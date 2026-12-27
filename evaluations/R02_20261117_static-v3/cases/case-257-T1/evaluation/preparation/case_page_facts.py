"""Case-257 fact probe, run as a separate process by case_program_proofs (written for this case).

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. Everything comes from full-page screenshots at
1280x900, 1920x1080 and 500x800, cut to the part a person can reach (evaluation_common/visible_page.py); no selector, class name or DOM structure of the page is used:
- background: the colour of the four corners and the largest difference along the outer 2 px ring (SR-01.C1, C2);
- content box: bounding box of pixels that differ from the corner colour, with a tight and a loose tolerance.
  When the two boxes differ (soft shadow, faint ground, gradient) or a separate piece (extra text) lies outside
  the largest one, or holds almost no background (a card or panel behind the house), the box is not
  certainly the house and the proofs leave the row to the Judge;
- shrink comparison: the narrow content box scaled to the wide one, mean absolute difference (SR-01.C10).
Chromium runs with the SwiftShader flags (evaluation_common/swiftshader_launch.py), as for every capture of this case.
Written 2026-12-27 before any case-257 model output exists; GT was used only to check the probe.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case257-page-facts/1.2"
COMMON = Path(__file__).resolve().parents[6] / "scripts/case_tools/evaluation_common"
TIGHT, LOOSE = 4, 24      # per-pixel colour distance from the corner colour that counts as content
CELL = 4                  # grid cell (px) for the one-piece check


def content_mask(image, background, tolerance):
    from PIL import Image, ImageChops
    r, g, b = ImageChops.difference(image, Image.new("RGB", image.size, background)).split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v > tolerance else 0)


def main_piece(mask):
    """Box (px, cell precision) of the largest connected piece of content (gaps up to 2 cells bridged)."""
    from PIL import Image, ImageFilter
    small = mask.resize((max(1, mask.width // CELL), max(1, mask.height // CELL)), Image.BOX).point(lambda v: 255 if v else 0)
    grown = small.filter(ImageFilter.MaxFilter(5))
    w, h = small.size
    content, near = small.tobytes(), bytearray(grown.tobytes())
    best, best_box = 0, None
    for start in range(w * h):
        if not near[start]:
            continue
        near[start] = 0
        stack, count, box = [start], 0, [w, h, 0, 0]
        while stack:
            i = stack.pop()
            x = i % w
            if content[i]:
                y = i // w
                count += 1
                box = [min(box[0], x), min(box[1], y), max(box[2], x + 1), max(box[3], y + 1)]
            for j in (i - 1 if x else -1, i + 1 if x < w - 1 else -1, i - w, i + w):
                if 0 <= j < w * h and near[j]:
                    near[j] = 0
                    stack.append(j)
        if count > best:
            best, best_box = count, box
    return [v * CELL for v in best_box] if best_box else None


def measure(png, extent):
    from PIL import Image
    with Image.open(io.BytesIO(png)) as opened:
        full = opened.convert("RGB")
    from visible_page import cut
    im = cut(full, extent)   # only what a person can reach
    w, h = im.size
    corners = [im.getpixel(p) for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
    background = corners[0]
    strips = [im.crop(b) for b in ((0, 0, w, 2), (0, h - 2, w, h), (0, 0, 2, h), (w - 2, 0, w, h))]
    ring = max(abs(v - background[k]) for s in strips for k, band in enumerate(s.split()) for v in band.getextrema())
    tight, loose = content_mask(im, background, TIGHT), content_mask(im, background, LOOSE)
    box = tight.getbbox()
    inside = round(tight.crop(box).histogram()[0] / ((box[2] - box[0]) * (box[3] - box[1])), 4) if box else None
    facts = {"size": [w, h], "full_page_screenshot_size": list(full.size), "visible_extent": extent, "corners": corners, "ring_max_difference": ring,
             "box_tight": box, "box_loose": loose.getbbox(),
             "background_share_in_box": inside, "main_piece_box": main_piece(tight)}
    return im, facts


def main(request_path, response_path):
    sys.path.insert(0, str(COMMON))
    import swiftshader_launch
    from visible_page import reach
    swiftshader_launch.install()
    from PIL import Image, ImageChops, ImageStat
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    env = request.get("environment", {})
    facts, images = {"version": VERSION, "viewports": {}, "shrink_mean_difference": None}, {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            for name, vp in request["viewports"].items():
                page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
                page.goto(url, wait_until="load", timeout=30000)
                page.evaluate("async()=>{await document.fonts.ready;}")
                page.wait_for_timeout(1000)
                png = page.screenshot(full_page=True)
                images[name], facts["viewports"][name] = measure(png, reach(page))
                facts["viewports"][name]["viewport"] = vp
                page.close()
        finally:
            browser.close()
    a, b = facts["viewports"]["wide"]["box_tight"], facts["viewports"]["narrow"]["box_tight"]
    if a and b:
        size = (b[2] - b[0], b[3] - b[1])
        wide = images["wide"].crop(a).resize(size, Image.LANCZOS)
        mean = ImageStat.Stat(ImageChops.difference(wide, images["narrow"].crop(b))).mean
        facts["shrink_mean_difference"] = round(sum(mean) / 3, 3)
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
