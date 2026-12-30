"""Case-264 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. No selector, class name or page code is read.
- 1280x900 and 500x800 at 2x, 1920x1080 at 1x: hole edges, papers, shadows, page border and brand text from the screenshot (paper_picture.read).
- All three sizes: space taken by scrollbars, and how far real wheel and key input moves the page; the visible text of the page.
- 1280x900: screenshots at uneven steps over 2 s; then the pointer goes to the four corners, to papers on every side and to the brand text,
  rests there and clicks each place once, with a screenshot after every step.
Written 2026-12-27 before any case-264 model output existed; GT was used only to check the probe.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case264-page-facts/1.0"
SCALES = {"wide": 2, "xwide": 1, "narrow": 2}


def changed(a, b):
    """Pixels that clearly differ and belong to a patch at least 2 px wide and high; without a GPU a slanted edge of the very same page is now
    and then drawn one pixel differently, and such thin lines are not a change."""
    import numpy as np
    if a.shape != b.shape:
        return a.shape[0] * a.shape[1]
    d = np.abs(a.astype(int) - b.astype(int)).max(-1) > 6      # low: the papers are dark, a moving edge changes them by 10 to 50 levels
    return int((d[1:, 1:] & d[:-1, 1:] & d[1:, :-1] & d[:-1, :-1]).sum())


def places(brand, vp):
    """Where to point, in CSS px: near the corners, papers on every side, floor, and the middle of icon, name and tagline when they were found."""
    w, h = vp["width"], vp["height"]
    out = [[8, 8], [w - 9, 8], [8, h - 9], [w - 9, h - 9]]
    out += [[fx * w, fy * h] for fx, fy in ((.1, .5), (.3, .15), (.5, .08), (.75, .2), (.9, .5), (.7, .85), (.5, .92), (.25, .8), (.5, .34))]
    for key in ("icon", "name", "tag"):
        if brand.get(key):
            x0, y0, x1, y1 = brand[key]["box"]
            out.append([(x0 + x1) / 2, (y0 + y1) / 2])
    return [[round(x), round(y)] for x, y in out]


def main(request_path, response_path):
    here = Path(__file__).resolve()
    sys.path[:0] = [str(here.parent), str(here.parents[6] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    import numpy as np
    from PIL import Image
    from playwright.sync_api import sync_playwright
    import paper_picture
    import visible_page
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    facts = {"version": VERSION, "viewports": {}, "dynamic": None}
    env = request.get("environment", {})
    skip = request.get("skip", [])          # only the variant tests leave parts out
    pixels = lambda png: np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            for name, vp in request["viewports"].items():
                page = browser.new_page(viewport=vp, device_scale_factor=SCALES[name], **env)
                page.goto(url, wait_until="load", timeout=30000)
                page.evaluate("async()=>{await document.fonts.ready;}")
                page.wait_for_timeout(1000)
                shot = page.screenshot()
                if request.get("keep_pictures"):          # only the variant tests ask for it
                    (Path(request["keep_pictures"]) / (name + ".png")).write_bytes(shot)
                entry = {"viewport": vp, "scale": SCALES[name], "picture": paper_picture.read(pixels(shot), SCALES[name])}
                entry["text"] = page.evaluate("()=>document.body?document.body.innerText+'\\n'+[...document.querySelectorAll('svg text')].map(t=>t.textContent).join('\\n'):''")
                entry["gutter"] = page.evaluate("()=>[innerWidth-document.documentElement.clientWidth,innerHeight-document.documentElement.clientHeight]")
                extent = [vp["width"], vp["height"]] if "scroll" in skip else visible_page.reach(page)
                entry["max_scroll"] = [extent[0] - vp["width"], extent[1] - vp["height"]]
                facts["viewports"][name] = entry
                page.close()
            if "dynamic" not in skip:
                vp = request["viewports"]["wide"]
                away = (vp["width"] - 1, 1)
                page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
                page.goto(url, wait_until="load", timeout=30000)
                page.evaluate("async()=>{await document.fonts.ready;}")
                page.mouse.move(*away)
                page.wait_for_timeout(700)
                first, idle = pixels(page.screenshot()), []
                for ms in (300, 450, 550, 700):          # uneven steps up to 2 s: a loop cannot be in the same phase every time
                    page.wait_for_timeout(ms)
                    second = pixels(page.screenshot())
                    idle.append(changed(first, second))
                spots, hover, click = places(facts["viewports"]["wide"]["picture"]["brand"], vp), [], []
                for x, y in spots:
                    page.mouse.move(x, y, steps=4)
                    page.wait_for_timeout(250)
                    hover.append(changed(second, pixels(page.screenshot())))
                for x, y in spots:
                    page.mouse.click(x, y)
                    page.mouse.move(*away)
                    page.wait_for_timeout(300)
                    click.append(changed(second, pixels(page.screenshot())))
                facts["dynamic"] = {"idle_steps": idle, "places": spots, "hover_changed_px": hover, "click_changed_px": click}
                page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
