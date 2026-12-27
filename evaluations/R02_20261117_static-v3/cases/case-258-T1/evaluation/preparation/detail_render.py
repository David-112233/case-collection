"""Case-258 detail render, run as a separate process by light_content_zoom.py (structure from case-249).

Usage: python -I detail_render.py <request.json> <response.json>

Rules render_baseline.detail_crops: a box is only one twentieth of the page width, so the Judge gets an enlarged image
of the boxes. The collector captures at CSS scale only, so this probe renders the same subject file at 1280x900 with
the same SwiftShader flags. A first 1x screenshot gives the crop: the bounding box of the clearly coloured pixels
(channel spread above saturation_min; the input asks for a black page and a grey floor, so colour means boxes), plus a
margin. When nothing is coloured, or the colour covers most of the page (a tinted floor), a fixed page region is used.
The crop is then rendered natively at the largest whole device scale that keeps it under max_side_px. Same procedure
for GT and every output; no DOM, selector or output-specific location. The page screenshot stays the primary evidence.

It also reports, per static state, whether a person can scroll the page (real mouse wheel and End key). A 3D scene often
overflows a page whose overflow is hidden; the collector's full-document image is then wider than the page a person sees
(GT: 1380 px for a 1280 px page), so light_content_zoom.py sends the viewport image instead for such states.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case258-detail-render/1.1"


def colour_box(image, spread):
    from PIL import ImageChops
    r, g, b = image.convert("RGB").split()
    high = ImageChops.lighter(ImageChops.lighter(r, g), b)
    low = ImageChops.darker(ImageChops.darker(r, g), b)
    return ImageChops.subtract(high, low).point(lambda v: 255 if v > spread else 0).getbbox()


def crop_box(image, s):
    W, H = image.size
    box, source = colour_box(image, s["saturation_min"]), "coloured_pixels"
    if box:
        m = s["margin_px"]
        box = (max(0, box[0] - m), max(0, box[1] - m), min(W, box[2] + m), min(H, box[3] + m))
    if not box or (box[2] - box[0]) * (box[3] - box[1]) > s["max_area_share"] * W * H:
        f = s["fallback_region_fraction"]
        box, source = (round(f[0] * W), round(f[1] * H), round(f[2] * W), round(f[3] * H)), "fixed_region"
    scale = max(1, min(s["max_scale"], s["max_side_px"] // max(box[2] - box[0], box[3] - box[1])))
    return box, scale, source


def main(request_path, response_path):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import swiftshader_launch
    swiftshader_launch.install()
    from playwright.sync_api import sync_playwright
    from PIL import Image
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            def shot(scale, clip=None):
                page = browser.new_page(viewport=request["viewport"], device_scale_factor=scale,
                                        locale="zh-CN", timezone_id="America/New_York")
                page.goto(url, wait_until="load", timeout=30000)
                page.evaluate("async()=>{await document.fonts.ready;}")
                page.wait_for_timeout(1000)
                page.mouse.move(-10, -10)
                png = page.screenshot(scale="device", **({"clip": clip} if clip else {}))
                page.close()
                return Image.open(io.BytesIO(png)).convert("RGB")
            def scrolls(viewport):
                page = browser.new_page(viewport=viewport, device_scale_factor=1, locale="zh-CN", timezone_id="America/New_York")
                page.goto(url, wait_until="load", timeout=30000)
                page.wait_for_timeout(300)
                page.mouse.move(viewport["width"] / 2, viewport["height"] / 2)
                for dx, dy in ((0, 600), (600, 0)):
                    page.mouse.wheel(dx, dy)
                    page.wait_for_timeout(200)
                page.keyboard.press("End")
                page.wait_for_timeout(300)
                moved = page.evaluate("()=>window.scrollX!==0||window.scrollY!==0")
                page.close()
                return moved
            scrollable = {name: scrolls(vp) for name, vp in request["state_viewports"].items()}
            box, scale, source = crop_box(shot(1), request)
            shot(scale, {"x": box[0], "y": box[1], "width": box[2] - box[0], "height": box[3] - box[1]}).save(request["out"])
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps({"version": VERSION, "status": "RENDERED", "crop_box_css_px": list(box),
                                               "device_scale_factor": scale, "crop_source": source, "scrollable": scrollable}), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
