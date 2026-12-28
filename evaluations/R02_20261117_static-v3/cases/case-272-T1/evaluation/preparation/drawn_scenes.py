"""Case-272: the haunted house drawn from scratch with PIL, for testing the picture reader without a browser and without GT.

scene() draws the same content as input.json describes with its own shapes, colours and slightly other proportions; every keyword changes one fact.
Coordinates: vmin, x from the page centre, y upwards from the page bottom. Written 2026-12-28; no model output is read.
"""
import functools

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = dict(
    sky="normal", stars=True, clouds="normal", moon=(20.0, 15.0, 10.0), moon_colour=(252, 252, 252), moon_shade=True, moon_squash=1.0, moon_side="left", glow="normal",
    hill_top=9.8, hill_wide=False, black=(0, 0, 0), front_curve=0.0, front_ends=(-29.5, 8.0), front_tip=(-7.4, 50.0), high_ends=(-20.0, 13.5), high_tip=(-6.7, 93.5), high_bend=.27,
    right_ends=(6.2, 26.4), right_tip=(17.6, 53.6), right_bend=.26, gap=.7, taper=1.0, door=(-15.2, -.8, 18.4), door_slope=.09, lamp=(255, 168, 50), lamp_door=None, figure=(126, 80, 26), giant=.86, witch_feet=.2,
    right_window=(12.4, 21.6, 32.0, 18.0), high_window=(-10.4, -4.5, 66.3, 55.5), round_window=(-8.4, 39.0, 3.4), round_lit=False, round_flat=False,
    pole_x=(-50.5, -45.6), pole_top=62.6, arms=2, arm_slope=-.25, knobs=(-4.4, -2.5, 2.5, 4.4), wires=5, sag=5.0, wires_left=5, wires_reach=True, bats=((-40.0, .85, 0), (-37.0, 1.05, 0), (-34.0, .7, 2.2)),
    left_boards=(-37.8, -33.0, -29.8, -27.8), right_boards=(29.6, 31.9, 34.3, 36.8), left_end=-40.6, level_tops=False, rails=2, overhang=True, fence_high=1.0, pumpkin=2, pumpkin_size=3.4, pumpkin_face=(16, 18, 70),
    tomb=True, tomb_high=7.6, tomb_tilt=22, tomb_text="RIP", tomb_colour=(66, 28, 92), balcony=True, balcony_side=1, balcony_y=57.6, bars=5, balcony_slope=-.1, bar_lean=.3, lower_rail=1.9,
    cat=True, cat_eyes=(248, 248, 248), cat_high=6.6, chimney="right", pipe=True, monster=True, monster_eyes=((236, 150, 30), .62, .9), mouth=(74, 4, 8), mouth_wide=2.1, tongue=(204, 28, 44), spot=True, shift=0.0, zoom=1.0)


def curve(a, b, bend, n=40):
    """From a to b; bend > 0 pulls the middle towards the axis of the roof and down: a slope that bends inwards."""
    t = np.linspace(0, 1, n)
    x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
    return list(zip(x + bend * (b[0] - a[0]) * 4 * t * (1 - t), y))


@functools.lru_cache(maxsize=8)
def background(width, height, scale, kind, stars, clouds, moon, moon_colour, moon_shade, moon_squash, moon_side, glow):
    """Sky, clouds, stars and moon as float pixels."""
    yy, xx = np.mgrid[:height * scale, :width * scale].astype(np.float32)
    h, w = yy.shape
    v = min(h, w) / 100
    # ---- sky
    t = np.clip(yy / h, 0, 1)[..., None]
    top, mid, low = np.array([7, 3, 9.]), np.array([64, 11, 68.]), np.array([70, 14, 72.])
    if kind == "flat":
        sky = np.ones((h, w, 3)) * np.array([50, 12, 60.])
    elif kind == "bright_top":
        sky = np.array([150, 130, 190.]) * (1 - t) + low * t
    else:
        sky = np.where(t < .5, top + (mid - top) * t * 2, mid + (low - mid) * (t - .5) * 2)
    if kind == "bands":
        sky = np.where(t < .33, top, np.where(t < .66, mid * .6, low)) * np.ones((h, w, 3))
    blue = np.exp(-(((xx - w / 2) / (40 * v)) ** 2 + ((yy - h * .9) / (45 * v)) ** 2))[..., None]
    if kind not in ("no_blue", "flat"):
        sky = sky * (1 - .92 * blue) + np.array([30, 40, 128.]) * .92 * blue
    if kind == "green_middle":
        sky = sky * np.array([.2, 3.5, .5])
    corner = np.clip(((xx / w) * 1.15 - (yy / h) * .6 - .25) / .75, 0, 1)[..., None]
    if kind not in ("flat", "bright_corner"):
        sky = sky * (1 - .97 * corner)
    if kind == "bright_corner":
        sky = sky + np.array([150, 40, 170.]) * corner ** 3
    if clouds:
        rng = np.random.default_rng(5)
        cloud = np.zeros((h, w))
        end = {"normal": .78, "to_edge": 1.05, "left_only": .3, "middle": .78, "white": .78}[clouds]
        base = .5 if clouds == "middle" else .045
        for x in np.arange(-.02, end, .045):
            cloud = np.maximum(cloud, np.exp(-(((xx - x * w) / (.05 * w)) ** 2 + ((yy - (base + .02 * rng.random()) * h) / (6.5 * v)) ** 2)))
        col = np.array([112, 106, 114.]) if clouds != "white" else np.array([255.] * 3)
        sky = sky * (1 - .85 * cloud[..., None]) + col * .85 * cloud[..., None]
    if stars:
        rng = np.random.default_rng(9)
        for x, y in zip(rng.random(170) * (w - 8) + 4, rng.random(170) * (h - 8) + 4):
            x, y = int(x), int(y)
            sky[y:y + scale, x:x + scale] += 34
    mx, my, mr = (q * v for q in moon)
    mx, my = mx + mr, my + mr
    if moon_side == "right":
        mx = w - mx
    d = np.hypot((xx - mx) / moon_squash, yy - my) / mr
    if glow == "normal":
        g = np.exp(-np.clip(d - 1, 0, None) / .42)[..., None]
        sky = sky * (1 - .8 * g) + np.array([112, 150, 172.]) * .8 * g
    elif glow == "yellow":
        g = np.exp(-np.clip(d - 1, 0, None) / .42)[..., None]
        sky = sky * (1 - .8 * g) + np.array([200, 170, 60.]) * .8 * g
    elif glow == "thin":
        sky = np.where((d < 1.045)[..., None], np.array([112, 150, 172.]), sky)
    disc = np.clip((1 - d) * mr + .5, 0, 1)[..., None]
    face = np.ones((h, w, 3)) * np.array(moon_colour, float)
    if moon_shade:
        s = {"left": 1, "right": -1}[moon_shade if isinstance(moon_shade, str) else "left"]
        face -= 34 * np.clip((-(xx - mx) * s / mr - .35) / .4, 0, 1)[..., None]
    return np.clip(sky * (1 - disc) + face * disc, 0, 255)


def scene(width=1280, height=900, scale=2, **change):
    o = {**BASE, **change}
    ss = 2 * scale                               # drawn twice as large, then reduced
    W, H = width * ss, height * ss
    u = min(W, H) / 100
    k = u * o["zoom"]
    pt = lambda x, y: (W / 2 + (x + o["shift"]) * k, H - y * k)
    names = ("sky", "stars", "clouds", "moon", "moon_colour", "moon_shade", "moon_squash", "moon_side", "glow")
    sky = background(width, height, scale, *(o[n] for n in names))
    h, w = sky.shape[:2]
    # ---- black shapes
    ink = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(ink)
    poly = lambda pts, v=255: dr.polygon([pt(*q) for q in pts], fill=v)

    def bar(a, b, th, v=255):
        (x0, y0), (x1, y1) = a, b
        n = max(1e-6, float(np.hypot(x1 - x0, y1 - y0)))
        dx, dy = -(y1 - y0) / n * th / 2, (x1 - x0) / n * th / 2
        poly([(x0 + dx, y0 + dy), (x1 + dx, y1 + dy), (x1 - dx, y1 - dy), (x0 - dx, y0 - dy)], v)

    def disk(x, y, r, v=255, ry=None):
        (a, b), (c, d) = pt(x - r, y + (ry or r)), pt(x + r, y - (ry or r))
        dr.ellipse([a, b, c, d], fill=v)
    top_ = o["hill_top"]
    arc = lambda x, c, low, r: low + np.sqrt(max(0, r * r - (x - c) ** 2)) if abs(x - c) < r else -99
    ground = lambda x: top_ - 9.8 + max(arc(x, 0, -42.5, 50), arc(x, -32, -31.2, 40.6), arc(x, 32, -30.8, 40.6))       # one low hill with a small mound at each side
    if o["hill_wide"]:
        poly([(-120, 0), (-120, 5), (0, top_), (120, 5), (120, 0)])
    else:
        xs = np.linspace(-64, 64, 300)
        poly([(x, max(-3, ground(x))) for x in xs] + [(64, -4), (-64, -4)])
    # high tower behind
    ta = o["taper"]
    hx = (-13.6, 2.2)
    poly([(hx[0], 68.4), (hx[1], 68.4), (hx[1] + 2.6 * ta, 30), (hx[0] - 5.6 * ta, 30)])
    # wires, box, post
    slope = o["arm_slope"]
    px = lambda y: o["pole_x"][0] + (o["pole_x"][1] - o["pole_x"][0]) * (y - 5.5) / (62.5 - 5.5)
    ay = (57.2, 54.0, 50.8)[:o["arms"]] if o["pole_top"] > 58 else (o["pole_top"] - 5, o["pole_top"] - 8)
    box = (-17.0, 56.0)
    bar((box[0] - .9, box[1]), (box[0] + .9, box[1] - .3), 3.4)
    for i in range(o["wires"]):
        s = (px(ay[0]) + 4.6, ay[0] - 1.3 - .95 * i)
        e = (box[0] - .8, box[1] + 1.2 - .5 * i)
        q = np.linspace(0, 1, 40)
        pts = [(s[0] + (e[0] - s[0]) * t, s[1] + (e[1] - s[1]) * t - o["sag"] * 4 * t * (1 - t)) for t in q]
        for a, b in zip(pts, pts[1:]):
            bar(a, b, .2)
    for i in range(o["wires_left"]):
        s = (px(ay[-1]) - 4.6 + 1.1 * i, ay[-1] + .3)
        e = (-70.5 + .45 * i, -1.0)
        if not o["wires_reach"]:
            e = (s[0] + (e[0] - s[0]) * .5, s[1] + (e[1] - s[1]) * .5)
        bar(s, e, .2)
    pb, pt_ = o["pole_x"]
    lean = (pt_ - pb) / 57
    w2 = .95
    poly([(pb - w2, 5), (pb + w2, 5), (pb + lean * (o["pole_top"] - 5) + w2, o["pole_top"] - 1), (pb + lean * (o["pole_top"] - 5) - w2, o["pole_top"])])
    for y in ay:
        x = pb + lean * (y - 5)
        bar((x - 5.6, y - 5.6 * slope), (x + 5.6, y + 5.6 * slope), .62)
        for q in o["knobs"]:
            yk = y + q * slope
            bar((x + q, yk), (x + q, yk + 1.0), .3), disk(x + q, yk + 1.25, .5), disk(x + q, yk + 1.95, .42)
    for x, s, up in o["bats"]:
        t = (x - (px(57) + 4.6)) / (box[0] - .8 - px(57) - 4.6)
        y = ay[0] - 1.3 - .95 * 4 + (box[1] - .8 - ay[0] + 5.1) * t - o["sag"] * 4 * t * (1 - t) + up
        poly([(x - .35 * s, y), (x - 1.05 * s, y - 2.6 * s), (x - .8 * s, y - 3.6 * s), (x - .3 * s, y - 3.4 * s), (x + .3 * s, y - 3.4 * s), (x + .8 * s, y - 3.6 * s), (x + 1.05 * s, y - 2.6 * s), (x + .35 * s, y)])
        poly([(x - .5 * s, y - 3.3 * s), (x - .55 * s, y - 4.2 * s), (x, y - 3.9 * s), (x + .55 * s, y - 4.2 * s), (x + .5 * s, y - 3.3 * s)])
    # chimney with its cap
    for side in {"right": (1,), "left": (-1,), None: ()}[o["chimney"]]:
        c = lambda x, y: (-6.7 + side * (x + 6.7), y)
        for a, b in (((2.0, 73.0), (4.6, 75.6)), ((4.6, 75.4), (5.6, 78.6)), ((5.6, 78.2), (5.8, 81.6))):
            bar(c(*a), c(*b), 1.9)
        poly([c(3.4, 82.2), c(8.2, 82.0), c(5.9, 86.0)])
    # right tower
    rx = (10.4, 22.2)
    gap = o["gap"]
    poly([(rx[0], 36.2), (rx[1], 36.2), (rx[1] + 5.2 * ta, 4), (rx[0] - 5.6 * ta, 4)])

    def roof(ends, tip, y, bend, v=255):
        poly(curve((ends[0], y), tip, bend) + curve(tip, (ends[1], y), 0)[:1] + curve((ends[1], y), tip, bend)[::-1], v)
    roof(o["right_ends"], o["right_tip"], 36.2 + gap, o["right_bend"])
    roof(o["high_ends"], o["high_tip"], 68.4 + gap, o["high_bend"])
    # balcony
    if o["balcony"]:
        s = o["balcony_side"]
        bx = (lambda x: x) if s > 0 else (lambda x: -11.4 - x)
        y0, sl = o["balcony_y"], o["balcony_slope"]
        n, ln = o["bars"], o["bar_lean"]
        bar((bx(2.0), y0 + 1 + .0), (bx(14.2), y0 + 1 + 12.2 * sl), 1.1), bar((bx(3.0), y0 - 8.4), (bx(14.2 - 9.4 * ln), y0 - 8.4 + 8 * sl), o["lower_rail"])
        for i in range(n):
            x = 5.0 + (8.9 * i / max(1, n - 1))
            bar((bx(x - 9.4 * ln), y0 - 8.4 + (x - 5) * sl), (bx(x + .5 * ln), y0 + 1.6 + (x - 3) * sl), .72)
        if o["cat"]:
            x, y, q = bx(12.4), y0 + 1.5 + 10.2 * sl, o["cat_high"] / 6.6
            disk(x, y + 1.7 * q, 1.75 * q, ry=2.0 * q), disk(x, y + 4.1 * q, 1.6 * q, ry=1.4 * q)
            poly([(x - 1.6 * q, y + 4 * q), (x - 1.7 * q, y + 6.6 * q), (x - .2 * q, y + 5.2 * q)]), poly([(x + 1.6 * q, y + 4 * q), (x + 1.7 * q, y + 6.6 * q), (x + .2 * q, y + 5.2 * q)])
    # front house: first a strip of sky around its roof, then roof and wall
    ends, tip = o["front_ends"], o["front_tip"]
    if gap:
        poly([(ends[0] - 1.2, 27.5 + gap), (tip[0], tip[1] + 1.4), (ends[1] + .9, 27.5 + gap)], 0)
        poly([(-22, 27.5 + gap), (6, 27.5 + gap), (6, 27.4), (-22, 27.4)], 0)
    if o["pipe"]:
        for a, b in (((-19.0, 33.2), (-23.5, 32.4)), ((-23.2, 32.2), (-27.4, 34.4)), ((-27.2, 34.0), (-29.0, 37.6))):
            bar(a, b, 2.4)
        poly([(-31.6, 36.8), (-27.6, 39.6), (-31.8, 42.0)])
    if o["monster"]:
        disk(-24.2, 38.8, 3.0, ry=4.4)
        poly([(-26.7, 41.0), (-25.9, 45.6), (-24.2, 43.0), (-22.5, 45.6), (-21.7, 41.0)])
    fc = o["front_curve"]
    poly(curve((ends[0], 27.5 + gap), tip, fc) + curve((ends[1], 27.5 + gap), tip, fc)[::-1])
    poly([(-21.4, 27.4), (5.6, 27.4), (5.6 + 4.0 * ta, 4), (-21.4 - 4.6 * ta, 4)])
    # fences
    fh = o["fence_high"]
    for boards, xe, tops, leans in ((o["left_boards"], (o["left_end"], -26.2 if o["overhang"] else -27.0), (13.0, 14.2, 12.6, 12.0, 13.4), (0, .2, -.2, .1, 0)),
                                    (o["right_boards"], (28.2, 38.4 if o["overhang"] else 37.3), (12.8, 11.4, 11.0, 11.6), (-.7, .3, -.9, .4))):
        g0 = float(np.mean([ground(b) for b in boards]))
        if not o["overhang"]:
            xe = (boards[0] - .75, boards[-1] + .75)
        for i, (x, tt, le) in enumerate(zip(boards, tops, leans)):
            tt = 13.0 if o["level_tops"] else tt
            t_ = g0 + tt * fh
            poly([(x - .75 + le * .3, ground(x) - 1), (x + .75 + le * .3, ground(x) - 1), (x + .75 - le * .3, t_ - (0 if o["level_tops"] else .7)), (x - .75 - le * .3, t_)])
        for j, y in enumerate((8.6, 3.6, 6.2)[:o["rails"]]):
            bar((xe[0], g0 + y * fh - .3), (xe[1], g0 + y * fh + .3), 1.5)
        if boards is o["right_boards"] and o["pumpkin"] is not None:
            x = boards[o["pumpkin"]]
            y, z = g0 + (13.0 if o["level_tops"] else tops[o["pumpkin"]]) * fh + 3.4, o["pumpkin_size"]
            bar((x, y - 5), (x, y), 1.1)
            for q in (-.6, -.3, 0, .3, .6):
                disk(x + q * z, y, .42 * z, ry=.68 * z)
            bar((x, y + .6 * z), (x + .5, y + .95 * z), .5)
            face_at = (x, y, z)
    if o["left_boards"]:
        disk(-35.2, ground(-35) + 13.6, 1.9)
    # tomb
    if o["tomb"]:
        tx, th = 41.6, o["tomb_high"]
        gy = ground(tx) - .8
        poly([(tx - 2.6, gy), (tx + 2.4, gy - .6), (tx + 2.8, gy + th - 2), (tx - 2.2, gy + th - 1.6)])
        disk(tx + .3, gy + th - 1.9, 2.5, ry=2.2)
    ink = np.asarray(ink.resize((w, h), Image.BOX), np.float32)[..., None] / 255
    out = sky * (1 - ink) + np.array(o["black"], float) * ink
    # ---- coloured things
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((W, H), Image.NEAREST)
    dr = ImageDraw.Draw(im)
    blk = (0, 0, 0)
    dl, drr, dh = o["door"]
    foot, sl = 5.8, o["door_slope"]
    lamp = o["lamp_door"] or o["lamp"]
    yb = lambda x: foot + (x - dl) * sl
    m = (dl + drr) / 2
    rw = (drr - dl) / 2 - 1
    (a, b), (c, d) = pt(m - rw, foot + dh), pt(m + rw, foot + dh - 2 * rw)
    dr.pieslice([a, b, c, d], 180, 360, fill=lamp)
    poly([(dl + .6, foot + dh - rw - .5), (drr - .6, foot + dh - rw - .5), (drr, yb(drr)), (dl, yb(dl))], lamp)
    poly([(m - 3.4, foot + dh - rw - 2.6), (m + 1.2, foot + dh - rw - 1.2), (m + 2.2, foot + dh - rw - 3.4), (m + .8, foot + 5), (m + 2.0, yb(m + 2)), (m - 3.0, yb(m - 3))], o["figure"])
    for i in (-.5, 0, .5):
        bar((m + i * (drr - dl) * .52, foot + dh - rw), (m + i * (drr - dl) * .55, foot - .5), .45, blk)
    for an in (32, 62, 95, 145):
        bar((m, foot + dh - rw), (m + 6.4 * np.cos(np.radians(an)), foot + dh - rw + 6.4 * np.sin(np.radians(an))), .4, blk)

    def window(q, fig):
        l, r, t, b = q
        half = (r - l) / 2 - .7
        (a, bb), (c, d) = pt((l + r) / 2 - half, t), pt((l + r) / 2 + half, t - 2 * half)
        dr.pieslice([a, bb, c, d], 180, 360, fill=o["lamp"])
        poly([(l + .7, t - half - .05), (r - .7, t - half - .05), (r, b), (l, b)], o["lamp"])
        fig(l, r, t, b, half)
        cx = (l + r) / 2
        bar((cx + .2, t + .1), (cx - .1, b), .42, blk)
        for f in (.36, .66):
            bar((l - .2, t + (b - t) * f), (r + .2, t + (b - t) * f - .1), .42, blk)
    window(o["right_window"], lambda l, r, t, b, half: poly([(l + .45 * (r - l), b), (l + .5 * (r - l), b + (t - b) * o["giant"] - 2), (l + .5 * (r - l), b + (t - b) * o["giant"]), (l + .82 * (r - l), b + (t - b) * o["giant"]), (l + .86 * (r - l), b)], o["figure"]))
    wf = o["witch_feet"]
    window(o["high_window"], lambda l, r, t, b, half: poly([(l + .3 * (r - l), b + (t - b) * (wf + .14)), (l + .45 * (r - l), t - 2.2), (l + .6 * (r - l), t - .5), (l + .66 * (r - l), t - 3), (l + .75 * (r - l), b + (t - b) * wf), (l + .55 * (r - l), b + (t - b) * wf)], o["figure"]))
    x, y, r_ = o["round_window"]
    n = 40
    for i in range(n):                              # dark grey above, greenish blue below
        t = i / (n - 1)
        col = tuple(int(q) for q in (np.array([20, 24, 28]) * (1 - t) + np.array([8, 62, 84]) * t))
        if o["round_flat"]:
            col = (30, 30, 34)
        if o["round_lit"]:
            col = o["lamp"]
        y1, y2 = r_ - 2 * r_ * i / n, r_ - 2 * r_ * (i + 1) / n
        a1, a2 = np.sqrt(max(0, r_ ** 2 - y1 ** 2)), np.sqrt(max(0, r_ ** 2 - y2 ** 2))
        poly([(x - a1, y + y1), (x + a1, y + y1), (x + a2, y + y2 - .02), (x - a2, y + y2 - .02)], col)
    bar((x, y + r_ + .1), (x - .1, y - r_ - .1), .4, blk), bar((x - r_ - .1, y + .1), (x + r_ + .1, y), .4, blk)
    if o["pumpkin"] is not None:
        x, y, z = face_at
        f = o["pumpkin_face"]
        poly([(x - .5 * z, y + .1 * z), (x - .3 * z, y + .4 * z), (x - .12 * z, y + .1 * z)], f), poly([(x + .5 * z, y + .1 * z), (x + .3 * z, y + .4 * z), (x + .12 * z, y + .1 * z)], f)
        poly([(x - .55 * z, y - .05 * z), (x, y - .2 * z), (x + .55 * z, y - .05 * z), (x + .3 * z, y - .45 * z), (x - .3 * z, y - .45 * z)], f)
    if o["balcony"] and o["cat"]:
        x, y, q = bx(12.4), y0 + 1.5 + 10.2 * sl_(o), o["cat_high"] / 6.6
        for s_ in (-.62, .62):
            (a, b), (c, d) = pt(x + s_ * q - .42 * q, y + 4.75 * q), pt(x + s_ * q + .42 * q, y + 3.9 * q)
            dr.ellipse([a, b, c, d], fill=o["cat_eyes"])
            (a, b), (c, d) = pt(x + s_ * q - .2 * q, y + 4.52 * q), pt(x + s_ * q + .2 * q, y + 4.12 * q)
            dr.ellipse([a, b, c, d], fill=blk)
    if o["monster"]:
        col, r1, r2 = o["monster_eyes"]
        el = lambda x, y, rx, ry, f: dr.ellipse([*pt(x - rx, y + ry), *pt(x + rx, y - ry)], fill=f)
        el(-25.4, 41.0, r1, r1 * 1.25, col), el(-23.2, 41.1, r2, r2 * 1.25, col)
        el(-25.3, 41.0, .25, .3, blk), el(-23.3, 41.1, .25, .3, blk), el(-25.2, 41.2, .12, .12, (255, 255, 255)), el(-23.2, 41.3, .12, .12, (255, 255, 255))
        mw = o["mouth_wide"]
        if mw:
            dr.pieslice([*pt(-24.2 - mw, 38.6 + 1.9), *pt(-24.2 + mw, 38.6 - 1.9)], 0, 180, fill=o["mouth"])
            if o["tongue"]:
                el(-24.2, 37.3, .5 * mw, .55, o["tongue"])
                if o["spot"]:
                    el(-24.0, 37.5, .22, .18, (252, 184, 198))
            for s_ in (-.45, .45):
                poly([(-24.2 + s_ * mw - .3, 38.55), (-24.2 + s_ * mw + .3, 38.55), (-24.2 + s_ * mw, 37.6)], (255, 255, 255))
    text_box = None
    if o["tomb"] and o["tomb_text"]:
        size = int(1.9 * k)
        font = ImageFont.load_default(size)
        tm = Image.new("L", (int(4.4 * k), int(4.4 * k)), 0)
        td = ImageDraw.Draw(tm)
        x = .3 * k
        for ch in o["tomb_text"]:                    # letters clearly apart, each one its own shape
            td.text((x, 1.2 * k), ch, font=font, fill=255, stroke_width=max(1, size // 30))
            x += td.textlength(ch, font=font) + .3 * k
        tm = tm.rotate(-o["tomb_tilt"], resample=Image.BICUBIC, center=(2.2 * k, 2.2 * k)).point(lambda v: 255 if v > 127 else 0)
        cx, cy = pt(41.9, ground(41.6) - .8 + .66 * o["tomb_high"])
        at = (int(cx - 2.2 * k), int(cy - 2.2 * k))
        im.paste(o["tomb_colour"], at, tm)
        b = tm.getbbox()
        text_box = [(at[0] + b[0]) / ss, (at[1] + b[1]) / ss, (at[0] + b[2]) / ss, (at[1] + b[3]) / ss]
    pixels = np.asarray(im.resize((w, h), Image.BOX))
    return pixels, ([{"text": o["tomb_text"], "box": text_box, "opacity": 1}] if text_box else [])


def sl_(o):
    return o["balcony_slope"]
