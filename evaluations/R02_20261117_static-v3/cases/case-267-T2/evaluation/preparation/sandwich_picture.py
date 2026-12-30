"""Case-267 reading of one screenshot: speech bubble, sandwich, its layers and its shadow.

Used by the pointer operations, the program probe and the enlarged views, the same way for GT and every model output.
Only pixels are read; no class, id or DOM. `s` is the device scale of the picture; every length comes back in CSS px.
- page colour: median of the outermost ring;
- food: clearly coloured pixels (the bubble and the shadow are grey). The sandwich is the largest coloured body plus
  every coloured body above or below it, so a spread sandwich counts as one;
- layers by hue: yellow = cheese, red = tomato, green = lettuce, tan = bread;
- bubble: a non-background body that is not joined to the sandwich or its shadow;
- shadow: grey pixels joined to the sandwich.
What cannot be told apart is left out of the answer, and the condition then goes to the Judge.
Written 2026-12-28 before any case-267 model output existed.
"""
import io
import math

import numpy as np
from PIL import Image

VERSION = "case267-picture/1.0"
CHANGE = 12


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


def bodies(mask, least=1):
    """Connected bodies (8 neighbours), largest first: [(area, mask)]; at most 40."""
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
            current.append((a, b, me)); rows.append((y, a, b, me))
        previous = current
    lab, area = np.zeros(mask.shape, np.int32), {}
    for y, a, b, me in rows:
        k = find(me) + 1
        lab[y, a:b] = k; area[k] = area.get(k, 0) + int(b - a)
    return [(n, lab == k) for k, n in sorted(area.items(), key=lambda e: -e[1])[:40] if n >= least]


def fill(mask):
    """The mask with its enclosed holes."""
    padded = np.pad(~mask, 1, constant_values=True)
    out = np.zeros_like(padded)
    for _, body in bodies(padded):
        if body[0, 0]:
            out = body
    return ~out[1:-1, 1:-1] | mask


def box_of(mask, s=1):
    ys, xs = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
    return None if not len(ys) else [round(float(v), 2) for v in (xs[0] / s, ys[0] / s, (xs[-1] + 1) / s, (ys[-1] + 1) / s)]


def colour(a, mask):
    return [int(v) for v in np.median(a[mask], axis=0)]


def hsv(a):
    """hue in degrees, saturation as max-min, value as max."""
    a = a.astype(np.float32); top, low = a.max(-1), a.min(-1); sat = top - low
    d = np.maximum(sat, 1); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    hue = np.where(top == r, (g - b) / d % 6, np.where(top == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return hue, sat, top


def tone(c):
    return sum(c) / 3


def changed(a, b):
    return np.abs(a - b).max(2) > CHANGE if a.shape == b.shape else np.ones(a.shape[:2], bool)


def changed_px(a, b):
    return int(changed(a, b).sum())


# ---- finding things -------------------------------------------------------------------------------------------
def masks_of(a, s=1):
    ring = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    bg = np.median(ring, axis=0)
    away = np.abs(a - bg).max(2)
    hue, sat, value = hsv(a)
    m = {"bg": bg, "away": away, "content": away > 8, "food": (sat > 25) & (away > 20)}
    empty = np.zeros(a.shape[:2], bool)
    found = bodies(grow(m["food"], 1), 150 * s * s)
    if found:
        most, main = found[0]; x0, _, x1, _ = box_of(main)
        whole = main.copy()
        for n, body in found[1:]:
            u0, _, u1, _ = box_of(body)
            if n < .015 * most or u1 - u0 < .25 * (x1 - x0):          # coloured writing or a small mark, not a layer
                continue
            if min(x1, u1) - max(x0, u0) >= .5 * (u1 - u0):
                whole |= body
        m["sandwich"] = whole & m["food"]
    else:
        m["sandwich"] = empty
    w = m["sandwich"]
    m["yellow"] = w & (hue >= 42) & (hue < 66) & (sat >= 95)
    m["red"] = w & ((hue < 14) | (hue >= 346)) & (sat >= 85)
    m["green"] = w & (hue >= 75) & (hue < 170) & (sat >= 35)
    m["tan"] = w & ((hue >= 14) & (hue < 42) | (hue >= 42) & (hue < 60) & (sat < 95)) & (sat < 150)
    m["bubble"], m["shadow"], m["other"] = empty, empty, empty
    joined, rest = empty.copy(), []
    for n, body in bodies(m["content"]):
        if (body & w).any():
            joined |= body
        elif n >= 6 * s * s:
            rest.append((n, body))
    # The faint outer part of the shadow lies below the content limit: take every grey trace joined to the sandwich.
    for n, body in bodies(away >= 3, 30 * s * s):
        if (body & w).any():
            m["shadow"] = m["shadow"] | body
    m["shadow"] = m["shadow"] & ~grow(w, 1) & (sat <= 14)
    if found:                       # grey joined to the upper part is something else, for example a bubble that touches the sandwich
        q = box_of(w); cut = int(q[1] + .35 * (q[3] - q[1]))
        m["grey_above"] = m["shadow"] & m["content"]; m["grey_above"][cut:] = False
        m["shadow"][:cut] = False
    else:
        m["grey_above"] = empty
    big = [(n, b) for n, b in rest if n >= 700 * s * s]
    if len(big) == 1:
        m["bubble"] = fill(big[0][1])
    m["bubbles"] = len(big)
    for n, b in rest:
        if not (b & m["bubble"]).any():
            m["other"] = m["other"] | b
    return m


def bubble_facts(a, m, s):
    """Box of the oval body, tail, colour, outline, writing; None unless there is exactly one separate body."""
    if m["bubbles"] != 1:
        return None
    x0, y0, x1, y1 = (int(v) for v in box_of(m["bubble"]))
    p = 6 * s
    cut = np.s_[max(0, y0 - p):y1 + p, max(0, x0 - p):x1 + p]
    mask, c = m["bubble"][cut], a[cut]
    k = max(2, (y1 - y0) // 5)
    body = grow(shrink(mask, k), k) & mask
    if not body.any():
        return None
    bx = box_of(body); w, h = bx[2] - bx[0], bx[3] - bx[1]
    yy, xx = np.mgrid[:mask.shape[0], :mask.shape[1]] + .5
    oval = ((xx - (bx[0] + bx[2]) / 2) / (w / 2)) ** 2 + ((yy - (bx[1] + bx[3]) / 2) / (h / 2)) ** 2
    tails = [n for n, _ in bodies(mask & (oval > 1.06), 4)]
    size = math.pi / 4 * w * h
    inner = shrink(mask, 2 * s)
    flat = colour(c, inner)
    off = np.abs(c - np.array(flat)).max(2)
    rim = mask & ~shrink(mask, 3 * s)
    writing = np.zeros_like(mask)
    for _, stroke in bodies(inner & (off > 24), 2 * s * s):
        # An outline or a drop shadow lies along the rim; large letters may touch the rim but lie mostly inside.
        if not (stroke & grow(rim, 1)).any() or (oval[stroke] < .85).mean() >= .5:
            writing |= stroke
    writing &= oval < .9
    facts = {"box": box_of(m["bubble"], s), "body": [round(w / s, 1), round(h / s, 1)],
             "body_centre": [round((cut[1].start + (bx[0] + bx[2]) / 2) / s, 1), round((cut[0].start + (bx[1] + bx[3]) / 2) / s, 1)],
             "oval_filled": round(float(mask[oval < .94].mean()), 4), "tails": [round(n / size, 4) for n in tails],
             "colour": flat, "flat_share": round(float((off <= 3)[inner & ~grow(writing, 2 * s)].mean()), 4),
             "edge_colour_off": int(np.percentile(off[shrink(mask, s) & ~shrink(mask, 3 * s)], 95)),
             "around_max": int(np.percentile(m["away"][cut][grow(mask, 4 * s) & ~grow(mask, s)], 98))}
    if writing.sum() >= 40 * s * s:
        t = box_of(writing)
        ink = off[writing]
        facts["writing"] = {"box": [round((cut[1].start + t[0]) / s, 1), round((cut[0].start + t[1]) / s, 1), round((cut[1].start + t[2]) / s, 1), round((cut[0].start + t[3]) / s, 1)],
                            "colour": colour(c, writing & (off >= np.percentile(ink, 85)))}
    return facts


def front_edge(bread, a, s):
    """Lower outline of one slice of bread: angle of its long front-left edge (degrees, positive = right side lower),
    front corner, thickness and the colours of its two side faces and of the upper face just behind them."""
    b = box_of(bread)
    if not b:
        return None
    x0, y0, x1, y1 = (int(v) for v in b); W = x1 - x0
    low = {}
    for x in range(x0, x1):
        ys = np.flatnonzero(bread[:, x])
        if len(ys):
            low[x] = int(ys[-1])
    if len(low) < .9 * W:
        return None
    xs = np.arange(int(x0 + .14 * W), int(x0 + .46 * W)); ys = np.array([low.get(int(x), np.nan) for x in xs], float)
    if np.isnan(ys).any():
        return None
    k, q = np.polyfit(xs, ys, 1); rest = float(np.sqrt(np.mean((ys - k * xs - q) ** 2)))
    corner = max(low, key=lambda x: (low[x], -abs(x - x0 - .6 * W)))
    deepest = [x for x in low if low[x] >= low[corner] - 1]
    facts = {"width": round(W / s, 1), "box": [round(v / s, 1) for v in b], "angle": round(math.degrees(math.atan(k)), 2), "rest_px": round(rest / s, 2),
             "corner_share": round((np.mean(deepest) - x0) / W, 3)}

    def side(share):
        """Going up from the lower outline: the even side colour, where it ends, and the colour well above it."""
        x = int(x0 + share * W); y = low.get(x)
        if y is None or y < 24 * s:
            return None
        column = np.median(a[:, x - s:x + s + 1], axis=1)
        start = y - 5 * s; base = column[start]; t = start
        while t > 0 and bread[t, x] and np.abs(column[t] - base).max() <= 5:
            t -= 1
        up = t - 9 * s
        return {"colour": [int(v) for v in base], "height": round((y - t) / s, 1),
                "above": [int(v) for v in column[up]] if up > 0 and bread[max(0, up), x] and bread[max(0, up - 3 * s), x] else None}
    facts["left_side"], facts["right_side"] = side(.3), side(.87)
    if facts["left_side"] and facts["right_side"]:
        l, r = (np.array(facts[k]["colour"], float) for k in ("left_side", "right_side"))
        if np.abs(l - r).max() >= 5:
            nearer = [x for x in low if np.abs(a[low[x] - 5 * s, x] - r).max() < np.abs(a[low[x] - 5 * s, x] - l).max()]
            facts["split_share"] = round((min(nearer) - x0) / W, 3) if nearer else None
    return facts


def slices(m, s):
    """(upper slice, lower slice) of a spread sandwich: exactly two large tan bodies, one above the other."""
    big = [(n, b) for n, b in bodies(m["tan"], 400 * s * s)]
    if len(big) < 2 or len(big) > 2 and big[2][0] > .2 * big[1][0]:
        return None
    one, two = sorted((b for _, b in big[:2]), key=lambda b: box_of(b)[1])
    return (one, two) if box_of(one)[3] <= box_of(two)[3] - 20 * s else None


def upper_slice_closed(m, s):
    """Tan pixels reached from the top of a closed sandwich going straight down (the upper slice)."""
    tan = m["tan"]; box = box_of(m["sandwich"])
    if not box:
        return None
    whole = np.zeros_like(tan)
    for x in range(int(box[0]), int(box[2])):
        ys = np.flatnonzero(m["sandwich"][:, x])
        if not len(ys) or not tan[ys[0]:ys[0] + 3 * s, x].any():
            continue
        y = ys[0]; stop = np.flatnonzero(~grow(tan[y:, x:x + 1], 1)[:, 0])
        whole[y:y + (stop[0] if len(stop) else tan.shape[0] - y), x] = True
    whole &= tan
    found = bodies(whole)
    return found[0][1] if found and found[0][0] >= .3 * tan.sum() else None


def tilt(mask):
    ys, xs = np.nonzero(mask)
    w, v = np.linalg.eigh(np.cov(xs, ys)); d = v[:, 1] * np.sign(v[0, 1] or 1)
    return round(math.degrees(math.atan2(d[1], d[0])), 2)


def layer_boxes(m, s):
    out = {}
    for name in ("yellow", "red", "green", "tan"):
        found = bodies(grow(m[name], 1), 60 * s * s)
        mask = np.zeros_like(m[name])
        for n, body in found:
            if n >= .04 * found[0][0]:
                mask |= body
        mask &= m[name]
        out[name] = {"box": box_of(mask, s), "px": round(float(m[name].sum()) / s / s)}
    return out


def holes(a, m, s):
    """Holes of the cheese: enclosed regions that are not yellow, largest first."""
    found = bodies(grow(m["yellow"], 1))
    if not found:
        return []
    cheese = found[0][1] & m["yellow"]; b = box_of(cheese)
    out = []
    for n, body in bodies(fill(cheese) & ~cheese, 8 * s * s):
        h = box_of(body); core = shrink(body, 1) if shrink(body, 1).sum() >= 6 else body
        out.append({"px": round(n / s / s, 1), "width_share": round((h[2] - h[0]) / (b[2] - b[0]), 3), "centre_share": round(((h[0] + h[2]) / 2 - b[0]) / (b[2] - b[0]), 3),
                    "aspect": round((h[2] - h[0]) / (h[3] - h[1]), 2), "colour": colour(a, core)})
    return out


def shadow_facts(a, m, s, bottom):
    """How far the grey reaches beyond the lower slice on each side, and how it fades below the slice."""
    b = box_of(bottom); seen = m["shadow"].copy()
    if b:
        seen[:int(b[1] + .45 * (b[3] - b[1]))] = False          # higher up it may be the shadow of the upper slice
    if not b or seen.sum() < 100 * s * s:
        return {"px": int(seen.sum())}
    q = box_of(seen); W = b[2] - b[0]
    facts = {"px": round(float(seen.sum()) / s / s), "right": round((q[2] - b[2]) / W, 3), "left": round((b[0] - q[0]) / W, 3), "below": round((q[3] - b[3]) / W, 3)}
    facts["cut_by_the_page"] = bool(q[2] >= a.shape[1] - 1 or q[0] <= 1 or b[2] >= a.shape[1] - 12 * s or b[0] <= 12 * s)
    dark = np.percentile(a[seen].mean(1), 1)
    facts.update(darkest=round(float(dark), 1), colour_sat=int(np.percentile(hsv(a[seen])[1], 98)))
    touching, fades = [], []
    for share in np.linspace(.2, .92, 25):
        x = int(b[0] + share * W); ys = np.flatnonzero(bottom[:, x])
        if not len(ys) or ys[-1] + 30 * s >= a.shape[0]:
            continue
        line = m["away"][ys[-1] + 2 * s:, x].astype(float)
        touching.append(line[0] > 8)
        gone = np.flatnonzero(line <= 3)
        reach = (gone[0] if len(gone) else len(line)) / s
        steps = np.diff(line[:int(reach * s)])
        fades.append([round(reach, 1), int(steps.max(initial=0)), int(-steps.min(initial=0))])
    facts.update(touching=round(float(np.mean(touching)), 3) if touching else 0, fades=fades)
    return facts


def cheese_shadow(a, m, upper, s):
    """Brightness of the cheese going down from the lower outline of the upper slice: [[distance, median tone], ...]."""
    rows = {}
    for x in np.flatnonzero(upper.any(0)):
        y = np.flatnonzero(upper[:, x])[-1]
        for d in range(2, 26, 2):
            t = y + d * s
            if t < a.shape[0] and m["yellow"][t, x] and m["yellow"][y + 2 * s:t, x].all():
                rows.setdefault(d, []).append(float(a[t, x].mean()))
    return [[d, round(float(np.median(v)), 1)] for d, v in sorted(rows.items()) if len(v) >= 12 * s]


def scene(a, s=1):
    """Facts of one screenshot, plus the masks."""
    m = masks_of(a, s)
    h, w = a.shape[0] / s, a.shape[1] / s
    far = ~grow(m["content"], 3)
    facts = {"size": [w, h], "background": [int(v) for v in m["bg"]], "background_off": int(np.percentile(m["away"][far], 99.9)) if far.any() else None,
             "bubbles": m["bubbles"], "other_px": round(float(m["other"].sum()) / s / s), "sandwich": box_of(m["sandwich"], s)}
    facts["bubble"] = bubble_facts(a, m, s)
    if facts["sandwich"]:
        b = [int(v * s) for v in facts["sandwich"]]
        facts["layers"] = layer_boxes(m, s)
        facts["pieces"] = len(bodies(grow(m["sandwich"][b[1]:b[3], b[0]:b[2]], s), max(30 * s * s, int(.02 * m["sandwich"].sum()))))
        facts["grey_above_px"] = round(float(m["grey_above"].sum()) / s / s)
        named = m["yellow"] | m["red"] | m["green"] | m["tan"]
        facts["unnamed_share"] = round(float(shrink(m["sandwich"] & ~named, s).sum() / m["sandwich"].sum()), 4)
    return facts, m


def sandwich_point(facts, m, share=.5):
    """A point on the food nearest to the middle of the sandwich (`share` of its height from the top); page centre when there is none."""
    b = facts["sandwich"]
    if not b:
        return [facts["size"][0] / 2, facts["size"][1] / 2], "page_centre"
    s = m["sandwich"].shape[1] / facts["size"][0]
    solid = shrink(m["sandwich"], int(5 * s)); solid = solid if solid.any() else m["sandwich"]
    ys, xs = np.nonzero(solid); cx, cy = (b[0] + b[2]) / 2 * s, (b[1] + share * (b[3] - b[1])) * s
    i = int(np.argmin((xs - cx) ** 2 + (ys - cy) ** 2))
    return [round(float(xs[i] / s), 1), round(float(ys[i] / s), 1)], "sandwich"


# ---- tomato, lettuce, cheese ------------------------------------------------------------------------------------
def covered(layer, food, s):
    """How much of the layer's upper outline lies right under the layers that belong above it (`food`): [left end, right end, whole width]."""
    b = box_of(layer); W = b[2] - b[0]; under = []
    for x in range(int(b[0]), int(b[2])):
        ys = np.flatnonzero(layer[:, x])
        if len(ys):
            above = food[max(0, ys[0] - 4 * s):ys[0], x] & ~layer[max(0, ys[0] - 4 * s):ys[0], x]
            under.append((x, bool(above[:2 * s + 1].any())))
    part = lambda lo, hi: round(float(np.mean([u for x, u in under if lo <= (x - b[0]) / W <= hi] or [1])), 3)
    return [part(0, .06), part(.94, 1), part(0, 1)]


def tomato_facts(a, m, s):
    """Tilt, ring colour, colour of the middle and of the band between, from the red body of a spread sandwich."""
    found = bodies(grow(m["red"], 1), 800 * s * s)
    if not found:
        return None
    red = found[0][1] & m["red"]; b = box_of(red); W = b[2] - b[0]
    facts = {"tilt": tilt(red), "width": round(W / s, 1), "covered": covered(red, m["yellow"], s)}

    def patch(x, y):
        x, y = int(x), int(y); q = np.s_[y - s:y + s + 1, x - s:x + s + 1]
        return [int(v) for v in np.median(a[q].reshape(-1, 3), axis=0)] if red[q].mean() > .8 else None
    facts["ring"] = [patch(b[0] + share * W, np.flatnonzero(red[:, int(b[0] + share * W)]).mean()) for share in (.05, .95)]
    middle = np.nonzero(fill(red)); cy, cx = middle[0].mean(), middle[1].mean()
    facts["middle"] = patch(cx, cy)
    facts["between"] = [patch(cx + share * W, cy + math.tan(math.radians(facts["tilt"])) * share * W) for share in (-.21, .21)]
    return facts


def tomato_rim(a, m, s):
    """The band along the front of the tomato: colour and height at its lowest part, and the red just above it."""
    if m["red"].sum() < 300 * s * s:
        return None
    b = box_of(m["red"]); out = []
    for share in (.4, .5, .6):
        x = int(b[0] + share * (b[2] - b[0])); ys = np.flatnonzero(m["red"][:, x])
        if len(ys) < 6 * s:
            return None
        y = ys[-1]; base = a[y - 2 * s, x]; t = y - 2 * s
        while t > 0 and m["red"][t, x] and np.abs(a[t, x] - base).max() <= 10:
            t -= 1
        above = a[t - 2 * s, x] if m["red"][t - 2 * s, x] else None
        out.append({"colour": [int(v) for v in base], "height": round((y - t) / s, 1), "above": None if above is None else [int(v) for v in above]})
    return out


def lettuce_facts(a, m, s):
    """Colour, and how much higher the right end lies than the left end (share of the width)."""
    found = bodies(grow(m["green"], 1), 800 * s * s)
    if not found:
        return None
    green = found[0][1] & m["green"]; b = box_of(green); W = b[2] - b[0]
    end = lambda x0, x1: np.nonzero(green[:, int(x0):int(x1)])[0].mean()
    return {"colour": colour(a, green), "tilt": tilt(green), "covered": covered(green, m["yellow"] | m["red"], s), "rise": round(float(end(b[0], b[0] + .06 * W) - end(b[2] - .06 * W, b[2])) / W, 3)}


def cheese_tones(a, m):
    """Main colour of the cheese and the spread of its brightness."""
    core = shrink(m["yellow"], 3)
    if core.sum() < 400:
        return None
    tones = a[core].mean(1)
    return {"colour": colour(a, core), "spread": round(float(np.percentile(tones, 97) - np.percentile(tones, 3)), 1)}


def back_edge(a, bread, s):
    """Blue value of the upper face just inside its rear edge and in its middle (the rear is the top of the page)."""
    b = box_of(bread); W = b[2] - b[0]; rows = []
    for share in np.linspace(.25, .6, 12):
        x = int(b[0] + share * W); ys = np.flatnonzero(bread[:, x])
        if len(ys):
            rows.append([float(np.median(a[ys[0] + 7 * s:ys[0] + 10 * s, x - s:x + s + 1, 2])), float(np.median(a[ys[0] + 38 * s:ys[0] + 42 * s, x - s:x + s + 1, 2]))])
    return [round(float(v), 1) for v in np.median(np.array(rows), axis=0)] if len(rows) >= 8 else None
