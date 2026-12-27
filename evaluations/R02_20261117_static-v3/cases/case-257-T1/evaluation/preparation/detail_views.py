"""Case-257 enlarged views for the Judge, rendered natively at 3x (rules render_baseline.detail_crops).

Usage: python -I detail_views.py <request.json> <response.json>

Why this case needs them: at 1280x900 the lit edges, the dark lines on the glass and sills and the rounded ends are
1-3 px, the door knob is about 4 px and the fence posts are about 15 px wide. An upscaled page screenshot holds no
more detail, so the same subject file is rendered again at device scale 3.

Which parts, from the input: the roof, gable, windows, door and porch fill the upper four fifths of the picture; the
deck, stairs, fence and the figure fill the lower half. The upper band reaches down to the feet of the porch posts and
the foot of the doorway. So the house box is cut into an upper band (0-80%) and a lower
band (50-100%), each split into a left and a right view that overlap in the middle (where the nearest wall corner, the
stairs and the figure stand). The views together cover the whole house, so a different layout loses nothing.
REQUIREMENT_VIEWS says which band each Requirement needs; page-level and viewpoint rules (SR-01, SR-03) use the page
image only.

The house box is the bounding box of pixels that clearly differ from the page corner colour, on the part of the page a
person can reach (evaluation_common/visible_page.py). When everything differs (ground, gradient) the box is the page and the scale
drops to 2 to keep the image size bounded. No selector, DOM or output-specific location; the same for GT and outputs.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case257-detail-views/1.0"
STATE = "wide"
VIEWPORT = {"width": 1280, "height": 900}
# Fractions of the house box: left, top, right, bottom.
VIEWS = {"upper_left": (0.0, 0.0, 0.56, 0.80), "upper_right": (0.44, 0.0, 1.0, 0.80),
         "lower_left": (0.0, 0.50, 0.56, 1.0), "lower_right": (0.44, 0.50, 1.0, 1.0)}
UPPER, LOWER = ("upper_left", "upper_right"), ("lower_left", "lower_right")
REQUIREMENT_VIEWS = {"SR-01": (), "SR-02": LOWER, "SR-03": (), "SR-04": LOWER, "SR-05": LOWER, "SR-06": LOWER,
                     "SR-07": LOWER, "SR-08": LOWER, "SR-09": UPPER, "SR-10": UPPER, "SR-11": UPPER,
                     "SR-12": UPPER, "SR-13": UPPER}
SCALE, MARGIN, MAX_PIXELS = 3, 12, 3_400_000


def views_for(evidence_id):
    return REQUIREMENT_VIEWS[evidence_id.split(".")[0]]


def view_box(house, fractions, size):
    x0, y0, x1, y1 = house
    w, h = x1 - x0, y1 - y0
    left, top, right, bottom = fractions
    return (max(0, round(x0 + left * w) - MARGIN), max(0, round(y0 + top * h) - MARGIN),
            min(size[0], round(x0 + right * w) + MARGIN), min(size[1], round(y0 + bottom * h) + MARGIN))


def main(request_path, response_path):
    here = Path(__file__).resolve()
    sys.path[:0] = [str(here.parent), str(here.parents[6] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    from PIL import Image
    from playwright.sync_api import sync_playwright
    from case_page_facts import LOOSE, content_mask
    from visible_page import cut, reach
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url, out = Path(request["html"]).resolve().as_uri(), Path(request["out"])
    out.mkdir(parents=True, exist_ok=True)
    result = {"version": VERSION, "views": {}}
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
            png = page.screenshot(full_page=True)
            extent = reach(page)
            page.close()
            with Image.open(io.BytesIO(png)) as image:
                seen = cut(image.convert("RGB"), extent)
            house = content_mask(seen, seen.getpixel((0, 0)), LOOSE).getbbox()
            result.update(visible_size=list(seen.size), house_box=house)
            if house:
                boxes = {name: view_box(house, f, seen.size) for name, f in VIEWS.items()}
                largest = max((b[2] - b[0]) * (b[3] - b[1]) for b in boxes.values())
                scale = next((s for s in range(SCALE, 0, -1) if largest * s * s <= MAX_PIXELS), 1)
                page = opened(scale)
                for name, b in boxes.items():
                    target = out / (name + ".png")
                    page.screenshot(path=str(target), full_page=True, scale="device",
                                    clip={"x": b[0], "y": b[1], "width": b[2] - b[0], "height": b[3] - b[1]})
                    with Image.open(target) as image:
                        result["views"][name] = {"file": target.name, "crop_box_css_px": list(b), "scale": scale,
                                                 "width": image.width, "height": image.height}
                page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
