"""Case-267 enlarged views for the Judge, rendered natively at a higher scale (rules render_baseline.detail_crops).

Usage: python -I detail_views.py <request.json> <response.json>

Why this case needs them: at 1280x900 the closed sandwich is about 320 px wide, its filling shows for a few to some
twenty pixels, the only visible hole of the cheese is 25x6 px and the two bits of the lower slice are smaller than 30 px.
- "closed" / "spread": the whole sandwich with its shadow, pointer away / pointer on it;
- "bubble": the speech bubble;
- "closed_rear": the upper half of the closed sandwich (rear edge of the upper slice);
- "closed_left", "closed_right": the left and the right half of its lower part (end and hole of the cheese; bits of the
  lower slice, right end of the cheese).
The places are found in the picture (sandwich_picture.py) and are the same shares of the sandwich for GT and every
output. Without a sandwich or a bubble the view shows a fixed part of the page, where input.json puts it.
Written 2026-12-28 before any case-267 model output existed.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case267-detail-views/1.0"
VIEWPORT = {"width": 1280, "height": 900}
SCALES = {"closed": 4, "spread": 4, "bubble": 6, "closed_rear": 5, "closed_left": 5, "closed_right": 5}
MAX_SIDE = 1680          # above about 6x the software renderer draws tilted layers with stair-step edges, so 5x is enough here


def regions(facts, spread):
    """{name: ([x0, y0, x1, y1] in CSS px, how it was found)}"""
    out = {}
    b, found = facts["sandwich"], "sandwich found in the picture"
    if not b:
        b, found = [480, 380, 800, 580], "fixed part of the page"
    W, H = b[2] - b[0], b[3] - b[1]
    out["closed"] = ([b[0] - .06 * W, b[1] - .06 * H, b[2] + .17 * W, b[3] + .22 * H], found)
    out["closed_rear"] = ([b[0], b[1] - .06 * H, b[2] + .02 * W, b[1] + .5 * H], found)
    out["closed_left"] = ([b[0] - .03 * W, b[1] + .35 * H, b[0] + .52 * W, b[3] + .03 * H], found)
    out["closed_right"] = ([b[0] + .48 * W, b[1] + .35 * H, b[2] + .03 * W, b[3] + .03 * H], found)
    s = spread["sandwich"] or b
    out["spread"] = ([s[0] - .05 * W, s[1] - .06 * H, s[2] + .15 * W, s[3] + .22 * H], found)
    q = facts["bubble"]
    out["bubble"] = ([q["box"][0] - 12, q["box"][1] - 12, q["box"][2] + 12, q["box"][3] + 12], "bubble found in the picture") if q else \
        ([b[0] - .65 * W, b[1] - .45 * H, b[0] + .1 * W, b[1] + .35 * H], "place left above the sandwich")
    limit = lambda v, top: min(max(0, round(v)), top)
    return {k: ([limit(v[0], 1279), limit(v[1], 899), max(limit(v[0], 1279) + 1, limit(v[2], 1280)), max(limit(v[1], 899) + 1, limit(v[3], 900))], how) for k, (v, how) in out.items()}


def main(request_path, response_path):
    here = Path(__file__).resolve()
    sys.path[:0] = [str(here.parent), str(here.parents[6] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    import case_actions
    import sandwich_picture as pic
    from PIL import Image
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url, out = Path(request["html"]).resolve().as_uri(), Path(request["out"])
    result = {"version": VERSION, "views": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            def fresh(scale):
                page = browser.new_page(viewport=VIEWPORT, device_scale_factor=scale, locale="zh-CN", timezone_id="America/New_York")
                page.goto(url, wait_until="load", timeout=30000)
                page.evaluate("async()=>{await document.fonts.ready;}")
                case_actions.outside(page); page.wait_for_timeout(1000)
                return page
            page = fresh(1)
            facts, masks = pic.scene(pic.load(page.screenshot()))
            where, _ = pic.sandwich_point(facts, masks)
            page.mouse.move(*where); page.wait_for_timeout(1500)
            spread = pic.scene(pic.load(page.screenshot()))[0]
            page.close()
            boxes = regions(facts, spread)
            scales = {k: min(SCALES[k], MAX_SIDE / max(b[2] - b[0], b[3] - b[1])) for k, (b, _) in boxes.items()}
            for scale in sorted(set(scales.values())):
                page = fresh(scale)
                for name in sorted((k for k in scales if scales[k] == scale), key=lambda k: k == "spread"):
                    if name == "spread":
                        page.mouse.move(*where); page.wait_for_timeout(1500)
                    (x0, y0, x1, y1), how = boxes[name]
                    png = page.screenshot(scale="device", clip={"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0})
                    with Image.open(io.BytesIO(png)) as image:
                        image.convert("RGB").save(out / (name + ".png"))
                        size = image.size
                    result["views"][name] = {"file": name + ".png", "state": "spread" if name == "spread" else "closed", "scale": round(scale, 3),
                                             "crop_box_css_px": [x0, y0, x1, y1], "found_by": how, "width": size[0], "height": size[1]}
                page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
