"""Case-265: read the winter papercut from a screenshot (pixels only, no selectors, no page code).

read(rgb) finds the page colour, the papercut on it, the borders of its paper layers (rays from the middle, stopped by the first tree, moon
or deer in front), the flat colour of every layer, the white shapes (two trees, moon, deer), the two dark trees and the snow dots.
A part that does not look as expected is missing in the result, and its conditions then stay with the Judge.
Lengths are px of the given picture; W and H are the width and height of the papercut.
Written 2026-12-28 before any case-265 model output existed; GT was used only to check the reading.
"""
import colorsys

import numpy as np

JUMP = 24            # a border between two papers: the colour changes by this much within three px


def hsv(c):
    h, s, v = colorsys.rgb_to_hsv(*(float(x) / 255 for x in c))
    return h * 360, s, v


def light(c):
    return float(.299 * c[0] + .587 * c[1] + .114 * c[2])


def near(a, c, tol):
    return np.abs(a - np.asarray(c)).max(-1) <= tol


def ints(c):
    return [int(round(float(v))) for v in c]


def common(px):
    """Most common colour of a list of pixels, its share, and nothing for an empty list."""
    if len(px) == 0:
        return None, 0.0
    code = px[:, 0].astype(np.int64) * 65536 + px[:, 1] * 256 + px[:, 2]
    values, counts = np.unique(code, return_counts=True)
    b = int(values[counts.argmax()])
    c = np.array([b >> 16, b >> 8 & 255, b & 255])
    return c, float((np.abs(px - c).max(-1) <= 3).mean())


def shapes(mask, least):
    """Connected shapes (8-neighbour) with at least `least` px: box, area and row spans, largest first."""
    parent, data, old = [], [], []

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    padded = np.zeros((mask.shape[0], mask.shape[1] + 2), np.int8)
    padded[:, 1:-1] = mask
    step = np.diff(padded, axis=1)
    for y in range(mask.shape[0]):
        if not mask[y].any():
            old = []
            continue
        row, k = [], 0
        for s, e in zip(np.flatnonzero(step[y] == 1).tolist(), np.flatnonzero(step[y] == -1).tolist()):
            me = len(parent)
            parent.append(me)
            data.append((y, s, e))
            while k < len(old) and old[k][1] < s:
                k += 1
            j = k
            while j < len(old) and old[j][0] <= e:
                a, b = root(old[j][2]), root(me)
                if a != b:
                    parent[max(a, b)] = min(a, b)
                j += 1
            row.append((s, e, me))
        old = row
    groups = {}
    for i, d in enumerate(data):
        groups.setdefault(root(i), []).append(d)
    out = []
    for spans in groups.values():
        v = np.array(spans)
        area = int((v[:, 2] - v[:, 1]).sum())
        if area >= least:
            out.append({"box": [int(v[:, 1].min()), int(v[:, 0].min()), int(v[:, 2].max()), int(v[:, 0].max()) + 1], "area": area, "spans": v})
    return sorted(out, key=lambda s: -s["area"])


def paper(a, small=False):
    """Page colour from the left and right edge, and the box of the one large thing on the page. On a small page the papercut may be cut off
    by two opposite edges; then the other two edges give the page colour."""
    h, w = a.shape[:2]
    m = max(2, w // 120)
    edge = np.concatenate([a[:, :m].reshape(-1, 3), a[:, -m:].reshape(-1, 3)])
    page, share = common(edge)
    if share < .9 and small:
        page, share = common(np.concatenate([a[:m].reshape(-1, 3), a[-m:].reshape(-1, 3)]))
    if share < .9:
        return None
    found = shapes(~near(a, page, 9), h * w // 4000)
    if not found:
        return {"page": ints(page), "box": None}
    big = found[0]
    x0, y0, x1, y1 = big["box"]
    out = np.ones((h, w), bool)
    out[max(0, y0 - 1):y1 + 1, max(0, x0 - 1):x1 + 1] = False
    rest = a[out]
    v = big["spans"]
    left = v[v[:, 1] <= x0 + max(1, (x1 - x0) // 400)][:, 0]
    right = v[v[:, 2] >= x1 - max(1, (x1 - x0) // 400)][:, 0]
    return {"page": ints(page), "box": big["box"], "fill": big["area"] / ((x1 - x0) * (y1 - y0)), "others": sum(s["area"] for s in found[1:]),
            "page_worst": int(np.abs(rest - page).max()) if len(rest) else 0, "left_at": float((left.mean() - y0) / (y1 - y0)), "right_at": float((right.mean() - y0) / (y1 - y0))}


def rays(a, p):
    """For every third degree: radii of the borders met from outside to the middle, until something lighter stands in the way."""
    x0, y0, x1, y1 = p["box"]
    cx, cy, reach = (x0 + x1) / 2, (y0 + y1) / 2, int(np.hypot(x1 - x0, y1 - y0) / 2) + 2
    page, out = np.array(p["page"]), {}
    for deg in range(0, 360, 3):
        t = np.radians(deg)
        r = np.arange(reach, 0, -1)
        xs, ys = np.round(cx + r * np.cos(t)).astype(int), np.round(cy - r * np.sin(t)).astype(int)
        ok = (xs >= 0) & (xs < a.shape[1]) & (ys >= 0) & (ys < a.shape[0])
        r, line = r[ok], a[ys[ok], xs[ok]].astype(int)
        inside = np.flatnonzero(np.abs(line - page).max(-1) > 9)
        if not len(inside):
            continue
        i = int(inside[0])
        if line[min(i + 3, len(line) - 1)].min() >= 200:        # a white tree stands right at the edge
            continue
        cuts, colours, last = [i], [], i
        k, end = i + 4, len(line) - 3
        while k < end:
            d = line[k + 3] - line[k]
            if d.max() >= JUMP:                       # a tree, the moon, the deer or a snow dot
                break
            if d.min() <= -JUMP:
                edge = k + int(np.abs(np.diff(line[k:k + 4], axis=0)).max(-1).argmax()) + 1
                colours.append(line[last + 3:edge - 1])
                cuts.append(edge)
                last, k = edge, edge + 3
                continue
            k += 1
        colours.append(line[last + 3:k])
        out[deg] = {"r": [int(r[c]) for c in cuts], "free_to": int(r[min(k, len(r) - 1)]), "colours": colours, "point": [(int(xs[ok][c]), int(ys[ok][c])) for c in cuts]}
    return out


def layers(a, p):
    """Borders and flat colours of the paper layers, from the rays that see exactly the usual number of borders."""
    all_rays = rays(a, p)
    x0, y0, x1, y1 = p["box"]
    W, H = x1 - x0, y1 - y0
    top = [all_rays[d]["r"] for d in range(60, 121, 3) if d in all_rays and all_rays[d]["free_to"] < .32 * H]
    if len(top) < 12:
        return None
    counts = [len(r) for r in top]
    n = max(set(counts), key=counts.count)
    out = {"count": n, "count_share": counts.count(n) / len(counts), "rays": len(top)}
    if n != 4 or out["count_share"] < .9:
        return out
    full = {d: v for d, v in all_rays.items() if len(v["r"]) == 4}
    flat, dark, reach = [], [], []
    for k in range(4):
        px = np.concatenate([v["colours"][k] for v in full.values() if len(v["colours"][k])])
        flat.append(common(px)[0])
    # shadow inside each border: how much darker right behind it, and how far until the flat colour is reached
    for k in range(4):
        drop, far = [], []
        for d, v in full.items():
            c = v["colours"][k]
            if len(c) >= 6:
                gap = np.abs(c - flat[k]).max(-1)
                drop.append(light(flat[k]) - light(c[0]))
                hit = np.flatnonzero(gap <= 3)
                if len(hit):
                    far.append(int(hit[0]) + 3)
        dark.append(float(np.median(drop)) if drop else 0.0)
        reach.append(float(np.median(far)) if len(far) >= 3 else None)
    up = [v for d, v in full.items() if 87 <= d <= 93]
    rims = [float(np.median([v["r"][k] - v["r"][k + 1] for v in up])) / H for k in range(3)] if up else None
    first = {}
    for name, degs in {"upper_left": range(141, 172, 3), "right": (354, 357, 0, 3, 6), "lower_right": range(318, 343, 3), "upper_right": range(48, 73, 3)}.items():
        v = [all_rays[d]["r"][0] - all_rays[d]["r"][1] for d in degs if d in all_rays and len(all_rays[d]["r"]) >= 2]
        first[name] = float(np.median(v)) if len(v) >= 3 else None
    # the innermost layer: an ellipse with level axes through its visible border
    pts = np.array([v["point"][3] for v in full.values()], float)
    inner = None
    spread = [any(lo <= d < lo + 45 for d in full) for lo in range(0, 360, 45)]
    if len(pts) >= 20 and sum(spread) >= 4:
        x, y = (pts[:, 0] - x0) / W - .5, (pts[:, 1] - y0) / H - .5
        def ellipse(use):
            A, B, C, D = np.linalg.lstsq(np.c_[x * x, y * y, x, y][use], np.ones(len(x))[use], rcond=None)[0]
            if A <= 0 or B <= 0:
                return None
            mx, my = -C / 2 / A, -D / 2 / B
            f = 1 + A * mx * mx + B * my * my
            rx, ry = (f / A) ** .5, (f / B) ** .5
            return mx, my, rx, ry, np.abs(np.hypot((x - mx) / rx, (y - my) / ry) - 1)
        # On some rays the shadow of a dark tree looks like the border: take the ellipse that most points agree on.
        draw, best = np.random.default_rng(265), None
        for _ in range(300):
            e = ellipse(draw.choice(len(x), 6, replace=False))
            if e and (best is None or (e[4] <= .01).sum() > best.sum()):
                best = e[4] <= .01
        e = ellipse(best) if best is not None and best.mean() >= .8 else None
        if e:
            mx, my, rx, ry, off = e
            off, x = off[best], x[best]
            inner = {"middle": [float(mx) + .5, float(my) + .5], "width": float(2 * rx), "height": float(2 * ry), "off": float(np.percentile(off, 95)), "points": len(x), "eighths_seen": sum(spread)}
    out.update(flat=[ints(c) for c in flat], shadow_drop=dark, shadow_reach=[None if r is None else r / H for r in reach], top_rims=rims, first_rim=first, inner=inner,
               nested=len(full) / len(all_rays), full_rays=sorted(full))
    return out


def round_shape(s):
    """Circle through the right half of a shape (the left of the moon is covered): middle, radius, misfit, filled share."""
    v = s["spans"]
    ys = np.unique(v[:, 0])
    right = np.array([v[v[:, 0] == y][:, 2].max() for y in ys], float)
    keep = right >= np.percentile(right, 35)
    x, y = right[keep], ys[keep] + .5
    sol, *_ = np.linalg.lstsq(np.c_[x, y, np.ones(len(x))], x * x + y * y, rcond=None)
    cx, cy = sol[0] / 2, sol[1] / 2
    r = float(max(sol[2] + cx * cx + cy * cy, 0) ** .5)
    if r < 3:
        return None
    off = float(np.percentile(np.abs(np.hypot(x - cx, y - cy) - r), 95) / r)
    x0, y0, x1, y1 = s["box"]
    outside = max(cx - r - x0, y0 * -1 + cy - r, x1 - cx - r, y1 - cy - r) / r
    return {"middle": [float(cx), float(cy)], "r": r, "off": off, "filled": s["area"] / (np.pi * r * r), "sticks_out": float(outside), "height_fit": (y1 - y0) / 2 / r}


def white_shapes(a, p):
    """Left tree, right tree, moon and deer among the white shapes of the papercut."""
    x0, y0, x1, y1 = p["box"]
    W, H = x1 - x0, y1 - y0
    crop = a[y0:y1, x0:x1]
    page_like = near(crop, p["page"], 9)
    white = (crop.min(-1) >= 225) & ~page_like
    found = shapes(white, W * H // 1500)
    out = {"moon": None, "left": None, "right": None, "deer": None, "rounds": 0}
    rest = []
    for s in found:
        c = round_shape(s)
        if c and c["off"] <= .03 and .6 <= c["filled"] <= 1.08 and c["sticks_out"] <= .06 and c["height_fit"] >= .93:
            out["rounds"] += 1
            if out["moon"] is None:
                out["moon"] = {**c, "box": s["box"], "colour": ints(np.median(a_colours(crop, s), axis=0))}
        else:
            rest.append(s)
    big = [s for s in rest if s["box"][3] - s["box"][1] >= .3 * H]
    left = [s for s in big if s["box"][0] <= .16 * W and s["box"][2] <= .5 * W]
    right = [s for s in big if s["box"][2] >= .84 * W and s["box"][0] >= .5 * W]
    middle = [s for s in big if .16 * W < s["box"][0] and s["box"][2] < .84 * W]
    for name, group in (("left", left), ("right", right), ("deer", middle)):
        if len(group) == 1:
            s = group[0]
            tip = s["box"][1]
            if name != "deer":          # loose bits above the tree belong to its tip
                for q in shapes(white, 6):
                    b = q["box"]
                    if q["area"] < .02 * s["area"] and s["box"][0] < (b[0] + b[2]) / 2 < s["box"][2] and b[3] <= s["box"][1] + .06 * H and b[1] >= s["box"][1] - .12 * H:
                        tip = min(tip, b[1])
            colours = a_colours(crop, s)
            out[name] = {"box": [s["box"][0], tip, s["box"][2], s["box"][3]], "area": s["area"], "colour": ints(np.median(colours, axis=0)), "spans": s["spans"]}
    out["big"] = len(big)
    return out


def a_colours(crop, s):
    v = s["spans"]
    return np.concatenate([crop[y, b:e] for y, b, e in v[::3]])


def dark_trees(a, p, lay, white):
    """The two trees in front of the sky: one more flat colour, in two groups left and right."""
    x0, y0, x1, y1 = p["box"]
    W, H = x1 - x0, y1 - y0
    crop = a[y0:y1, x0:x1].astype(int)
    zone = np.zeros((H, W), bool)
    zone[int(.12 * H):int(.9 * H), int(.12 * W):int(.88 * W)] = True
    used = np.zeros((H, W), bool)
    for c in lay["flat"]:
        used |= near(crop, c, 5)
    pool = crop[zone & ~used & (crop.min(-1) < 200)]
    colour, share = common(pool)
    if colour is None or share < .25:
        return None
    mask = near(crop, colour, 3)
    if mask.mean() < .03:
        return None
    parts = [s for s in shapes(mask, W * H // 2500)]
    if not parts:
        return None
    # two groups: cut at the widest empty stretch of columns, or around the deer
    cover = np.zeros(W, bool)
    for s in parts:
        cover[s["box"][0]:s["box"][2]] = True
    seen = np.flatnonzero(cover)
    holes = [(int(a0) + 1, int(b0)) for a0, b0 in zip(seen, seen[1:]) if b0 - a0 > 1]
    out = {"colour": ints(colour), "groups": []}
    if not holes:
        return out
    cut = max(holes, key=lambda h: h[1] - h[0])
    if cut[1] - cut[0] < .03 * W:
        return out
    for side in (0, 1):
        g = [s for s in parts if ((s["box"][0] + s["box"][2]) / 2 > cut[0]) == bool(side)]
        b = np.array([s["box"] for s in g])
        box = [int(b[:, 0].min()), int(b[:, 1].min()), int(b[:, 2].max()), int(b[:, 3].max())]
        out["groups"].append({"box": box, "area": sum(s["area"] for s in g)})
    return out


def snow(a, p, lay):
    """Small light dots inside the innermost layer: size, strength and how white they are."""
    e = lay.get("inner")
    if not e:
        return None
    x0, y0, x1, y1 = p["box"]
    W, H = x1 - x0, y1 - y0
    crop = a[y0:y1, x0:x1].astype(int)
    yy, xx = np.mgrid[0:H, 0:W]
    zone = np.hypot((xx / W - e["middle"][0]) / (e["width"] / 2), (yy / H - e["middle"][1]) / (e["height"] / 2)) <= .97
    sky = np.array(lay["flat"][3])
    lift = (crop - sky).min(-1)
    dots = []
    for s in shapes(zone & (lift >= 22), 5):
        b = s["box"]
        w, h = b[2] - b[0], b[3] - b[1]
        if max(w, h) > .03 * W:
            continue
        ring = crop[max(0, b[1] - 3):b[3] + 3, max(0, b[0] - 3):b[2] + 3]
        rim = np.concatenate([ring[0], ring[-1], ring[:, 0], ring[:, -1]])
        if np.abs(rim - sky).max(-1).max() > 22:             # next to a tree, the moon or the deer
            continue
        px = a_colours(crop, s)
        top = px[light_of(px).argmax()]
        part = (top - sky) / (255 - sky)
        dots.append({"box": b, "size": max(w, h) / W, "share": float(part.mean()), "tint": float(part.max() - part.min()), "square": w / h, "fill": s["area"] / (w * h)})
    return dots


def light_of(px):
    return px @ np.array([.299, .587, .114])


def read(rgb, full=True, small=False):
    a = rgb.astype(int)
    p = paper(a, small)
    out = {"size": [a.shape[1], a.shape[0]], "paper": p, "layers": None, "white": None, "dark": None, "snow": None}
    if not p or not p["box"] or p["fill"] < .5:
        return out
    out["white"] = white_shapes(a, p)
    if full:
        out["layers"] = layers(a, p)
        if out["layers"] and "flat" in out["layers"]:
            out["dark"] = dark_trees(a, p, out["layers"], out["white"])
            out["snow"] = snow(a, p, out["layers"])
            d = out["white"]["deer"]
            if d:       # the lowest point of the deer against the border of the second layer below it
                x0, y0, x1, y1 = p["box"]
                low = d["spans"][d["spans"][:, 0] >= d["box"][3] - .06 * (y1 - y0)]
                gaps = []
                for x in np.unique(np.concatenate([low[:, 1], low[:, 2] - 1])):
                    foot = int(low[(low[:, 1] <= x) & (low[:, 2] > x)][:, 0].max())
                    line = a[y0 + foot + 2:y1, x0 + x]
                    hit = np.flatnonzero(near(line, out["layers"]["flat"][0], 12) | (np.abs(line - np.array(out["layers"]["flat"][0])).max(-1) <= 60) & (line[:, 2] > out["layers"]["flat"][1][2] + 20))
                    if len(hit):
                        gaps.append(int(hit[0]) + 2)
                out["feet_to_border"] = [min(gaps) / (y1 - y0), float(np.median(gaps)) / (y1 - y0)] if gaps else None
    for k in ("left", "right", "deer"):
        if out["white"].get(k):
            out["white"][k].pop("spans")
    return out
