"""Case-263: read the school building from a screenshot (pixels only, no selectors, no page code).

read_wide(rgb) measures the 1280x900 page rendered at 2x: ground, building, roof, walls, windows, towers, small tower, portico, door,
shadows and trees. read_size(rgb) measures only what the other page sizes need. Every part is read on its own from flat colours and
their borders; a part that does not look as expected is simply missing in the result, and its conditions then stay with the Judge.
All lengths are px of the given picture; H is the height of the main wall, B the width of the building at the foot of its walls.
Written 2026-12-27 before any case-263 model output existed; GT was used only to check the reading.
"""
import colorsys

import numpy as np


# ---- small helpers ----
def hsv(c):
    h, s, v = colorsys.rgb_to_hsv(*(float(x) / 255 for x in c))
    return h * 360, s, v


def near(a, c, tol=6):
    return np.abs(a - np.asarray(c)).max(-1) <= tol


def runs(line, tol=5, least=2):
    """Flat pieces of one pixel line: [start, end, colour]. Anti-aliased pixels between two pieces are left out."""
    n, out, i = len(line), [], 0
    step = np.abs(np.diff(line.astype(int), axis=0)).max(-1) > tol
    cuts = [0, *(np.flatnonzero(step) + 1).tolist(), n]
    for s, e in zip(cuts, cuts[1:]):
        if e - s >= least:
            colour = np.median(line[s:e], axis=0)
            if out and np.abs(out[-1][2] - colour).max() <= tol and s - out[-1][1] <= 1:
                out[-1][1] = e
            else:
                out.append([s, e, colour])
    return out


def spans(flags, least=1):
    d = np.diff(np.concatenate([[0], np.asarray(flags).astype(int), [0]]))
    return [(int(s), int(e)) for s, e in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)) if e - s >= least]


def parts(mask, least=20):
    """Connected parts (8-neighbour) as {box: [x0, y0, x1, y1], area}, found from row spans."""
    parent, box, area, before = [], [], [], []

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for y in np.flatnonzero(mask.any(1)):
        row, k = [], 0
        old = before if before and before[0][3] == y - 1 else []
        for s, e in spans(mask[y]):
            me = len(parent)
            parent.append(me)
            box.append([s, int(y), e, int(y) + 1])
            area.append(e - s)
            for (a, b, i, _) in old:
                if a <= e and b >= s:
                    r, q = root(i), root(me)
                    if r != q:
                        parent[q] = r
                        box[r] = [min(box[r][0], box[q][0]), min(box[r][1], box[q][1]), max(box[r][2], box[q][2]), max(box[r][3], box[q][3])]
                        area[r] += area[q]
            row.append((s, e, me, int(y)))
        before = row
    return sorted(({"box": box[i], "area": area[i]} for i in range(len(parent)) if parent[i] == i and area[i] >= least), key=lambda p: p["box"])


def common(pixels, step=4):
    """Most common colour (true value, not the bin) and its share."""
    q = (pixels // step).astype(np.int64)
    code = q[:, 0] * 65536 + q[:, 1] * 256 + q[:, 2]
    values, counts = np.unique(code, return_counts=True)
    best = values[counts.argmax()]
    return np.median(pixels[code == best], axis=0), float(counts.max() / len(code))


def mid(span):
    return (span[0] + span[1]) / 2


def rgb(c):
    return [int(round(float(v))) for v in c]


GREY = lambda c, low=0, high=175: hsv(c)[1] <= .14 and low <= max(c) <= high
WALLISH = lambda c: 5 <= hsv(c)[0] <= 60 and hsv(c)[1] >= .5 and hsv(c)[2] >= .5          # any clear warm colour; which one is judged later


# ---- page: sky, ground, silhouette ----
def ground(a):
    h, w = a.shape[:2]
    sky, _ = common(a[:max(8, h // 25)].reshape(-1, 3))
    out, sides = {"sky": rgb(sky), "page": [w, h]}, []
    for places in ((.004, .01, .017, .024, .031), (.996, .99, .983, .976, .969)):
        lines = [[p for p in runs(a[:, int(w * x)]) if p[1] - p[0] >= 3] for x in places]
        r = min(lines, key=len)                       # a mark on the road may sit at one of the places
        if len(r) < 2 or r[-1][1] < h - 2 or r[0][0] > 2:
            return out
        if len(r) == 2:                               # no grass: the sky ends at the road
            sides.append((r[1][0], r[1][0], None, r[1][2]))
        elif r[-3][1] - r[-3][0] > .25 * h:
            sides.append((r[-2][0], r[-1][0], r[-2][2], r[-1][2]))
        else:
            return out
    (g0, r0, gc, rc), (g1, r1, gc1, rc1) = sides
    if abs(g0 - g1) > 2 or abs(r0 - r1) > 2 or np.abs(rc - rc1).max() > 6 or (gc is None) != (gc1 is None):
        return out
    out.update(grass_top=int(g0), road_top=int(r0), road=rgb(rc), foot_of_sky=rgb(a[max(0, g0 - 4), int(w * .01)]))
    road = near(a[r0 + 2:h - 1], rc)
    out.update(road_even=float(road.mean()), road_same_everywhere=bool(road[-1].all() and road[0].all() and near(a[h - 1], rc, 60).all()))
    if gc is None:
        return {**out, "grass": None, "grass_gaps": [], "path": []}
    if np.abs(gc - gc1).max() > 6 or r0 - g0 < 6:
        return {k: v for k, v in out.items() if k in ("sky", "page")}
    grass = near(a[g0 + 2:r0 - 2], gc)
    path = [list(p) for p in spans(near(a[g0 + 1:r0 + 2], rc, 8).mean(0) >= .98, 4)]
    return {**out, "grass": rgb(gc), "grass_gaps": [list(p) for p in spans(grass.mean(0) < .98, 2)], "path": path}


def sky_mask(a, tol=5):
    """Compared row by row with the left edge of the page, so a sky that changes from top to foot is still one sky."""
    return np.abs(a - a[:, int(a.shape[1] * .01)][:, None]).max(-1) <= tol


def silhouette(a, g):
    sky, top = sky_mask(a), g["grass_top"] - 1          # the row above the grass may be a mixed border row
    rest = ~sky[:top]
    found = parts(rest, 6)
    main = max(found, key=lambda p: p["area"])
    foot = rest[int(top - .03 * (top - main["box"][1])) - 1]
    base = max(spans(foot), key=lambda s: s[1] - s[0])
    return {"box": main["box"], "base": list(base), "others": [p for p in found if p is not main][:8], "touches_grass": bool(rest[top - 2, base[0] + 4:base[1] - 4].all()),
            "sky_even": float(near(a[:max(1, main["box"][1] - 2)], g["sky"], 2).mean())}


# ---- towers ----
def tower(a, base, B, top, side):
    """side 0 = left, 1 = right. The picture is mirrored for the right tower, so x counts from the outer edge."""
    m = a if side == 0 else a[:, ::-1]
    x0 = base[0] if side == 0 else a.shape[1] - base[1]
    colour, _ = common(m[int(top - .02 * B):top - 1, x0 + 3:x0 + int(.02 * B)].reshape(-1, 3))
    column = runs(m[:top, x0 + int(.006 * B)])
    wall = near(m[:top], colour, 3)
    # width: the longest unbroken stretch of the tower colour, over the rows without a window
    lengths = []
    for y in range(int(top - .32 * B), top - 1):
        row = wall[y, x0 + 2:x0 + int(.4 * B)]
        stop = np.flatnonzero(~row)
        lengths.append((stop[0] if len(stop) else len(row)) + 2)
    lengths = np.array(lengths)
    long = lengths[lengths >= lengths.max() - 3]
    out = {"colour": rgb(colour), "width": float(np.median(long)), "clean_rows": int(len(long)), "x0": x0}
    pieces = []
    for s, e, c in reversed(column):
        if near(c, colour, 4):
            pieces.append(["wall", s, e])
        elif WALLISH(c):
            pieces.append(["line", s, e, rgb(c)])
        else:
            pieces.append(["roof" if GREY(c, 60, 175) else "other", s, e, rgb(c)])
            break
    out["column"] = pieces
    if pieces[-1][0] != "roof":
        return out
    roof_colour, y1 = pieces[-1][3], pieces[-1][2]
    out["roof_colour"], out["wall_top"] = roof_colour, int(y1)
    x1 = x0 + out["width"]
    zone = near(m[:y1 + 2, :int(x1 + .06 * B)], roof_colour, 5)
    ends = next((v for v in spans(zone[y1 - 3]) if v[0] <= x0 + out["width"] / 2 <= v[1]), None)          # not a dormer cover beside it
    if ends is None:
        return out
    out["roof_over"] = [round(x0 - ends[0], 1), round(ends[1] - x1, 1)]
    column_hit = np.flatnonzero(zone[:, int(x0 + .3 * out["width"]):int(x0 + .7 * out["width"])].any(1))
    y = int(column_hit.max())
    rows = set(column_hit.tolist())
    while y - 1 in rows or y - 2 in rows:
        y -= 1
    out["tip"] = int(y)
    return out


# ---- main wall between the towers ----
def main_wall(a, inner, over, top, B):
    """Reads the clean columns (no window in the way) beside each tower: roof, eave, wall, floor lines."""
    found = []
    for side in (0, 1):
        for d in range(int(max(4, over[side] + 3)), int(.03 * B), 2):          # beside the tower roof, which may hang over the wall
            x = int(inner[0] + d if side == 0 else inner[1] - d)
            r = runs(a[:top, x], 4)
            k = next((i for i, p in enumerate(r[1:], 1) if p[1] - p[0] > .007 * B), None)
            if k is None or k + 1 >= len(r):
                continue
            roof, rest, white, pale = r[k], r[k + 1:], None, None
            if len(rest) > 1 and GREY(rest[0][2], 200, 255):
                white, rest = rest[0], rest[1:]
                if len(rest) > 1 and GREY(rest[0][2], 190, 255) and rest[0][1] - rest[0][0] < .01 * B:      # a shadow border crosses the white
                    white, rest = [white[0], rest[0][1], white[2]], rest[1:]
                if len(rest) > 1 and hsv(rest[0][2])[1] < .5 and rest[0][1] - rest[0][0] < .02 * B:
                    pale, rest = rest[0], rest[1:]
            if not rest or any(not WALLISH(p[2]) for p in rest) or rest[-1][1] < top - 3:
                continue
            wall_top, H = rest[0][0], top - rest[0][0]
            lines = [p for i, p in enumerate(rest) if 0 < i < len(rest) - 1 and .008 * H < p[1] - p[0] < .09 * H]
            lit = wall_colour([(p[1] - p[0], p[2]) for p in rest])
            found.append({"x": x, "side": side, "roof": [roof[0], roof[1]], "roof_colour": rgb(roof[2]), "white": [white[0], white[1]] if white is not None else None, "top": roof[1],
                          "pale": [pale[0], pale[1], rgb(pale[2])] if pale is not None else None, "wall_top": wall_top, "lit": rgb(lit),
                          "lines": [[p[0], p[1], rgb(p[2])] for p in lines], "pieces": len(rest),
                          "tones": [(int(p[1] - p[0]), rgb(p[2])) for p in rest]})
    if not found:
        return None
    # the columns that no shadow border crosses inside a floor line agree with each other
    key = lambda f: (f["white"] is not None, len(f["lines"]), tuple(round(mid(l) / 4) for l in f["lines"]))
    keys = [key(f) for f in found]
    best = max(set(keys), key=keys.count)
    chosen = [f for f in found if key(f) == best]
    lit = wall_colour([t for f in found for t in f.pop("tones")])
    first = next((f for f in chosen if f["lit"] == lit), chosen[0])
    left, right = [any(f["side"] == s for f in chosen) for s in (0, 1)]
    return {**first, "lit": lit, "agree": len(chosen), "columns": len(found), "both_sides": left and right}


def wall_colour(pieces):
    """The lightest colour that covers a good part of the wall: not a thin floor line, and not the shaded wall."""
    total, sums = sum(n for n, _ in pieces), []
    for n, c in pieces:
        same = next((s for s in sums if np.abs(np.asarray(s[1], float) - c).max() <= 4), None)
        if same:
            same[0] += n
        else:
            sums.append([n, c])
    return rgb(max((c for n, c in sums if n >= .15 * total), key=lambda c: (max(c), sum(c))))


def gaps_in_eave(a, wall, inner, portico, B):
    if not wall["white"]:
        return None
    """The places where the white eave is interrupted, left and right of the portico."""
    y, out = int(mid(wall["white"])), []
    for s, e in ((inner[0], portico[0]), (portico[1], inner[1])):
        line = a[y, int(s):int(e)]
        white = (line.min(-1) >= 200) & (line.max(-1) - line.min(-1) <= 12)
        found = [(u + int(s), v + int(s)) for u, v in spans(~white, int(.01 * B)) if u > 6 and v < int(e) - int(s) - 3]
        out.append([[u, v] for u, v in found])
    return out


def dormer(a, gap, wall, B):
    x0, x1 = gap
    y = int(mid(wall["white"]))
    face, share = common(a[y - 4:y + 4, x0 + 2:x0 + 2 + max(4, int(.1 * (x1 - x0)))].reshape(-1, 3))
    out = {"face": [x0, x1], "colour": rgb(face), "even": share}
    c = int(mid(gap))
    up = runs(a[wall["roof"][0] - int(.12 * B):y, c], 4)
    # upwards in the middle: (window) - face - light grey - roof or sky
    k = next((i for i in range(len(up) - 1) if GREY(up[i][2], 60, 175) and np.abs(up[i + 1][2] - face).max() <= 6), None)
    if k is not None:
        out["cover"] = rgb(up[k][2])
        off = wall["roof"][0] - int(.12 * B)
        out["apex"] = int(up[k][0] + off)
        zone = near(a[out["apex"]:y, int(x0 - .3 * (x1 - x0)):int(x1 + .3 * (x1 - x0))], up[k][2], 5)
        found = parts(zone, 30)
        if found:
            b = [min(p["box"][0] for p in found), min(p["box"][1] for p in found), max(p["box"][2] for p in found), max(p["box"][3] for p in found)]
            shift = int(x0 - .3 * (x1 - x0))
            out["cover_x"] = [b[0] + shift, b[2] + shift]
    return out


def chimneys(a, wall, inner, B, centre):
    y1 = wall["roof"][0]
    sky, zone = a[y1 - int(.04 * B), int(a.shape[1] * .01)], ~sky_mask(a[y1 - int(.08 * B):y1 - 1], 6)
    found = []
    for s, e in spans(zone[-1], 3):
        if e < inner[0] + 2 or s > inner[1] - 2 or s <= centre <= e:
            continue
        x = (s + e) // 2
        col = runs(a[y1 - int(.08 * B):y1 + 4, x], 3)
        col = [p for p in col if np.abs(p[2] - sky).max() > 6]
        rows = []
        for p in col:
            y = int(mid(p)) + y1 - int(.08 * B)
            line = near(a[y], p[2], 5)
            u = v = x
            while line[u - 1]:
                u -= 1
            while line[v]:
                v += 1
            rows.append([int(p[0] + y1 - int(.08 * B)), int(p[1] + y1 - int(.08 * B)), rgb(p[2]), int(u), int(v)])
        found.append({"x": [int(s), int(e)], "pieces": rows})
    return found


# ---- portico ----
def pediment(a, wall, centre, B):
    white = a[:, :].min(-1) >= 250
    x0, x1 = int(centre - .3 * B), int(centre + .3 * B)
    y0, y1 = max(0, int(wall["roof"][0] - .3 * B)), int(wall["wall_top"] + .1 * B)
    zone = white[y0:y1, x0:x1]
    found = [p for p in parts(zone, 200) if p["box"][0] <= centre - x0 <= p["box"][2] and p["box"][2] - p["box"][0] > .15 * B]
    if not found:
        return None
    p = min(found, key=lambda q: q["box"][1])
    bx0, by0, bx1, by1 = p["box"]
    ext = {}
    for y in range(by0, by1):
        k = np.flatnonzero(zone[y, bx0:bx1])
        if not len(k):
            break
        e = (int(k[0]) + bx0, int(k[-1]) + bx0 + 1)
        if ext and max(ext[y - 1][0] - e[0], e[1] - ext[y - 1][1]) > .02 * B:          # runs into something wider: the triangle ends here
            break
        ext[y] = e
    ys = np.array(sorted(ext))
    left, right = np.array([ext[y][0] for y in ys]), np.array([ext[y][1] for y in ys])
    widest = int((right - left).argmax())
    # straight sides from the tip to the widest row
    use = slice(4, max(5, widest - 1))
    fit = lambda v: float(np.abs(v[use] - np.polyval(np.polyfit(ys[use], v[use], 1), ys[use])).max()) if widest > 12 else 99.0
    tip, low = int(ys[0]) + y0, int(ys[widest]) + y0 + 1
    out = {"tip": [float((left[0] + right[0]) / 2 + x0), tip], "low": low, "base": [int(left[widest]) + x0, int(right[widest]) + x0],
           "straight": [round(fit(left), 2), round(fit(right), 2)]}
    h, w = low - tip, out["base"][1] - out["base"][0]
    # colours across the middle height and up from the base
    row = []
    for part in (.62, .72):
        y = int(tip + part * h)
        seg = runs(a[y, int(ext[y - y0][0]) + x0:int(ext[y - y0][1]) + x0], 4)
        row.append([rgb(s[2]) for s in seg])
    out["across"] = row
    low_line = []
    for part in (.3, .4, .6, .7):
        x = int(out["base"][0] + part * w)
        seg = runs(a[tip:low, x], 4)
        low_line.append([[rgb(s[2]), int(s[1] - s[0])] for s in seg][-3:])
    out["upwards"] = low_line
    # clock: a dark grey ring inside
    ix0, ix1 = int(centre - .15 * B), int(centre + .15 * B)
    inside = a[tip:low, ix0:ix1]
    dark = (inside.max(-1) <= 125) & (inside.max(-1) - inside.min(-1) <= 18)
    rings = [q for q in parts(dark, 40) if q["box"][3] - q["box"][1] >= .15 * h and q["box"][0] > 0 and q["box"][2] < ix1 - ix0]
    if rings:
        q = max(rings, key=lambda r: r["box"][3] - r["box"][1])
        c = [q["box"][0] + ix0, q["box"][1] + tip, q["box"][2] + ix0, q["box"][3] + tip]
        out["clock"] = clock(a, c)
        out["rings"] = len(rings)
    return out


def clock(a, c):
    x0, y0, x1, y1 = c
    cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 4 + (y1 - y0) / 4
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dist, img = np.hypot(xx + .5 - cx, yy + .5 - cy), a[y0:y1, x0:x1]
    dark = (img.max(-1) <= 135) & (img.max(-1) - img.min(-1) <= 18)
    # ring thickness along 16 directions
    thick, outer = [], []
    for k in range(16):
        t = np.pi * (k + .5) / 8
        ray = [bool(dark[min(y1 - y0 - 1, max(0, int(cy - y0 + s * np.sin(t)))), min(x1 - x0 - 1, max(0, int(cx - x0 + s * np.cos(t))))]) for s in np.arange(r + 1, r * .55, -.5)]
        found = spans(ray)
        if found:
            thick.append((found[0][1] - found[0][0]) / 2)
            outer.append(r + 1 - found[0][0] / 2)
    ring = float(np.median(thick)) if thick else 0.0
    disc = dist <= r - ring - 2
    face, share = common(img[disc].reshape(-1, 3))
    hand = dark & disc
    out = {"box": c, "ring": ring, "ring_gaps": 16 - len(thick), "round": [round(float(min(outer)), 2), round(float(max(outer)), 2)] if outer else None,
           "ring_colour": rgb(common(img[dark & (dist > r - ring)].reshape(-1, 3))[0]) if (dark & (dist > r - ring)).any() else None,
           "face": rgb(face), "face_share": round(share, 3), "hands_px": int(hand.sum())}
    if hand.sum() < 12:
        return out
    angle = np.degrees(np.arctan2(xx + .5 - cx, -(yy + .5 - cy))) % 360          # 0 = twelve o'clock, clockwise
    reach = np.array([dist[hand & (np.abs((angle - t + 180) % 360 - 180) <= 5)].max(initial=0) for t in range(0, 360, 2)])
    tips = []
    for _ in range(4):
        k = int(reach.argmax())
        if reach[k] < .3 * r:
            break
        level = reach[k]
        same = [j for j in range(-12, 13) if reach[(k + j) % 180] >= level - 2.5]
        good = [j for j in same if all(reach[(k + i) % 180] >= level - 2.5 for i in range(min(j, 0), max(j, 0) + 1))]
        t = (2 * (k + (min(good) + max(good)) / 2)) % 360
        near_tip = hand & (np.abs((angle - t + 180) % 360 - 180) <= 25) & (dist > .35 * level)
        px, py = xx[near_tip] + .5 - cx, yy[near_tip] + .5 - cy
        # direction of the hand itself (its long axis) and of its tip seen from the middle of the face
        value, vector = np.linalg.eigh(np.cov(np.stack([px, py])))
        ax, ay = vector[:, 1] * np.sign(vector[:, 1] @ [px.mean(), py.mean()])
        tips.append({"axis": round(float(np.degrees(np.arctan2(ax, -ay)) % 360), 1), "slim": round(float(np.sqrt(value[1] / max(value[0], .01))), 2),
                     "tip": round(float(np.degrees(np.arctan2(px.mean(), -py.mean())) % 360), 1), "length": round(float(level) / r, 3)})
        for j in range(-14, 15):
            reach[(k + j) % 180] = 0
    out["hands"] = tips
    return out


def columns(a, wall, top, centre, B):
    """Tall pale upright stripes in front of the wall."""
    x0, x1, H = int(centre - .3 * B), int(centre + .3 * B), top - wall["wall_top"]
    y0 = wall["wall_top"]
    zone = a[y0 - int(.05 * H):top, x0:x1]
    flat = np.concatenate([np.zeros((1, x1 - x0), bool), np.abs(np.diff(zone, axis=0)).max(-1) <= 2])
    tall, longest = np.zeros(x1 - x0, bool), {}
    for x in range(x1 - x0):
        s, e = max(spans(flat[:, x]) or [(0, 0)], key=lambda v: v[1] - v[0])
        c = zone[(s + e) // 2, x]
        if e - s >= .4 * H and min(c) >= 150 and max(c) >= 235 and hsv(c)[1] <= .4:
            tall[x] = True
            longest[x] = (s, e, c)
    found = []
    # an anti-aliased pixel column inside the shaft may be missing
    for s, e in spans(np.convolve(tall, np.ones(3), "same") > 0, 6):
        xs = [x for x in range(s, e) if tall[x]]
        if not xs or xs[-1] - xs[0] < .006 * B:
            continue
        s, e = xs[0], xs[-1] + 1
        ym = y0 - int(.05 * H) + int(np.median([(longest[x][0] + longest[x][1]) / 2 for x in xs]))
        tones = runs(a[ym, s + x0:e + x0], 4)
        item = {"x": [s + x0, e + x0], "tones": [[int(t[0]), int(t[1]), rgb(t[2])] for t in tones], "ends": []}
        starts, stops = [longest[x][0] for x in xs], [longest[x][1] for x in xs]
        shaft = [y0 - int(.05 * H) + int(np.median(starts)), y0 - int(.05 * H) + int(np.median(stops))]
        item["shaft"] = shaft
        found.append(item)
    for item in found:
        s, e = item["x"]
        c, w = (s + e) // 2, e - s
        up = runs(a[shaft_top(item) - int(.12 * H):shaft_top(item) + 2, c], 3)[::-1]
        off = shaft_top(item) - int(.12 * H)
        item["above"] = [[int(p[0] + off), int(p[1] + off), rgb(p[2]), *block(a, p[0] + off, p[1] + off, c, p[2], w)] for p in up[:4]]
        down = runs(a[item["shaft"][1] - 2:top + 4, c], 3)
        off = item["shaft"][1] - 2
        item["below"] = [[int(p[0] + off), int(p[1] + off), rgb(p[2]), *block(a, p[0] + off, p[1] + off, c, p[2], w)] for p in down[:12]]
        # same width at five heights of the free shaft
        widths = []
        for part in (.08, .3, .5, .7, .92):
            y = int(item["shaft"][0] + part * (item["shaft"][1] - item["shaft"][0]))
            row = a[y, s - 4:e + 4]
            pale = np.zeros(len(row), bool)
            for t in item["tones"]:
                pale |= near(row, t[2], 4)
            k = np.flatnonzero(pale)
            widths.append(int(k[-1] - k[0] + 1) if len(k) else 0)
        item["widths"] = widths
    return found


def block(a, y0, y1, x, colour, w):
    """Widest row of a piece above or below a shaft that is still a piece of its own (white eaves behind a capital are wider)."""
    found = [across(a, y, x, colour) for y in range(int(y0) + 1, max(int(y0) + 2, int(y1) - 1))]
    own = [f for f in found if f[1] - f[0] < 2.4 * w]
    return max(own, key=lambda f: f[1] - f[0]) if own else found[len(found) // 2]


def shaft_top(item):
    return item["shaft"][0]


def across(a, y, x, colour, tol=5):
    line = near(a[y], colour, tol)
    u = v = x
    while u > 0 and line[u - 1]:
        u -= 1
    while v < len(line) and line[v]:
        v += 1
    return int(u), int(v)


# ---- windows ----
def window_parts(a, box, green, stops=()):
    """Everything in the box that is neither wall nor tree: frames with their glass."""
    x0, y0, x1, y1 = (int(v) for v in box)
    z = a[y0:y1, x0:x1].astype(float)
    top, low = z.max(-1), z.min(-1)
    sat = np.where(top > 0, (top - low) / np.maximum(top, 1), 0)
    mask = (sat < .55) & ~green[y0:y1, x0:x1]
    for s, e in stops:
        mask[:, max(0, s - x0):max(0, e - x0)] = False
    out = []
    for p in parts(mask, 30):
        b = p["box"]
        sub = mask[b[1]:b[3], b[0]:b[2]]
        # dots at the sides do not belong to the frame: keep columns and rows that are mostly covered
        cols, rows = np.flatnonzero(sub.mean(0) >= .75), np.flatnonzero(sub.mean(1) >= .5)
        if len(cols) < 6 or len(rows) < 6:
            continue
        frame = [b[0] + int(cols[0]) + x0, b[1] + int(rows[0]) + y0, b[0] + int(cols[-1]) + 1 + x0, b[1] + int(rows[-1]) + 1 + y0]
        full = [b[0] + x0, b[1] + y0, b[2] + x0, b[3] + y0]
        pad = green[max(0, full[1] - 3):full[3] + 3, max(0, full[0] - 3):full[2] + 3].any()
        out.append({"box": frame, "full": full, "tree": bool(pad), "edge": bool(frame[0] <= x0 + 1 or frame[1] <= y0 + 1 or frame[2] >= x1 - 1 or frame[3] >= y1 - 1), **glass(a, frame)})
    return out


def glass(a, f):
    """Frame colour and thickness, glass colour, number of panes across and down."""
    x0, y0, x1, y1 = f
    w, h = x1 - x0, y1 - y0
    dark = lambda line: (line.max(-1) <= 150) & (line.max(-1) - line.min(-1) <= 70)
    zone = a[y0:y1, x0:x1]
    d = dark(zone)
    if d.sum() < .1 * w * h:
        return {"panes": None}
    colour, _ = common(zone[d].reshape(-1, 3))
    # rows and columns that run through glass
    ys = [int(y) for y in np.flatnonzero(d.mean(1) >= .45)]
    xs = [int(x) for x in np.flatnonzero(d.mean(0) >= .45)]
    if not ys or not xs:
        return {"panes": None}
    r = [spans(d[y], 2) for y in ys]
    c = [spans(d[:, x], 2) for x in xs]
    many = lambda v: max(set(v), key=v.count)
    nx, ny = many([len(s) for s in r]), many([len(s) for s in c])
    left = [s[0][0] for s in r if len(s) == nx]
    right = [w - s[-1][1] for s in r if len(s) == nx]
    upper = [s[0][0] for s in c if len(s) == ny]
    lower = [h - s[-1][1] for s in c if len(s) == ny]
    thick = [float(np.median(v)) for v in (left, right, upper, lower)]
    t = max(1, int(min(thick[0], thick[1]) / 2))
    rim = np.concatenate([zone[int(.3 * h):int(.9 * h), t - 1:t + 1].reshape(-1, 3), zone[int(.3 * h):int(.9 * h), w - t - 1:w - t + 1].reshape(-1, 3)])
    sides = [common(zone[int(.3 * h):int(.9 * h), k:k + 2].reshape(-1, 3))[0] for k in (t - 1, w - t - 1)]
    return {"panes": [nx, ny], "glass": rgb(colour), "frame": rgb(common(rim)[0]), "frame_sides": [rgb(s) for s in sides], "thick": thick}


def dots(a, w, colour, bg):
    """Small pale dots beside the frame: their centres down each side."""
    x0, y0, x1, y1 = w["box"]
    out = []
    for side in (0, 1):
        reach = x0 - w["full"][0] if side == 0 else w["full"][2] - x1
        if reach < 2:
            out.append([])
            continue
        x = x0 - max(1, reach // 2) if side == 0 else x1 + max(1, reach // 2) - 1
        line = ~near(a[y0 - 6:y1 + 6, x], bg, 40)
        out.append([round(mid(s) - 6, 1) for s in spans(line, 2)])
    return out


# ---- small tower and flag ----
def small_tower(a, centre, B, pedi, wall):
    x0, x1 = int(centre - .12 * B), int(centre + .12 * B)
    y1 = pedi["tip"][1] - 2
    y0 = max(0, int(y1 - .3 * B))
    zone = a[y0:y1, x0:x1]
    solid = ~sky_mask(a[y0:y1], 6)[:, x0:x1]
    out = {}
    red = (zone[..., 0] >= 150) & (zone[..., 1] <= 90) & (zone[..., 2] <= 90)
    flags = [p for p in parts(red, 60)]
    c = int(centre - x0)
    rows = []
    for y in range(y1 - y0):
        found = [s for s in spans(solid[y]) if s[0] - 4 <= c <= s[1] + 4]
        rows.append(found[0] if found else None)
    body, bar, roof, mast = [], [], [], []
    for y, s in enumerate(rows):
        if s is None:
            continue
        ends = [zone[y, min(s[1] - 1, s[0] + 3)], zone[y, max(s[0], s[1] - 4)]]
        wide = s[1] - s[0]
        if wide >= 12 and all(WALLISH(e) for e in ends):
            body.append((y, s, ends[0]))
        elif wide >= 12 and all(min(e) >= 245 for e in ends):
            bar.append((y, s))
        elif wide >= 8 and all(GREY(e, 30, 175) for e in ends):
            roof.append((y, s, zone[y, c]))
        elif wide <= .012 * B:
            mast.append((y, s, zone[y, mid(s).__int__()]))
    if body:
        widths = np.array([s[1] - s[0] for _, s, _ in body])
        w = float(np.median(widths))
        s = [float(np.median([b[1][0] for b in body])) + x0, float(np.median([b[1][1] for b in body])) + x0]
        out["body"] = {"x": s, "width": w, "y": [body[0][0] + y0, body[-1][0] + y0 + 1], "colour": rgb(np.median([b[2] for b in body], axis=0)),
                       "even_width": float((np.abs(widths - w) <= 2).mean())}
    if bar:
        w = float(np.median([s[1] - s[0] for _, s in bar]))
        out["bar"] = {"y": [bar[0][0] + y0, bar[-1][0] + y0 + 1], "width": w, "x": [float(np.median([s[0] for _, s in bar])) + x0, float(np.median([s[1] for _, s in bar])) + x0], "rows": len(bar)}
    if roof:
        ys, w = np.array([r[0] for r in roof]), np.array([r[1][1] - r[1][0] for r in roof])
        fit = np.polyfit(ys, w, 1) if len(ys) > 5 else (0, 0)
        out["roof"] = {"y": [int(ys[0]) + y0, int(ys[-1]) + y0 + 1], "width": int(w[-1]), "x": [roof[-1][1][0] + x0, roof[-1][1][1] + x0],
                       "colour": rgb(np.median([r[2] for r in roof], axis=0)),
                       "straight": round(float(np.abs(np.polyval(fit, ys) - w).max()), 2), "tip": round(float(-fit[1] / fit[0]), 1) + y0 if fit[0] > 0 else None}
    if mast:
        out["mast"] = {"y": [mast[0][0] + y0, mast[-1][0] + y0 + 1], "width": float(np.median([m[1][1] - m[1][0] for m in mast])),
                       "x": float(np.median([mid(m[1]) for m in mast])) + x0, "colour": rgb(np.median([m[2] for m in mast], axis=0))}
    if len(flags) == 1:
        b = flags[0]["box"]
        colour, share = common(zone[b[1] + 2:b[3] - 2, b[0] + 2:b[2] - 2].reshape(-1, 3))
        out["flag"] = {"box": [b[0] + x0, b[1] + y0, b[2] + x0, b[3] + y0], "colour": rgb(colour), "fill": flags[0]["area"] / ((b[2] - b[0]) * (b[3] - b[1])), "even": share}
    out["flags"] = len(flags)
    return out


# ---- door ----
def door(a, bay, top, H, line_low):
    """The pale door between the two middle columns."""
    c, w = int(mid(bay)), bay[1] - bay[0]
    y = int(top - .12 * H)
    colour, _ = common(np.concatenate([a[y - 6:y, c - int(.25 * w):c - 6], a[y - 6:y, c + 6:c + int(.25 * w)]]).reshape(-1, 3))
    panel = near(a[int(top - .6 * H):top, bay[0] - int(.3 * w):bay[1] + int(.3 * w)], colour, 4)
    found = [p for p in parts(panel, 100) if p["box"][3] >= int(.6 * H) - .12 * H]
    if not found:
        return None
    off = (bay[0] - int(.3 * w), int(top - .6 * H))
    b = [min(p["box"][0] for p in found) + off[0], min(p["box"][1] for p in found) + off[1], max(p["box"][2] for p in found) + off[0], max(p["box"][3] for p in found) + off[1]]
    out = {"box": b, "colour": rgb(colour), "area": sum(p["area"] for p in found), "bay": [int(v) for v in bay]}
    inside = a[b[1]:b[3], b[0]:b[2]]
    dark = (inside.max(-1) <= 150) & (inside.max(-1) - inside.min(-1) <= 40)
    h, dw = b[3] - b[1], b[2] - b[0]
    line = [s for s in spans(dark[int(.15 * h):int(.95 * h)].mean(0) >= .95)]
    out["line"] = [[s[0] + b[0], s[1] + b[0]] for s in line]
    if len(line) == 1:
        s = line[0]
        out["line_colour"] = rgb(np.median(inside[int(.15 * h):int(.95 * h), s[0]:s[1]].reshape(-1, 3), axis=0))
        out["line_top"] = int(np.flatnonzero(dark[:, s[0]:s[1]].any(1))[0]) / h
        rest = dark.copy()
        rest[:, max(0, s[0] - 1):s[1] + 1] = False
        out["knobs"] = [{"box": [p["box"][0] + b[0], p["box"][1] + b[1], p["box"][2] + b[0], p["box"][3] + b[1]], "fill": p["area"] / ((p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1]))}
                        for p in parts(rest, 12) if p["box"][0] > 2 and p["box"][2] < dw - 2 and p["box"][1] > .1 * h and p["box"][3] < h - 2]
    # the edge around the arch, straight up and on two slanted rays
    rim = []
    cy = b[1] + dw / 2
    for t in (-90, -120, -60, -140, -40):
        ray = np.array([a[int(cy + s * np.sin(np.radians(t))), int(mid((b[0], b[2])) + s * np.cos(np.radians(t)) + (6 if t == -90 else 0))] for s in np.arange(dw * .3, dw * .75, .5)])
        seg = runs(ray, 6, 3)
        k = next((i for i in range(len(seg) - 1) if near(seg[i][2], colour, 5) and not near(seg[i + 1][2], colour, 5)), None)
        rim.append([rgb(seg[k + 1][2]), (seg[k + 1][1] - seg[k + 1][0]) / 2] if k is not None else None)
    out["rim"] = rim
    return out


# ---- shadows on the wall ----
def shadows(a, wall, inner, top, B):
    x0, x1, y0 = int(inner[0]) + 2, int(inner[1]) - 2, wall["wall_top"]
    zone, lit = a[y0:top, x0:x1], np.array(wall["lit"], float)
    ratio = zone / lit
    k = ratio[..., 0]
    same = (np.abs(ratio[..., 1] - k) <= .025) & (np.abs(zone[..., 2] - k * lit[2]) <= 6) & (k >= .4) & (k <= .97)
    out = {"dark_share": float(same.mean())}
    if same.mean() < .03:
        return out
    colour, share = common(zone[same].reshape(-1, 3))
    dark, bright = near(zone, colour, 4), near(zone, lit, 4)
    out.update(colour=rgb(colour), factor=round(float(np.mean(colour / lit)), 3), one_tone=round(float(dark.sum() / same.sum()), 3))
    # places where lit and dark wall touch in a row (up to 3 px of mixed colour between them)
    pts = {"LD": [], "DL": []}
    for y in range(0, top - y0):
        state = np.where(bright[y], 1, np.where(dark[y], 2, 0))
        idx = np.flatnonzero(state)
        if len(idx) < 2:
            continue
        s, gap = state[idx], np.diff(idx)
        for i in np.flatnonzero((s[1:] != s[:-1]) & (gap <= 4)):
            pts["LD" if s[i] == 1 else "DL"].append(((idx[i] + idx[i + 1]) / 2 + x0 + .5, y + y0 + .5))
    lines = []
    for kind, p in pts.items():
        p = np.array(p) if p else np.zeros((0, 2))
        while len(p) >= .12 * (top - y0):
            best, rng = None, np.random.default_rng(263)
            for _ in range(200):
                i, j = rng.integers(0, len(p), 2)
                if abs(p[i, 1] - p[j, 1]) < .05 * (top - y0):
                    continue
                slope = (p[i, 0] - p[j, 0]) / (p[i, 1] - p[j, 1])
                fit = np.abs(p[:, 0] - p[i, 0] - slope * (p[:, 1] - p[i, 1])) <= 2
                if best is None or fit.sum() > best.sum():
                    best = fit
            if best is None or best.sum() < .12 * (top - y0):
                break
            q = p[best]
            m, n = np.polyfit(q[:, 1], q[:, 0], 1)          # x = m * y + n
            lines.append({"kind": kind, "m": round(float(m), 4), "n": round(float(n), 2), "points": int(len(q)), "y": [float(q[:, 1].min()), float(q[:, 1].max())]})
            p = p[~best]
        out["stray_" + kind] = int(len(p))
    out["lines"] = sorted(lines, key=lambda l: l["m"] * (y0 + top) / 2 + l["n"])
    d = [l for l in out["lines"] if l["kind"] == "LD"]
    if d:
        yy, xx = np.mgrid[y0:top, x0:x1]
        after = xx > d[-1]["m"] * yy + d[-1]["n"] + 4
        out["lit_after_last"] = float((bright & after).sum() / max(1, ((bright | dark) & after).sum()))
    return out


def window_light(a, w, dark, lit):
    """Is the wall around this window dark (2), lit (1) or mixed (0)?"""
    x0, y0, x1, y1 = w["box"]
    ring = np.concatenate([a[y0:y1, x0 - 5:x0 - 2].reshape(-1, 3), a[y0:y1, x1 + 2:x1 + 5].reshape(-1, 3), a[y0 - 5:y0 - 2, x0:x1].reshape(-1, 3), a[y1 + 2:y1 + 5, x0:x1].reshape(-1, 3)])
    d, l = near(ring, dark, 5).mean(), near(ring, lit, 5).mean()
    return 2 if d > .97 else 1 if l > .97 else 0


# ---- trees ----
def green_mask(a, g):
    z = a.astype(float)
    r, gr, b = z[..., 0], z[..., 1], z[..., 2]
    top, low = z.max(-1), z.min(-1)
    return (gr >= r) & (gr >= b) & (top - low >= .22 * top) & (top - low >= 14) & (gr - r >= 12) & ~sky_mask(a, 14) & (True if g["grass"] is None else ~near(a, g["grass"], 14))


def trees(a, g, green, sil):
    base, out = sil["base"], []
    for p in parts(green[:g["grass_top"] - 1], 400):
        x0, y0, x1, y1 = p["box"]
        zone, mask = a[y0:y1, x0:x1], green[y0:y1, x0:x1]
        tones, left = [], mask.copy()
        for _ in range(6):
            if left.sum() < .03 * mask.sum():
                break
            c, share = common(zone[left].reshape(-1, 3))
            m = near(zone, c, 4) & mask
            if m.sum() < .02 * mask.sum():
                break
            solid = m[1:-1, 1:-1] & m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:]          # no stray mixed pixels on the borders
            if solid.sum() < 50:
                break
            q = [int(v) for v in (np.flatnonzero(solid.any(0))[0], np.flatnonzero(solid.any(1))[0], np.flatnonzero(solid.any(0))[-1] + 3, np.flatnonzero(solid.any(1))[-1] + 3)]
            tones.append({"colour": rgb(c), "area": int(m.sum()), "box": [q[0] + x0, q[1] + y0, q[2] + x0, q[3] + y0], "centre": [float(np.nonzero(m)[1].mean()) + x0, float(np.nonzero(m)[0].mean()) + y0]})
            left &= ~near(zone, c, 8)
        item = {"box": p["box"], "tones": tones}
        # trunk: brown just below the crown
        low = a[y1 - int(.1 * (y1 - y0)):min(a.shape[0], y1 + int(.5 * (y1 - y0))), x0:x1].astype(float)
        brown = (low[..., 0] > low[..., 1] + 8) & (low[..., 0] < 170) & (low.max(-1) - low.min(-1) < 120) & (low[..., 1] < 110)
        t = [q for q in parts(brown, 20) if q["box"][3] - q["box"][1] >= 6]
        if len(t) == 1:
            b = t[0]["box"]
            c, _ = common(low[b[1]:b[3], b[0]:b[2]].reshape(-1, 3).astype(int))
            off = y1 - int(.1 * (y1 - y0))
            item["trunk"] = {"box": [b[0] + x0, b[1] + off, b[2] + x0, b[3] + off], "colour": rgb(c), "fill": t[0]["area"] / ((b[2] - b[0]) * (b[3] - b[1]))}
        item["trunks"] = len(t)
        if len(tones) == 3:
            item["discs"] = discs(a, item, mask)
        out.append(item)
    return out


def discs(a, tree, mask):
    """Front (right), middle (left) and back (top) disc; redraw them and compare with the picture."""
    t = tree["tones"]
    top = min(t, key=lambda q: q["centre"][1])
    left, right = sorted((q for q in t if q is not top), key=lambda q: q["centre"][0])
    r = right["box"]
    R = (r[2] - r[0] + r[3] - r[1]) / 4
    c = {"right": (mid(r[::2]), mid(r[1::2])), "left": (left["box"][0] + R, left["box"][3] - R), "top": (mid(top["box"][::2]), top["box"][1] + R)}
    x0, y0, x1, y1 = tree["box"]
    yy, xx = np.mgrid[y0:y1, x0:x1]
    drawn = np.zeros(mask.shape, int)
    for k, name in enumerate(("top", "left", "right"), 1):
        drawn[np.hypot(xx + .5 - c[name][0], yy + .5 - c[name][1]) <= R] = k
    real = np.zeros(mask.shape, int)
    for k, q in enumerate((top, left, right), 1):
        real[near(a[y0:y1, x0:x1], q["colour"], 4)] = k
    share = [round(float(((drawn == k) & (real == k)).sum() / max(1, ((drawn == k) | (real == k)).sum())), 4) for k in (1, 2, 3)]
    return {"radius": R, "right_box": r, "agree": share, "colours": {"top": top["colour"], "left": left["colour"], "right": right["colour"]}}


# ---- all together ----
def read_wide(a):
    a = a.astype(int)
    out = {"page": [a.shape[1], a.shape[0]]}

    def take(name, make):
        try:
            value = make()
        except Exception as error:
            out.setdefault("errors", {})[name] = type(error).__name__ + ": " + str(error)[:80]
            return None
        if value is not None:
            out[name] = value
        return value
    g = take("ground", lambda: ground(a))
    if not g or "grass_top" not in g:
        return out
    top, sil = g["grass_top"], take("silhouette", lambda: silhouette(a, g))
    if not sil:
        return out
    base = sil["base"]
    B, centre = base[1] - base[0], mid(base)
    out["B"], out["centre"] = B, centre
    green = green_mask(a, g)
    take("trees", lambda: trees(a, g, green, sil))
    towers = [take("tower_left", lambda: tower(a, base, B, top, 0)), take("tower_right", lambda: tower(a, base, B, top, 1))]
    if not all(towers) or not all(.03 * B < t["width"] < .3 * B for t in towers):
        return out
    inner = [base[0] + towers[0]["width"], base[1] - towers[1]["width"]]
    out["inner"] = inner
    wall = take("wall", lambda: main_wall(a, inner, [t.get("roof_over", [0, 0])[1] for t in towers], top, B))
    if not wall:
        return out
    H = top - wall["wall_top"]
    out["H"] = H
    take("chimneys", lambda: chimneys(a, wall, inner, B, centre))
    middle = [s for s in spans(~sky_mask(a[wall["roof"][0] - 3:wall["roof"][0] - 2], 6)[0], 3) if s[0] <= centre <= s[1]]
    out["middle_above_roof"] = (middle[0][1] - middle[0][0]) / B if middle else 0.0          # what stands there may hide the inner chimneys
    cols = take("columns", lambda: columns(a, wall, top, centre, B)) or []
    pedi = take("pediment", lambda: pediment(a, wall, centre, B))
    take("shadows", lambda: shadows(a, wall, inner, top, B))
    if pedi:
        take("small_tower", lambda: small_tower(a, centre, B, pedi, wall))
        body = (out.get("small_tower") or {}).get("body")
        if body:
            take("small_tower_windows", lambda: window_parts(a, [body["x"][0] + 3, body["y"][0] + 2, body["x"][1] - 3, min(body["y"][1], pedi["tip"][1])], green))
    for k, t in enumerate(towers):
        if "wall_top" not in t:
            continue
        x = [base[0] + 2, inner[0] - 2] if k == 0 else [inner[1] + 2, base[1] - 2]
        found = take("tower_windows_" + ("left", "right")[k], lambda: window_parts(a, [x[0], t["wall_top"] + 2, x[1], top], green))
        for w in found or []:
            if w["panes"]:
                w["dots"] = dots(a, w, w["frame"], t["colour"])
        # the small window in the tower roof: pale frame on grey
        def roof_window():
            z = [int(x[0]), t["tip"], int(x[1]), t["wall_top"] - 2]
            zone = a[z[1]:z[3], z[0]:z[2]]
            other = ~near(zone, t["roof_colour"], 6) & ~sky_mask(a[z[1]:z[3]], 8)[:, z[0]:z[2]]
            found = []
            for p in parts(other, 60):
                b = [p["box"][0] + z[0], p["box"][1] + z[1], p["box"][2] + z[0], p["box"][3] + z[1]]
                if p["box"][0] > 3 and p["box"][2] < z[2] - z[0] - 3 and b[3] - b[1] > .03 * H and max(a[b[1] + 1, (b[0] + b[2]) // 2]) > 150:
                    found.append({"box": b, **glass(a, b)})
            return found
        take("roof_windows_" + ("left", "right")[k], roof_window)
    if len(cols) >= 2:
        beam = next((p for p in cols[0]["above"] if GREY(p[2], 180, 243) and p[4] - p[3] > .1 * B), None)
        out["beam"] = beam
        edge = [min(cols[0]["x"][0], beam[3] if beam else 10 ** 9), max(cols[-1]["x"][1], beam[4] if beam else 0)]
        out["portico_x"] = edge
        gaps = take("eave_gaps", lambda: gaps_in_eave(a, wall, inner, edge, B))
        if gaps and all(len(v) == 1 for v in gaps):
            take("dormers", lambda: [dormer(a, v[0], wall, B) for v in gaps])
        y0 = wall["wall_top"] + 2
        out["windows"] = {"left": take("w_left", lambda: window_parts(a, [inner[0] + 1, y0, cols[0]["x"][0] - 2, top], green)),
                          "right": take("w_right", lambda: window_parts(a, [cols[-1]["x"][1] + 2, y0, inner[1] - 1, top], green)), "bays": []}
        for p, q in zip(cols, cols[1:]):
            out["windows"]["bays"].append(window_parts(a, [p["x"][1] + 2, max(p["shaft"][0], q["shaft"][0]) + 2, q["x"][0] - 2, top], green))
        out.pop("w_left", None), out.pop("w_right", None)
        if "dormers" in out:
            for side, d in zip(("left", "right"), out["dormers"]):
                f = d["face"]
                # the lower end of the dormer window reaches into the wall zone: it is counted with the dormer
                out["windows"][side] = [w for w in out["windows"][side] or [] if not (w["full"][1] <= y0 + 3 and f[0] < mid(w["box"][::2]) < f[1])]
                d["windows"] = window_parts(a, [f[0] + 3, d.get("apex", wall["roof"][0]) + .5 * (f[1] - f[0]), f[1] - 3, (wall["lines"][0][0] if wall["lines"] else y0 + .3 * H)], green)
        sh = out.get("shadows") or {}
        if "colour" in sh:
            for w in [*(out["windows"]["left"] or []), *(out["windows"]["right"] or []), *[w for b in out["windows"]["bays"] for w in b]]:
                w["light"] = window_light(a, w, sh["colour"], wall["lit"])
        if len(cols) == 4:
            take("door", lambda: door(a, [cols[1]["x"][1], cols[2]["x"][0]], top, H, wall["lines"]))
    return out


def read_size(a):
    a = a.astype(int)
    out = {"page": [a.shape[1], a.shape[0]]}
    try:
        g = ground(a)
        out["ground"] = g
        if "grass_top" in g:
            out["silhouette"] = silhouette(a, g)
            out["trees"] = [t["box"] for t in trees(a, g, green_mask(a, g), out["silhouette"])]
    except Exception as error:
        out["errors"] = type(error).__name__
    return out
