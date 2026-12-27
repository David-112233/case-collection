"""Case-262 enlarged view of the three overlapping letters for the Judge, rendered natively (rules render_baseline.detail_crops).

Usage: python -I letters_view.py <request.json> <response.json>

Why this case needs it: the black a is only visible inside the strokes of j and m, and at 1280x800 those strokes are about 80 px
wide. Whether the pieces join up to one a, how the arcs run, the notches of the m, the small grey-white corner at the foot and thin
outlines are decided by edges of a few px. The pieces only mean something together, so one view shows them all.

The view is found from the picture (poster_picture.py): full poster width, from the top of the highest to the bottom of the lowest
tall letter part (the dot, which is simple and well visible on the page image, is left out), plus a margin. Without any tall part the
page has no letters to enlarge and there is no view. 3x, less when the box is larger. The same for GT and every output.
Written 2026-12-27 before any case-262 model output existed.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case262-letters-view/1.0"
STATE, VIEWPORT = "wide", {"width": 1280, "height": 800}
SCALE, MARGIN, TALL, MAX_PIXELS = 3, 14, 0.18, 3_000_000


def view_box(poster, parts, size):
    """Box in page px, or None. `parts` are boxes on the poster in px."""
    x0, y0, x1, y1 = poster
    tall = [p for p in parts if p[3] - p[1] >= TALL * (y1 - y0)]
    if not tall:
        return None
    top, bottom = y0 + min(p[1] for p in tall), y0 + max(p[3] for p in tall)
    return [max(0, x0 - MARGIN), max(0, top - MARGIN), min(size[0], x1 + MARGIN), min(size[1], bottom + MARGIN)]


def view_scale(box):
    area = (box[2] - box[0]) * (box[3] - box[1])
    return next((s for s in (SCALE, 2.5, 2, 1.5) if area * s * s <= MAX_PIXELS), 1)


def main(request_path, response_path):
    here = Path(__file__).resolve()
    sys.path[:0] = [str(here.parent), str(here.parents[6] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    from PIL import Image
    from playwright.sync_api import sync_playwright
    from poster_picture import read_picture
    from visible_page import cut, reach
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url, target = Path(request["html"]).resolve().as_uri(), Path(request["out"]) / "letters.png"
    result = {"version": VERSION, "view": None}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)

        def opened(scale):
            page = browser.new_page(viewport=VIEWPORT, device_scale_factor=scale, locale="zh-CN", timezone_id="America/New_York")
            page.goto(url, wait_until="load", timeout=30000)
            page.evaluate("async()=>{await document.fonts.ready;}")
            page.wait_for_timeout(1000)
            return page
        try:
            page = opened(1)
            png, extent = page.screenshot(full_page=True), reach(page)
            page.close()
            with Image.open(io.BytesIO(png)) as image:
                seen = cut(image.convert("RGB"), extent)
            facts = read_picture(seen, letters=True)
            box = view_box(facts["poster"], facts["letters"]["ink_boxes_px"], seen.size) if facts["poster"] else None
            if box:
                scale = view_scale(box)
                page = opened(scale)
                page.screenshot(path=str(target), full_page=True, scale="device",
                                clip={"x": box[0], "y": box[1], "width": box[2] - box[0], "height": box[3] - box[1]})
                page.close()
                with Image.open(target) as image:
                    result["view"] = {"file": target.name, "poster_css_px": facts["poster"], "crop_box_css_px": box, "scale": scale,
                                      "width": image.width, "height": image.height}
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
