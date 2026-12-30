"""Case-266 pixel measurements of one screenshot: background, the eight rows of the switch list, card and burger.

Used by the capture operations (case_actions.py), the program probe (case_page_facts.py) and the detail renders
(detail_render.py), the same way for GT and every model output. Input: the screenshot and the boxes of the eight names.
- background: median colour of the outermost ring of pixels;
- track: the body of non-background pixels beside a name, in the same row; its commonest colour is the track colour, the
  largest patch of another colour inside is the knob, and the knob's side says whether the switch is on;
- card: the largest thin closed near-white outline outside the list; burger: what differs clearly from the card's fill.
A part that is not found is simply missing from the result; the program then leaves its conditions to the Judge.
Written 2026-12-28 before any case-266 model output existed.
"""
import io

import numpy as np
from PIL import Image

VERSION = "case266-scene/1.1"
CONTENT, CHANGE = 22, 12          # channel difference from the background / between two screenshots


def load(png):
    with Image.open(io.BytesIO(png)) as image:
        return np.asarray(image.convert("RGB")).astype(np.int16)


def label(mask):
    """Connected components (run based, 8-neighbour): label image and {label: [area, x1, y1, x2, y2]}."""
    parent, rows, previous = [], [], []

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for y in range(mask.shape[0]):
        edge = np.flatnonzero(np.diff(np.concatenate(([0], mask[y].view(np.int8), [0]))))
        current = []
        for a, b in zip(edge[::2], edge[1::2]):
            parent.append(len(parent)); me = len(parent) - 1
            for c, d, other in previous:
                if c <= b and a <= d:
                    parent[find(other)] = find(me)
            current.append((a, b, me)); rows.append((y, int(a), int(b), me))
        previous = current
    out, info = np.zeros(mask.shape, np.int32), {}
    for y, a, b, me in rows:
        k = find(me) + 1
        out[y, a:b] = k
        e = info.setdefault(k, [0, a, y, b, y + 1])
        e[0] += b - a; e[1] = min(e[1], a); e[3] = max(e[3], b); e[4] = y + 1
    return out, info


def commonest(pixels):
    """Median of the pixels within 10 of the most frequent colour, and their share."""
    values, counts = np.unique(pixels // 8, axis=0, return_counts=True)
    near = np.abs(pixels - (values[counts.argmax()] * 8 + 4)).max(1) <= 10
    return [int(v) for v in np.median(pixels[near], axis=0)], round(float(near.mean()), 4)


def far(c, d):
    return int(max(abs(int(x) - int(y)) for x, y in zip(c, d)))


def find_track(a, content, text, taken):
    """The switch beside one name: nearest suitable body in the row, on either side; None when there is none."""
    x1, y1, x2, y2 = text
    H, W = content.shape
    cy, h = (y1 + y2) / 2, y2 - y1
    top, bottom = max(0, int(cy - 1.6 * h)), min(H, int(cy + 1.6 * h) + 1)
    left, right = max(0, int(x1 - 9 * h)), min(W, int(x2 + 9 * h))
    part = content[top:bottom, left:right].copy()
    for b in taken:           # the letters themselves
        part[max(0, int(b[1]) - 2 - top):max(0, int(b[3]) + 3 - top), max(0, int(b[0]) - 2 - left):max(0, int(b[2]) + 3 - left)] = False
    lab, info = label(part)
    best = None
    for k, (area, u1, v1, u2, v2) in info.items():
        w, t = u2 - u1, v2 - v1
        if w < 0.9 * h or t < 0.4 * h or w > 6 * h or area < 0.35 * w * t or not v1 + top - 2 <= cy <= v2 + top + 2:
            continue
        if v1 == 0 and top > 0 and v2 == bottom - top:      # runs through the whole band: a panel, not a switch
            continue
        gap = max(x1 - (u2 + left), u1 + left - x2)
        if gap < -2:
            continue
        if best is None or gap < best[0]:
            best = (gap, k, [u1 + left, v1 + top, u2 + left, v2 + top])
    if best is None:
        return None
    gap, k, box = best
    body = lab == k
    # fill the holes a knob of the background's colour would leave
    filled = np.maximum.accumulate(body, 1) & np.maximum.accumulate(body[:, ::-1], 1)[:, ::-1]
    region = a[top:bottom, left:right]
    colour, share = commonest(region[filled])
    track = {"box": [int(v) for v in box], "gap": round(float(gap), 1), "side": "left" if box[2] <= x1 + 2 else "right", "colour": colour, "share": share}
    inner = filled.copy()
    inner[1:] &= filled[:-1]; inner[:-1] &= filled[1:]; inner[:, 1:] &= filled[:, :-1]; inner[:, :-1] &= filled[:, 1:]
    other = inner & (np.abs(region - colour).max(2) > 30)
    lab2, parts = label(other)
    if parts:
        k2 = max(parts, key=lambda q: parts[q][0])
        area, u1, v1, u2, v2 = parts[k2]
        bw, bh = box[2] - box[0], box[3] - box[1]
        if area >= 0.06 * bw * bh:
            tone, _ = commonest(region[lab2 == k2])
            centre = (u1 + u2) / 2 + left
            # `inner` leaves out the outermost line of the track: a knob that reaches it is measured to the track's edge
            mid, edge = (u1 + u2) // 2, lambda y: far(region[y, mid], tone) < far(region[y, mid], colour)
            v1 = box[1] - top if v1 <= box[1] - top + 1 and edge(box[1] - top) else v1
            v2 = box[3] - top if v2 >= box[3] - top - 1 and edge(box[3] - top - 1) else v2
            knob = {"box": [u1 + left, v1 + top, u2 + left, v2 + top], "colour": tone, "fill": round(area / ((u2 - u1) * (v2 - v1)), 3)}
            shift = (centre - (box[0] + box[2]) / 2) / bw
            track["knob"] = knob
            track["on"] = True if shift > 0.08 else False if shift < -0.08 else None
    return track


def scene(a, texts, names):
    H, W = a.shape[:2]
    ring = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    bg = np.median(ring, axis=0)
    diff = np.abs(a - bg).max(2)
    content = diff > CONTENT
    facts = {"size": [W, H], "background": [int(v) for v in bg], "content_px": int(content.sum()), "rows": {}, "name_counts": {}}
    letters = [t["box"] for t in texts]
    for name in names:
        found = [t for t in texts if t["name"] == name]
        facts["name_counts"][name] = len(found)
        options = [{"text": t, "track": find_track(a, content, t["box"], letters)} for t in found]
        if options:
            facts["rows"][name] = next((o for o in options if o["track"]), options[0])
    rows = facts["rows"]
    if rows:
        boxes = [r["text"]["box"] for r in rows.values()] + [r["track"]["box"] for r in rows.values() if r["track"]]
        facts["list_box"] = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
        x0, x = facts["list_box"][0], facts["list_box"][2]          # the wider side beside the list
        facts["right_part"] = [min(W - 40, x + 8), 0, W, H] if W - x >= x0 else [0, 0, x0 - 8, H]
    else:
        facts["list_box"], facts["right_part"] = None, [W // 4, 0, W, H]
    best = None
    for level in (215, 120):          # a border scaled below two pixels is blended with its surroundings
        white = a.min(2) >= level
        if facts["list_box"]:
            b = [int(v) for v in facts["list_box"]]
            white[max(0, b[1] - 3):b[3] + 4, max(0, b[0] - 3):b[2] + 4] = False
        lab, info = label(white)
        for k, (area, x1, y1, x2, y2) in info.items():
            w, h = x2 - x1, y2 - y1
            if w < 80 or h < 50 or area > 0.2 * w * h or (best and best[0] >= w * h):
                continue
            outline = lab[y1:y2, x1:x2] == k
            # closed: seen from each side, almost every line meets the outline near that side
            rim = max(6, int(0.06 * min(w, h)))
            top, bottom, left, right = outline[:rim].any(0).mean(), outline[-rim:].any(0).mean(), outline[:, :rim].any(1).mean(), outline[:, -rim:].any(1).mean()
            if x2 >= W - 20 and min(top, bottom, left) >= 0.8 > right:
                facts["cut_card"] = [x1, y1, x2, y2]        # runs out of the picture on the right; not used as the card
            if min(top, bottom, left, right) >= 0.8:
                best = (w * h, k, [x1, y1, x2, y2])
        if best:
            break
    if best:
        x1, y1, x2, y2 = best[2]
        facts["card"] = [x1, y1, x2, y2]
        outline = lab[y1:y2, x1:x2] == best[1]
        cx, cy = (x2 - x1) // 2, (y2 - y1) // 2
        lead = lambda line: int(np.argmin(line)) if not line.all() else len(line)
        facts["border"] = [lead(outline[:, cx]), lead(outline[::-1, cx]), lead(outline[cy]), lead(outline[cy, ::-1])]
        m = max(facts["border"]) + 2
        inside = a[y1 + m:y2 - m, x1 + m:x2 - m]
        near = np.concatenate([inside[:5, 20:-20].reshape(-1, 3), inside[-5:, 20:-20].reshape(-1, 3), inside[20:-20, :5].reshape(-1, 3), inside[20:-20, -5:].reshape(-1, 3)])
        fill, share = commonest(near)
        facts["fill"], facts["fill_range"] = fill, int(np.ptp(near, axis=0).max())
        lab3, parts = label(np.abs(inside - fill).max(2) > 45)
        big = [p for p in parts.values() if p[0] >= 60]
        if big:
            facts["burger"] = [min(p[1] for p in big) + x1 + m, min(p[2] for p in big) + y1 + m, max(p[3] for p in big) + x1 + m, max(p[4] for p in big) + y1 + m]
    # background evenness: away from the list, the card and the card's shadow
    clear = np.ones((H, W), bool)
    for b, m in ((facts["list_box"], 12), (facts.get("card"), 70)):
        if b:
            clear[max(0, int(b[1]) - m):int(b[3]) + m, max(0, int(b[0]) - m):int(b[2]) + m] = False
    if clear.sum() >= 0.2 * W * H:
        facts["clear_range"] = int(np.percentile(np.abs(a[clear] - bg).max(1), 99.5))
        facts["clear_content_px"] = int((content & clear).sum())
    return facts


def changed(a, b):
    return np.abs(a - b).max(2) > CHANGE if a.shape == b.shape else np.ones(a.shape[:2], bool)


def changed_px(a, b):
    return int(changed(a, b).sum())
