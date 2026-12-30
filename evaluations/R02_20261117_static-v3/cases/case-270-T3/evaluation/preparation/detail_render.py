"""Case-270 enlarged images of the ornament and the button, run as a separate process by light_content_zoom.py.

Usage: python -I detail_render.py <request.json> <response.json>

Rules render_baseline.detail_crops: blocks, lettering, shadow and grid lines are small, so the Judge gets 3x images
rendered at a higher device scale from the same subject file at 1280x900 (not an upscale). The operations of
case_actions.py are replayed up to the requested state. Cuts are found in the page itself, the same way for GT and every
model output (case_scene.py): the box of the ornament with its shadow and wire frame, and the box of the button, each
plus a margin. Without an ornament the middle of the page is kept, without a button the upper left corner. The page
screenshot stays the primary evidence.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case270-detail-render/1.0"


def main(request_path, response_path):
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(here.parents[5] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    import case_actions
    import case_scene
    from playwright.sync_api import sync_playwright
    from PIL import Image
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    vp, settings = request["viewport"], request["settings"]
    env = {"locale": "zh-CN", "timezone_id": "America/New_York"}

    def replay(browser, scale):
        page = browser.new_page(viewport=vp, device_scale_factor=scale, **env)
        page.goto(Path(request["html"]).resolve().as_uri(), wait_until="load", timeout=45000)
        page.evaluate("async()=>{await document.fonts.ready;}")
        case_actions.outside(page)
        page.wait_for_timeout(1000)
        for operation in request["operations"]:
            case_actions.OPS[operation](page)
        png, button = page.screenshot(scale="device"), case_scene.button(page)
        page.close()
        return png, button

    def cut_box(crop, png, button):
        if crop == "button":
            return (button["box"], "button") if button else ([0, 0, 320, 120], "fallback")
        facts = case_scene.scene(case_scene.load(png), button)
        return (facts["box"], "ornament") if "box" in facts else ([vp["width"] // 4, vp["height"] // 6, vp["width"] * 3 // 4, vp["height"] - 10], "fallback")

    done, images = {}, {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            small, button = replay(browser, 1)
            for crop in request["out"]:
                box, source = cut_box(crop, small, button)
                m = settings["margin_px"]
                box = [max(0, int(box[0] - m)), max(0, int(box[1] - m)), min(vp["width"], int(box[2] + m)), min(vp["height"], int(box[3] + m))]
                scale = min(settings["scale"], round(settings["max_side_px"] / max(box[2] - box[0], box[3] - box[1]), 3))
                if scale not in images:
                    images[scale] = replay(browser, scale)[0]
                with Image.open(io.BytesIO(images[scale])) as image:
                    image.convert("RGB").crop([round(v * scale) for v in box]).save(request["out"][crop])
                done[crop] = {"crop_box_css_px": box, "crop_source": source, "device_scale_factor": scale}
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps({"version": VERSION, "status": "RENDERED", "crops": done}), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
