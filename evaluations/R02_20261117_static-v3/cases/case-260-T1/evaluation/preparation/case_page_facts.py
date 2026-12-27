"""Case-260 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. No selector, class name or DOM structure is read. The page is
one frame on a plain background, so everything follows from the picture, at 1280x900 and 768x1024:
- background: the most common colour on the outer 4 px ring of the page;
- frame: pixels that differ clearly from it are grouped (8 px cells, groups up to two cells apart belong together, so
  the narrow gaps never split the frame); the largest group is the frame, its tight box and outline are measured;
- plain: share of pixels away from the frame box that differ from the background at all;
- outline: how well the convex hull of the frame fills the point-up regular hexagon that has the frame's height;
- scroll: how far real mouse wheel and keyboard input move the window (evaluation_common/visible_page.py), and
  whether a wheel over the page centre changes the view (an inner scroll container).
The page image is first cut to the part a person can reach. Written 2026-12-27 before any case-260 model output existed;
GT was used only to check the probe.
"""
import io
import json
import sys
from collections import Counter
from pathlib import Path

VERSION = "case260-page-facts/1.0"
CLEAR, SLIGHT = 40, 6    # per-channel difference: surely not background / not exactly background
CELL, REACH = 8, 2       # grouping cell in px, and how many cells apart still counts as one group


def locate(image):
    """(background colour, frame box or None, frame mask, share of clearly different pixels outside the frame group)."""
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
    for start in zip(*np.nonzero(count >= 3)):
        if label[start]:
            continue
        number, stack, total = len(groups) + 1, [start], 0
        label[start] = number
        while stack:
            r, c = stack.pop()
            total += int(count[r, c])
            for rr in range(max(0, r - REACH), min(rows, r + REACH + 1)):
                for cc in range(max(0, c - REACH), min(cols, c + REACH + 1)):
                    if not label[rr, cc] and count[rr, cc] >= 3:
                        label[rr, cc] = number
                        stack.append((rr, cc))
        groups.append(total)
    if not groups:
        return background, None, mask, 0.0
    best = groups.index(max(groups)) + 1
    frame = mask & np.kron(label == best, np.ones((CELL, CELL), bool))[:h, :w]
    ys, xs = np.nonzero(frame)
    box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    return background, box, frame, (sum(groups) - max(groups)) / max(groups)


def hull_fit(frame, box):
    """Overlap (intersection over union) of the frame's convex hull with the regular point-up hexagon as high as the frame."""
    import numpy as np
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = box
    part = frame[y0:y1, x0:x1]
    points = []
    for y in range(part.shape[0]):
        xs = np.nonzero(part[y])[0]
        if len(xs):
            points += [(int(xs[0]), y), (int(xs[-1]), y)]
    points = sorted(set(points))

    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                    - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    hull = half(points) + half(points[::-1])
    if len(hull) < 3:
        return 0.0
    height, centre = y1 - y0 - 1, (x1 - x0 - 1) / 2
    side = height * 3 ** 0.5 / 4
    pad = 40 + int(max(0, side - centre))
    ideal = [(centre, 0), (centre + side, height / 4), (centre + side, height * 3 / 4), (centre, height),
             (centre - side, height * 3 / 4), (centre - side, height / 4)]
    masks = []
    for polygon in (hull, ideal):
        canvas = Image.new("1", (x1 - x0 + 2 * pad, y1 - y0 + 2 * pad))
        ImageDraw.Draw(canvas).polygon([(x + pad, y + pad) for x, y in polygon], fill=1)
        masks.append(np.asarray(canvas))
    return float((masks[0] & masks[1]).sum() / (masks[0] | masks[1]).sum())


def picture(image):
    import numpy as np
    background, box, frame, other = locate(image)
    fact = {"size": list(image.size), "background": list(background), "frame_box": box, "other_share": round(other, 4)}
    away = abs(np.asarray(image.convert("RGB")).astype(int) - np.array(background)).max(2) > SLIGHT
    if box:
        x0, y0, x1, y1 = box
        away[max(0, y0 - 12):y1 + 12, max(0, x0 - 12):x1 + 12] = False
        fact["hexagon_fit"] = round(hull_fit(frame, box), 4)
    fact["not_plain_share"] = round(float(away.mean()), 6)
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
                                            "wheel_changed": wheel, "moving": moving, **picture(seen)}
                page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
