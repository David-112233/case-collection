"""Case-256 fact probe, run as a separate process by case_program_proofs (structure from case-254).

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. Nothing is located by selectors, class names or
DOM structure. For each viewport (1280x900, 768x1024), on one full-page screenshot and the live page:
- scroll: how far real mouse wheel and keyboard input move the window in x and y (evaluation_common/visible_page.py; not
  window.scrollTo, which also moves a page whose overflow is hidden), and whether a mouse wheel over the
  page centre changes the view (catches an inner scroll container);
- the full-page screenshot is cut to the part a person can reach, so hidden overflow does not move the edges;
- border: the most common colour of the top pixel rows; for each side, 61 scanlines between 20% and 80% of
  that side run inward while the colour stays the same. Reported per side: the share of scanlines that start
  with that colour, and the most common run length (the border thickness where no letter covers it).
Chromium runs with the SwiftShader flags (swiftshader_launch.py), as for every capture of this case.
Written 2026-12-27 before any case-256 model output existed; GT was used only to check the probe.
"""
import io
import json
import sys
from collections import Counter
from pathlib import Path

VERSION = "case256-page-facts/1.2"
TOLERANCE = 24      # per-channel difference still counted as the border colour
SCANLINES = 61
MAX_RUN = 0.3       # scanlines stop after this share of the page width
SIZE_JS = """()=>{const d=document.documentElement;
 return {inner:[window.innerWidth,window.innerHeight],client:[d.clientWidth,d.clientHeight],
         scroll:[d.scrollWidth,d.scrollHeight]};}"""


def border(png, extent):
    from PIL import Image
    import visible_page
    with Image.open(io.BytesIO(png)) as image:
        image = visible_page.cut(image.convert("RGB"), extent)
        w, h = image.size
        px = image.load()
        top = Counter(px[x, y] for y in (2, 3) for x in range(0, w, 2))
        colour, count = top.most_common(1)[0]
        limit = round(w * MAX_RUN)

        def same(p):
            return max(abs(a - b) for a, b in zip(p, colour)) <= TOLERANCE

        def run(at):
            n = 0
            while n < limit and same(at(n)):
                n += 1
            return n
        spots = [0.2 + 0.6 * i / (SCANLINES - 1) for i in range(SCANLINES)]
        sides = {"top": [run(lambda n, x=round(f * w): px[x, min(n, h - 1)]) for f in spots],
                 "bottom": [run(lambda n, x=round(f * w): px[x, max(h - 1 - n, 0)]) for f in spots],
                 "left": [run(lambda n, y=round(f * h): px[n, y]) for f in spots],
                 "right": [run(lambda n, y=round(f * h): px[w - 1 - n, y]) for f in spots]}
        out = {"size": [w, h], "colour": list(colour), "top_row_share": round(2 * count / (2 * w), 3), "sides": {}}
        for name, runs in sides.items():
            started = [r for r in runs if r >= 3]
            mode, n = Counter(started).most_common(1)[0] if started else (0, 0)
            out["sides"][name] = {"edge_share": round(len(started) / len(runs), 3), "thickness_px": mode,
                                  "thickness_share": round(n / len(runs), 3)}
        return out


def changed(a_png, b_png):
    from PIL import Image, ImageChops
    with Image.open(io.BytesIO(a_png)) as a, Image.open(io.BytesIO(b_png)) as b:
        diff = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).convert("L").point(lambda v: 255 if v > 8 else 0)
        return round(diff.histogram()[255] / (a.size[0] * a.size[1]), 6)


def main(request_path, response_path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[6] / "scripts/case_tools/evaluation_common"))
    import swiftshader_launch
    swiftshader_launch.install()
    from playwright.sync_api import sync_playwright
    import visible_page
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    facts = {"version": VERSION, "viewports": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            for name, vp in request["viewports"].items():
                page = browser.new_page(viewport=vp, device_scale_factor=1, **request.get("environment", {}))
                page.goto(url, wait_until="load", timeout=30000)
                page.evaluate("async()=>{await document.fonts.ready;}")
                page.wait_for_timeout(1000)
                scroll, full = page.evaluate(SIZE_JS), page.screenshot(full_page=True)
                before = page.screenshot()
                facts["viewports"][name] = {"viewport": vp, "scroll": scroll}
                page.mouse.move(vp["width"] / 2, vp["height"] / 2)
                page.mouse.wheel(0, 600)
                page.wait_for_timeout(500)
                facts["viewports"][name]["wheel_changed_share"] = changed(before, page.screenshot())
                extent = visible_page.reach(page)
                scroll["max_scroll"] = [extent[0] - vp["width"], extent[1] - vp["height"]]
                facts["viewports"][name]["border"] = border(full, extent)
                page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
