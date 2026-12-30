"""Case-265 enlarged views of the papercut for the Judge, rendered natively (rules render_baseline.detail_crops).

Usage: python -I detail_views.py <request.json> <response.json>

Why this case needs them: at 1280x900 the papercut is 700 px wide; snow dots are 1 to 6 px, the tines of the antlers 3 px, the shadows under
the branches 3 px, the gap under one hoof about 8 px. All views show the 1280x900 page:
- "papercut" (2x): the whole papercut. For the layers, what stands in front of what, how the trees are cut.
- "sky" (3x): the innermost layer with a margin. For moon, snow, dark trees and their shadows.
- "deer" (4x): the deer from antlers to hooves, with the edges of the two layers below it.
Papercut and deer are found in the picture (papercut_picture). Without a clear one the view shows the part of the page where input.json
places it. The same for GT and every output. Written 2026-12-28 before any case-265 model output existed.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case265-detail-views/1.0"
VIEWPORT = {"width": 1280, "height": 900}
SCALES = {"papercut": 2, "sky": 3, "deer": 4}
MAX_PIXELS = 2_400_000


def regions(picture):
    """{name: [x0, y0, x1, y1]} in CSS px and how papercut and deer were found. `picture` is the 1x window."""
    import papercut_picture
    w, h = VIEWPORT["width"], VIEWPORT["height"]
    how = {"papercut": "found in the picture", "deer": "found in the picture"}
    box = deer = None
    try:
        read = papercut_picture.read(picture, False)
        p = read["paper"]
        if p and p["box"] and p["fill"] >= .5 and p["box"][2] - p["box"][0] >= .25 * w and p["box"][3] - p["box"][1] >= .25 * h:
            box = p["box"]
            deer = (read["white"] or {}).get("deer")
    except Exception:
        pass
    if box is None:
        box, how["papercut"] = [.2 * w, .2 * h, .8 * w, .8 * h], "fixed part of the page"
    x0, y0, x1, y1 = box
    W, H = x1 - x0, y1 - y0
    if deer:
        a, b, c, d = deer["box"]
        d = [x0 + a - .02 * W, y0 + b - .03 * H, x0 + c + .02 * W, y0 + d + .06 * H]
    else:
        d, how["deer"] = [x0 + .4 * W, y0 + .4 * H, x0 + .74 * W, y0 + H], "where the input places it"
    boxes = {"papercut": [x0 - 12, y0 - 12, x1 + 12, y1 + 12], "sky": [x0 + .13 * W, y0 + .12 * H, x0 + .87 * W, y0 + .9 * H], "deer": d}
    return {k: [max(0, round(v[0])), max(0, round(v[1])), min(w, round(v[2])), min(h, round(v[3]))] for k, v in boxes.items()}, how


def main(request_path, response_path):
    here = Path(__file__).resolve()
    sys.path[:0] = [str(here.parent), str(here.parents[6] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    import numpy as np
    from PIL import Image
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url, out = Path(request["html"]).resolve().as_uri(), Path(request["out"])
    result = {"version": VERSION, "views": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            shots = {}
            for scale in (1, *sorted(set(SCALES.values()))):
                page = browser.new_page(viewport=VIEWPORT, device_scale_factor=scale, locale="zh-CN", timezone_id="America/New_York")
                page.goto(url, wait_until="load", timeout=30000)
                page.evaluate("async()=>{await document.fonts.ready;}")
                page.wait_for_timeout(1000)
                shots[scale] = Image.open(io.BytesIO(page.screenshot(scale="device"))).convert("RGB")
                page.close()
            boxes, result["found_by"] = regions(np.asarray(shots[1]))
            for name, (x0, y0, x1, y1) in boxes.items():
                s = SCALES[name]
                image = shots[s].crop((x0 * s, y0 * s, x1 * s, y1 * s))
                if image.width * image.height > MAX_PIXELS:          # a much larger papercut or deer: keep the request small
                    k = (MAX_PIXELS / (image.width * image.height)) ** .5
                    image = image.resize((round(image.width * k), round(image.height * k)), Image.LANCZOS)
                image.save(out / (name + ".png"))
                result["views"][name] = {"file": name + ".png", "state": "wide", "scale": round(image.width / (x1 - x0), 3), "crop_box_css_px": [x0, y0, x1, y1],
                                         "width": image.width, "height": image.height}
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
