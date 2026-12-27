"""Cut the full-page image sent to the Judge down to what a person can reach on the page.

A full-page screenshot also contains overflow that the page hides (overflow: hidden). Found in case-258: a 1280 px page
was shown to the Judge 1380 px wide, so the scene looked shifted to the left. Reachable size = viewport + how far real
mouse wheel and key input scrolls the window. window.scrollTo is not used, because it also moves a page whose overflow
is hidden. No selector or DOM fact is read; the same procedure runs for GT and every output.

Judge images (inside the case's own `_image_sources` wrapper, right after the original selection):
    chosen = _ORIGINAL(request, directory, config)
    chosen = visible_page.cut_hidden_overflow(request, directory, config, SUBJECT_HTML)
A case without its own wrapper calls visible_page.install(config, subject_html) instead (never both).
Frozen Judge config: "visible_page": {"state_viewports": {<static state>: {"width": .., "height": ..}, ...}}.
Program probes: reach(page) on a page not used for screenshots afterwards, or cut(image, extent).
Command line (used by extents()): python -I visible_page.py <request.json> <response.json>
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = "visible-page/1.0"
SLACK = 2                # px: a rounded document size is not hidden overflow
_EXTENTS = {}


def _settled(page):
    """Scroll offset once it stops changing (smooth scrolling); at most 3 s."""
    last = None
    for _ in range(20):
        now = page.evaluate("()=>[window.scrollX,window.scrollY]")
        if now == last:
            return now
        last = now
        page.wait_for_timeout(150)
    return last


def reach(page):
    """[width, height] in CSS px that a person can reach. Leaves the page scrolled."""
    size = page.viewport_size
    w, h = size["width"], size["height"]
    far = [0, 0]

    def act(action):
        action()
        page.wait_for_timeout(50)
        x, y = _settled(page)
        far[0], far[1] = max(far[0], x), max(far[1], y)
    for x, y in ((w / 2, h / 2), (w - 4, h - 4)):
        page.mouse.move(x, y)
        act(lambda: page.mouse.wheel(0, 100000))
        act(lambda: page.mouse.wheel(100000, 0))
    act(lambda: page.keyboard.press("End"))
    act(lambda: page.keyboard.press("ArrowRight"))
    return [w + round(far[0]), h + round(far[1])]


def cut(image, extent):
    """The image, which starts at the document origin, without the part nobody can reach; never enlarged."""
    size = tuple(full if full - seen <= SLACK else seen for full, seen in zip(image.size, extent))
    return image if size == image.size else image.crop((0, 0, *size))


def extents(html, state_viewports):
    """{state: [width, height]}, measured once per subject file; None when the probe failed twice."""
    from scripts.eval_rules_generation.runtime.common import sha
    key = (sha(Path(html)), json.dumps(state_viewports, sort_keys=True))
    if key not in _EXTENTS:
        _EXTENTS[key] = None
        for _ in range(2):
            with tempfile.TemporaryDirectory(prefix="visible_page_") as folder:
                request, response = Path(folder) / "request.json", Path(folder) / "response.json"
                request.write_text(json.dumps({"html": str(html), "viewports": state_viewports}), encoding="utf-8")
                try:
                    subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), str(request), str(response)],
                                   check=True, timeout=180, capture_output=True)
                    _EXTENTS[key] = json.loads(response.read_text(encoding="utf-8"))["extent"]
                    break
                except (subprocess.SubprocessError, OSError, ValueError, KeyError):
                    continue
    return _EXTENTS[key]


def _cut_asset(source, directory, crop_directory, extent):
    from PIL import Image
    from scripts.eval_rules_generation.runtime import light_judge as legacy
    from scripts.eval_rules_generation.runtime.common import fingerprint, sha
    path = legacy._source_path(source, directory)
    if sha(path) != source["sha256"]:
        raise ValueError("Source image changed before cutting hidden overflow")
    with Image.open(path) as image:
        seen = cut(image, extent)
        if seen is image:
            return source
        identity = fingerprint({"source": source["sha256"], "visible_size": list(seen.size)})
        destination = Path(crop_directory) / ("page-" + identity + ".png")
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            seen.convert("RGB").save(destination)
    return {"asset_id": "page-" + identity[:20], "kind": source["kind"], "sample_id": source.get("sample_id"),
            "path": destination.name, "absolute_path": str(destination.resolve()), "sha256": sha(destination),
            "width": seen.size[0], "height": seen.size[1], "crop_source_asset_id": source["asset_id"],
            "crop_box": [0, 0, *seen.size], "boundary": "full-page image without the overflow that the page hides"}


def cut_hidden_overflow(request, directory, config, subject_html):
    """Replace each full-page image that shows hidden overflow. Records `page_image` on every sample it looks at.

    A failed probe keeps the image as captured and records PROBE_FAILED, so evidence is never removed.
    """
    settings = config.get("visible_page")
    if not settings:
        return request["assets"]
    crop_directory = config.get("light_asset_directory")
    if not crop_directory or not subject_html:
        raise ValueError("visible_page requires light_asset_directory and the subject HTML path")
    by_id = {a["asset_id"]: a for a in request["assets"]}
    replaced = False
    for sample in request.get("samples", []):
        pages = [a for a in sample.get("asset_ids", []) if by_id.get(a, {}).get("kind") == "document_context"]
        states = [s for s in sample.get("state_templates", []) if s in settings["state_viewports"]]
        if len(pages) != 1:
            continue
        if len(states) != 1:
            raise ValueError("visible_page.state_viewports must name the state of every full-page image: "
                             + ",".join(sample.get("state_templates", [])))
        extent = extents(subject_html, settings["state_viewports"])
        if extent is None:
            sample["page_image"] = "PROBE_FAILED"
            continue
        page = _cut_asset(by_id[pages[0]], directory, crop_directory, extent[states[0]])
        if page["asset_id"] == pages[0]:
            sample["page_image"] = "AS_CAPTURED"
            continue
        sample["page_image"] = "HIDDEN_OVERFLOW_CUT"
        sample["asset_ids"] = [page["asset_id"] if a == pages[0] else a for a in sample["asset_ids"]]
        by_id[page["asset_id"]] = page
        replaced = True
    if replaced:
        used = {a for sample in request["samples"] for a in sample["asset_ids"]}
        request["assets"] = [a for key, a in by_id.items() if key in used]
    return request["assets"]


def install(config, subject_html):
    """For a case without its own `_image_sources` wrapper."""
    if not config.get("visible_page"):
        return False
    from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
    original = light._image_sources

    def image_sources(request, directory, config):
        original(request, directory, config)
        return cut_hidden_overflow(request, directory, config, subject_html)
    light._image_sources = image_sources
    return True


def main(request_path, response_path):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import swiftshader_launch
    swiftshader_launch.install()
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    extent = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            for state, viewport in request["viewports"].items():
                page = browser.new_page(viewport=viewport, device_scale_factor=1, locale="zh-CN", timezone_id="America/New_York")
                page.goto(url, wait_until="load", timeout=30000)
                page.evaluate("async()=>{await document.fonts.ready;}")
                page.wait_for_timeout(500)
                extent[state] = reach(page)
                page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps({"version": VERSION, "extent": extent}), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
