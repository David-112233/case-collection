"""Case-264 enlarged views for the Judge, rendered natively at 3x and checked against 1x by whole_picture.py (rules render_baseline.detail_crops: a stretch of the hole edges, the icon,
the name and the tagline).

Usage: python -I detail_views.py <request.json> <response.json>

- "brand": icon, name and tagline with 40 px of their surroundings, so that the shadow on the green floor can be judged. Found in the picture
  (paper_picture.read_brand); if they are not found, the middle part of the page where input.json places them.
- "edges": a fixed part of the upper left of the page, clear of the text. It crosses the outer hole edges at the angle where the shadow
  is deep, so outlines, texture and the softness of the shadow can be seen.
The same for GT and every output. Written 2026-12-27 before any case-264 model output existed.
"""
import json
import sys
from pathlib import Path

VERSION = "case264-detail-views/1.0"
VIEWPORT = {"width": 1280, "height": 900}
SCALE = 3
MARGIN = 40
EDGES = (0, 0, .36, .38)              # share of the page; clear of the text of the input's layout
BRAND_FALLBACK = (.2, .33, .8, .67)
MAX_PIXELS = 3_200_000


def regions(picture):
    """{name: [x0, y0, x1, y1]} in CSS px and how the brand text was found. `picture` is the window at 1x."""
    import paper_picture
    w, h = VIEWPORT["width"], VIEWPORT["height"]
    share = lambda q: [q[0] * w, q[1] * h, q[2] * w, q[3] * h]
    brand, found = share(BRAND_FALLBACK), "fixed part of the page"
    try:
        read = paper_picture.read_brand(picture, 1)
        boxes = [read[k]["box"] for k in ("name", "icon", "tag") if read[k]]
        x0, y0, x1, y1 = min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)
        if len(boxes) == 3 and x1 - x0 >= .05 * w and y1 - y0 >= .03 * h:
            brand, found = [x0 - MARGIN, y0 - MARGIN, x1 + MARGIN, y1 + MARGIN], "brand text found in the picture"
    except Exception:
        pass
    boxes = {"brand": brand, "edges": share(EDGES)}
    return {k: [max(0, round(v[0])), max(0, round(v[1])), min(w, round(v[2])), min(h, round(v[3]))] for k, v in boxes.items()}, found


def main(request_path, response_path):
    here = Path(__file__).resolve()
    sys.path[:0] = [str(here.parent), str(here.parents[6] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    import whole_picture
    from PIL import Image
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url, out = Path(request["html"]).resolve().as_uri(), Path(request["out"])
    result = {"version": VERSION, "views": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True, args=whole_picture.FLAGS)
        try:
            env = {"locale": "zh-CN", "timezone_id": "America/New_York"}
            small = whole_picture.shot(browser, url, VIEWPORT, 1, env)[1]
            _, large, taken, result["lost_at_scale"] = whole_picture.shot(browser, url, VIEWPORT, SCALE, env)
            large, result["taken_at_scale"] = Image.fromarray(large), taken
            boxes, result["found_by"] = regions(small)
            for name, (x0, y0, x1, y1) in boxes.items():
                image = large.crop((x0 * taken, y0 * taken, x1 * taken, y1 * taken))
                if taken != SCALE:                                   # layers were lost at 3x: the same part, enlarged from the smaller picture
                    image = image.resize(((x1 - x0) * SCALE, (y1 - y0) * SCALE), Image.LANCZOS)
                if image.width * image.height > MAX_PIXELS:          # much larger text: keep the request small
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
