"""Case-262 picture reading: finds the poster on the dark page and the three huge letters on the red poster.

Works on a screenshot only: no selector, class name or DOM structure, so letters drawn as text, SVG, clip-path or canvas are read
alike. Used by case_page_facts.py (program checks) and letters_view.py (enlarged view). Measures only; no verdicts.

Poster: rows and columns where a good share of the pixels differ from the page corners.
Letters: everything on the poster that is not the poster colour, grouped (4 px cells); groups at least 8% of the poster high
are letter parts, smaller ones are text. `parts` is filled only for the layout the task asks for: exactly three parts, one
touching the right poster edge (m) and two at the left, one above the other (dot and body of the j). Any other drawing gives
parts = None and stays with the Judge. Lengths are shares of the poster width (x) or height (y).
Written 2026-12-27 before any case-262 model output existed; GT was used only to check the reading.
"""
from collections import Counter

import numpy as np

CELL, BIG = 4, 0.08
CLEAR = 40          # per channel: surely another colour


def most_common(pixels):
    return Counter(map(tuple, pixels.reshape(-1, 3).tolist())).most_common(1)[0][0]


def away(a, colour):
    return abs(a - np.array(colour)).max(-1)


def ends(flags):
    where = np.nonzero(flags)[0]
    return (int(where[0]), int(where[-1]) + 1) if len(where) else None


def runs(flags, least=3):
    """[start, stop) stretches of True at least `least` long."""
    edges = np.flatnonzero(np.diff(np.concatenate([[0], np.asarray(flags).astype(int), [0]])))
    return [(int(a), int(b)) for a, b in zip(edges[::2], edges[1::2]) if b - a >= least]


def shrink(mask, by=2):
    out = mask.copy()
    for _ in range(by):
        inner = np.zeros_like(out)
        inner[1:-1, 1:-1] = out[1:-1, 1:-1] & out[:-2, 1:-1] & out[2:, 1:-1] & out[1:-1, :-2] & out[1:-1, 2:]
        out = inner
    return out


def find_poster(a):
    """(page colour, poster box [x0, y0, x1, y1] or None)."""
    page = most_common(np.concatenate([a[:6, :6], a[:6, -6:], a[-6:, :6], a[-6:, -6:]]))
    other = away(a, page) > CLEAR
    columns, rows = other.mean(0), other.mean(1)
    if columns.max() < 0.2 or rows.max() < 0.1:
        return page, None
    x, y = ends(columns > 0.3 * columns.max()), ends(rows > 0.3 * rows.max())
    return page, [x[0], y[0], x[1], y[1]]


def groups(mask):
    """Connected groups on a CELL grid as (pixel mask, box), largest first."""
    h, w = mask.shape
    rows, cols = -(-h // CELL), -(-w // CELL)
    padded = np.zeros((rows * CELL, cols * CELL), bool)
    padded[:h, :w] = mask
    on = padded.reshape(rows, CELL, cols, CELL).sum((1, 3)) >= 3
    label, out = np.zeros((rows, cols), int), []
    for start in zip(*np.nonzero(on)):
        if label[start]:
            continue
        number, stack = len(out) + 1, [start]
        label[start] = number
        while stack:
            r, c = stack.pop()
            for rr in range(max(0, r - 1), min(rows, r + 2)):
                for cc in range(max(0, c - 1), min(cols, c + 2)):
                    if on[rr, cc] and not label[rr, cc]:
                        label[rr, cc] = number
                        stack.append((rr, cc))
        out.append(number)
    found = []
    for number in out:
        part = mask & np.kron(label == number, np.ones((CELL, CELL), bool))[:h, :w]
        y, x = ends(part.any(1)), ends(part.any(0))
        found.append((part, [x[0], y[0], x[1], y[1]]))
    return sorted(found, key=lambda g: -int(g[0].sum()))


def even(p, mask):
    """(most common colour, largest difference from it) inside the mask, away from its edges."""
    inner = shrink(mask)
    if inner.sum() < 50:
        return None, None
    colour = most_common(p[inner])
    return list(colour), int(away(p[inner], colour).max())


def poster_ground(p):
    """Middle colour of a frame just inside the poster edge: the ground also when it is shaded and a letter colour is more common."""
    a, b = 3, max(6, p.shape[1] // 40)
    frame = [p[a:b, a:-a], p[-b:-a, a:-a], p[a:-a, a:b], p[a:-a, -b:-a]]
    return [int(v) for v in np.median(np.concatenate([f.reshape(-1, 3) for f in frame]), axis=0)]


def read_letters(p):
    """Facts about the poster picture p (int array)."""
    h, w = p.shape[:2]
    base = poster_ground(p)
    ink = away(p, base) > 60
    light, dark = ink & (p.min(-1) > 150), ink & (p.max(-1) < 70)
    fact = {"poster_colour": list(base), "parts": None}
    ground = shrink(~light & ~dark, 3)                      # 3 px off every letter edge
    fact["poster_even"] = int(away(p[ground], base).max()) if ground.any() else None
    big = [g for g in groups(ink) if g[1][3] - g[1][1] >= BIG * h]
    fact["big_parts"] = [[round(b[0] / w, 4), round(b[1] / h, 4), round(b[2] / w, 4), round(b[3] / h, 4)] for _, b in big]
    fact["ink_boxes_px"] = [b for _, b in big]
    if not big:
        return fact
    letters = np.logical_or.reduce([m for m, _ in big])
    fact["light"], fact["dark"] = even(p, letters & light), even(p, letters & dark)
    fact["light_share"], fact["dark_share"] = (round(float((letters & m).mean()), 4) for m in (light, dark))
    if (letters & dark).any():
        x, y = ends((letters & dark).any(0)), ends((letters & dark).any(1))
        fact["dark_box_px"] = [x[0], y[0], x[1], y[1]]
    right = [g for g in big if g[1][2] >= w - 2]
    left = sorted((g for g in big if g[1][2] < w - 2), key=lambda g: g[1][1])
    if len(right) != 1 or len(left) != 2 or left[0][1][3] >= left[1][1][1] or left[1][1][2] >= right[0][1][0] + 1:
        return fact
    (dot, db), (body, jb), (m, mb) = left[0], left[1], right[0]
    parts = {}
    # j: stem limits from the rows between its top and the bottom of the m, hook from the rest
    span = range(jb[1] + int(.1 * h), max(jb[1] + int(.1 * h) + 1, mb[3] - int(.05 * h)))
    sides = [ends(body[y]) for y in span if y < h and body[y].any()]
    if not sides:
        return fact
    jl, jr = (float(np.median([s[i] for s in sides])) for i in (0, 1))
    # m: the stretches just above its bottom are the stems
    feet = [runs(m[y], 4) for y in range(mb[3] - int(.12 * h), mb[3] - int(.02 * h))]
    count = Counter(map(len, feet)).most_common(1)[0][0]
    parts["m_feet"] = count
    if count < 2:
        return fact
    stems = [[float(np.median([f[i][k] for f in feet if len(f) == count])) for k in (0, 1)] for i in range(count)]
    (al, ar), (bl, br) = stems[:2]
    first = lambda mask: np.where(mask.any(0), mask.argmax(0), h)
    last = lambda mask: np.where(mask.any(0), h - 1 - mask[::-1].argmax(0), -1)
    top, bottom, col = first(m), last(m), lambda a, b: slice(int(a), max(int(a) + 1, int(b)))
    stem_top = float(np.median(top[col(al + 2, ar - 2)][:max(1, int(.8 * (ar - al)))]))
    flat = lambda line: int(line.max() - line.min())
    arch1, arch2 = int(top[col(ar, bl)].min()), int(top[col(br, w)].min()) if br < w - 3 else None
    parts.update(
        j_stem=[jl / w, jr / w], j_top=jb[1] / h, j_bottom=jb[3] / h, j_left_px=jb[0],
        j_edge_height=float(body[:, :2].any(1).sum()) / h,
        dot=[db[0] / w, db[1] / h, db[2] / w, db[3] / h], dot_px=[db[2] - db[0], db[3] - db[1]],
        dot_fill=float(dot[db[1]:db[3], db[0]:db[2]].mean()),
        m_stems=[[a / w, b / w] for a, b in stems], m_left=mb[0] / w, m_top=mb[1] / h, m_bottom=mb[3] / h,
        m_stem_top=stem_top / h, m_arch1_top=arch1 / h, m_arch2_top=None if arch2 is None else arch2 / h,
        m_stem_top_flat_px=flat(top[col(al + 2, al + .85 * (ar - al))]),
        m_feet_flat_px=[flat(bottom[col(a + 2, b - 2)]) for a, b in stems[:2]],
        m_edge=[v / h for v in (ends(m[:, -3:].all(1)) or (0, 0))],
        gap_red=not bool(ink[jb[1]:mb[3], int(jr) + 2:int(al) - 2].any()),
        counter_red=not bool(ink[int(mb[1] + .55 * (mb[3] - mb[1])):mb[3], int(ar) + 2:int(bl) - 2].any()))
    # where the black letter shows
    solid = dark & letters
    jw, aw = jr - jl, ar - al
    lines = lambda mask, l, width, at: [runs(mask[:, int(l + f * width)]) for f in at]
    parts["dark_in_j"] = [[[a / h, b / h] for a, b in r] for r in lines(solid & body, jl, jw, (.6, .7, .8, .9))]
    parts["dark_in_m"] = [[[a / h, b / h] for a, b in r] for r in lines(solid & m, al, aw, (.1, .3, .5, .7))]
    parts["light_between"] = {
        "j": [bool(light[r[0][1]:r[1][0], int(jl + f * jw)].mean() > .9) for f, r in zip((.6, .7, .8, .9), lines(solid & body, jl, jw, (.6, .7, .8, .9))) if len(r) == 2],
        "m": [all(bool(light[r[i][1]:r[i + 1][0], int(al + f * aw)].mean() > .9) for i in (0, 1)) for f, r in zip((.1, .3, .5, .7), lines(solid & m, al, aw, (.1, .3, .5, .7))) if len(r) == 3]}
    inside = (solid & body)[:, int(jl):int(jr)]
    parts["dark_from_j_left"] = float(ends(inside.any(0))[0] / jw) if inside.any() else None
    foot = int(np.median(bottom[col(al + 2, ar - 2)])) - 2
    parts["foot_left_dark"] = float(solid[foot, int(al) + 2:int(al + .4 * aw)].mean())
    parts["foot_right_light"] = float(light[foot, int(al + .85 * aw):int(ar) - 2].mean())
    bow = m[:, int(ar):int(bl)] & (light | dark)[:, int(ar):int(bl)]
    black, half = solid[:, int(ar):int(bl)] & bow, bow.shape[1] // 2
    share = lambda part: float(black[:, part].sum() / max(1, bow[:, part].sum()))
    parts.update(arch1_dark_share=share(slice(None)), arch1_left_dark=share(slice(0, half)), arch1_right_dark=share(slice(half, None)))
    parts["dark_px_elsewhere"] = {
        "dot": int(shrink(solid & dot, 1).sum()), "hook": int(shrink(solid & body, 1)[int((parts["m_bottom"] + .03) * h):].sum()),
        "m_middle_stem": int(shrink(solid & m, 1)[:, int(bl) + 2:int(br)].sum()), "m_second_arch": int(shrink(solid & m, 1)[:, int(br):].sum())}
    rounded = lambda v: round(v, 4) if isinstance(v, float) else [rounded(x) for x in v] if isinstance(v, (list, tuple)) else {k: rounded(x) for k, x in v.items()} if isinstance(v, dict) else v
    fact["parts"] = rounded(parts)
    return fact


def read_picture(image, letters=False):
    """All picture facts of one page image (already cut to what a person can reach)."""
    a = np.asarray(image.convert("RGB")).astype(int)
    page, box = find_poster(a)
    fact = {"size": list(image.size), "page_colour": list(page), "poster": box}
    if not box:
        return fact
    x0, y0, x1, y1 = box
    outside = np.ones(a.shape[:2], bool)
    outside[max(0, y0 - 2):y1 + 2, max(0, x0 - 2):x1 + 2] = False
    fact["outside_px"] = int(outside.sum())
    fact["outside_worst"] = int(away(a[outside], page).max()) if outside.any() else 0
    p = a[y0:y1, x0:x1]
    h, w = p.shape[:2]
    red = poster_ground(p)
    corner = max(4, w // 120)
    fact["corners_filled"] = [bool((away(c, page) > CLEAR)[1:-1, 1:-1].all())       # 1 px spared for a poster edge between two pixels
                              for c in (p[:corner, :corner], p[:corner, -corner:], p[-corner:, :corner], p[-corner:, -corner:])]
    # a border would make the outer ring differ from the pixels a little further in, all along a side
    side = lambda outer, inner: round(float((abs(outer - inner).max(-1) > 24).mean()), 4)
    fact["ring_differs"] = [side(p[2], p[14]), side(p[-3], p[-15]), side(p[:, 2], p[:, 14]), side(p[:, -3], p[:, -15])]
    fact["ring_poster_share"] = [round(float((away(line, red) <= 24).mean()), 4) for line in (p[2], p[-3], p[:, 2], p[:, -3])]
    fact["poster_colour"] = list(red)
    if letters:
        fact["letters"] = read_letters(p)
    return fact
