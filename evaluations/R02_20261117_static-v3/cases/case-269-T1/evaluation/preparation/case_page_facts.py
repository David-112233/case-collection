"""Case-269 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. No selector, class name or DOM structure is read. The page is
one small picture on an empty page, so everything follows from the screenshot, at 1280x900, 1920x1080 and 375x667:
- background: the most common colour on the outer 4 px ring of the page;
- picture: everything clearly different from the background, grouped (8 px cells, touching cells); the largest group is the
  picture. The white parts of the ship lie inside its box and do not matter for the box;
- surround: the largest difference from the background in the 40 px around the picture (a shadow or glow would show), and
  whether the outermost pixels on the middle of each side equal the ones further in (a border would show);
- sky (wide only): one colour per row in the band right of the chimneys (68-82% of the picture's width), from the top of
  the picture down to the first abrupt change of colour, which is where the ship or the sea begins;
- scroll: how far real mouse wheel and keyboard input move the window (evaluation_common/visible_page.py), and whether a
  wheel over the page changes the view (an inner scroll container).
The page image is first cut to the part a person can reach. Written 2026-12-28 before any case-269 model output existed;
GT was used only to check the probe.
"""
import io
import json
import sys
from collections import Counter
from pathlib import Path

VERSION = "case269-page-facts/1.0"
CLEAR = 40               # per-channel difference that is surely not background
CELL = 8                 # grouping cell in px
AROUND = 40              # px around the picture checked for a shadow
JUMP = 24                # row-to-row colour change that no smooth sky gradient has


def locate(image):
    """(background colour, picture box or None, clearly different pixels outside the picture box / picture box area)."""
    import numpy as np
    a = np.asarray(image.convert("RGB")).astype(int)
    h, w = a.shape[:2]
    ring = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    background = Counter(map(tuple, ring.tolist())).most_common(1)[0][0]
    mask = abs(a - np.array(background)).max(2) > CLEAR
    rows, cols = -(-h // CELL), -(-w // CELL)
    padded = np.zeros((rows * CELL, cols * CELL), bool)
    padded[:h, :w] = mask
    count = padded.reshape(rows, CELL, cols, CELL).sum((1, 3))
    label, groups = np.zeros((rows, cols), int), []
    for start in zip(*np.nonzero(count)):
        if label[start]:
            continue
        number, stack, total = len(groups) + 1, [start], 0
        label[start] = number
        while stack:
            r, c = stack.pop()
            total += int(count[r, c])
            for rr in range(max(0, r - 1), min(rows, r + 2)):
                for cc in range(max(0, c - 1), min(cols, c + 2)):
                    if not label[rr, cc] and count[rr, cc]:
                        label[rr, cc] = number
                        stack.append((rr, cc))
        groups.append(total)
    if not groups:
        return background, None, 0.0
    best = groups.index(max(groups)) + 1
    part = mask & np.kron(label == best, np.ones((CELL, CELL), bool))[:h, :w]
    ys, xs = np.nonzero(part)
    box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    outside = mask.copy()
    outside[box[1]:box[3], box[0]:box[2]] = False
    return background, box, float(outside.sum()) / ((box[2] - box[0]) * (box[3] - box[1]))


def surround(a, background, box):
    """Largest difference from the background around the box, and the largest edge-to-inside difference on the four sides."""
    import numpy as np
    h, w = a.shape[:2]
    x0, y0, x1, y1 = box
    ring = np.zeros((h, w), bool)
    ring[max(0, y0 - AROUND):y1 + AROUND, max(0, x0 - AROUND):x1 + AROUND] = True
    ring[max(0, y0 - 1):y1 + 1, max(0, x0 - 1):x1 + 1] = False      # the outermost antialiased pixel belongs to the picture
    glow = int(abs(a[ring] - np.array(background)).max()) if ring.any() else 0
    cx, quarter = (x0 + x1) // 2, y0 + (y1 - y0) // 4
    pairs = [(a[y0 + 1, cx], a[y0 + 8, cx]), (a[y1 - 2, cx], a[y1 - 9, cx]),
             (a[quarter, x0 + 1], a[quarter, x0 + 8]), (a[quarter, x1 - 2], a[quarter, x1 - 9])]
    return glow, int(max(abs(p - q).max() for p, q in pairs))


def sky(a, box):
    """Row colours of the sky band and how far it reaches; None when a row is not one colour (a cloud, a bird)."""
    import numpy as np
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    band = a[y0 + 2:y1, x0 + round(w * 0.68):x0 + round(w * 0.82)]
    rows = np.median(band, axis=1)
    end = next((i for i in range(1, len(rows)) if abs(rows[i] - rows[i - 1]).max() > JUMP), len(rows))
    # Wave crests are narrow: also stop at the first row where part of the band is no longer the row's colour.
    uneven = [i for i in range(end) if (abs(band[i] - rows[i]).max(1) > JUMP).any()]
    if uneven:
        end = uneven[0]
    if end < h * 0.2:
        return {"rows": end, "share": round(end / h, 4), "clean": False}
    light = rows[:end].mean(1)
    total = light[-1] - light[0]
    hold = next((i for i in range(end) if abs(light[i] - light[0]) > 0.1 * abs(total)), end) / end if abs(total) > 3 else None
    return {"rows": end, "share": round(end / h, 4), "clean": True, "top": rows[0].astype(int).tolist(), "bottom": rows[end - 1].astype(int).tolist(),
            "lighter_by": round(float(total), 1), "drop": round(float((light - np.maximum.accumulate(light)).min()), 1),
            "hold": None if hold is None else round(hold, 4)}


def picture(image, with_sky):
    import numpy as np
    background, box, outside = locate(image)
    fact = {"size": list(image.size), "background": list(background), "picture_box": box, "outside_share": round(outside, 5)}
    if box and box[2] - box[0] >= 60 and box[3] - box[1] >= 60:
        a = np.asarray(image.convert("RGB")).astype(int)
        fact["glow"], fact["edge_step"] = surround(a, background, box)
        if with_sky:
            fact["sky"] = sky(a, box)
    return fact


def changed(a_png, b_png):
    from PIL import Image, ImageChops
    with Image.open(io.BytesIO(a_png)) as a, Image.open(io.BytesIO(b_png)) as b:
        return ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getbbox() is not None


def main(request_path, response_path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[6] / "scripts/case_tools/evaluation_common"))
    import swiftshader_launch
    swiftshader_launch.install()
    from PIL import Image
    from playwright.sync_api import sync_playwright
    import visible_page
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    facts = {"version": VERSION, "viewports": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            for name, vp in request["viewports"].items():
                page = browser.new_page(viewport=vp, device_scale_factor=1, **request.get("environment", {}))
                page.goto(url, wait_until="load", timeout=30000)
                page.evaluate("async()=>{await document.fonts.ready;}")
                page.wait_for_timeout(1000)
                full, before = page.screenshot(full_page=True), page.screenshot()
                page.wait_for_timeout(400)
                moving = changed(before, page.screenshot())     # the page changes by itself: a wheel test proves nothing
                page.mouse.move(vp["width"] / 2, vp["height"] / 2)
                page.mouse.wheel(0, 600)
                page.wait_for_timeout(400)
                wheel = changed(before, page.screenshot())
                extent = visible_page.reach(page)
                with Image.open(io.BytesIO(full)) as image:
                    seen = visible_page.cut(image.convert("RGB"), extent)
                facts["viewports"][name] = {"viewport": vp, "max_scroll": [extent[0] - vp["width"], extent[1] - vp["height"]],
                                            "wheel_changed": wheel, "moving": moving, **picture(seen, name == "wide")}
                page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
