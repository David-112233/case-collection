"""Case-272: read the haunted-house drawing from a screenshot. Pixels only: no page code, selector or class name is used.

The picture is a black silhouette (hill, house, pole, fences, tomb, small figures) before a dark coloured sky, with a white moon and orange windows.
How the parts are found:
- `dark` = nearly black pixels; dark areas that hang on the upper page border belong to the sky (the top right corner is black).
- `solid` = dark without that sky; `filled` = solid with everything it encloses (windows, eyes); what is left is open sky.
- The three orange areas are the door (lowest), the window right of it and the highest one. From each, its wall is followed up to the gap below the roof,
  and the roof up to its tip. Edges are straight lines through most of the border points, so wires, balcony, fences and figures do not matter.
- Pole, wires, fences, tomb, balcony, cat and little monster are looked for where the drawing must have them, relative to the house.
Every part is read by itself; a part that is not found or looks different is left out and listed in "errors". All lengths in CSS px.
Written 2026-12-28 before any case-272 model output existed.
"""
import numpy as np

DARK = 20          # a pixel whose brightest channel is at most this is "black"


def spans(line, least=1):
    d = np.diff(np.concatenate(([0], line.astype(np.int8), [0])))
    return [(int(s), int(e)) for s, e in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)) if e - s >= least]


def blobs(mask):
    """Label array (0 = background) and [{box, area}] by label, 4-neighbour, built from row runs."""
    h, w = mask.shape
    parent, rows, before = [0], [], []

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for y in range(h):
        now, k = [], 0
        for s, e in spans(mask[y]):
            me = 0
            while k < len(before) and before[k][1] <= s:
                k += 1
            j = k
            while j < len(before) and before[j][0] < e:
                r = root(before[j][2])
                if me == 0:
                    me = r
                elif r != me:
                    a, b = min(r, me), max(r, me)
                    parent[b] = a
                    me = a
                j += 1
            if me == 0:
                me = len(parent)
                parent.append(me)
            now.append((s, e, me))
        rows.append(now)
        before = now
    number, info, label = {}, [None], np.zeros((h, w), np.int32)
    for y, now in enumerate(rows):
        for s, e, i in now:
            r = root(i)
            if r not in number:
                number[r] = len(info)
                info.append({"box": [s, y, e, y + 1], "area": 0})
            n = number[r]
            b = info[n]["box"]
            info[n]["box"] = [min(b[0], s), b[1], max(b[2], e), y + 1]
            info[n]["area"] += e - s
            label[y, s:e] = n
    return label, info


def shrink(mask, ry, rx):
    """True where the whole (2ry+1) x (2rx+1) window is True."""
    for r, axis in ((ry, 0), (rx, 1)):
        if r:
            pad = np.pad(mask.astype(np.int32), [(r + 1, r) if a == axis else (0, 0) for a in (0, 1)])
            c = pad.cumsum(axis)
            n = mask.shape[axis]
            mask = np.take(c, range(2 * r + 1, 2 * r + 1 + n), axis) - np.take(c, range(0, n), axis) == 2 * r + 1
    return mask


def grow(mask, ry, rx):
    big = np.pad(mask, ((ry, ry), (rx, rx)))
    return ~shrink(~big, ry, rx)[ry:ry + mask.shape[0], rx:rx + mask.shape[1]]


def line(t, v, within):
    """v = a + b*t through as many points as possible: [a, b, share of points within `within`]."""
    t, v = np.asarray(t, float), np.asarray(v, float)
    if len(t) < 8:
        raise ValueError("too few border points")
    rng, best = np.random.default_rng(272), None
    for _ in range(300):
        i, j = rng.choice(len(t), 2, replace=False)
        if abs(t[i] - t[j]) < .2 * (t.max() - t.min()):
            continue
        b = (v[j] - v[i]) / (t[j] - t[i])
        n = np.abs(v - v[i] - b * (t - t[i])) <= within
        if best is None or n.sum() > best.sum():
            best = n
    b, a = np.polyfit(t[best], v[best], 1)
    return [float(a), float(b), float((np.abs(v - a - b * t) <= within).mean())]


def hsv(p):
    p = p.astype(float)
    hi, lo = p.max(-1), p.min(-1)
    d = np.where(hi > lo, hi - lo, 1)
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    h = np.where(hi == r, ((g - b) / d) % 6, np.where(hi == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return np.where(hi > lo, h, 0), np.where(hi > 0, (hi - lo) / np.where(hi > 0, hi, 1), 0), hi / 255


def luma(p):
    return p[..., 0] * .299 + p[..., 1] * .587 + p[..., 2] * .114


class Picture:
    def __init__(self, pixels, scale):
        self.a, self.k = pixels.astype(np.int16), scale
        self.h, self.w = pixels.shape[:2]
        self.H, self.W = self.h / scale, self.w / scale
        self.top = self.a.max(-1)
        self.hue, self.sat, self.val = hsv(self.a)
        # the upper sky may be nearly black as well: go down with the limit until it no longer runs together with the house
        for limit in (DARK, 13, 8, 5):
            dark = self.top <= limit
            label, info = blobs(dark)
            touching = [i for i, c in enumerate(info) if c and c["box"][1] <= 1]
            if not np.isin(label[int(.22 * self.h):int(.7 * self.h), int(.3 * self.w):int(.7 * self.w)], touching).any():
                break
        sky = [i for i, c in enumerate(info) if c and (c["box"][1] <= 1 or (c["box"][2] >= self.w - 1 and c["box"][1] < .5 * self.h and c["box"][3] < .97 * self.h) or
                                                      (c["box"][0] <= 1 and c["box"][1] < .3 * self.h))]
        tiny = [i for i, c in enumerate(info) if c and c["area"] < 12 * scale * scale]
        self.black_sky = np.isin(label, sky)
        self.solid = dark & ~self.black_sky & ~np.isin(label, tiny)
        label, info = blobs(~self.solid)
        self.holes, self.hole_info = label, info
        outer = [i for i, c in enumerate(info) if c and (c["box"][0] == 0 or c["box"][1] == 0 or c["box"][2] == self.w or c["box"][3] == self.h)]
        self.open = np.isin(label, outer)
        self.filled = ~self.open

    def run(self, y, x, mask=None):
        """Run of `mask` (default filled) through column x in row y (device px)."""
        row = (self.filled if mask is None else mask)[y]
        x = int(round(x))
        if not (0 <= x < self.w) or not row[x]:
            return None
        left = np.flatnonzero(~row[:x])
        right = np.flatnonzero(~row[x:])
        return (int(left[-1]) + 1 if len(left) else 0), (x + int(right[0]) if len(right) else self.w)

    def css(self, v):
        return [round(float(q) / self.k, 2) for q in v]


def moon(p):
    a, k = p.a, p.k
    mask = (a.min(-1) >= 185) | ((p.val >= .72) & (p.sat <= .72) & (a.min(-1) >= 60))
    label, info = blobs(mask)
    i = max(range(1, len(info)), key=lambda n: info[n]["area"])
    x0, y0, x1, y1 = info[i]["box"]
    w, h = x1 - x0, y1 - y0
    if min(w, h) < .06 * p.h:
        raise ValueError("no moon")
    disc = label == i
    inside = disc[y0:y1, x0:x1]
    filled = np.maximum.accumulate(inside, 1) & np.maximum.accumulate(inside[:, ::-1], 1)[:, ::-1]
    out = {"box": p.css([x0, y0, x1, y1]), "round": round(float(filled.sum() / (np.pi / 4 * w * h)), 4)}
    cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, (w + h) / 4
    out["colour"] = np.median(a[disc], axis=0).tolist()
    lum = luma(a.astype(float))

    def patch(u, v, s=.05):          # mean brightness around a point given in radii from the centre
        yy, xx = int(cy + v * r), int(cx + u * r)
        d = max(1, int(s * r))
        return float(lum[yy - d:yy + d + 1, xx - d:xx + d + 1].mean())
    out["left_to_right"] = [round(patch(u, .3), 1) for u in (-.86, -.7, -.5, -.3, 0, .3, .5, .7, .86)]
    # glow: brightness by distance, straight left, below left and below: away from clouds and house
    yy, xx = np.mgrid[max(0, int(cy - 3.2 * r)):min(p.h, int(cy + 3.2 * r)), max(0, int(cx - 3.2 * r)):min(p.w, int(cx + 3.2 * r))]
    dist, ang = np.hypot(xx - cx, yy - cy) / r, np.degrees(np.arctan2(yy - cy, xx - cx))
    free = p.open[yy, xx] & ~disc[yy, xx] & (ang > 5) & (ang < 175)
    prof, cols = [], []
    steps = [1.03, 1.08, 1.15, 1.25, 1.4, 1.6, 1.8, 2.0, 2.3, 2.6]
    for q in steps:
        ring = free & (np.abs(dist - q) < .025)
        px = a[yy[ring], xx[ring]]
        prof.append(round(float(luma(px.astype(float)).mean()), 1) if len(px) > 20 else None)
        cols.append(np.median(px, axis=0).tolist() if len(px) > 20 else None)
    out["glow"] = {"at": steps, "luma": prof, "colour": cols}
    # the grey spot: compare with the same place mirrored at the horizontal axis through the centre
    return out


def sky(p, mo):
    a, k = p.a.astype(float), p.k
    base = p.open | p.black_sky
    if mo:
        x0, y0, x1, y1 = [v * k for v in mo["box"]]
        yy, xx = np.ogrid[:p.h, :p.w]
        base = base & (np.hypot(xx - (x0 + x1) / 2, yy - (y0 + y1) / 2) > .5 * max(x1 - x0, y1 - y0) + .012 * p.h)
    free = shrink(base, 3 * k, 3 * k)
    lum = luma(a)
    out = {}

    def area(x0, y0, x1, y1, least=.25):
        ys, xs = slice(int(y0 * p.h), int(y1 * p.h)), slice(int(x0 * p.w), int(x1 * p.w))
        m = free[ys, xs]
        return a[ys, xs][m] if m.mean() >= least else None
    med = lambda q: None if q is None else [round(float(v), 1) for v in np.median(q, axis=0)]
    out["corner"] = med(area(.95, 0, 1, .06))
    out["grid"] = [[med(area(i / 16, j / 10, (i + 1) / 16, (j + 1) / 10, .7)) for i in range(16)] for j in range(10)]
    out["left_middle"], out["right_middle"] = med(area(0, .5, .1, .66)), med(area(.72, .4, .84, .6))
    q = area(.05, .02, .72, .22, 0)          # the black corner at the right has its own condition
    out["top_dark"] = round(float(np.quantile(luma(q), .1)), 1), [round(float(v), 1) for v in np.median(q[luma(q) <= np.quantile(luma(q), .2)], axis=0)]
    low = area(.28, .55, .72, .86, 0)
    if low is not None and len(low) > 400:
        b = low[:, 2] - low[:, 0]
        h, s, v = hsv(low)
        out["low_middle"] = {"n": int(len(low)), "blue_share": round(float(((h >= 212) & (h <= 264) & (s > .35) & (v > .2)).mean()), 3), "colour": med(low)}
    # smoothness: 6 px steps inside open sky, stars and grain averaged away
    s = 6 * k
    hh, ww = p.h // s, p.w // s
    small = a[:hh * s, :ww * s].reshape(hh, s, ww, s, 3).mean((1, 3))
    ok = shrink(free, k, k)[:hh * s, :ww * s].reshape(hh, s, ww, s).all((1, 3))
    d1 = np.abs(np.diff(small, axis=0)).max(-1)[ok[1:] & ok[:-1]]
    d2 = np.abs(np.diff(small, axis=1)).max(-1)[ok[:, 1:] & ok[:, :-1]]
    steps = np.concatenate([d1, d2])
    out["steps"] = {"q999": round(float(np.quantile(steps, .999)), 1), "max": round(float(steps.max()), 1)}
    vals = small[ok]
    out["range"] = [round(float(v), 1) for v in np.quantile(vals, .98, axis=0) - np.quantile(vals, .02, axis=0)]
    # clouds: greyish light patches at the top
    grey = (p.sat <= .3) & (lum >= 45) & free
    top = grey[:int(.2 * p.h)]
    cols = top[:, :].mean(0)
    n = 32
    out["cloud_columns"] = [round(float(cols[int(i * p.w / n):int((i + 1) * p.w / n)].mean()), 2) for i in range(n)]
    out["cloud_rows"] = [round(float(grey[int(j * p.h / 10):int((j + 1) * p.h / 10)].mean()), 3) for j in range(10)]
    px = a[:int(.2 * p.h)][top]
    out["cloud_colour"] = med(px) if len(px) > 500 else None
    out["cloud_brightest"] = [round(float(v), 1) for v in np.quantile(px, .98, axis=0)] if len(px) > 500 else None
    out["cloud_peak"] = [round(float(np.quantile(lum[:int(.2 * p.h), int(i * p.w / n):int((i + 1) * p.w / n)][free[:int(.2 * p.h), int(i * p.w / n):int((i + 1) * p.w / n)]], .95)), 1)
                         if free[:int(.2 * p.h), int(i * p.w / n):int((i + 1) * p.w / n)].any() else None for i in range(n)]
    # stars: small spots brighter than their surroundings
    r = 3 * k
    m = np.maximum(np.maximum(np.roll(lum, r, 0), np.roll(lum, -r, 0)), np.maximum(np.roll(lum, r, 1), np.roll(lum, -r, 1)))
    spot = (lum - m >= 7) & free
    spot[:r] = spot[-r:] = False
    spot[:, :r] = spot[:, -r:] = False
    _, info = blobs(spot)
    lift = lum - m
    stars = [[(c["box"][0] + c["box"][2]) / 2 / k, (c["box"][1] + c["box"][3]) / 2 / k, max(c["box"][2] - c["box"][0], c["box"][3] - c["box"][1]) / k,
              float(lift[c["box"][1]:c["box"][3], c["box"][0]:c["box"][2]].max())] for c in info[1:]]
    if stars:
        q = np.array(stars)
        out["stars"] = {"n": len(q), "size_q90": round(float(np.quantile(q[:, 2], .9)), 1), "lift_q90": round(float(np.quantile(q[:, 3], .9)), 1), "size_max": float(q[:, 2].max()), "lift_max": round(float(q[:, 3].max()), 1),
                        "areas": np.histogram2d(q[:, 1], q[:, 0], bins=[[0, p.H / 3, p.H * 2 / 3, p.H], [0, p.W / 4, p.W * 3 / 4, p.W]])[0].astype(int).tolist()}
    else:
        out["stars"] = {"n": 0}
    return out


def lights(p, mo=None):
    """The three lit openings: door, right window, high window."""
    r, g, b = (p.a[..., i] for i in range(3))
    orange = (r >= 175) & (b <= .62 * r) & (g >= .35 * r) & (g <= .9 * r)
    k = p.k
    _, info = blobs(grow(orange, 4 * k, 4 * k))
    found = []
    for c in info[1:]:
        x0, y0, x1, y1 = c["box"]
        m = orange[y0:y1, x0:x1]
        ys, xs = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
        box = [x0 + int(xs[0]), y0 + int(ys[0]), x0 + int(xs[-1]) + 1, y0 + int(ys[-1]) + 1]
        w, h = box[2] - box[0], box[3] - box[1]
        if mo and box[0] < mo["box"][2] * k and box[2] > mo["box"][0] * k and box[1] < mo["box"][3] * k and box[3] > mo["box"][1] * k:
            continue                                    # a yellow moon is no window
        if w * h >= .0028 * p.h * p.h and .3 <= h / w <= 4 and h >= .05 * p.h:
            found.append(box)
    if len(found) != 3:
        raise ValueError("%d lit openings" % len(found))
    door = max(found, key=lambda q: q[3])
    rest = [q for q in found if q is not door]
    high = min(rest, key=lambda q: q[1])
    right = next(q for q in rest if q is not high)
    if not (right[0] > door[2] and high[3] < door[1]):
        raise ValueError("lit openings elsewhere")
    out = {}
    for name, (x0, y0, x1, y1) in (("door", door), ("right", right), ("high", high)):
        px, m = p.a[y0:y1, x0:x1], orange[y0:y1, x0:x1]
        core = shrink(m, 2 * k, 2 * k)
        lit = px[core].astype(float)
        dim = ~m & (px.max(-1) >= 34)
        dim = shrink(grow(shrink(dim, k, k), k, k), 0, 0)
        # a figure: dim pixels of one dull colour, not the borders of the black bars
        f = px[shrink(dim, k, k)].astype(float)
        fy, fx = np.nonzero(shrink(dim, k, k))
        item = {"box": p.css([x0, y0, x1, y1]), "lit": np.median(lit, axis=0).tolist(), "lit_spread": round(float(np.quantile(np.abs(lit - np.median(lit, axis=0)).max(-1), .97)), 1),
                "lit_share": round(float(m.mean()), 3)}
        if len(f) > 150 * k * k:
            c = np.median(f, axis=0)
            near = np.abs(f - c).max(-1) <= 22
            item["figure"] = {"colour": c.tolist(), "same": round(float(near.mean()), 3), "box": p.css([x0 + np.quantile(fx, .004), y0 + np.quantile(fy, .004), x0 + np.quantile(fx, .996), y0 + np.quantile(fy, .996)]),
                              "share": round(float(len(f) / m.size), 3)}
        # lower border of the light, by column
        low = [(x, int(np.flatnonzero(m[:, x])[-1])) for x in range(m.shape[1]) if m[int(.8 * m.shape[0]):, x].any()]
        try:
            q = line([v[0] for v in low], [v[1] for v in low], 1.5 * k)
            item["bottom_slope"] = [round(q[1], 4), round(q[2], 3)]
        except ValueError:
            pass
        out[name] = item
    return out


def wall_and_roof(p, box, name):
    """Follow the wall up from a lit opening: wall top, gap, roof with its rows and tip. `box` in device px."""
    k = p.k
    x0, y0, x1, y1 = box
    cx, y = (x0 + x1) / 2, int(y0)
    col = p.filled[:, int(cx)]
    if not col[y0:y1].mean() > .98:
        raise ValueError(name + ": opening not inside a wall")
    while y > 0 and col[y - 1]:
        y -= 1
    top = y                       # first black row below the open sky on the axis
    out = {"axis": round(cx / k, 2)}
    gap = 0
    while top - gap > 0 and not col[top - gap - 1] and gap < .06 * p.h:
        gap += 1
    if gap >= .06 * p.h or gap == 0:
        raise ValueError(name + ": no gap between wall and roof")
    out["gap"] = round(gap / k, 2)
    out["gap_colour"] = np.median(p.a[max(0, top - gap // 2 - 1):top - gap // 2 + 1, int(cx)], axis=0).tolist()
    # roof rows
    rows, c, y = [], cx, top - gap - 1
    seen = None
    while y >= 0:
        q = p.run(y, c)
        if q is None:             # a slanted roof may leave the axis: take the nearest run below
            break
        if seen and q[1] - q[0] > seen * 1.35 + 6 * k and len(rows) > .03 * p.h:
            break
        rows.append((y, *q))
        n = [r for r in rows[-6 * k:]]
        seen = min(r[2] - r[1] for r in n)
        c = min(max(c, q[0] + .2 * (q[1] - q[0])), q[1] - .2 * (q[1] - q[0]))
        y -= 1
    if len(rows) < .06 * p.h:
        raise ValueError(name + ": no roof")
    rows = np.array(rows)
    width = rows[:, 2] - rows[:, 1]
    eave = int(np.argmax(np.where(np.arange(len(rows)) < .3 * len(rows), width, 0)))
    tip_y, bottom = int(rows[-1, 0]), int(rows[0, 0])
    out["roof"] = {"tip": p.css([(rows[-1, 1] + rows[-1, 2]) / 2, tip_y]), "left": rows[:, 1][:int(.3 * len(rows))].min() / k, "right": rows[:, 2][:int(.3 * len(rows))].max() / k,
                   "bottom": round(bottom / k, 2), "height": round((bottom - tip_y) / k, 2)}
    out["_rows"] = rows
    # wall edges between its top and the bottom of the opening
    pts = [(y, p.run(y, cx)) for y in range(top + 2 * k, int(y1))]
    pts = [(y, q) for y, q in pts if q]
    out["_wall"] = pts
    out["top"] = round(top / k, 2)
    return out


def edges(p, part, y_to):
    """Straight left and right border of a wall, from its top to y_to (device px)."""
    k = p.k
    pts = [(y, q) for y, q in part["_wall"] if y <= y_to]
    ys = np.array([y for y, _ in pts], float)
    sides = {}
    for name, i in (("left", 0), ("right", 1)):
        xs = np.array([q[i] for _, q in pts], float)
        use = ys <= ys[0] + max(.35 * (ys[-1] - ys[0]), .04 * p.h)          # near the top the wall stands free
        a, b, share = line(ys[use], xs[use], 1.5 * k)
        on = np.abs(xs - a - b * ys) <= 3 * k
        a, b, _ = line(ys[on], xs[on], 1.5 * k)
        sides[name] = {"x_at_top": round((a + b * ys[0]) / k, 2), "slope": round(b, 4), "share": round(share, 3), "rows": int(on.sum())}
    return sides


def roof_shape(p, rows, tip_x=None):
    """Border of a roof relative to a straight line from the eave end to the tip: + bulges out, - bends in; in widths of that side."""
    ys = rows[:, 0].astype(float)
    n = len(rows)
    out = {}
    width = rows[:, 2] - rows[:, 1]
    e = int(np.argmax(np.where(np.arange(n) < .3 * n, width, 0)))
    tip_y, tipx = ys[-1], (rows[-1, 1] + rows[-1, 2]) / 2
    for name, i in (("left", 1), ("right", 2)):
        x = rows[:, i].astype(float)
        sgn = -1 if name == "left" else 1
        ext = x[:max(1, int(.3 * n))]
        e = int(np.argmax(sgn * ext))
        ex, ey = x[e], ys[e]
        side = abs(ex - tipx)
        straight = tipx + (ex - tipx) * (ys - tip_y) / (ey - tip_y)
        off = sgn * (x - straight) / side
        mid = [(float(np.median(off[(ys > tip_y + (f - .06) * (ey - tip_y)) & (ys < tip_y + (f + .06) * (ey - tip_y))]))) for f in (.25, .5, .75)]
        try:
            m = (ys < ey - .04 * (ey - tip_y)) & (ys > tip_y + .04 * (ey - tip_y))
            q = line(ys[m], x[m], 2 * p.k)
        except ValueError:
            q = [0, 0, 0]
        out[name] = {"half": round(side / p.k, 2), "bend": [round(v, 3) for v in mid], "straight_share": round(q[2], 3)}
    return out


def house(p, opening):
    k = p.k
    dev = {n: [int(round(v * k)) for v in opening[n]["box"]] for n in opening}
    parts = {n: wall_and_roof(p, dev[n], n) for n in ("door", "right", "high")}
    f, r, h = parts["door"], parts["right"], parts["high"]
    stop = {"door": dev["door"][3], "right": dev["right"][3], "high": f["roof"]["tip"][1] * k}
    for n in parts:
        parts[n]["wall"] = edges(p, parts[n], stop[n])
        parts[n]["shape"] = roof_shape(p, parts[n]["_rows"])
    left = min(v["roof"]["left"] for v in parts.values())
    right = max(v["roof"]["right"] for v in parts.values())
    out = {"front": f, "right": r, "high": h, "left": left, "right_end": right}
    # colours: a strip of each wall above its opening and of each roof above its lower edge
    cols = []
    for n in parts:
        x0, y0, x1, _ = dev[n]
        t = int(parts[n]["top"] * k)
        cols.append(p.a[t + 3 * k:max(t + 5 * k, y0 - 3 * k), x0:x1].reshape(-1, 3))
        b = int(parts[n]["roof"]["bottom"] * k)
        cols.append(p.a[b - int(.1 * parts[n]["roof"]["height"] * k):b - 2 * k, x0:x1].reshape(-1, 3))
    out["colours"] = [np.median(c, axis=0).tolist() for c in cols]
    # gap between the front roof and the high tower: walk outwards across each slope, at several heights
    rows, tip = f["_rows"], f["roof"]["tip"]
    gaps = {"left": [], "right": []}
    for y, a, b in rows[::-1][int(.02 * p.h)::max(1, int(.012 * p.h))]:
        for side, x, d in (("left", a, -1), ("right", b, 1)):
            m = 0
            while 0 < x + d * (m + 1) < p.w and p.open[y, x + d * (m + (d < 0) * 1) - (0 if d < 0 else 0)] and m < 60 * k:
                m += 1
            wall = h["wall"]["left" if side == "left" else "right"]
            edge = wall["x_at_top"] + wall["slope"] * (y / k - h["top"])
            beyond = (x / k + d * m / k)
            if (side == "left" and x / k > edge + 12) or (side == "right" and x / k < edge - 12):
                gaps[side].append(round(m / k, 2))
    out["slopes_gap"] = gaps
    return out


def round_window(p, hs):
    """The enclosed non-black area in the front roof."""
    k = p.k
    f = hs["front"]
    rows = f["_rows"]
    y0, y1 = int(rows[-1, 0]), int(rows[0, 0])
    x0, x1 = int(f["roof"]["left"] * k), int(f["roof"]["right"] * k)
    inside = np.zeros((y1 - y0, x1 - x0), bool)
    s = {n: f["shape"][n] for n in ("left", "right")}
    tip = f["roof"]["tip"]
    m = ~p.solid[y0:y1, x0:x1] & ~p.open[y0:y1, x0:x1]
    m = grow(m, 4 * k, 4 * k)
    lab, info = blobs(m)
    best = None
    for i, c in enumerate(info):
        if not c:
            continue
        a, b, cc, d = c["box"]
        mx, my = (a + cc) / 2 + x0, (b + d) / 2 + y0
        t = (my / k - tip[1]) / f["roof"]["height"]
        l, r = tip[0] - s["left"]["half"] * t, tip[0] + s["right"]["half"] * t
        u = (mx / k - (l + r) / 2) / max(1, (r - l) / 2)
        if abs(u) < .8 and .1 < t < .95 and (best is None or c["area"] > best[0]):
            best = (c["area"], [a + x0 + 4 * k, b + y0 + 4 * k, cc + x0 - 4 * k, d + y0 - 4 * k], u, t)
    if not best or best[1][2] - best[1][0] < .02 * p.h:
        raise ValueError("no window in the front roof")
    a, b, c, d = best[1]
    px = p.a[b:d, a:c].astype(float)
    glass = shrink(~p.solid[b:d, a:c], k, k)
    band = lambda u, v: np.median(px[int(u * (d - b)):int(v * (d - b))][glass[int(u * (d - b)):int(v * (d - b))]], axis=0).tolist()
    h, sa, v = hsv(px[glass])
    return {"box": p.css(best[1]), "off_centre": round(best[2], 3), "height_in_roof": round(best[3], 3), "upper": band(.04, .25), "middle": band(.4, .6), "lower": band(.72, .96),
            "lit_share": round(float(((v > .6) & (h > 15) & (h < 65) & (sa > .4)).mean()), 3)}


def ground(p, hs, opening):
    k, H = p.k, p.h
    last = p.solid[-3 * k:].all(0)
    mid = int((opening["door"]["box"][0] + opening["door"]["box"][2]) / 2 * k)
    q = p.run(p.h - 2, mid, p.solid)
    out = {"bottom_run": p.css(q)}
    # visible outline of the hill: top of the black that reaches the page bottom, where nothing stands on it
    top = np.full(p.w, p.h)
    for x in range(q[0], q[1]):
        c = np.flatnonzero(~p.solid[:, x])
        top[x] = int(c[-1]) + 1 if len(c) else 0
    out["_top"] = top
    out["heights"] = {str(f): round((p.h - top[int(q[0] + f * (q[1] - q[0]))]) / p.h, 4) for f in (.01, .02, .04, .06, .94, .96, .98, .99)}
    low = [(x, top[x]) for x in range(q[0], q[1]) if top[x] > .8 * p.h]
    out["highest_free"] = round((p.h - min(t for _, t in low)) / p.h, 4)
    a, b = int(hs["front"]["wall"]["left"]["x_at_top"] * k), int(hs["right"]["wall"]["right"]["x_at_top"] * k)
    out["sky_under_walls"] = round(float((~p.solid[int(.95 * p.h):, a:b]).mean()), 4)          # open sky between the house and the page bottom
    # anything bright among the black things outside the house (brown wood, orange pumpkin, white bones ...)
    low = p.top[int(.58 * p.h):] >= 125
    low[:, int((hs["left"] - .07 * p.H) * k):int((hs["right_end"]) * k)] = False
    out["bright_outside"] = int(low.sum() / k / k)
    out["colour"] = np.median(p.a[int(.965 * p.h):, q[0] + 40 * k:q[1] - 40 * k].reshape(-1, 3), axis=0).tolist()
    return out


def pole(p, hs):
    """The tall narrow post left of the house."""
    k = p.k
    left = hs["left"] * k
    best = None
    lo, hi = .004 * p.h, .05 * p.h
    # start in the middle of the page height and follow narrow runs up and down
    for y0 in (int(.62 * p.h), int(.7 * p.h), int(.56 * p.h), int(.77 * p.h)):
        for s, e in spans(p.solid[y0, :int(left)]):
            if not lo <= e - s <= hi:
                continue
            path = {y0: (s, e)}
            for d in (-1, 1):
                y, c, w = y0, [(s, e)], e - s
                miss = 0
                while 0 < y + d < p.h:
                    y += d
                    x = (c[-1][0] + c[-1][1]) / 2
                    q = p.run(y, x, p.solid)
                    if q is None:
                        break
                    if q[1] - q[0] > 1.5 * w + 3 * k:      # an arm, a wire or the hill crosses here
                        miss += 1
                        if miss > .05 * p.h:
                            break
                        continue
                    miss = 0
                    c.append(q)
                    path[y] = q
            ys = sorted(path)
            if best is None or ys[-1] - ys[0] > best[0]:
                best = (ys[-1] - ys[0], path)
    if not best or best[0] < .2 * p.h:
        raise ValueError("no post")
    ys = np.array(sorted(best[1]), float)
    mid = np.array([sum(best[1][int(y)]) / 2 for y in ys])
    wid = np.array([best[1][int(y)][1] - best[1][int(y)][0] for y in ys])
    a, b, share = line(ys, mid, 2 * k)
    w = float(np.median(wid))
    # the top end: last row where the post is still there
    y = int(ys[0])
    top = y
    while top > 0 and (q := p.run(top - 1, a + b * (top - 1), p.solid)) and q[1] - q[0] < 12 * w:
        top -= 1
    while top > 0:           # slanted end: any black within the post width
        x = a + b * (top - 1)
        if not p.solid[top - 1, max(0, int(x - .5 * w)):int(x + .5 * w) + 1].any():
            break
        top -= 1
    foot = int(ys[-1])
    return {"top": round(top / k, 2), "foot": round(foot / k, 2), "width": round(w / k, 2), "x_at_top": round((a + b * top) / k, 2), "x_at_foot": round((a + b * foot) / k, 2),
            "lean": round(-b, 4), "straight": round(share, 3), "_line": (a, b, w)}


def along(mask, a, b, xs):
    """Values of `mask` on the line y = a + b*x."""
    ys = np.rint(a + b * xs).astype(int)
    ok = (ys >= 0) & (ys < mask.shape[0]) & (xs >= 0) & (xs < mask.shape[1])
    out = np.zeros(len(xs), bool)
    out[ok] = mask[ys[ok], xs[ok]]
    return out


def arms(p, po):
    """Straight bars that cross the post near its top, and the knobs standing on them."""
    k = p.k
    a, b, w = po["_line"]
    top = int(po["top"] * k)
    t = max(1, int(round(.0018 * p.h)))
    thick = shrink(p.solid, t, 0)                       # wires are thinner than this
    reach, found = int(.03 * p.h), []
    xc = a + b * (top + .06 * p.h)
    xs = np.arange(int(xc - reach), int(xc + reach) + 1)
    off = np.abs(xs - xc) > .6 * w + 2 * k
    for slope in np.arange(-.6, .601, .02):
        for y in range(top, int(top + .14 * p.h), 1):
            v = along(thick, y - slope * xc, slope, xs)[off]
            if v.mean() >= .96:
                found.append((float(v.mean()), y, float(slope)))
    groups = []
    for f in sorted(found, key=lambda f: f[1]):
        if groups and f[1] - groups[-1][-1][1] <= .012 * p.h:
            groups[-1].append(f)
        else:
            groups.append([f])
    out = []
    for g in groups:
        y, slope = float(np.mean([f[1] for f in g])), float(np.mean([f[2] for f in g]))
        ends = []
        for d in (-1, 1):                               # how far the bar goes on each side
            x = np.arange(0, int(.14 * p.h))
            v = along(thick, y - slope * xc, slope, (xc + d * x).astype(int))
            v[:int(.6 * w + 2 * k)] = True
            stop = np.flatnonzero(~v)
            ends.append(int(stop[0]) if len(stop) else len(v))
        half = 0
        while half < .03 * p.h and along(p.solid, y - half - slope * xc, slope, np.array([int(xc - ends[0] * .97)]))[0]:
            half += 1
        counts = []
        for up in np.arange(half + .003 * p.h, half + .02 * p.h, 1):    # parallel lines above the bar cut every knob once
            row = []
            for d in (-1, 1):
                x = np.arange(int(.55 * w + k), ends[0 if d < 0 else 1] + int(.004 * p.h))
                v = along(p.solid, y - up - slope * xc, slope, (xc + d * x).astype(int))
                row.append(len([1 for q in spans(v) if .0045 * p.h <= q[1] - q[0] <= .025 * p.h]))
            counts.append(tuple(row))
        best = max(set(counts), key=lambda c: (counts.count(c), sum(c)))
        out.append({"y": round(y / k, 1), "slope": round(slope, 3), "reach": p.css(ends), "knobs": list(best), "knobs_share": round(counts.count(best) / len(counts), 2)})
    return out


def wires(p, po, hs, ar, ba):
    k = p.k
    a, b, w = po["_line"]
    h = hs["high"]
    ytop = po["top"] * k
    wall_x = lambda y: (h["wall"]["left"]["x_at_top"] + h["wall"]["left"]["slope"] * (y / k - h["top"])) * k
    out = {}
    thin = .016 * p.h
    # right: from the end of the arms to the high wall
    y0, y1 = int(ytop - .02 * p.h), int(ytop + .2 * p.h)
    x0 = int(a + b * (ytop + .06 * p.h) + (max((q["reach"][1] for q in ar), default=.05 * p.H) + .006 * p.H) * k)
    x1 = int(wall_x(ytop + .04 * p.h) - 2 * k)
    rec = []
    for x in range(x0, x1, k):
        runs = spans(p.solid[y0:y1, x])
        rec.append((x / k, [((s + e) / 2 + y0) / k for s, e in runs if e - s <= thin], [((s + e) / 2 + y0) / k for s, e in runs if e - s > thin]))
    cutoff = next((i for i in range(len(rec) // 2, len(rec)) if rec[i][2]), len(rec))
    rec = [r for r in rec[:cutoff] if not any(q["box"][0] - 2 <= r[0] <= q["box"][2] + 2 for q in ba)]
    if len(rec) > 20:
        late = rec[len(rec) // 3:int(.93 * len(rec))]
        item = {"columns": len(rec), "with_wire": round(sum(bool(r[1] or r[2]) for r in rec) / len(rec), 3), "counts": np.bincount([len(r[1]) for r in rec[:int(.93 * len(rec))]]).tolist(), "counts_late": np.bincount([len(r[1]) for r in late]).tolist()}
        low = [(r[0], min(r[1])) for r in rec if r[1]]
        if len(low) > 20:
            xs, ys = np.array(low).T
            chord = ys[0] + (ys[-1] - ys[0]) * (xs - xs[0]) / (xs[-1] - xs[0])
            item["sag"], item["rise"] = round(float((ys - chord).max() / (xs[-1] - xs[0])), 4), round(float((chord - ys).max() / (xs[-1] - xs[0])), 4)
        out["right"] = item
    # left: rows below the arms, left of the post
    rows = []
    low = max((q["y"] for q in ar), default=po["top"] + .08 * p.H) + .05 * p.H
    for y in range(int(low * k), p.h - 1, 2 * k):
        x_post = a + b * y - .5 * w - 2 * k
        if x_post <= 0:
            continue
        runs = [r for r in spans(p.solid[y, :int(x_post)]) if r[1] - r[0] <= .02 * p.h and r[1] < int(x_post)]
        rows.append((y / k, [(s + e) / 2 / k for s, e in runs]))
    use = [r for r in rows if r[1]]
    if len(use) > 20:
        bands = np.array_split(np.arange(len(rows)), 8)
        out["left"] = {"rows": len(rows), "with_wire": round(len(use) / len(rows), 3), "counts": np.bincount([len(r[1]) for r in rows]).tolist(),
                       "bands": [{"y": round(rows[q[0]][0], 1), "n": int(np.median([len(rows[i][1]) for i in q])), "spread": round(float(np.median([rows[i][1][-1] - rows[i][1][0] for i in q if rows[i][1]] or [0])), 1),
                                  "x": round(float(np.median([rows[i][1][0] for i in q if rows[i][1]] or [-1])), 1)} for q in bands], "last_row": [round(v, 1) for v in rows[-1][1]],
                       "touches_left_edge": bool(p.solid[int(low * k):, 0].any())}
    return out


def hanging(p, po, hs):
    """Compact black shapes under the wires between post and house: the bats."""
    k = p.k
    a, b, w = po["_line"]
    ytop = po["top"] * k
    y0, y1 = int(ytop + .03 * p.h), int(ytop + .2 * p.h)
    x0 = int(a + b * (ytop + .1 * p.h) + .045 * p.h)
    x1 = int(hs["high"]["wall"]["left"]["x_at_top"] * k - .06 * p.h)
    r = int(round(.0035 * p.h))
    body = grow(shrink(p.solid[y0:y1, x0:x1], r, r), r, r)
    _, info = blobs(body)
    out = []
    for c in info[1:]:
        bx = c["box"]
        if c["area"] < (.008 * p.h) ** 2 * 1.5 or bx[0] == 0 or bx[2] == x1 - x0 or bx[3] == y1 - y0:
            continue
        m = p.solid[y0:, x0 + bx[0]:x0 + bx[2]]         # down to the lower end of the whole shape
        y = bx[3]
        while y < m.shape[0] and m[y].any():
            y += 1
        if y - bx[1] <= .1 * p.h:
            out.append({"box": p.css([x0 + bx[0], y0 + bx[1], x0 + bx[2], y0 + y]), "area": round(c["area"] / k / k)})
    return {"span": p.css([x0, x1]), "shapes": sorted(out, key=lambda q: q["box"][0])}


def rolling_max(v, r):
    pad = np.pad(v, r, mode="edge")
    return np.lib.stride_tricks.sliding_window_view(pad, 2 * r + 1).max(-1)


def ground_line(p, g):
    """Row of the ground under every column, also under the things standing on it."""
    top = g["_top"].astype(int)
    near = rolling_max(top, int(.012 * p.h))
    good = (near >= rolling_max(top, int(.045 * p.h)) - .03 * p.h) & (near > .8 * p.h)
    x = np.arange(p.w)
    line_ = np.interp(x, x[good], near[good]) if good.sum() > 10 else near
    return np.where((top <= line_) & (top >= line_ - .02 * p.h), top, line_)          # on a slope the outline itself


def standing(p, hs, po, g):
    """Things on the ground beside the house: left fence, right fence (with what sits on it), tomb."""
    k = p.k
    gl = ground_line(p, g)
    f, r = hs["front"], hs["right"]
    a, b, w = po["_line"] if po else (0, 0, 0)
    yy, xx = np.mgrid[:p.h, :p.w]
    above = p.solid & (yy < gl[None, :] - .006 * p.h) & (yy > .6 * p.h)
    wall_l = (f["wall"]["left"]["x_at_top"] + f["wall"]["left"]["slope"] * (yy / k - f["top"])) * k
    wall_r = (r["wall"]["right"]["x_at_top"] + r["wall"]["right"]["slope"] * (yy / k - r["top"])) * k
    out = {}
    post = a + b * yy
    for name, zone in (("left", (xx > post + .5 * w + 2 * k) & (xx < wall_l - 2 * k)), ("right", xx > wall_r + 1.5 * k)):
        lab, info = blobs(above & zone)
        near = []
        for i, c in enumerate(info):
            if c and c["area"] > (.012 * p.h) ** 2:
                x0, y0, x1, y1 = c["box"]
                on = y1 >= gl[x0:x1].min() - .02 * p.h
                near.append((i, c, on))
        out[name] = (lab, near)
    res = {"_gl": gl}
    lab, near = out["left"]
    cand = [(i, c) for i, c, on in near if on and c["box"][2] - c["box"][0] > .05 * p.h]
    if cand:
        i, c = min(cand, key=lambda q: q[1]["box"][0])
        res["left_fence"] = fence(p, lab == i, c["box"], gl)
    lab, near = out["right"]
    near = sorted(near, key=lambda q: q[1]["box"][0])
    cand = [(i, c) for i, c, on in near if on and c["box"][2] - c["box"][0] > .05 * p.h]
    if cand:
        i, c = cand[0]
        res["right_fence"] = fence(p, lab == i, c["box"], gl)
        end = c["box"][2]
        rest = [c for i, c, on in near if on and c["box"][0] >= end - 2 * k]
        chain = []
        for c in rest:                                  # tomb and its side face; not the slope of the hill further out
            if not chain or c["box"][0] <= max(q["box"][2] for q in chain) + .02 * p.h:
                chain.append(c)
        rest = chain
        if rest:
            box = [min(c["box"][0] for c in rest), min(c["box"][1] for c in rest), max(c["box"][2] for c in rest), max(c["box"][3] for c in rest)]
            if .025 * p.h <= box[2] - box[0] < .16 * p.h and gl[box[0]:box[2]].mean() - box[1] >= .022 * p.h:
                res["tomb"] = {"box": p.css(box), "height": round(float(gl[box[0]:box[2]].mean() - box[1]) / k, 2), "pieces": len(rest)}
    x0, x1 = (int(v * k) for v in g["bottom_run"])
    side = np.concatenate([gl[x0:max(x0, int(f["wall"]["left"]["x_at_top"] * k - .02 * p.h))], gl[int(r["wall"]["right"]["x_at_top"] * k + .06 * p.h):x1]])
    if len(side):
        res["highest_ground"] = round(float(1 - side.min() / p.h), 4)
    return res


def fence(p, m, box, gl):
    """Boards = straight, nearly upright black strips from the upper part of the fence down to the ground."""
    k = p.k
    x0, y0, x1, y1 = box
    foot = float(np.median(gl[x0:x1]))
    out = {"box": p.css(box), "ground": round(foot / k, 2)}
    width = m.sum(1)
    # rails: rows where the black covers most of the fence width
    lo = int(foot - .11 * p.h)
    ya, yb = max(y0, int(foot - .075 * p.h)), int(foot - .012 * p.h)
    ys = np.arange(ya, yb)
    fits = [[] for _ in range(x1 - x0)]
    mid = (ya + yb) / 2
    for slope in np.arange(-.24, .241, .02):
        for x in range(x0, x1):
            xs = np.rint(x + slope * (ys - mid)).astype(int)
            ok = (xs >= 0) & (xs < p.w)
            if ok.all() and m[ys, xs].mean() >= .995:
                fits[x - x0].append(slope)
    strips = np.array([bool(f) for f in fits])
    most = np.array([len(f) for f in fits])
    boards = []
    for s, e in spans(strips, max(2, int(.006 * p.h))):
        core = [i for i in range(s, e) if most[i] >= .8 * most[s:e].max()]        # where most leans fit = the middle of the board
        c = float(np.mean(core)) + x0
        sl = float(np.median([v for i in core for v in fits[i]]))
        y = ya
        while y > 0 and p.filled[y - 1, min(p.w - 1, int(round(c + sl * (y - 1 - mid))))]:
            y -= 1
        # the widest black run on the board above the fence body
        wide = 0
        for yy in range(y, max(y, ya - int(.045 * p.h))):
            q = p.run(yy, c + sl * (yy - mid))
            wide = max(wide, q[1] - q[0] if q else 0)
        boards.append({"x": round(c / k, 1), "width": round((e - s) / k, 1), "lean": round(-sl, 2), "top": round(y / k, 1), "widest_above": round(wide / k, 1), "_line": (c, sl, mid)})
    out["boards"] = boards
    # rails in the open spaces between the boards
    rails = []
    for u, v in zip(boards, boards[1:]):
        lo_x, hi_x = int((u["x"] + u["width"] / 2 + 1) * k), int((v["x"] - v["width"] / 2 - 1) * k)
        body = int(max(q["top"] for q in boards) * k) if boards else y0        # below the ends of all boards: nothing sits on top there
        cols = [len([1 for q in spans(m[body:y1, x]) if q[1] - q[0] >= .008 * p.h and q[1] + body < gl[x] - .012 * p.h]) for x in range(lo_x, hi_x)]
        if cols:
            rails.append(int(np.bincount(cols).argmax()))
    out["rails"] = rails
    if boards:
        out["overhang"] = [round(boards[0]["x"] - boards[0]["width"] / 2 - x0 / k, 1), round(x1 / k - boards[-1]["x"] - boards[-1]["width"] / 2, 1)]
    return out


def pumpkin(p, st):
    """The wide shape on top of one board of the right fence."""
    k = p.k
    f = st["right_fence"]
    plain_tops = sorted(b["top"] for b in f["boards"])
    b = min(f["boards"], key=lambda q: q["top"])
    others = [q["top"] for q in f["boards"] if q is not b]
    if not others or b["top"] > min(others) - .03 * p.H:
        raise ValueError("nothing on the right fence")
    c, sl, mid = b["_line"]
    rows = [(y, p.run(y, c + sl * (y - mid))) for y in range(int(b["top"] * k), int(min(others) * k + .02 * p.h))]
    rows = [(y, q) for y, q in rows if q and q[1] - q[0] < .2 * p.h]
    widest = max(rows, key=lambda r: r[1][1] - r[1][0])
    big = [(y, q) for y, q in rows if q[1] - q[0] > 1.6 * b["width"] * k]
    box = [min(q[0] for _, q in big), big[0][0], max(q[1] for _, q in big), big[-1][0] + 1]
    out = {"board": f["boards"].index(b) + 1, "box": p.css(box), "width": round((widest[1][1] - widest[1][0]) / k, 1)}
    zone = (slice(box[1], box[3]), slice(box[0], box[2]))
    holes = ~p.solid[zone] & ~p.open[zone]
    px = p.a[zone][shrink(holes, k, k)].astype(float)
    if len(px) > 60 * k:
        out["face"] = {"colour": np.median(px, axis=0).tolist(), "px": int(len(px) / k / k), "brightest": np.quantile(px, .97, axis=0).tolist()}
    return out


def balcony(p, hs, opening):
    k = p.k
    h = hs["high"]
    e = h["wall"]["right"]
    yy, xx = np.mgrid[:p.h, :p.w]
    edge = (e["x_at_top"] + e["slope"] * (yy / k - h["top"])) * k
    y0, y1 = int((h["top"] + .01 * p.H) * k), int((h["top"] + .24 * p.H) * k)
    x1 = int(min(p.w, (e["x_at_top"] + .3 * p.H) * k))
    m = p.solid & (xx > edge + 2 * k) & (yy > y0) & (yy < y1)
    m[:, x1:] = False
    # the right tower's roof may reach into this area
    for y, a, b in hs["right"]["_rows"]:
        m[y, max(0, a - 3 * k):] = False
    lab, info = blobs(m)
    out = {"black_px": int(m.sum() / k / k)}
    cand = [c for c in info[1:] if c["box"][0] <= edge[c["box"][1]:c["box"][3]].max() + 6 * k and c["box"][2] - c["box"][0] > .04 * p.h]
    if not cand:
        return out
    c = max(cand, key=lambda c: c["area"])
    m = lab == info.index(c)
    x0, yb, xe, ye = c["box"]
    out["box"] = p.css([x0, yb, xe, ye])
    # rails: straight lines that stay black over most of the width
    xs = np.arange(int(x0 + .06 * (xe - x0)), int(x0 + .6 * (xe - x0)))
    xm, found = float(xs.mean()), {}
    for slope in np.arange(-.4, .401, .02):
        for y in range(yb, ye):
            if along(m, y - slope * xm, slope, xs).mean() >= .985:
                found.setdefault(round(float(slope), 2), []).append(y)
    groups = {sl: [g for g in np.split(np.array(ys), np.flatnonzero(np.diff(ys) > 2) + 1)] for sl, ys in found.items()}
    lo_part, hi_part = [], []
    for sl, gs in groups.items():
        for g in gs:
            (hi_part if g[-1] < (yb + ye) / 2 + .1 * (ye - yb) else lo_part).append((len(g), sl, float(g[0]), float(g[-1])))
    if not hi_part or not lo_part:
        return out
    U, L = max(hi_part), max(lo_part)                  # the lean at which most parallel lines fit
    for name, q in (("upper", U), ("lower", L)):
        out[name] = {"y": round((q[2] + q[3]) / 2 / k, 1), "y_at_wall": round(((q[2] + q[3]) / 2 + q[1] * (x0 - xm)) / k, 1), "thick": round(q[0] / k, 1), "slope": q[1]}
    a, b = int(U[3] + abs(U[1]) * (xs[-1] - xm)) + 2 * k, int(L[2] - abs(L[1]) * (xs[-1] - xm)) - 2 * k
    if b - a < .03 * p.h:
        return out
    rows = [(y, [q for q in spans(p.solid[y, :x1] & (np.arange(x1) > edge[y, 0] + 1.5 * k)) if q[1] - q[0] >= .003 * p.h and q[0] < xe]) for y in range(a, b)]
    counts = np.bincount([len(q) for _, q in rows])
    n = int(counts.argmax())
    out["bars"] = {"count": n, "share": round(float(counts[n] / counts.sum()), 2), "counts": counts.tolist()}
    same = [(y, q) for y, q in rows if len(q) == n]
    if n and len(same) > 10:
        out["bars"]["lean"] = [round(-float(np.polyfit([y for y, _ in same], [(q[i][0] + q[i][1]) / 2 for _, q in same], 1)[0]), 3) for i in range(n)]
    return out


def extras(p, hs):
    """Black things beside the two big roofs: chimney (high roof), bent pipe with the little monster (front roof)."""
    k = p.k
    out = {}
    yy, xx = np.mgrid[:p.h, :p.w]
    h = hs["high"]["roof"]
    ya, yb = int((h["tip"][1] + .08 * h["height"]) * k), int((h["tip"][1] + .72 * h["height"]) * k)
    for name, sgn, half in (("chimney_right", 1, hs["high"]["shape"]["right"]["half"]), ("chimney_left", -1, hs["high"]["shape"]["left"]["half"])):
        t = (yy / k - h["tip"][1]) / h["height"]
        line_x = h["tip"][0] + sgn * half * t                       # straight line from tip to eave
        zone = (yy > ya) & (yy < yb) & (sgn * (xx / k - line_x) > .008 * p.H) & (sgn * (xx / k - h["tip"][0]) < 1.05 * half)
        m = p.solid & zone
        ys, xs = np.nonzero(m)
        out[name] = {"px": int(m.sum() / k / k), "box": p.css([xs.min(), ys.min(), xs.max(), ys.max()]) if len(xs) else None}
    f = hs["front"]["roof"]
    s = hs["front"]["shape"]
    hw = hs["high"]["wall"]
    t = (yy / k - f["tip"][1]) / f["height"]
    left = f["tip"][0] - s["left"]["half"] * t
    zone = (t > -.35) & (t < .95) & (xx / k < left - .012 * p.H) & (xx / k < hw["left"]["x_at_top"] + hw["left"]["slope"] * (yy / k - hs["high"]["top"]) - .01 * p.H) & (xx / k > hs["left"] - .06 * p.H) & (t > .05)
    r = int(round(.0045 * p.h))
    m = grow(shrink(p.solid, r, r), r, r) & zone                 # without the thin wires
    ys, xs = np.nonzero(m)
    out["pipe_left"] = {"px": int(m.sum() / k / k), "box": p.css([xs.min(), ys.min(), xs.max(), ys.max()]) if len(xs) else None}
    # rows where the black at the left reaches the slope of the roof (a thin grey light on the edge may lie between)
    near = m & (np.abs(xx / k - (left - .0135 * p.H)) < .0025 * p.H) & (t > .25) & (t < .9)
    out["pipe_left"]["joined_rows"] = round(float(near.any(1).sum()) / k, 1)
    return out


def small_lights(p, hs):
    """Eyes and mouth: the little monster left of the front roof, the white eyes of the cat right of the high wall."""
    k = p.k
    a = p.a
    r, g, b = (a[..., i] for i in range(3))
    f, h = hs["front"], hs["high"]
    out = {}
    # monster: orange spots left of the front roof tip, above its lower edge
    x0, x1 = int(max(0, (hs["left"] - .12 * p.H) * k)), int((h["wall"]["left"]["x_at_top"] - .012 * p.H) * k)
    y0, y1 = int((f["roof"]["tip"][1] - .1 * p.H) * k), int(f["roof"]["bottom"] * k)
    zone = (slice(y0, y1), slice(x0, x1))
    orange = (r[zone] >= 150) & (b[zone] <= .45 * r[zone]) & (g[zone] >= .3 * r[zone]) & (g[zone] <= .85 * r[zone])
    _, info = blobs(grow(orange, k, k))
    eyes = [c for c in info[1:] if c["area"] > (.006 * p.h) ** 2]
    item = {"eyes": [{"box": p.css([c["box"][0] + x0 + k, c["box"][1] + y0 + k, c["box"][2] + x0 - k, c["box"][3] + y0 - k])} for c in sorted(eyes, key=lambda c: c["box"][0])]}
    size = lambda q: (q["box"][2] - q["box"][0]) * (q["box"][3] - q["box"][1])
    red = (r[zone] >= 48) & (g[zone] <= .32 * r[zone]) & (b[zone] <= .4 * r[zone]) & ~p.open[zone]
    _, info = blobs(grow(red, 2 * k, 2 * k))
    big = [c for c in info[1:] if c["area"] > (.012 * p.h) ** 2]
    if big:
        c = max(big, key=lambda c: c["area"])["box"]
        box = [c[0] + x0 + 2 * k, c[1] + y0 + 2 * k, c[2] + x0 - 2 * k, c[3] + y0 - 2 * k]
        px = a[box[1]:box[3], box[0]:box[2]].astype(float)
        hu, sa, va = hsv(px)
        hot = ((hu <= 12) | (hu >= 340)) & (sa > .6)
        deep, bright = hot & (va > .15) & (va < .5), hot & (va >= .62)
        pink = (px[..., 0] > 215) & (px[..., 1] > 90) & (px[..., 1] < 225) & (px[..., 2] > 100) & (px[..., 0] - px[..., 1] > 25) & (np.abs(px[..., 1] - px[..., 2]) < 60)
        row = lambda m: round(float(np.nonzero(m)[0].mean() / m.shape[0]), 3) if m.any() else None
        # pink must lie inside the tongue, not on the border of a white tooth
        pink = shrink(pink, 0, 0) & grow(shrink(bright, k, k), 3 * k, 3 * k)
        item["mouth"] = {"box": p.css(box), "deep_share": round(float(deep.mean()), 3), "bright_share": round(float(bright.mean()), 3), "deep_row": row(deep), "bright_row": row(bright),
                         "deep_colour": np.median(px[deep], axis=0).tolist() if deep.any() else None, "bright_colour": np.median(px[bright], axis=0).tolist() if bright.any() else None, "pink_px": int(pink.sum() / k / k)}
        x, y = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
        rows = {yy: p.run(yy, x) for yy in range(max(0, int(box[1] - .1 * p.h)), min(p.h, int(box[3] + .06 * p.h)))}
        if rows.get(y):
            item["body_width"] = round((rows[y][1] - rows[y][0]) / k, 1)
        up = box[1]
        while up > 0 and p.filled[up - 1, box[0]:box[2]].any() and up > box[1] - .15 * p.h:
            up -= 1
        low = None                                       # down to where the body is narrowest, before the pipe widens it again
        for yy in range(box[3], min(p.h, int(box[3] + .06 * p.h))):
            if not rows.get(yy):
                break
            v = rows[yy][1] - rows[yy][0]
            if low and v > 1.3 * low[0]:
                break
            low = min(low, (v, yy)) if low else (v, yy)
        if low:
            item["height"] = round((low[1] - up) / k, 1)
        item["eyes"] = sorted(sorted((q for q in item["eyes"] if q["box"][3] <= box[1] / k + 4), key=size)[-2:], key=lambda q: q["box"][0])
        item["top"] = round(up / k, 1)
    out["monster"] = item
    # cat: white spots right of the high wall, below its roof
    hx = h["wall"]["right"]
    x0, x1 = int((hx["x_at_top"] + 2) * k), int(min(p.W, hx["x_at_top"] + .35 * p.H) * k)
    y0, y1 = int((h["top"] - .02 * p.H) * k), int((h["top"] + .25 * p.H) * k)
    white = a[y0:y1, x0:x1].min(-1) >= 175
    _, info = blobs(grow(white, k, k))
    eyes = [c for c in info[1:] if c["area"] > (.004 * p.h) ** 2]
    out["cat"] = {"eyes": []}
    for c in sorted(eyes, key=lambda c: c["box"][0]):
        bx = [c["box"][0] + x0 + k, c["box"][1] + y0 + k, c["box"][2] + x0 - k, c["box"][3] + y0 - k]
        w, hh = bx[2] - bx[0], bx[3] - bx[1]
        core = a[bx[1] + hh // 2 - max(1, hh // 10):bx[1] + hh // 2 + max(1, hh // 10) + 1, bx[0] + w // 2 - max(1, w // 10):bx[0] + w // 2 + max(1, w // 10) + 1].max(-1)
        out["cat"]["eyes"].append({"box": p.css(bx), "pupil": int(np.min(core)), "white": np.median(a[bx[1]:bx[3], bx[0]:bx[2]][white[bx[1] - y0:bx[3] - y0, bx[0] - x0:bx[2] - x0]], axis=0).tolist()})
    if len(out["cat"]["eyes"]) == 2:
        e0, e1 = (q["box"] for q in out["cat"]["eyes"])
        d = e1[2] - e0[0]
        xa, xb = int((e0[0] - .8 * d) * k), int((e1[2] + .8 * d) * k)
        y = int(e0[1] * k)
        while y > 0 and p.filled[y - 1, xa:xb].any() and y > e0[1] * k - .1 * p.h:
            y -= 1
        out["cat"].update(top=round(y / k, 1), x=round((e0[0] + e1[2]) / 2, 1), body=np.median(p.a[int(e1[3] * k) + 2 * k:int(e1[3] * k) + int(.02 * p.h), int(e0[2] * k):int(e1[0] * k) + 1].reshape(-1, 3), axis=0).tolist())
    return out


def tomb_letters(p, st):
    """What is written on the tomb: separate non-black shapes inside its face."""
    k = p.k
    x0, y0, x1, y1 = (int(v * k) for v in st["tomb"]["box"])
    zone = (slice(y0, y1), slice(x0, x1))
    m = ~p.solid[zone] & ~p.open[zone] & (p.top[zone] > 30)
    lab, info = blobs(m)
    big = [(i, c) for i, c in enumerate(info) if c and c["area"] >= 12 * k * k and c["box"][3] - c["box"][1] >= .1 * (y1 - y0) and c["box"][2] - c["box"][0] < .5 * (x1 - x0)]
    big = sorted(big, key=lambda q: q[1]["box"][0])
    out = {"n": len(big)}
    if big:
        px = p.a[zone][np.isin(lab, [i for i, _ in big])].astype(float)
        lum = luma(px)
        out["colour"] = np.median(px[lum >= np.median(lum)], axis=0).tolist()
        cs = [((c["box"][0] + c["box"][2]) / 2, (c["box"][1] + c["box"][3]) / 2) for _, c in big]
        out["centre_height"] = round(float(1 - np.mean([c[1] for c in cs]) / (y1 - y0)), 3)
        # line through the lower ends of the letters' leftmost stems: R, I, P all start with an upright stem
        feet = []
        for i, c in big:
            a, b, cc, d = c["box"]
            q = (lab == i)[b:d, a:a + max(2, int(.45 * (cc - a)))]
            feet.append((a + float(np.nonzero(q)[1].mean()), b + int(np.nonzero(q)[0].max())))
        if len(big) == 3:
            out["slope_down_right"] = round(float(np.polyfit([v[0] for v in feet], [v[1] for v in feet], 1)[0]), 3)
    return out


def places(o):
    """Where to point: the parts of DR-01.C2 as found in the picture (CSS px)."""
    mid = lambda b: [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]
    out = {}
    for n in ("door", "right", "high"):
        if o.get("lights"):
            out[n] = mid(o["lights"][n]["box"])
    if o.get("round_window"):
        out["round"] = mid(o["round_window"]["box"])
    if (o.get("balcony") or {}).get("upper"):
        b = o["balcony"]
        out["balcony"] = [(b["box"][0] + b["box"][2]) / 2, b["upper"]["y"]]
    st = o.get("standing") or {}
    if st.get("tomb"):
        out["tomb"] = [st["tomb"]["box"][0] + .4 * (st["tomb"]["box"][2] - st["tomb"]["box"][0]), sum(st["tomb"]["box"][1::2]) / 2]
    if o.get("pumpkin"):
        b = o["pumpkin"]["box"]
        out["pumpkin"] = [b[0] + .15 * (b[2] - b[0]), (b[1] + b[3]) / 2]
    m = (o.get("small") or {}).get("monster") or {}
    if m.get("mouth"):
        out["monster"] = mid(m["mouth"]["box"])
    for n in ("left_fence", "right_fence"):
        if (st.get(n) or {}).get("boards"):
            b = st[n]["boards"][0]
            out[n] = [b["x"], st[n]["ground"] - .05 * o["page"][1]]
    return out


def areas(o):
    """The page area of each of those parts, to try more than one point of it (CSS px)."""
    out = {n: o["lights"][n]["box"] for n in ("door", "right", "high") if o.get("lights")}
    for n, b in (("round", (o.get("round_window") or {}).get("box")), ("balcony", (o.get("balcony") or {}).get("box")), ("pumpkin", (o.get("pumpkin") or {}).get("box")),
                 ("tomb", ((o.get("standing") or {}).get("tomb") or {}).get("box")), ("monster", (((o.get("small") or {}).get("monster") or {}).get("mouth") or {}).get("box"))):
        if b:
            out[n] = b
    return out


def _reader(p):
    out = {"errors": {}, "page": [p.W, p.H]}

    def part(name, make, *need):
        if any(out.get(n) is None for n in need):
            out["errors"][name] = "needs " + ",".join(n for n in need if out.get(n) is None)
            return
        try:
            out[name] = make()
        except Exception as e:
            out[name] = None
            out["errors"][name] = str(e)[:120]
    return out, part


def read(pixels, scale):
    """Everything, from the 1280x900 page."""
    p = Picture(pixels, scale)
    out, part = _reader(p)
    part("moon", lambda: moon(p))
    part("sky", lambda: sky(p, out["moon"]))
    part("lights", lambda: lights(p, out["moon"]))
    part("house", lambda: house(p, out["lights"]), "lights")
    part("round_window", lambda: round_window(p, out["house"]), "house")
    part("ground", lambda: ground(p, out["house"], out["lights"]), "house")
    part("pole", lambda: pole(p, out["house"]), "house")
    part("arms", lambda: arms(p, out["pole"]), "house", "pole")
    part("hanging", lambda: hanging(p, out["pole"], out["house"]), "house", "pole")
    part("wires", lambda: wires(p, out["pole"], out["house"], out["arms"] or [], (out["hanging"] or {}).get("shapes", [])), "house", "pole")
    part("standing", lambda: standing(p, out["house"], out["pole"], out["ground"]), "house", "ground")
    part("letters", lambda: tomb_letters(p, out["standing"]), "standing")
    part("pumpkin", lambda: pumpkin(p, out["standing"]), "standing")
    part("balcony", lambda: balcony(p, out["house"], out["lights"]), "house")
    part("extras", lambda: extras(p, out["house"]), "house")
    part("small", lambda: small_lights(p, out["house"]), "house")
    part("places", lambda: places(out))
    part("areas", lambda: areas(out))
    return out


def read_size(pixels, scale):
    """Another page size: moon, sky, and the house with post, right fence and tomb. On a tall page the house is read in a square at the page bottom."""
    whole = Picture(pixels, scale)
    out, part = _reader(whole)
    part("moon", lambda: moon(whole))
    part("sky", lambda: sky(whole, out["moon"]))
    cut = max(0, whole.h - whole.w)
    p = Picture(pixels[cut:], scale) if cut else whole
    part("lights", lambda: lights(p))
    part("house", lambda: house(p, out["lights"]), "lights")
    part("ground", lambda: ground(p, out["house"], out["lights"]), "house")
    part("pole", lambda: pole(p, out["house"]), "house")
    part("standing", lambda: standing(p, out["house"], out["pole"], out["ground"]), "house", "ground")
    out["cut"] = cut / scale          # add this to every y of the house parts
    return out


def key_points(o):
    """Named points of the drawing as [x from the page centre, height above the page bottom], CSS px."""
    w, h = o["page"]
    cut = o.get("cut", 0)
    out = {}
    if o.get("house"):
        for n, q in o["house"].items():
            if isinstance(q, dict) and "roof" in q:
                out[n + " roof tip"] = q["roof"]["tip"]
                out[n + " roof left end"] = [q["roof"]["left"], q["roof"]["bottom"]]
                out[n + " roof right end"] = [q["roof"]["right"], q["roof"]["bottom"]]
    if o.get("lights"):
        out["door top left"] = o["lights"]["door"]["box"][:2]
        out["right window lower right"] = o["lights"]["right"]["box"][2:]
    if o.get("pole"):
        out["post top"] = [o["pole"]["x_at_top"], o["pole"]["top"]]
    st = o.get("standing") or {}
    if st.get("right_fence"):
        out["right fence end"] = [st["right_fence"]["box"][2], st["right_fence"]["box"][1]]
    if st.get("left_fence"):
        out["left fence end"] = [st["left_fence"]["box"][0], st["left_fence"]["box"][1]]
    if st.get("tomb"):
        out["tomb top"] = [st["tomb"]["box"][2], st["tomb"]["box"][1]]
    return {n: [round(x - w / 2, 2), round(h - (y + cut), 2)] for n, (x, y) in out.items()}


def plain(v):
    """Facts without the working arrays (keys that start with _)."""
    if isinstance(v, dict):
        return {k: plain(q) for k, q in v.items() if not str(k).startswith("_")}
    if isinstance(v, (list, tuple)):
        return [plain(q) for q in v]
    if isinstance(v, np.generic):
        return v.item()
    return v
