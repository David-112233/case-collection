"""Case-263 enlarged views of the building for the Judge, rendered natively (rules render_baseline.detail_crops).

Usage: python -I detail_views.py <request.json> <response.json>

Why this case needs them: at 1280x900 the building is about 850 px wide and holds some 150 parts; small windows are 18 px, window bars and
the hands of the clock 3 px, the dots beside the big windows 5 px. Three kinds of question need three views, all of the 1280x900 page:
- "building" (2x): the whole building with trees and ground. For what lies where, floors, roofs, shadows, what stands in front.
- "portico" (4x): the middle, from the flag to the grass. For small tower, pediment, clock, columns, arched window, door and trees.
- "left_end" (4x): left tower and the wall beside it with the first dormer. For windows, dots, eave, dormer, chimneys; the right end
  repeats it and is seen on "building".
The building is found in the picture (school_picture.silhouette). Without a clear building the views show fixed parts of the lower page where
input.json places it. The same for GT and every output. Written 2026-12-27 before any case-263 model output existed.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case263-detail-views/1.0"
VIEWPORT = {"width": 1280, "height": 900}
SCALES = {"building": 2, "portico": 4, "left_end": 4}
MAX_PIXELS = 3_200_000


def regions(picture):
    """{name: [x0, y0, x1, y1]} in CSS px and how the building was found. `picture` is the 1x window."""
    import school_picture
    w, h = VIEWPORT["width"], VIEWPORT["height"]
    try:
        a = picture.astype(int)
        g = school_picture.ground(a)
        s = school_picture.silhouette(a, g)
        x0, y0, x1, _ = s["box"]
        foot, found = g["grass_top"], "building found in the picture"
        if not (.2 * w < x1 - x0 < w and .1 * h < foot - y0):
            raise ValueError
    except Exception:
        x0, y0, x1, foot, found = .16 * w, .46 * h, .84 * w, .95 * h, "fixed part of the page"
    b, m = x1 - x0, (x0 + x1) / 2
    boxes = {"building": [x0 - 16, y0 - 16, x1 + 16, foot + .06 * b], "portico": [m - .235 * b, y0 - 8, m + .235 * b, foot + .035 * b],
             "left_end": [x0 - 8, y0 + .1 * (foot - y0), x0 + .345 * b, foot + .02 * b]}
    return {k: [max(0, round(v[0])), max(0, round(v[1])), min(w, round(v[2])), min(h, round(v[3]))] for k, v in boxes.items()}, found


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
            pages = {}
            for scale in (1, 2, 4):
                pages[scale] = browser.new_page(viewport=VIEWPORT, device_scale_factor=scale, locale="zh-CN", timezone_id="America/New_York")
                pages[scale].goto(url, wait_until="load", timeout=30000)
                pages[scale].evaluate("async()=>{await document.fonts.ready;}")
            pages[4].wait_for_timeout(1000)
            shots = {scale: Image.open(io.BytesIO(page.screenshot(scale="device"))).convert("RGB") for scale, page in pages.items()}
            boxes, result["found_by"] = regions(np.asarray(shots[1]))
            for name, (x0, y0, x1, y1) in boxes.items():
                s = SCALES[name]
                image = shots[s].crop((x0 * s, y0 * s, x1 * s, y1 * s))
                if image.width * image.height > MAX_PIXELS:          # a much larger building: keep the request small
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
