"""Case-261 pixel measurements of one screenshot: background, staircase, red ball, arrow.

Used by the capture operations (case_actions.py), the program probe (case_page_facts.py) and the detail renders
(detail_render.py), the same way for GT and every model output. Only screenshot pixels are read: no class, id or DOM.
- background: median colour of the outermost ring of pixels;
- staircase: the largest connected body of pixels that differ from the background (hairline seams bridged);
- front edge: its lowest point, where the two outer walls meet;
- ball: the largest roughly round connected body of clearly red pixels (the largest red body when none is round);
- arrow: what a pointer adds outside the staircase (difference of two screenshots).
Written 2026-12-27 before any case-261 model output existed.
"""
import io

import numpy as np
from PIL import Image

VERSION = "case261-scene/1.0"
CONTENT, CHANGE = 22, 12          # channel difference from the background / between two screenshots


def load(png):
    with Image.open(io.BytesIO(png)) as image:
        return np.asarray(image.convert("RGB")).astype(np.int16)


def grow(mask, n=1):
    for _ in range(n):
        out = mask.copy()
        out[1:] |= mask[:-1]; out[:-1] |= mask[1:]; out[:, 1:] |= mask[:, :-1]; out[:, :-1] |= mask[:, 1:]
        mask = out
    return mask


def shrink(mask, n=1):
    return ~grow(~mask, n)


def label(mask):
    """Connected components (run based, 8-neighbour); returns the label image and {label: area}."""
    parent, rows = [], []

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    previous = []
    for y in range(mask.shape[0]):
        edge = np.flatnonzero(np.diff(np.concatenate(([0], mask[y].view(np.int8), [0]))))
        current = []
        for a, b in zip(edge[::2], edge[1::2]):
            parent.append(len(parent)); me = len(parent) - 1
            for (c, d, other) in previous:
                if c <= b and a <= d:
                    parent[find(other)] = find(me)
            current.append((a, b, me)); rows.append((y, a, b, me))
        previous = current
    out, area = np.zeros(mask.shape, np.int32), {}
    for y, a, b, me in rows:
        root = find(me) + 1
        out[y, a:b] = root; area[root] = area.get(root, 0) + int(b - a)
    return out, area


def box_of(mask):
    ys, xs = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
    return None if not len(ys) else [int(xs[0]), int(ys[0]), int(xs[-1]) + 1, int(ys[-1]) + 1]


def median(a, mask):
    return [int(v) for v in np.median(a[mask], axis=0)]


def runs(column):
    edge = np.flatnonzero(np.diff(np.concatenate(([0], column.view(np.int8), [0]))))
    return [(int(a), int(b)) for a, b in zip(edge[::2], edge[1::2])]


def palette(a, mask):
    """Flat colours of the masked pixels: [[r, g, b], share], colours within 6 merged, at least 2 %."""
    values, counts = np.unique(a[mask], axis=0, return_counts=True)
    order, found = np.argsort(-counts), []
    for i in order[:400]:
        for entry in found:
            if np.abs(values[i] - entry[0]).max() <= 6:
                entry[1] += int(counts[i]); break
        else:
            found.append([values[i], int(counts[i])])
    total = max(1, int(mask.sum()))
    return [[[int(v) for v in c], round(n / total, 4)] for c, n in found if n / total >= 0.02]


def scene(a):
    """Facts of one screenshot plus the masks; `ok` is False when no single clear body stands on the background."""
    h, w = a.shape[:2]
    ring = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    bg = np.median(ring, axis=0)
    content = np.abs(a - bg).max(2) > CONTENT
    facts = {"size": [w, h], "background": [int(v) for v in bg], "content_px": int(content.sum()), "ok": False}
    masks = {"content": content, "stairs": np.zeros((h, w), bool), "ball": np.zeros((h, w), bool)}
    far = ~grow(content, 4)
    facts["background_max"] = int(np.percentile(a[far].max(1), 99.9)) if far.any() else None
    red = (a[..., 0] > 90) & (a[..., 0] - np.maximum(a[..., 1], a[..., 2]) > 60)
    facts["red_px"] = int(red.sum())
    if facts["red_px"] >= 30:
        lab, area = label(red)
        candidates = [k for k, n in sorted(area.items(), key=lambda e: -e[1])[:12] if n >= 100]
        boxes = {k: box_of(lab == k) for k in candidates}

        def roundish(k):
            w_, h_ = boxes[k][2] - boxes[k][0], boxes[k][3] - boxes[k][1]
            return 0.6 <= w_ / h_ <= 1.6 and area[k] / (w_ * h_) >= 0.68
        big = next((k for k in candidates if roundish(k)), max(area, key=area.get))
        ball = lab == big
        masks["ball"] = ball
        b = box_of(ball)
        core = shrink(ball, 3)
        facts["ball"] = {"box": b, "area": area[big], "others": sorted((n for k, n in area.items() if k != big and n >= 30), reverse=True),
                         "fill": round(area[big] / (np.pi / 4 * (b[2] - b[0]) * (b[3] - b[1])), 4),
                         "aspect": round((b[2] - b[0]) / (b[3] - b[1]), 4),
                         "centre": [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]}
        if core.sum() >= 50:
            tone = a[core].mean(1)
            facts["ball"].update(colour=median(a, core), spread=round(float(np.percentile(tone, 98) - np.percentile(tone, 2)), 2))
    if not content.any():
        return facts, masks
    lab, area = label(grow(content, 2))
    big = max(area, key=area.get)
    stairs = (lab == big) & content
    masks["stairs"] = stairs
    body = box_of(stairs)
    W, H = body[2] - body[0], body[3] - body[1]
    facts.update(stairs_box=body, other_px=int((content & ~stairs).sum()),
                 touches_edge=[body[0] <= 1, body[1] <= 1, body[2] >= w - 1, body[3] >= h - 1])
    facts["ok"] = bool(stairs.sum() >= 0.85 * content.sum() and W >= 60 and H >= 60)
    low = stairs[body[3] - 2:body[3]].any(0)
    facts["front"] = [round(float(np.flatnonzero(low).mean()), 1), body[3]]

    def edge(x_values):
        lengths = []
        for x in x_values:
            r = [q for q in runs(stairs[:, x]) if q[1] - q[0] >= 4]
            if len(r) != 1:
                return None
            lengths.append(r[0][1] - r[0][0])
        return float(np.median(lengths))
    facts["left_edge"], facts["right_edge"] = edge(range(body[0] + 2, body[0] + 6)), edge(range(body[2] - 6, body[2] - 2))
    # A large red-brown body is a coloured wall, not the ball.
    on_ball = masks["ball"] if masks["ball"].sum() < 0.15 * stairs.sum() else np.zeros((h, w), bool)
    walls = {}
    for side, sign in (("left", -1), ("right", 1)):
        x = int(round(facts["front"][0] + sign * 0.1 * W))
        if 3 <= x < w - 3 and stairs[:, x].any():
            y = int(np.flatnonzero(stairs[:, x])[-1] - 0.12 * H)
            patch = a[max(0, y - 3):y + 4, x - 3:x + 4].reshape(-1, 3)
            walls[side] = {"point": [x, y], "colour": [int(v) for v in np.median(patch, axis=0)], "spread": int(np.ptp(patch, axis=0).max()),
                           "on_stairs": bool(stairs[y, x] and not on_ball[y, x])}
    facts["walls"] = walls
    facts["palette"] = palette(a, stairs & ~grow(red, 2))
    return facts, masks


def stairs_point(facts, masks):
    """(point, source): on the outer wall left of the front edge, about an eighth of the height above its foot; else the
    wall on the right; else the body pixel nearest to the body's middle; else, on an empty page, the page centre."""
    for side in ("left", "right"):
        wall = facts.get("walls", {}).get(side)
        if wall and wall["on_stairs"]:
            return wall["point"], side + "_wall"
    ys, xs = np.nonzero(masks["stairs"] & ~masks["ball"])
    if len(xs) >= 200:
        i = int(np.argmin((xs - xs.mean()) ** 2 + (ys - ys.mean()) ** 2))
        return [int(xs[i]), int(ys[i])], "body_middle"
    return [facts["size"][0] / 2, facts["size"][1] / 2], "page_centre"


def ball_point(facts, masks):
    """(point, source): the ball's middle; the staircase when the page has no red ball (its absence is SR-03.C1's fact)."""
    if facts.get("ball") and facts["ball"]["area"] >= 100:
        return facts["ball"]["centre"], "ball"
    return stairs_point(facts, masks)


def changed(a, b):
    return np.abs(a - b).max(2) > CHANGE if a.shape == b.shape else np.ones(a.shape[:2], bool)


def changed_px(a, b):
    return int(changed(a, b).sum())


def arrow(before, after, masks):
    """What the pointer adds outside the staircase; {"px": 0} when nothing. The mask comes back as well."""
    outside = changed(before, after) & ~grow(masks["stairs"], 2)
    px = int(outside.sum())
    if px < 30:
        return {"px": px}, None
    b = box_of(outside)
    lab, area = label(grow(outside, 1))
    core = shrink(outside, 2)
    facts = {"px": px, "box": b, "parts": sum(n >= 30 for n in area.values()), "changed_on_stairs": int((changed(before, after) & masks["stairs"]).sum()),
             "touches_stairs": bool((grow(outside, 1) & grow(masks["stairs"], 2)).any())}
    if core.sum() >= 20:
        tone = after[core].mean(1)
        facts.update(colour=median(after, core), spread=round(float(np.percentile(tone, 95) - np.percentile(tone, 5)), 2))
    cx = (b[0] + b[2]) // 2
    middle = [runs(outside[:, x]) for x in (cx - 2, cx, cx + 2) if 0 <= x < outside.shape[1]]
    if all(len(r) == 1 for r in middle):
        facts["stroke"] = float(np.median([r[0][1] - r[0][0] for r in middle]))
    return facts, outside[b[1]:b[3], b[0]:b[2]]


def overlap(p, q):
    """Best intersection over union of two cut-out masks for shifts of up to 2 px."""
    H, W = max(p.shape[0], q.shape[0]) + 4, max(p.shape[1], q.shape[1]) + 4
    base = np.zeros((H, W), bool); base[2:2 + p.shape[0], 2:2 + p.shape[1]] = p
    best = 0.0
    for dy in range(H - q.shape[0] + 1):
        for dx in range(W - q.shape[1] + 1):
            if dy > 6 or dx > 6:
                continue
            other = np.zeros((H, W), bool); other[dy:dy + q.shape[0], dx:dx + q.shape[1]] = q
            best = max(best, float((base & other).sum() / (base | other).sum()))
    return round(best, 4)
