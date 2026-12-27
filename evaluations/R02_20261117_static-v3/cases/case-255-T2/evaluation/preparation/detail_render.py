"""Case-255 enlarged detail render, run as a separate process by light_content_zoom.py.

Usage: python -I detail_render.py <request.json> <response.json>

Rules render_baseline.detail_crops: the fold, the fold bar, the buttons and the sliders are small, so the Judge gets
an enlarged image of the region a condition is about, rendered at a higher device scale from the same subject file
at 1280x900 (not an upscale of the 1x screenshot). The declared operations (case_actions.py) are replayed up to the
requested state. Regions are fixed fractions of the viewport taken from where the input puts the parts, the same for
GT and every model output; no DOM, selector or output-specific location. The full-page screenshot stays the primary
evidence; this image is supplementary.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case255-detail-render/1.0"


def main(request_path, response_path):
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(here.parents[5] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    import case_actions
    from playwright.sync_api import sync_playwright
    from PIL import Image
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    vp, scale, region = request["viewport"], request["scale"], request["region_fraction"]
    result = {"version": VERSION, "status": "UNRESOLVED"}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            page = browser.new_page(viewport=vp, device_scale_factor=scale, locale="zh-CN", timezone_id="America/New_York")
            page.goto(Path(request["html"]).resolve().as_uri(), wait_until="load", timeout=45000)
            page.evaluate("async()=>{await document.fonts.ready;}")
            page.wait_for_timeout(1000)
            case_actions.outside(page)
            try:
                for operation in request["operations"]:
                    case_actions.OPS[operation](page)
            except case_actions.Gap as gap:
                result["reason"] = str(gap)
                Path(response_path).write_text(json.dumps(result), encoding="utf-8")
                return
            png = page.screenshot(scale="device")
        finally:
            browser.close()
    with Image.open(io.BytesIO(png)) as image:
        box = [round(region[0] * vp["width"] * scale), round(region[1] * vp["height"] * scale),
               round(region[2] * vp["width"] * scale), round(region[3] * vp["height"] * scale)]
        image.convert("RGB").crop(box).save(request["out"])
    result.update(status="RENDERED", crop_box_device_px=box, device_scale_factor=scale)
    Path(response_path).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
