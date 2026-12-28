"""Case-266 enlarged views, run as a separate process by light_content_zoom.py.

Usage: python -I detail_render.py <request.json> <response.json>

Rules render_baseline.detail_crops: the burger's layers are a few to twenty-odd pixels thick, so the Judge gets views
rendered at a higher device scale from the same subject file at 1280x900 (not an upscale). The operations of
case_actions.py are replayed up to the requested state. Two regions, found the same way for GT and every model output:
"switches" is the box around the eight names and their switches; "card" is the card's outline, and without one everything
that stands to the right of the list. A page where neither is found gives its whole content, an empty page the viewport's
middle. The page screenshot stays the primary evidence.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case266-detail-render/1.0"


def main(request_path, response_path):
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(here.parents[5] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    import case_actions
    import numpy as np
    from playwright.sync_api import sync_playwright
    from PIL import Image
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    vp, settings, region = request["viewport"], request["settings"], request["region"]
    env = {"locale": "zh-CN", "timezone_id": "America/New_York"}

    def replay(browser, scale):
        page = browser.new_page(viewport=vp, device_scale_factor=scale, **env)
        page.goto(Path(request["html"]).resolve().as_uri(), wait_until="load", timeout=45000)
        page.evaluate("async()=>{await document.fonts.ready;}")
        case_actions.outside(page)
        page.wait_for_timeout(400)
        return page

    def content_box(a, facts, part):
        x1, y1, x2, y2 = (int(v) for v in part)
        mask = np.abs(a[y1:y2, x1:x2] - np.array(facts["background"])).max(2) > 22
        ys, xs = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
        return [int(xs[0]) + x1, int(ys[0]) + y1, int(xs[-1]) + 1 + x1, int(ys[-1]) + 1 + y1] if len(ys) else None

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            page = replay(browser, 1)
            for operation in request["operations"]:
                case_actions.run(page, operation)
            a, facts = case_actions.shot(page), case_actions.look(page)
            page.close()
            points = [u for u in case_actions.USED]
            if region == "switches":
                box, source = facts["list_box"], "names_and_switches"
            else:
                box, source = facts.get("card"), "card_outline"
                if not box and facts["list_box"]:
                    box, source = content_box(a, facts, facts["right_part"]), "right_of_list"
            if not box or box[2] - box[0] < 20 or box[3] - box[1] < 20:
                box, source = content_box(a, facts, [0, 0, vp["width"], vp["height"]]), "whole_content"
            if not box:
                box, source = [vp["width"] // 4, vp["height"] // 6, vp["width"] * 3 // 4, vp["height"] * 5 // 6], "fallback"
            m = settings["margin_px"]
            box = [max(0, round(box[0]) - m), max(0, round(box[1]) - m), min(vp["width"], round(box[2]) + m), min(vp["height"], round(box[3]) + m)]
            limit = settings["max_side_px"] if len(request["operations"]) == 0 or request["operations"] == ["all_on"] else settings["small_side_px"]
            scale = min(settings["scale"], limit / max(box[2] - box[0], box[3] - box[1]))
            page = replay(browser, scale)
            for what, point, source_ in points:            # the clicks found at 1x, in the same order
                if point:
                    page.mouse.click(*point)
                    page.wait_for_timeout(200)
            case_actions.outside(page)
            page.wait_for_timeout(800)
            png = page.screenshot(scale="device")
        finally:
            browser.close()
    with Image.open(io.BytesIO(png)) as image:
        image.convert("RGB").crop([round(v * scale) for v in box]).save(request["out"])
    Path(response_path).write_text(json.dumps({"version": VERSION, "status": "RENDERED", "crop_box_css_px": box, "crop_source": source,
                                               "device_scale_factor": scale}), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
