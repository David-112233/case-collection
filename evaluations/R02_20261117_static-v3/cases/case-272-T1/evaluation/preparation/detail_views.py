"""Case-272 enlarged views for the Judge, rendered natively from the 1280x900 page (rules render_baseline.detail_crops).

Usage: python -I detail_views.py <request.json> <response.json>

The page image shows the whole; most conditions are about parts of 20 to 130 px. Each view shows one place of the page:
  moon 3x | outside_left 3x (post, wires, bats, left fence, skeleton, slope) | outside_right 4x (right fence, pumpkin, tomb, slope) | house 2x (walls, roofs, chimney, pipe)
  door 6x (with the open door leaf) | right_window 7x | high_window 8x | round_window 9x | balcony 6x (with the cat) | monster 7x (with the pipe)
Where: found in the picture (haunted_picture.py). A place that is not found is shown where input.json puts it, seen from the bottom centre of the page.
The same for GT and every output. Written 2026-12-28 before any case-272 model output existed.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case272-detail-views/1.0"
VIEWPORT = {"width": 1280, "height": 900}
SCALES = {"moon": 3, "outside_left": 3, "outside_right": 4, "house": 2, "door": 6, "right_window": 7, "high_window": 8, "round_window": 9, "balcony": 6, "monster": 7}
MAX_PIXELS = 2_400_000
# input.json in numbers: x from the page centre, y above the page bottom, in hundredths of the page height
DEFAULT = {"moon": (-55, 62, -26, 89), "outside_left": (-71, 0, -20, 66), "outside_right": (22, 3, 50, 32), "house": (-37, 1, 32, 97), "door": (-31, 3, 4, 28),
           "right_window": (8, 15, 24, 35), "high_window": (-14, 52, 0, 69), "round_window": (-15, 32, -1, 46), "balcony": (0, 47, 20, 70), "monster": (-36, 29, -18, 49)}


def regions(facts):
    """{name: [x0, y0, x1, y1]} in CSS px and the names that were found in the picture."""
    w, h = VIEWPORT["width"], VIEWPORT["height"]
    u = h / 100
    boxes = {n: [w / 2 + a * u, h - d * u, w / 2 + c * u, h - b * u] for n, (a, b, c, d) in DEFAULT.items()}
    found = []

    def put(name, box, pad):
        boxes[name] = [box[0] - pad * u, box[1] - pad * u, box[2] + pad * u, box[3] + pad * u]
        found.append(name)
    if facts.get("moon"):
        put("moon", facts["moon"]["box"], 5)
    li, ho = facts.get("lights"), facts.get("house")
    if li and ho:
        d = li["door"]["box"]
        leaf = ho["front"]["wall"]["left"]["x_at_top"] - 7 * u
        put("door", [min(d[0], max(leaf, d[0] - 14 * u)), d[1], d[2], d[3]], 1.5)
        put("right_window", li["right"]["box"], 1.5)
        put("high_window", li["high"]["box"], 1.5)
        put("house", [ho["left"] - 4 * u, ho["high"]["roof"]["tip"][1], ho["right_end"], h - 3 * u], 1)
        hx, ht = ho["high"]["wall"]["right"]["x_at_top"], ho["high"]["top"]
        put("balcony", [hx, ht, hx + 14 * u, ht + 19 * u], 1.5)
        f = ho["front"]["roof"]
        put("monster", [f["left"] - 3 * u, f["tip"][1] + 3 * u, f["left"] + 9.5 * u, f["bottom"] - 4 * u], 1)
        put("outside_left", [0 if not facts.get("pole") else max(0, facts["pole"]["x_at_foot"] - 19 * u), min(facts["pole"]["top"] if facts.get("pole") else h, h - 60 * u), ho["front"]["wall"]["left"]["x_at_top"] + 5 * u, h], .5)
        rx = ho["right"]["wall"]["right"]["x_at_top"] + 1 * u
        put("outside_right", [rx, h - 29 * u, rx + 26 * u, h - 4 * u], .5)
    if facts.get("round_window"):
        put("round_window", facts["round_window"]["box"], 1.5)
    return {n: [max(0, round(b[0])), max(0, round(b[1])), min(w, round(b[2])), min(h, round(b[3]))] for n, b in boxes.items()}, found


def view(shoot, name, box):
    """One view as an image, never larger than MAX_PIXELS. shoot(scale, box) returns the picture of `box` at `scale` px per CSS px."""
    s = SCALES[name]
    image = shoot(s, box)
    if image.width * image.height > MAX_PIXELS:
        from PIL import Image
        k = (MAX_PIXELS / (image.width * image.height)) ** .5
        image = image.resize((round(image.width * k), round(image.height * k)), Image.LANCZOS)
    return image


def main(request_path, response_path):
    here = Path(__file__).resolve()
    sys.path[:0] = [str(here.parent), str(here.parents[6] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    import numpy as np
    from PIL import Image
    from playwright.sync_api import sync_playwright
    import haunted_picture
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url, out = Path(request["html"]).resolve().as_uri(), Path(request["out"])
    result = {"version": VERSION, "views": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        pages = {}

        def shoot(scale, box=None):
            if scale not in pages:
                page = pages[scale] = browser.new_page(viewport=VIEWPORT, device_scale_factor=scale, locale="zh-CN", timezone_id="America/New_York")
                page.goto(url, wait_until="load", timeout=30000)
                page.evaluate("async()=>{await document.fonts.ready;}")
                page.wait_for_timeout(700)
            clip = None if box is None else {"x": box[0], "y": box[1], "width": box[2] - box[0], "height": box[3] - box[1]}
            return Image.open(io.BytesIO(pages[scale].screenshot(scale="device", **({"clip": clip} if clip else {})))).convert("RGB")
        try:
            boxes, result["found"] = regions(haunted_picture.plain(haunted_picture.read(np.asarray(shoot(2)), 2)))
            for name, box in boxes.items():
                image = view(shoot, name, box)
                image.save(out / (name + ".png"))
                result["views"][name] = {"file": name + ".png", "state": "wide", "scale": round(image.width / (box[2] - box[0]), 3), "crop_box_css_px": box, "width": image.width, "height": image.height}
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
