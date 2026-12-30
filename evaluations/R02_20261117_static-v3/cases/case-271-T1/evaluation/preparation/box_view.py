"""Case-271 enlarged view of the box for the Judge, rendered natively at 3x (rules render_baseline.detail_crops).

Usage: python -I box_view.py <request.json> <response.json>

Why this case needs it: at 1280x900 the grey line round the flaps and the dark line between the inner walls are one px wide, and the
visible inside is only about 60 px high, with a faint slanted boundary on its left wall. One view holds the whole box, because the
flaps, the mouth and the walls are judged against each other.

The box is found from the picture (box_picture.locate, no selector or DOM); the view is its bounding rectangle plus a margin, on the
part of the page a person can reach. A box drawn larger gets a smaller scale so that the image stays bounded; without any object
on the page there is no view. The same for GT and every output.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case271-box-view/1.0"
STATE, VIEWPORT = "wide", {"width": 1280, "height": 900}
MARGIN, MAX_PIXELS = 16, 2_600_000


def view_box(box, size):
    return (max(0, box[0] - MARGIN), max(0, box[1] - MARGIN), min(size[0], box[2] + MARGIN), min(size[1], box[3] + MARGIN))


def view_scale(box):
    area = (box[2] - box[0]) * (box[3] - box[1])
    return next((s for s in (3, 2.5, 2, 1.5) if area * s * s <= MAX_PIXELS), 1)


def main(request_path, response_path):
    here = Path(__file__).resolve()
    sys.path[:0] = [str(here.parent), str(here.parents[6] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    from PIL import Image
    from playwright.sync_api import sync_playwright
    from box_picture import locate
    from visible_page import cut, reach
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url, target = Path(request["html"]).resolve().as_uri(), Path(request["out"]) / "box.png"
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
            png = page.screenshot(full_page=True)
            extent = reach(page)
            page.close()
            with Image.open(io.BytesIO(png)) as image:
                seen = cut(image.convert("RGB"), extent)
            box = locate(seen)["box"]
            if box:
                b = view_box(box, seen.size)
                scale = view_scale(b)
                page = opened(scale)
                page.screenshot(path=str(target), full_page=True, scale="device",
                                clip={"x": b[0], "y": b[1], "width": b[2] - b[0], "height": b[3] - b[1]})
                page.close()
                with Image.open(target) as image:
                    result["view"] = {"file": target.name, "box_css_px": list(box), "crop_box_css_px": list(b),
                                      "scale": scale, "width": image.width, "height": image.height}
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
