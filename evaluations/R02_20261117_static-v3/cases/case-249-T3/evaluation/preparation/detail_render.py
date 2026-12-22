"""Case-249 2x detail render, run as a separate process by light_content_zoom.py.

Usage: python -I detail_render.py <request.json> <response.json>

Rules measure_policy.detail_crops: the top face, the left side face and the door window are small, so the Judge
gets a zoom rendered separately at device scale 2 (render_baseline.detail_crop_device_scale_factor). The collector
always captures at CSS scale, so this probe renders the same subject file at 1280x800, device scale 2, with the
same SwiftShader flags, replays the declared steps up to the requested state (default: load; playing: click the
play key at the case-frozen locator's point, pointer outside, 1 s; back: then click again, pointer outside, 1 s),
and crops one fixed region of the viewport, given as fractions, at native 2x pixels. One region covers all three
parts: the input puts the walkman in the middle of the page at two thirds of the page height. The region is the
same for GT and every model output and uses no DOM, selector or output-specific location. The full-page
screenshot from the collector stays the primary evidence; this image is supplementary.
"""
import json
import sys
from pathlib import Path

VERSION = "case249-detail-render/1.0"
STEPS = {"default": 0, "playing": 1, "back": 2}


def main(request_path, response_path):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import swiftshader_launch
    swiftshader_launch.install()
    from playwright.sync_api import sync_playwright
    from PIL import Image
    import io
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    state, region, scale = request["state"], request["region_fraction"], request["scale"]
    vp = request["viewport"]
    W, H = vp["width"], vp["height"]
    result = {"version": VERSION, "state": state, "status": "UNRESOLVED"}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            page = browser.new_page(viewport=vp, device_scale_factor=scale,
                                    locale="zh-CN", timezone_id="America/New_York")
            page.goto(Path(request["html"]).resolve().as_uri(), wait_until="load", timeout=30000)
            page.evaluate("async()=>{await document.fonts.ready;}")
            page.wait_for_timeout(1000)
            page.mouse.move(-10, -10)
            clicks = STEPS[state]
            if clicks:
                point = page.evaluate(Path(request["locator"]).read_text(encoding="utf-8"))
                result["locator"] = point
                if not point:
                    result["reason"] = "LOCATOR_GAP"
                    Path(response_path).write_text(json.dumps(result), encoding="utf-8")
                    return
                for _ in range(clicks):
                    page.mouse.click(point["x"], point["y"])
                    page.mouse.move(-10, -10)
                    page.wait_for_timeout(1000)
            png = page.screenshot(scale="device")
        finally:
            browser.close()
    with Image.open(io.BytesIO(png)) as image:
        box = (round(region[0] * W * scale), round(region[1] * H * scale),
               round(region[2] * W * scale), round(region[3] * H * scale))
        image.convert("RGB").crop(box).save(request["out"])
    result.update(status="RENDERED", crop_box_device_px=list(box), device_scale_factor=scale)
    Path(response_path).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
