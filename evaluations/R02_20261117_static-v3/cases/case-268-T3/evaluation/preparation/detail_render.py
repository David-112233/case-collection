"""Case-268 enlarged image of the envelope, run as a separate process by light_content_zoom.py.

Usage: python -I detail_render.py <request.json> <response.json>

Rules render_baseline.detail_crops: the fold lines, the string, the bow and the letter's text are small, so the Judge gets a 3x image rendered
at a higher device scale from the same subject file at 1280x900 (not an upscale). The operations of case_actions.py are
replayed up to the requested state. The cut is the bounding box of everything that differs from the page background,
the line of text included, plus a margin: the same procedure for GT and every model output, no DOM or output-specific location.
A page with nothing on its background keeps the middle of the viewport. The page screenshot stays the primary evidence.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case268-detail-render/1.0"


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
    result = {"version": VERSION, "status": "UNRESOLVED"}
    env = {"locale": "zh-CN", "timezone_id": "America/New_York"}

    def replay(browser, scale):
        page = browser.new_page(viewport=vp, device_scale_factor=scale, **env)
        page.goto(Path(request["html"]).resolve().as_uri(), wait_until="load", timeout=45000)
        page.evaluate("async()=>{await document.fonts.ready;}")
        case_actions.outside(page)
        page.wait_for_timeout(1000)
        for operation in request["operations"]:
            case_actions.OPS[operation](page)
        png = page.screenshot(scale="device")
        page.close()
        return png

    points = []
    original = case_actions.target

    def remember(page, name):
        points.append(original(page, name))
        return points[-1]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            case_actions.target = remember
            small = case_scene.load(replay(browser, 1))
            _, masks = case_scene.scene(small)
            box = case_scene.box_of(masks["content"])
            source = "content"
            if not box:
                box, source = [vp["width"] // 4, vp["height"] // 6, vp["width"] * 3 // 4, vp["height"] * 5 // 6], "fallback"
            m = settings["margin_px"]
            box = [max(0, box[0] - m), max(0, box[1] - m), min(vp["width"], box[2] + m), min(vp["height"], box[3] + m)]
            scale = min(settings["scale"], settings["max_side_px"] / max(box[2] - box[0], box[3] - box[1]))
            queue = iter(list(points))
            case_actions.target = lambda page, name: next(queue)      # the points found at 1x, in the same order
            png = replay(browser, scale)
        finally:
            browser.close()
    with Image.open(io.BytesIO(png)) as image:
        cut = [round(v * scale) for v in box]
        image.convert("RGB").crop(cut).save(request["out"])
    result.update(status="RENDERED", crop_box_css_px=box, crop_source=source, device_scale_factor=scale)
    Path(response_path).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
