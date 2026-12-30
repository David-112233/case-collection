"""Case-264 picture reader: hole edges, paper colours, shadows and brand text, read from one screenshot of the page. Numpy only.

No selector, class name or page code is used, so any way of drawing the papers is read the same way.
- Holes: 180 rays from the page centre. A hole edge is a sharp step in brightness (4 CSS px), much steeper than the soft shadow beside it.
  Rays that leave the brand text while still over the floor give the count directly; the other rays are joined to them by nearest radius.
- Papers: the colour of a paper is the brightest colour between its own hole edge and the next one, that is, outside the shadow.
- Shadow at an edge: how much darker the picture is just inside the edge than the colour of the layer that is seen there.
- Brand: lemon pixels (icon and tagline) and pale, hardly coloured pixels (the name), split into rows and letters.
Whatever is not found is None; the caller then leaves the condition to the Judge.
Lengths are CSS px. Written 2026-12-27 before any case-264 model output existed. First checked without a browser on
pictures redrawn from the GT numbers (EVALUATION_NOTES.md), then by test_program_proofs.py.
"""
import numpy as np

RAYS = 180
STEP_PX = 4            # an edge is measured over this many CSS px
SHARP = 6              # brightness step that the shadow beside it cannot explain
TEXT_MARGIN = 5        # CSS px around text that are not used for the papers


def _runs(flags):
    """[(first, last + 1)] of the True stretches of a 1-D array."""
    d = np.diff(np.concatenate(([0], np.asarray(flags, int), [0])))
    return list(zip(np.flatnonzero(d == 1).tolist(), np.flatnonzero(d == -1).tolist()))


def _grow(mask, n):
    out = mask.copy()
    for _ in range(n):
        m = out.copy()
        m[1:] |= out[:-1]
        m[:-1] |= out[1:]
        m[:, 1:] |= out[:, :-1]
        m[:, :-1] |= out[:, 1:]
        out = m
    return out


def masks(a):
    """(lemon, pale) pixels."""
    r, g, b = (a[..., i].astype(int) for i in range(3))
    lemon = (np.minimum(r, g) > 140) & (b < .72 * np.minimum(r, g)) & (np.abs(r - g) < 90)
    low, high = np.minimum(np.minimum(r, g), b), np.maximum(np.maximum(r, g), b)
    return lemon, (low > 112) & (high - low < .36 * high)


# ------------------------------------------------------------------ brand text
def _box(mask, x0=0, y0=0):
    ys, xs = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
    return None if not len(ys) else [int(xs[0] + x0), int(ys[0] + y0), int(xs[-1] + 1 + x0), int(ys[-1] + 1 + y0)]


def _css(box, s):
    return [round(float(v) / s, 2) for v in box]


def read_brand(a, s):
    lemon, pale = masks(a)
    h, w = lemon.shape
    out = {"name": None, "icon": None, "tag": None}
    # The name: the tallest band of pale rows.
    bands = [b for b in _runs(pale.sum(1) >= 2) if b[1] - b[0] >= 8 * s]
    if not bands:
        return out
    top, bottom = max(bands, key=lambda b: pale[b[0]:b[1]].sum())
    name = _box(pale[top:bottom], 0, top)
    part = pale[name[1]:name[3], name[0]:name[2]]
    letters = [r for r in _runs(part.any(0))]
    out["name"] = {"box": _css(name, s), "column_runs": len(letters)}
    if letters and letters[0][1] - letters[0][0] >= 4 * s:
        first = part[:, letters[0][0]:letters[0][1]]
        e = _box(first, name[0] + letters[0][0], name[1])
        eh, ew = e[3] - e[1], e[2] - e[0]
        glyph = pale[e[1]:e[3], e[0]:e[2]]
        # An "E" has a full-height stem on the left and open space between its bars on the right.
        rows = glyph[:, int(ew * .55):int(ew * .85)].mean(1) > .5
        bars = _runs(rows)
        looks_e = eh > 10 * s and .35 < ew / eh < 1.0 and glyph[:, :max(1, int(ew * .12))].mean(0).max() > .9 and len(bars) == 3
        if looks_e:
            stems = []
            for i in range(2):
                for y in range(bars[i][1] + 1, bars[i + 1][0] - 1):
                    run = _runs(glyph[y])
                    if run and run[0][0] <= 1:
                        stems.append(run[0][1] - run[0][0])
            rgb = a[e[1]:e[3], e[0]:e[2]].astype(float)
            stem_x = max(1, int(np.median(stems) * .3)) if stems else 1
            column = rgb[:, stem_x:max(stem_x + 1, int(np.median(stems) * .75))].mean(1) if stems else rgb[:, 1:3].mean(1)
            at = lambda f: [round(float(v), 1) for v in column[int(np.clip(f * eh, 2, eh - 3))]]
            out["name"]["E"] = {"box": _css(e, s), "stem": round(float(np.median(stems)) / s, 2) if stems else None,
                                "colours": [at(f) for f in (.04, .25, .5, .75, .97)]}
            # colour on one height across the whole name: a sideways gradient would show here
            y = e[1] + int(.94 * eh)
            inner = np.flatnonzero(pale[y, name[0]:name[2]] & pale[y - 1, name[0]:name[2]] & pale[y + 1, name[0]:name[2]])
            if len(inner):
                row = a[y, name[0] + inner].astype(int).max(1)
                out["name"]["sideways_change"] = round(float(np.percentile(row, 90) - np.percentile(row, 10)), 1)
        out["name"]["letter_gaps"] = [round((q[0] - p[1]) / s, 2) for p, q in zip(letters, letters[1:])]
    # Lemon rows: the icon shares rows with the name and stands beside it, the tagline is a row of its own.
    rows = [b for b in _runs(lemon.sum(1) >= 2) if b[1] - b[0] >= 5 * s]
    for y0, y1 in rows:
        box = _box(lemon[y0:y1], 0, y0)
        overlap = min(y1, name[3]) - max(y0, name[1])
        key = "icon" if overlap > .5 * min(y1 - y0, name[3] - name[1]) else "tag"
        if out[key] is None or (box[2] - box[0]) * (box[3] - box[1]) > out[key]["area"]:
            m = lemon[box[1]:box[3], box[0]:box[2]]
            inside = ~_grow(~np.pad(m, 1), max(2, round(1.5 * s)))[1:-1, 1:-1]
            px = a[box[1]:box[3], box[0]:box[2]][inside if inside.sum() > 20 else m].astype(float)
            out[key] = {"box": _css(box, s), "area": (box[2] - box[0]) * (box[3] - box[1]), "fill": round(float(m.mean()), 3),
                        "colour": [round(float(v), 1) for v in np.median(px, 0)], "spread": round(float(px.std(0).max()), 2),
                        "gaps": [round((q[0] - p[1]) / s, 2) for p, q in zip(_runs(m.any(0)), _runs(m.any(0))[1:])]}
    out["lemon_rows"] = len(rows)
    return out


# ------------------------------------------------------------------ papers
def _rays(a, s, text):
    h, w = a.shape[:2]
    cx, cy = w / 2, h / 2
    n = int(np.hypot(w, h) / 2) + 1
    angle = np.arange(RAYS) * 2 * np.pi / RAYS
    r = np.arange(n)
    x = (cx + r[None] * np.cos(angle)[:, None]).astype(int)
    y = (cy - r[None] * np.sin(angle)[:, None]).astype(int)
    ok = (x >= 0) & (x < w) & (y >= 0) & (y < h)
    x, y = x.clip(0, w - 1), y.clip(0, h - 1)
    return angle, a[y, x].astype(int), ok, text[y, x]


def _edges(value, ok, hidden, s):
    """Radii (image px) of the sharp steps on one ray that are not under text."""
    d = STEP_PX * s
    v = value.astype(float)
    step = np.zeros(len(v))
    step[d // 2:len(v) - d // 2] = v[d:] - v[:-d]
    valid = ok.copy()
    valid[d // 2:] &= ok[:-(d // 2)]
    valid[:-(d // 2)] &= ok[d // 2:]
    step[~valid] = 0
    size = np.abs(step)
    out = []
    i = d
    while i < len(v) - d:
        window = size[i - d // 2:i + d // 2 + 1]
        if size[i] >= SHARP and size[i] == window.max():
            plateau = i + (np.flatnonzero(window == size[i]).mean() - d // 2)
            c = int(round(plateau))
            around = [abs(v[max(0, c - d // 2 - 1)] - v[max(0, c - d // 2 - 1 - d)]), abs(v[min(len(v) - 1, c + d // 2 + 1 + d)] - v[min(len(v) - 1, c + d // 2 + 1)])]
            if not ok[min(len(v) - 1, c + d // 2 + 1 + d)]:
                around = around[:1]
            if size[i] - max(around) >= SHARP and size[i] > 1.8 * max(around) and not hidden[max(0, c - d):c + d + 1].any():
                out.append((c, float(step[i])))
                i = c + d
        i += 1
    return out


def _join(found, starts, count, hidden, reach, s):
    """radius[k, ray] of every hole edge, followed from the counted rays in both directions, and off[k, ray]: gone behind the page border.

    Each edge is followed from ray to ray by nearest radius; under text it is carried on without being marked as seen. Where the two
    directions disagree the ray is left out."""
    d = STEP_PX * s

    def walk(turn):
        got, off = np.full((count, RAYS), np.nan), np.zeros((count, RAYS), bool)
        full = [i for i, st in starts.items() if len([e for e in found[i] if e[0] > st]) == count]
        order = [(full[0] + turn * n) % RAYS for n in range(2 * RAYS)]
        last, slope = np.full(count, np.nan), np.zeros(count)
        for i in order:
            edges = np.array([e[0] for e in found[i]], float)
            if i in starts:                                         # counted from the inside: no guessing
                edges = edges[edges > starts[i]]
                now = np.full(count, np.nan)
                now[:len(edges)] = edges
                step = now - last
                slope = np.where(np.isfinite(step), step, 0)
                got[:, i] = now
                off[:, i] = np.isnan(now)
                last = np.where(np.isfinite(now), now, reach[i])
                continue
            guess = last + slope
            taken = {}
            for r in edges:
                gap = np.abs(guess - r)
                if np.isfinite(gap).any():
                    k = int(np.nanargmin(gap))
                    if gap[k] < .05 * r + 2 * s and (k not in taken or gap[k] < taken[k][0]):
                        taken[k] = (gap[k], r)
            for k in range(count):
                if k in taken:
                    r = taken[k][1]
                    slope[k] = np.clip(r - last[k], -.05 * r, .05 * r) if np.isfinite(last[k]) else 0
                    got[k, i], last[k] = r, r
                elif np.isfinite(guess[k]):
                    if guess[k] > reach[i] - 1.5 * d:
                        off[k, i] = True
                        last[k], slope[k] = max(guess[k], reach[i]), 0
                    else:                                           # under text, or an edge that cannot be seen here
                        last[k], slope[k] = guess[k], .7 * slope[k]
        return got, off
    (one, off1), (two, off2) = walk(1), walk(-1)
    # both directions have to agree; a step taken by two holes, or out of order, is dropped
    radius = np.where(np.abs(one - two) <= 1, one, np.nan)
    for i in range(RAYS):
        order = np.where(np.isfinite(radius[:, i]))[0]
        if len(order) > 1 and (np.diff(radius[order, i]) <= 0).any():
            radius[:, i] = np.nan
    # one false step shifts the outer edges of that ray by one place: a ray that jumps away from the rays around it is dropped
    around = np.stack([np.roll(radius, d, 1) for d in range(-4, 5) if d])
    known = np.isfinite(around).sum(0) >= 4
    usual = np.where(known, np.nanmedian(np.where(known, around, 0), 0), np.nan)
    radius[:, (np.abs(radius / usual - 1) > .08).any(0)] = np.nan
    return radius, off1 & off2 & np.isnan(radius)


def read_papers(a, s, brand):
    lemon, pale = masks(a)
    h, w = lemon.shape
    text = _grow(lemon | pale, TEXT_MARGIN * s)
    angle, rgb, ok, hidden = _rays(a, s, text)
    value = rgb.max(-1)
    found = [_edges(value[i], ok[i], hidden[i], s) for i in range(RAYS)]
    reach = [int(np.flatnonzero(o)[-1]) for o in ok]
    # Rays that come out of the text with no edge hidden under it: the first free stretch starts on the floor colour.
    free = []
    first_values = []
    for i in range(RAYS):
        covered = np.flatnonzero(hidden[i] & ok[i])
        start = 0 if not len(covered) else int(covered[-1]) + 1
        if start < reach[i] - 8 * s:
            free.append((i, start))
            first_values.append(value[i][start:start + 4 * s].mean())
    if not free:
        return {"count": None, "holes": []}
    floor_level = np.percentile(first_values, 85)
    starts = {i: st for (i, st), v in zip(free, first_values) if v > .55 * floor_level}
    counted = {i: len([e for e in found[i] if e[0] > st]) for i, st in starts.items()}
    count = max(counted.values(), default=0)
    if not count:
        return {"count": count, "holes": []}
    # A counted ray on which the first edge was missed would shift all others: compare it with the counted rays around it.
    first = {i: next((e[0] for e in found[i] if e[0] > st), None) for i, st in starts.items()}
    for i in list(starts):
        around = [first[j % RAYS] for j in range(i - 12, i + 13) if j % RAYS in first and first[j % RAYS]]
        if not first[i] or abs(first[i] / np.median(around) - 1) > .12:
            del starts[i], counted[i]
    # A number of edges that only one ray shows comes from a false step on that ray.
    often = [v for v in set(counted.values()) if sum(c == v for c in counted.values()) >= 2]
    count = max(often or counted.values())
    for i in [i for i, c in counted.items() if c > count]:
        del starts[i], counted[i]
    radius, off = _join(found, starts, count, hidden, reach, s)
    seen = np.isfinite(radius)
    deg = np.arange(RAYS) * 360 / RAYS
    # the four diagonals reach furthest out: how many edges are followed there
    diag, sides = np.degrees(np.arctan2(h, w)), []
    for d in (diag, 180 - diag, 180 + diag, 360 - diag):
        near = np.abs((deg - d + 180) % 360 - 180) <= 15
        sides.append(int(seen[:, near].any(1).sum()))
    filled = np.where(seen, radius, np.nan)
    ordered = all(not (filled[k + 1] <= filled[k]).any() for k in range(count - 1))
    holes = []
    px, py = w / 2 + radius * np.cos(angle), h / 2 - radius * np.sin(angle)
    for k in range(count):
        use = seen[k]
        o = {"seen_share": round(float(use.mean()), 3), "extent": None, "off_page_deg": [int(v) for v in deg[off[k]]]}
        if use.sum() >= 8:
            x, y = px[k][use], py[k][use]
            o["seen_box"] = _css([x.min(), y.min(), x.max(), y.max()], s)
            o["seen_left"], o["seen_up"], o["seen_down"] = (bool(use[np.abs((deg - v + 180) % 360 - 180) <= 10].any()) for v in (180, 90, 270))
            # near the right page edge: how far apart, as a share of the page height, the arc above and the arc below are
            right = x > .88 * w
            up, down = y[right & (y < h / 2)], y[right & (y >= h / 2)]
            o["right_corners"] = [bool(len(up)), bool(len(down))]
            o["right_gap"] = round(float((down.min() - up.max()) / h), 3) if len(up) and len(down) else None
        if use.mean() >= .55 and not off[k].any():
            # smooth closed curve through the seen points (the text hides a few)
            order = 6
            basis = lambda t: np.stack([np.ones_like(t)] + [f(m * t) for m in range(1, order + 1) for f in (np.cos, np.sin)], 1)
            coef, *_ = np.linalg.lstsq(np.vstack([basis(angle[use]), np.diag([0.] + [.05 * m * m for m in range(1, order + 1) for _ in (0, 1)])]),
                                       np.concatenate([radius[k][use], np.zeros(2 * order + 1)]), rcond=None)
            t = np.arange(720) * np.pi / 360
            r = basis(t) @ coef
            x, y = w / 2 + r * np.cos(t), h / 2 - r * np.sin(t)
            o["extent"] = _css([x.min(), y.min(), x.max(), y.max()], s)
            o["fit_error_px"] = round(float(np.abs(basis(angle[use]) @ coef - radius[k][use]).max()) / s, 2)
        holes.append(o)
    # spaces between neighbouring edges along the two axes
    spaces = []
    for k in range(count - 1):
        both = seen[k] & seen[k + 1]
        width = (radius[k + 1] - radius[k]) / s
        horizontal = both & (np.abs(np.cos(angle)) > .94)
        vertical = both & (np.abs(np.sin(angle)) > .94)
        spaces.append({"horizontal": round(float(np.median(width[horizontal])), 2) if horizontal.sum() >= 3 else None,
                       "vertical": round(float(np.median(width[vertical])), 2) if vertical.sum() >= 3 else None,
                       "smallest": round(float(width[both].min()), 2) if both.any() else None})
    # colours
    d = STEP_PX * s
    layers = []                                         # 0 = floor, k = paper k
    for k in range(count + 1):
        best, noise = [], []
        for i in range(RAYS):
            lo = (radius[k - 1, i] if k else 0)
            if k and not seen[k - 1, i]:
                continue
            # an outer edge that is not seen on this ray (under text, too faint) says nothing about where the layer ends: leave the ray out
            hi = radius[k, i] if k < count and seen[k, i] else (reach[i] if k == count or off[k, i] else None)
            if hi is None or hi - lo < 3 * d:
                continue
            part = slice(int(lo + d), int(hi - d))
            free_px = ~hidden[i][part]
            if free_px.sum() < d:
                continue
            c = rgb[i][part][free_px]
            best.append(c[c.max(1) >= np.percentile(c.max(1), 85)].mean(0))
            line = value[i][part].astype(float)
            curve = np.abs(line[2:] - 2 * line[1:-1] + line[:-2])[free_px[1:-1]]
            if len(curve):
                noise.append(np.percentile(curve, 95))
        best = np.array(best)
        layers.append(None if len(best) < 4 else {"colour": [round(float(v), 1) for v in np.median(best[best.max(1) >= np.percentile(best.max(1), 60)], 0)],
                                                   "grain": round(float(np.median(noise)), 2)})
    # shadow just inside every edge
    shade = []
    for k in range(count):
        under = layers[k]
        if under is None:
            shade.append(None)
            continue
        level = max(under["colour"])
        entry = {}
        for name, use in (("upper", (deg >= 20) & (deg <= 160)), ("lower", (deg >= 200) & (deg <= 340)), ("top", (deg >= 60) & (deg <= 120)), ("bottom", (deg >= 240) & (deg <= 300))):
            idx = [i for i in np.flatnonzero(use & seen[k]) if not hidden[i][int(radius[k, i]) - 2 * d:int(radius[k, i])].any()]
            if len(idx) < 3:
                entry[name] = None
                continue
            c = np.array([rgb[i][int(radius[k, i]) - d + s:int(radius[k, i]) - d // 2].mean(0) for i in idx])
            dark = 1 - c.max(1) / level
            entry[name] = {"darkening": round(float(np.median(dark)), 3), "colour": [round(float(v), 1) for v in np.median(c, 0)]}
        shade.append(entry)
    return {"count": count, "count_rays": sum(v == count for v in counted.values()), "count_by_diagonal": sides, "ordered": bool(ordered),
            "holes": holes, "spaces": spaces, "layers": layers, "shade": shade, "page": [w / s, h / s]}


def read_border(a, s):
    """Colours along the four page edges and in the corners."""
    n = max(1, s)
    lines = {"top": a[:n], "bottom": a[-n:], "left": a[:, :n], "right": a[:, -n:]}
    out = {k: {"brightest": int(v.reshape(-1, 3).max(1).max()), "darkest": int(v.reshape(-1, 3).max(1).min()), "mean": [round(float(x), 1) for x in v.reshape(-1, 3).mean(0)]} for k, v in lines.items()}
    c = 6 * s
    out["corners"] = [[round(float(x), 1) for x in q.reshape(-1, 3).mean(0)] for q in (a[:c, :c], a[:c, -c:], a[-c:, :c], a[-c:, -c:])]
    return out


def read(a, s):
    """Everything for one screenshot `a` (uint8 RGB) taken at device scale `s`."""
    brand = read_brand(a, s)
    try:
        papers = read_papers(a, s, brand)
    except Exception as error:                # an unusual picture: no paper facts, the Judge decides
        papers = {"count": None, "holes": [], "error": type(error).__name__ + ": " + str(error)}
    return {"brand": brand, "papers": papers, "border": read_border(a, s)}
