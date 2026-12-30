"""Conservative case-272 program proofs before Light Judge.

decide_row() answers PASS or FAIL only when the measurement of case_page_facts.py is certain; everything else stays on its Judge route.
- BANDS: every size or ratio has a PASS band around the wording of the condition and FAIL limits at the wording's own outer limits; what lies between goes to the Judge.
- The 89 conditions that the rules give to the Judge (decider "judge") are never decided here.
- A part that the picture reader does not find gives no verdict: a missing part is confirmed by the Judge, except where the reader has found the house
  and the place where the part must be is completely empty sky (EMPTY).
Bands written 2026-12-28 before any case-272 model output existed. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case272-program-proofs/1.1"
CASE_ID = "case-272"
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080}, "narrow": {"width": 500, "height": 800}}
# value: (PASS from, PASS to, FAIL below, FAIL above); None = never FAIL on that side
BANDS = {
    "SR-02.C3": (.17, .24, .125, 1 / 3),       # moon / page height, "about a fifth"
    "SR-03.C2": (.065, .15, .03, .25),         # highest visible ground / page height, "about a tenth"
    "SR-04.C2": (.062, .14, .03, .2),          # tomb above the ground / page height, "about a tenth"
    "SR-05.C2": (.5, .7, .4, .8),              # post / page height, "about six tenths"
    "SR-06.C3": (1.08, 1.7, .97, 2.2),         # left / right fence width, "somewhat wider"
    "SR-06.C4": (.105, .18, 1 / 12, .25),      # left fence / page height, "about a seventh"
    "SR-06.C5": (.09, .155, 1 / 12, .2),       # right fence / page height, "about an eighth"
    "SR-07.C3": (.5, .85, 1 / 3, 1.0),         # pumpkin / right fence width, "about two thirds"
    "SR-09.C7": (.88, .985, .75, 1.0),         # highest tip / page height, "a good nine tenths"
    "SR-09.C8": (.32, .5, .25, .6),            # house / page width, "about four tenths"
    "SR-10.C1": (.42, .6, 1 / 3, 2 / 3),       # front house with roof / page height, "about half"
    "SR-10.C5": (.25, .43, .2, .5),            # round window / roof height, "about a third"
    "SR-11.C2": (.155, .26, .125, 1 / 3),      # door / page height, "about a fifth"
    "SR-13.C1": (.5, .7, .4, .8),              # right / high tower height, "about six tenths"
    "SR-13.C2": (.012, .12, -.004, .25),       # right tip above the front tip, in page heights, "slightly higher"
    "SR-13.C3": (1.45, 1.95, 1.08, 2.5),       # right roof / wall top width, "about 1.7 times"
    "SR-13.C6": (.38, .68, 1 / 3, .75),        # right window / wall height, "about half"
    "SR-14.C1": (1.7, 2.5, 1.08, 3.0),         # high roof / wall top width, "about twice"
    "SR-14.C8": (.65, .88, .5, 1.0),           # high / right window height, "about three quarters"
    "SR-15.C10": (.5, .85, 1 / 3, 1.0),        # cat / high window height, "about two thirds"
    "SR-16.C5": (.06, .13, .035, .18),         # monster from its ears to where it meets the pipe / page height, "about a tenth"
}
PICTURE = {
    "SR-01.C1", "SR-01.C2", "SR-01.C3", "SR-01.C4", "SR-01.C5", "SR-01.C6", "SR-01.C7", "SR-01.C8", "SR-01.C10", "SR-01.C11", "SR-01.C12", "SR-01.C13",
    "SR-02.C1", "SR-02.C2", "SR-02.C4", "SR-02.C5", "SR-02.C8", "SR-02.C9", "SR-02.C10", "SR-03.C1", "SR-03.C3", "SR-03.C5",
    "SR-04.C1", "SR-04.C7", "SR-04.C10", "SR-04.C11",
    "SR-05.C1", "SR-05.C3", "SR-05.C5", "SR-05.C6", "SR-05.C7", "SR-05.C8", "SR-05.C9", "SR-05.C10", "SR-05.C11", "SR-05.C13", "SR-05.C14", "SR-05.C16",
    "SR-05.C18", "SR-05.C19", "SR-05.C22", "SR-05.C23", "SR-05.C24",
    "SR-06.C1", "SR-06.C2", "SR-06.C6", "SR-06.C7", "SR-06.C8", "SR-06.C10", "SR-07.C1", "SR-07.C2", "SR-07.C10",
    "SR-09.C3", "SR-09.C6", "SR-09.C12", "SR-09.C13", "SR-09.C14", "SR-09.C15", "SR-10.C2", "SR-10.C3", "SR-10.C4", "SR-10.C7", "SR-10.C8",
    "SR-11.C1", "SR-11.C5", "SR-12.C1", "SR-12.C2", "SR-12.C4", "SR-13.C4", "SR-13.C5", "SR-13.C8",
    "SR-14.C2", "SR-14.C3", "SR-14.C7", "SR-14.C16", "SR-15.C1", "SR-15.C2", "SR-15.C4", "SR-15.C5", "SR-15.C6", "SR-15.C7", "SR-15.C9", "SR-15.C13",
    "SR-16.C1", "SR-16.C4", "SR-16.C11", "SR-16.C12", "SR-16.C15", "SR-16.C16", "SR-16.C18", "SR-16.C19"}
SEVERAL_SIZES = {"SR-01.C15", "SR-09.C5", "SR-09.C9", "SR-09.C10", "SR-09.C11"}
DYNAMIC = {"DR-01.C1", "DR-01.C2"}
PROGRAM_IDS = set(BANDS) | PICTURE | SEVERAL_SIZES | DYNAMIC
QUIET, CHANGED = 6, 20     # changed px that still count as the same picture / that surely are a change (a star or an eye that blinks)


def band(eid, value, what):
    low, high, bad_low, bad_high = BANDS[eid]
    seen = {what: round(value, 4), "band": [None if v is None else round(v, 4) for v in BANDS[eid]]}
    if low <= value <= high:
        return "PASS", what + " fits the condition", seen
    if (bad_low is not None and value < bad_low) or (bad_high is not None and value > bad_high):
        return "FAIL", what + " is clearly outside the condition", seen
    return None


def judge(good, bad, reason, wrong, **seen):
    """PASS if good, FAIL if bad, otherwise the Judge."""
    if good and not bad:
        return "PASS", reason, seen
    if bad and not good:
        return "FAIL", wrong, seen
    return None


def sure(good, reason, **seen):
    return ("PASS", reason, seen) if good else None


def hsv(c):
    h, s, v = colorsys.rgb_to_hsv(*(min(255, max(0, q)) / 255 for q in c))
    return h * 360, s, v


light = lambda c: .299 * c[0] + .587 * c[1] + .114 * c[2]
height = lambda b: b[3] - b[1]
width = lambda b: b[2] - b[0]
centre = lambda b: (b[0] + b[2]) / 2


def wall_x(part, y):
    """Left and right border of a wall in page row y."""
    return [part["wall"][s]["x_at_top"] + part["wall"][s]["slope"] * (y - part["top"]) for s in ("left", "right")]


def wall_top(part):
    return part["wall"]["right"]["x_at_top"] - part["wall"]["left"]["x_at_top"]


def sky_row(c, p, H, W):
    s = p["sky"]
    if c == "C1":
        # colours of places without clouds, glow and stars: corner, both sides, behind the house
        seen = [q for q in (s["corner"], s["left_middle"], s["right_middle"], (s.get("low_middle") or {}).get("colour")) if q]
        spread, step = max(max(q[i] for q in seen) - min(q[i] for q in seen) for i in range(3)), s["steps"]["q999"]
        return len(seen) == 4 and judge(spread >= 25 and step <= 14, spread <= 4, "the sky changes gradually without a border", "the whole sky has one colour", spread=spread, step=step) or None
    if c == "C2":
        lum, col = s["top_dark"]
        return judge(lum <= 32 and max(col) <= 55, lum >= 95, "the upper sky beside clouds and moon is nearly black", "the upper sky is bright", luma=lum, colour=col)
    if c == "C3":
        seen = [q for q in (s["left_middle"], s["right_middle"]) if q]
        ok = [280 <= hsv(q)[0] <= 338 and hsv(q)[1] >= .4 and 22 <= max(q) <= 150 and q[1] <= .6 * q[0] for q in seen]
        return sure(len(seen) == 2 and all(ok), "dark purple-red in the middle at both sides", colours=seen)
    if c == "C4":
        q = s.get("low_middle")
        return q and judge(q["blue_share"] >= .3, q["n"] > 20000 and q["blue_share"] == 0 and not 200 <= hsv(q["colour"])[0] <= 285, "deep blue behind the house", "no blue behind the house", **q)
    if c == "C5":
        cells = [light(q) for row in s["grid"] for q in row if q]
        return judge(max(s["corner"]) <= 14 and light(s["corner"]) <= min(cells) + 2, light(s["corner"]) >= 60, "the top right corner is black and the darkest part", "the top right corner is bright", colour=s["corner"], darkest=round(min(cells), 1))
    if c in ("C6", "C7"):
        q = s["stars"]
        if q["n"] < 40:
            return None
        rows, cols = [sum(r) for r in q["areas"]], [sum(r[i] for r in q["areas"]) for i in range(3)]
        if c == "C6":
            return sure(min(rows) >= 6 and cols[0] >= 8 and cols[2] >= 8, "many small stars at both sides and at all heights", n=q["n"], rows=rows, columns=cols)
        return sure(q["size_q90"] <= 4 and q["lift_q90"] <= 60 and q["lift_max"] <= 90, "the stars are tiny and dim", size=q["size_q90"], lift=q["lift_q90"], brightest=q["lift_max"])
    cols, rows, peak = s["cloud_columns"], s["cloud_rows"], s["cloud_peak"]
    if s["cloud_colour"] is None or not (rows[0] >= .15 and max(rows[4:]) <= .02):
        return None
    if c == "C8":
        return sure(sum(v >= .2 for v in cols) >= 6, "grey clouds along the top of the page", rows=rows)
    if c == "C10":
        h, sa, v = hsv(s["cloud_colour"])
        return sure(sa <= .22 and .2 <= v <= .75 and max(s["cloud_brightest"]) <= 205, "greyish, the sky shows through", colour=s["cloud_colour"], brightest=s["cloud_brightest"])
    if c == "C11":
        return sure(cols[0] >= .4 and peak[0] >= 60, "a cloud touches the top left corner", share=cols[0])
    if c == "C12":
        if not p.get("house"):
            return None
        tip = p["house"]["high"]["roof"]["tip"][0]
        a, b = int((tip - .07 * W) / W * 32), int((tip + .28 * W) / W * 32)
        return sure(all(v >= .25 for v in cols[a:b + 1]), "one stretch of cloud from left of the tip to far right of it", shares=cols[a:b + 1])
    if c == "C13":
        return judge(max(cols[-2:]) <= .01 and max(q or 0 for q in peak[-2:]) <= 45, min(cols[-2:]) >= .3 and min(q or 0 for q in peak[-2:]) >= 60, "no cloud at the right edge", "the clouds go on to the right edge", shares=cols[-2:], peak=peak[-2:])


def moon_row(c, p, H, W):
    m = p["moon"]
    b, col = m["box"], m["colour"]
    if c in ("C1", "C5") and (b[0] <= 1 or b[1] <= 1 or b[2] >= W - 1 or b[3] >= H - 1):
        return None                                                          # cut by the page edge: its shape and left rim are not all visible
    if c == "C1":
        r = width(b) / height(b)
        return judge(.97 <= r <= 1.03 and .97 <= m["round"] <= 1.03, r < .85 or r > 1.18 or m["round"] < .8, "a full round disc", "the moon is not a full round disc", ratio=round(r, 3), filled=m["round"])
    if c == "C2":
        return judge(p.get("house") and centre(b) < .36 * W and (b[1] + b[3]) / 2 < .42 * H and b[2] < p["house"]["left"] + .02 * W, centre(b) > .55 * W or (b[1] + b[3]) / 2 > .62 * H, "upper left, left of the house", "the moon is elsewhere", box=b)
    if c == "C3":
        return band("SR-02.C3", height(b) / H, "moon to page height")
    if c == "C4":
        h, s, v = hsv(col)
        return judge(min(col) >= 232 and s <= .05, s >= .22 or max(col) < 170, "bright white", "the moon is not white", colour=col)
    if c == "C5":
        q = m["left_to_right"]
        mid, left, right = max(q[3:6]), min(q[:2]), min(q[-2:])
        return judge(mid - left >= 12 and right - left >= 12 and left >= 170, max(q) - min(q) <= 1.5 or (mid - right >= 12 and mid - left <= 2), "grey at the left edge, white further right", "no grey at the left edge", brightness=q)
    g = m["glow"]
    lum = [v for v in g["luma"]]
    if None in lum[:8]:
        return None
    base = lum[-1] if lum[-1] is not None else lum[7]
    lift = [v - base for v in lum if v is not None]
    if c == "C8":
        steps = [x - y for x, y in zip(lum[:8], lum[1:8])]
        return judge(lift[0] >= 30 and min(steps) >= -2 and max(steps) <= .4 * lift[0], lift[0] <= 2, "brightest at the moon, fading outwards", "no glow around the moon", luma=lum)
    if lift[0] < 30:
        return None
    if c == "C9":
        h, s, v = hsv(g["colour"][0])
        return lift[1] >= 15 and judge(190 <= h <= 235 and .12 <= s <= .65, s >= .2 and (h < 150 or h > 275), "grey-blue glow", "the glow has another colour", colour=g["colour"][0]) or None
    if c == "C10":
        # the background itself darkens away from the moon: the glow ends where a quarter of the lift is left
        end = next((at for at, q in zip(g["at"], lift) if q <= .25 * lift[0]), None)
        return judge(end is not None and end >= 1.35 and lift[4] >= .15 * lift[0], lift[2] <= .06 * lift[0], "the glow reaches well beyond the moon", "only a thin rim", ends_at_radius=end, luma=lum)


def ground_row(c, p, H, W):
    g, st = p["ground"], p.get("standing") or {}
    a, b = g["bottom_run"]
    q = g["heights"]
    if c == "C1":
        rises = 0 < q["0.01"] < q["0.02"] < q["0.04"] and 0 < q["0.99"] < q["0.98"] < q["0.96"] < q["0.94"]
        return sure(rises and .05 <= st.get("highest_ground", 0) <= .2 and a > 0 and b < W, "a flat hill, high in the middle and low at the sides", heights=q)
    if c == "C2" and "highest_ground" in st:
        return band("SR-03.C2", st["highest_ground"], "highest visible ground to page height")
    if c == "C3":
        left, right = a / W, 1 - b / W
        return judge(.015 <= left <= .3 and .015 <= right <= .3, left == 0 and right == 0, "sky at both ends of the hill", "the black ground runs from edge to edge", left=round(left, 3), right=round(right, 3))
    if c == "C5":
        found = p.get("pole") and st.get("left_fence") and st.get("right_fence") and st.get("tomb") and p.get("pumpkin") and len((p.get("hanging") or {}).get("shapes", [])) >= 1
        return sure(found and max(g["colour"]) <= 20 and g["bright_outside"] == 0, "hill, post, fences, pumpkin, tomb and bats are black, nothing bright among them", hill=g["colour"], bright_px=g["bright_outside"])


def tomb_row(c, p, H, W, texts):
    st = p["standing"]
    t = st.get("tomb")
    if not t:
        return None
    b, q = t["box"], p.get("letters") or {}
    if c == "C1":
        return sure(st.get("right_fence") and b[0] >= st["right_fence"]["box"][2] - 2 and b[2] < p["ground"]["bottom_run"][1] + 2, "stands right of the right fence on the slope", box=b)
    if c == "C2":
        return band("SR-04.C2", t["height"] / H, "tomb to page height")
    if c == "C7":
        inside = [v for v in texts if v["opacity"] > .3 and b[0] - 3 <= centre(v["box"]) <= b[2] + 3 and b[1] - 3 <= (v["box"][1] + v["box"][3]) / 2 <= b[3] + 3]
        return sure(len(inside) == 1 and inside[0]["text"] == "RIP" and q.get("n") == 3 and q["centre_height"] > .45, "the text RIP on the upper half of the tomb", texts=[v["text"] for v in inside])
    if q.get("n") != 3:
        return None
    if c == "C10":
        h, s, v = hsv(q["colour"])
        return judge(255 <= h <= 312 and s >= .3 and 14 <= light(q["colour"]) <= 85, light(q["colour"]) >= 150 or (s >= .5 and v >= .5 and (h < 20 or h > 345)), "dark purple letters", "the letters have another colour", colour=q["colour"])
    if c == "C11":
        v = q["slope_down_right"]
        return judge(.08 <= v <= .9, abs(v) <= .012, "the letters go down to the right", "the letters stand level", slope=v)


def pole_row(c, p, H, W):
    q, st, h = p["pole"], p.get("standing") or {}, p["house"]
    if c == "C1":
        return sure(st.get("left_fence") and q["x_at_foot"] < st["left_fence"]["box"][0] and q["x_at_foot"] > p["ground"]["bottom_run"][0], "stands on the left slope, left of the left fence", x=q["x_at_foot"])
    if c == "C2":
        return band("SR-05.C2", (q["foot"] - q["top"]) / H, "post to page height")
    if c == "C3":
        return judge(.03 <= q["lean"] <= .4 and q["straight"] > .8, q["lean"] <= .004 and q["straight"] > .9, "leans to the right", "the post stands upright or leans to the left", lean=q["lean"])
    ar = p.get("arms") or []
    if c in ("C5", "C6", "C7", "C8"):
        if len(ar) != 2 or min(min(a["reach"]) for a in ar) < .02 * H:
            return None
        if c == "C5":
            return sure(ar[0]["y"] - q["top"] < .1 * H and abs(ar[0]["slope"] - ar[1]["slope"]) <= .08, "two parallel bars cross the post near its top", arms=ar)
        if c == "C6":
            s = [a["slope"] for a in ar]
            return judge(min(s) >= .05, max(s) <= 0, "both bars go down to the right", "the bars are level or rise to the right", slopes=s)
        good = all(a["knobs"] == [2, 2] and a["knobs_share"] >= .4 for a in ar)
        return sure(good, "four knobs on every bar" if c == "C7" else "two knobs on each side of the post", knobs=[a["knobs"] for a in ar])
    w = p.get("wires") or {}
    r, l = w.get("right"), w.get("left")
    if c in ("C9", "C10", "C11"):
        if not r or r["with_wire"] < .97:
            return None
        if c == "C9":
            return sure(max(i for i, n in enumerate(r["counts"]) if n) >= 2, "thin lines all the way from the bars to the high tower", **r)
        if c == "C10":
            n = max(i for i, v in enumerate(r["counts"]) if v >= 2)
            return sure(n == 5, "five wires where they lie apart", most=n)
        return sure(r["sag"] >= .02 and r["rise"] <= .01, "the wires hang down in the middle", sag=r["sag"])
    if c in ("C13", "C14", "C16"):
        if not l or l["with_wire"] < .95:
            return None
        xs = [v["x"] for v in l["bands"]]
        falls = all(x > y for x, y in zip(xs, xs[1:]))
        n = max(i for i, v in enumerate(l["counts"]) if v >= .04 * l["rows"])
        if c == "C13":
            return sure(falls and n >= 2, "thin lines go down to the left", x=xs)
        if c == "C14":
            return judge(4 <= n <= 6 and falls, False, "about five wires where they lie apart", "", most=n)
        return sure(falls and (l["last_row"] or l["touches_left_edge"]), "the lines leave the page", last_row=l["last_row"])
    ba = p.get("hanging") or {}
    s = ba.get("shapes", [])
    if len(s) != 3 or max(q["area"] for q in s) > 4 * min(q["area"] for q in s):
        return None
    if c == "C18":
        gaps = [s[1]["box"][0] - s[0]["box"][2], s[2]["box"][0] - s[1]["box"][2]]
        return sure(max(gaps) <= .05 * H and min(gaps) >= -.01 * H, "three shapes hang side by side", boxes=[q["box"] for q in s])
    if c == "C19":
        x0, x1 = q["x_at_top"], h["high"]["wall"]["left"]["x_at_top"]
        at = [(centre(q["box"]) - x0) / (x1 - x0) for q in s]
        return judge(max(at) <= .5, min(at) >= .6, "in the half near the post", "in the half near the high tower", places=[round(v, 2) for v in at])
    a = [q["area"] for q in s]
    if c == "C22":
        return judge(a[1] >= 1.06 * max(a[0], a[2]), a[1] <= .97 * max(a[0], a[2]), "the middle one is the largest", "the middle one is not the largest", areas=a)
    if c == "C23":
        return judge(a[2] <= .95 * min(a[0], a[1]), a[2] >= 1.04 * min(a[0], a[1]), "the right one is the smallest", "the right one is not the smallest", areas=a)
    if c == "C24":
        low = [q["box"][3] for q in s]                   # the lower ends: at the top the shapes merge with the wires
        d = min(low[0], low[1]) - low[2]
        return judge(.004 * H <= d <= .06 * H, d <= 0, "the right one hangs a little higher", "the right one does not hang higher", higher_by=round(d, 1))


def fence_row(c, p, H, W):
    st = p["standing"]
    l, r = st.get("left_fence"), st.get("right_fence")
    if c == "C1":
        return sure(l and p.get("pole") and len(l["boards"]) >= 3 and l["box"][0] > p["pole"]["x_at_foot"], "a fence between post and house", box=l and l["box"])
    if c == "C2":
        return sure(r and len(r["boards"]) >= 3 and r["box"][0] <= wall_x(p["house"]["right"], r["box"][3])[1] + .05 * H, "a fence at the right wall of the right tower", box=r and r["box"])
    if not l or not r:
        return None
    if c == "C3":
        return band("SR-06.C3", width(l["box"]) / width(r["box"]), "left to right fence width")
    # a board with something wide on top (skull behind it, pumpkin) does not show its own end
    tops = [[b["top"] for b in f["boards"] if b["widest_above"] <= 2.2 * b["width"]] for f in (l, r)]
    if c in ("C4", "C5"):
        f, t = (l, tops[0]) if c == "C4" else (r, tops[1])
        return len(t) >= 2 and band("SR-06." + c, (f["ground"] - min(t)) / H, "fence to page height") or None
    if c == "C6":
        return sure(len(l["boards"]) == 4 and len(r["boards"]) == 4, "four boards in each fence", boards=[[b["x"] for b in f["boards"]] for f in (l, r)])
    if c == "C7":
        most = [max(set(f["rails"]), key=f["rails"].count) if f["rails"] else 0 for f in (l, r)]
        return sure(most == [2, 2], "two rails in each fence", between_boards=[l["rails"], r["rails"]])
    if c == "C8":
        spread = [max(t) - min(t) if len(t) >= 2 else None for t in tops]
        if None in spread:
            return None
        return judge(min(spread) >= .006 * H, min(spread) <= .001 * H and all(len(t) >= 3 for t in tops), "the boards end at different heights", "the boards end at one height", spread=spread)
    if c == "C10":
        return sure(min(l["overhang"]) >= 3 and r["overhang"][1] >= 3, "the rails stick out beyond the outer boards", left=l["overhang"], right=r["overhang"])


def pumpkin_row(c, p, H, W):
    q, f = p["pumpkin"], p["standing"]["right_fence"]
    if c == "C1":
        return sure(q["width"] >= .03 * H, "a wide shape sits on one board of the right fence", **{k: q[k] for k in ("board", "box")})
    if c == "C2":
        return len(f["boards"]) == 4 and judge(q["board"] == 3, q["board"] != 3, "on the third board from the left", "on another board", board=q["board"]) or None
    if c == "C3":
        return band("SR-07.C3", q["width"] / width(f["box"]), "pumpkin to fence width")
    if c == "C10" and q.get("face"):
        h, s, v = hsv(q["face"]["colour"])
        return judge(205 <= h <= 265 and .06 <= v <= .5 and max(q["face"]["brightest"]) <= 140, v >= .6 and s >= .45 and h <= 70, "dark blue face, not lit", "the face is lit", **q["face"])


def house_row(c, p, H, W):
    h = p["house"]
    f, r, t = h["front"], h["right"], h["high"]
    if c == "C3":
        ok = t["roof"]["tip"][1] < r["roof"]["tip"][1] < f["top"] and t["roof"]["tip"][1] < f["roof"]["tip"][1] and r["axis"] > f["axis"] and abs(t["axis"] - f["axis"]) < .15 * H
        return sure(ok, "front house, high tower above it, lower tower at the right", tips=[q["roof"]["tip"] for q in (f, r, t)])
    if c == "C6":
        return sure(p["ground"]["sky_under_walls"] == 0, "walls and hill are one black piece", open_px=0)
    if c == "C7":
        return band("SR-09.C7", 1 - t["roof"]["tip"][1] / H, "highest tip to page height") if t["roof"]["tip"][1] > 1 else None
    if c == "C8":
        return band("SR-09.C8", (h["right_end"] - h["left"]) / W, "house to page width")
    if c == "C12":
        small = p.get("small") or {}
        ok = small.get("monster", {}).get("body_width") and small.get("cat", {}).get("body")
        return sure(ok and max(max(q) for q in h["colours"]) <= 20 and max(small["cat"]["body"]) <= 24, "walls, roofs, cat and little monster are black", colours=h["colours"], cat=small.get("cat", {}).get("body"))
    if c == "C13":
        v = {n: [q["wall"]["left"]["slope"], q["wall"]["right"]["slope"]] for n, q in (("front", f), ("right", r), ("high", t))}
        clear = all(q["wall"][s]["share"] >= .6 for q in (f, r, t) for s in ("left", "right"))
        return judge(clear and all(q["wall"]["left"]["slope"] <= -.02 and q["wall"]["right"]["slope"] >= .02 for q in (f, r, t)),
                     clear and any(abs(a) <= .003 and abs(b) <= .003 or (a > .02 and b < -.02) for a, b in v.values()), "every wall is narrower at the top", "a wall is upright or wider at the top", slopes=v)
    if c == "C14":
        gaps = [q["gap"] for q in (f, r, t)]
        return sure(all(.0015 * H <= g <= .02 * H for g in gaps) and all(max(q["gap_colour"]) >= 26 for q in (f, r, t)), "a thin gap of sky under every roof", gaps=gaps, colours=[q["gap_colour"] for q in (f, r, t)])
    if c == "C15":
        g = h["slopes_gap"]
        return sure(all(len(g[s]) >= 3 and all(.0015 * H <= v <= .03 * H for v in g[s]) for s in ("left", "right")), "a thin gap along both slopes of the front roof", **g)


def front_row(c, p, H, W):
    f = p["house"]["front"]
    rf, sh = f["roof"], f["shape"]
    if c == "C1":
        return band("SR-10.C1", 1 - rf["tip"][1] / H, "front house to page height")
    if c == "C2":
        bend = [v for s in sh.values() for v in s["bend"][:2]]          # upper half and middle: lower down the bent pipe joins the left slope
        return judge(all(s["straight_share"] >= .85 for s in sh.values()) and max(map(abs, bend)) <= .05, min(map(abs, bend)) >= .13, "both slopes are straight up to one tip", "the slopes are curved", bend=bend)
    if c == "C3":
        ratio = (rf["right"] - rf["left"]) / wall_top(f)
        out = [(f["wall"]["left"]["x_at_top"] - rf["left"]) / wall_top(f), (rf["right"] - f["wall"]["right"]["x_at_top"]) / wall_top(f)]
        return judge(1.18 <= ratio <= 1.8 and min(out) >= .06, ratio >= 2.05 or min(out) <= .008, "the roof reaches beyond the wall at both ends", "the roof is as wide as the wall, or twice as wide", ratio=round(ratio, 3), ends=[round(v, 3) for v in out])
    w = p.get("round_window")
    if not w:
        return None
    ratio = width(w["box"]) / height(w["box"])
    if c == "C4":
        return sure(abs(w["off_centre"]) <= .22 and .8 <= ratio <= 1.25 and .25 <= w["height_in_roof"] <= .85, "a round opening in the middle of the roof", off_centre=w["off_centre"], ratio=round(ratio, 2))
    if c == "C5":
        return band("SR-10.C5", (width(w["box"]) + height(w["box"])) / 2 / rf["height"], "round window to roof height")
    if c == "C7":
        return judge(w["lit_share"] <= .01 and max(light(w[n]) for n in ("upper", "middle", "lower")) <= 90, w["lit_share"] >= .3, "the round window is dark", "the round window is lit", lit=w["lit_share"])
    if c == "C8":
        u, l = w["upper"], w["lower"]
        h, s, _ = hsv(l)
        return sure(w["lit_share"] <= .01 and light(u) <= 60 and 172 <= h <= 225 and s >= .4 and l[2] - u[2] >= 18 and l[2] - l[0] >= 25, "dark grey above, dark greenish blue below", upper=u, lower=l)


def door_row(c, p, H, W):
    f, d = p["house"]["front"], p["lights"]["door"]
    if c == "C1":
        a, b = wall_x(f, d["box"][1])
        off = abs(centre(d["box"]) - (a + b) / 2) / (b - a)
        return judge(off <= .1, off >= .28, "the door is in the middle of the front wall", "the door is clearly off the middle", off_centre=round(off, 3))
    if c == "C2":
        return band("SR-11.C2", height(d["box"]) / H, "door to page height")
    if c == "C5" and d.get("bottom_slope"):
        s, share = d["bottom_slope"]
        return judge(-.35 <= s <= -.025 and share >= .6, s >= -.004 and share >= .7, "the lower edge rises to the right", "the lower edge is level or rises to the left", slope=s)


def shared_row(c, p, H, W):
    l, h = p["lights"], p["house"]
    if c == "C1":
        q = {n: hsv(v["lit"]) for n, v in l.items()}
        ok = all(22 <= v[0] <= 48 and v[1] >= .55 and v[2] >= .8 for v in q.values()) and all(v["lit_spread"] <= 14 for v in l.values())
        return sure(ok, "all three are lit in one even orange-yellow", colours={n: v["lit"] for n, v in l.items()}, spread={n: v["lit_spread"] for n, v in l.items()})
    if c == "C2":
        q = {n: v.get("figure") for n, v in l.items()}
        if None in q.values():
            return None
        return sure(all(15 <= hsv(v["colour"])[0] <= 48 and hsv(v["colour"])[1] >= .45 and .2 <= hsv(v["colour"])[2] <= .68 and v["same"] >= .95 and v["share"] >= .06 for v in q.values()), "one dark brown in each figure", colours={n: v["colour"] for n, v in q.items()})
    if c == "C4":
        b = {n: [h[n]["shape"][s]["bend"] for s in ("left", "right")] for n in ("right", "high")}
        every = [v for q in b.values() for s in q for v in s]
        middles = [s[1] for q in b.values() for s in q]
        return judge(max(every) <= -.07 and max(middles) <= -.12, max(middles) >= -.02 and min(abs(v) for v in every) >= 0 and min(middles) >= -.02, "both roofs bend inwards to a thin tip", "the slopes are straight or bulge outwards", bend=b)


def right_row(c, p, H, W):
    h, l = p["house"], p["lights"]
    r, w = h["right"], l["right"]["box"]
    if c == "C1":
        return band("SR-13.C1", (H - r["roof"]["tip"][1]) / (H - h["high"]["roof"]["tip"][1]), "right to high tower height")
    if c == "C2":
        return band("SR-13.C2", (h["front"]["roof"]["tip"][1] - r["roof"]["tip"][1]) / H, "right tip above the front tip")
    if c == "C3":
        return band("SR-13.C3", (r["roof"]["right"] - r["roof"]["left"]) / wall_top(r), "right roof to wall width")
    if c == "C4":
        a, b = r["wall"]["left"]["x_at_top"] - r["roof"]["left"], r["roof"]["right"] - r["wall"]["right"]["x_at_top"]
        return sure(min(a, b) > 0 and .62 <= a / b <= 1.6, "both ends reach about equally far beyond the wall", left=round(a, 1), right=round(b, 1))
    if c == "C5":
        a, b = wall_x(r, (w[1] + w[3]) / 2)
        off = abs(centre(w) - (a + b) / 2) / (b - a)
        return judge(off <= .1, off >= .28, "the window is in the middle of the wall", "the window is clearly off the middle", off_centre=round(off, 3))
    if c == "C6":
        foot = H * (1 - (p.get("standing") or {}).get("highest_ground", .1))
        return band("SR-13.C6", height(w) / (foot - r["top"]), "right window to wall height")
    if c == "C8" and l["right"].get("figure"):
        v = height(l["right"]["figure"]["box"]) / height(w)
        return judge(v >= .76, v <= .55, "the figure nearly fills the height of the window", "the figure is only half as high as the window", share=round(v, 3))


def high_row(c, p, H, W):
    h, l = p["house"], p["lights"]
    t, w = h["high"], l["high"]["box"]
    a, b = t["wall"]["left"]["x_at_top"] - t["roof"]["left"], t["roof"]["right"] - t["wall"]["right"]["x_at_top"]
    if c == "C1":
        return band("SR-14.C1", (t["roof"]["right"] - t["roof"]["left"]) / wall_top(t), "high roof to wall width")
    if c == "C2":
        return judge(a > 0 and b / a >= 1.25, b <= 1.02 * a, "the right side reaches further out", "the right side does not reach further out", left=round(a, 1), right=round(b, 1))
    if c == "C3":
        x = p["extras"]
        least = 1.5 * (.012 * H) ** 2
        return judge(x["chimney_right"]["px"] >= least and x["chimney_left"]["px"] == 0 and height(x["chimney_right"]["box"]) >= .035 * H, x["chimney_right"]["px"] == 0, "something black stands on the right slope", "nothing stands on the right slope",
                     right=x["chimney_right"], left=x["chimney_left"])
    if c == "C7":
        q, r = wall_x(t, (w[1] + w[3]) / 2)
        off = abs(centre(w) - (q + r) / 2) / (r - q)
        return sure(off <= .14 and w[1] - t["top"] <= .1 * H, "a window in the upper part of the wall, near its middle", off_centre=round(off, 3), below_wall_top=round(w[1] - t["top"], 1))
    if c == "C8":
        return band("SR-14.C8", height(w) / height(l["right"]["box"]), "high to right window height")
    if c == "C16" and l["high"].get("figure"):
        v = (w[3] - l["high"]["figure"]["box"][3]) / height(w)
        return sure(.07 <= v <= .5, "light shows below the feet", space=round(v, 3))


def balcony_row(c, p, H, W):
    q, w = p["balcony"], p["lights"]["high"]["box"]
    cat = (p.get("small") or {}).get("cat") or {}
    eyes = cat.get("eyes") or []
    full = q.get("upper") and q.get("lower") and q.get("bars")
    if c == "C1":
        return judge(bool(full), q["black_px"] == 0, "rails and bars at the right wall of the high tower", "nothing stands at the right wall of the high tower", box=q.get("box"))
    if c == "C13":
        if len(eyes) != 2:
            return None
        return sure(all(min(e["white"]) >= 205 and e["pupil"] <= 45 and .7 <= width(e["box"]) / height(e["box"]) <= 1.4 for e in eyes), "two white eyes with a black pupil", eyes=eyes)
    if not full:
        return None
    u, lo, b = q["upper"], q["lower"], q["bars"]
    if c == "C2":
        v = (u["y_at_wall"] - (w[1] + w[3]) / 2) / height(w)
        return judge(abs(v) <= .35, v <= -1.0 or u["y_at_wall"] >= p["house"]["front"]["roof"]["tip"][1] + .05 * H, "level with the middle of the window", "far above or below the window", offset=round(v, 3))
    if c == "C4":
        n = sum(b["counts"])                                              # rows between the rails; near the wall a leaning bar may already be hidden
        fits = sum(b["counts"][4:7]) / n
        return judge(fits >= .9, fits <= .05, "four to six bars", "another number of bars", **b)
    if c == "C5":
        v = lo["thick"] / u["thick"]
        return judge(v >= 1.25, v <= 1.0, "the lower rail is thicker", "the lower rail is not thicker", ratio=round(v, 2))
    if c == "C6":
        s = [u["slope"], lo["slope"]]
        return judge(min(s) >= .035 and max(s) <= .4, max(s) <= .005, "both rails go down to the right", "the rails are level or rise", slopes=s)
    if c == "C7":
        s = b.get("lean") or [0]
        return judge(min(s) >= .08, max(s) <= .015 and b["count"] >= 4 and b["share"] >= .7, "all bars lean to the right", "the bars stand upright or lean to the left", lean=s)
    if len(eyes) != 2 or "top" not in cat:
        return None
    rail = u["y"] + u["slope"] * (cat["x"] - (q["box"][0] + .33 * width(q["box"]))) - u["thick"] / 2
    if c == "C9":
        return sure(cat["x"] >= q["box"][0] + .55 * width(q["box"]) and cat["x"] <= q["box"][2] + .02 * H and .01 * H <= rail - eyes[0]["box"][3] <= .1 * H, "two eyes above the right end of the upper rail", x=cat["x"], rail=round(rail, 1))
    if c == "C10":
        return band("SR-15.C10", (rail - cat["top"]) / height(w), "cat to window height")


def pipe_row(c, p, H, W):
    m, x = p["small"]["monster"], p["extras"]["pipe_left"]
    mouth, eyes = m.get("mouth"), m.get("eyes") or []
    least = 2 * (.012 * H) ** 2
    if c == "C1":
        return judge(x["px"] >= least and x["joined_rows"] >= .012 * H, x["px"] < 60 and x["joined_rows"] == 0, "something black grows out of the left slope of the front roof", "nothing stands on the left slope of the front roof", **x)
    if c == "C11":
        good = len(eyes) == 2 and mouth
        return sure(good and all(.5 <= width(e["box"]) / height(e["box"]) <= 1.05 for e in eyes), "two orange oval eyes above the mouth", eyes=eyes)
    if c == "C12" and len(eyes) == 2 and mouth:
        v = width(eyes[1]["box"]) * height(eyes[1]["box"]) / (width(eyes[0]["box"]) * height(eyes[0]["box"]))
        return judge(v >= 1.2, v <= 1.03, "the right eye is larger", "the right eye is not larger", ratio=round(v, 2))
    if not mouth:
        return None
    if c == "C4":
        b = x["box"]
        return sure(len(eyes) == 2 and x["joined_rows"] >= .012 * H and b[0] < mouth["box"][0] and b[3] > mouth["box"][3] + .02 * H, "eyes and mouth just above the bend of the pipe", mouth=mouth["box"], black=b)
    if c == "C5" and m.get("height"):
        return band("SR-16.C5", m["height"] / H, "monster to page height")
    if c == "C15" and m.get("body_width"):
        v = width(mouth["box"]) / m["body_width"]
        return judge(.5 <= v <= 1, v <= .25, "the mouth takes most of the body width", "the mouth is small", share=round(v, 3))
    if c == "C16" and mouth["deep_colour"]:
        r, g, b = mouth["deep_colour"]
        return sure(mouth["deep_share"] >= .15 and 42 <= r <= 150 and max(g, b) <= .35 * r, "dark red inside the mouth", colour=mouth["deep_colour"], share=mouth["deep_share"])
    if c == "C18" and mouth["bright_colour"] and mouth["deep_row"] is not None:
        return sure(mouth["bright_share"] >= .06 and mouth["bright_row"] >= max(.55, mouth["deep_row"] + .1) and mouth["bright_colour"][0] >= mouth["deep_colour"][0] + 50, "bright red below, brighter than the mouth", colour=mouth["bright_colour"], row=mouth["bright_row"])
    if c == "C19":
        return sure(mouth["pink_px"] >= 5, "a small pink spot inside the bright red", px=mouth["pink_px"])


def fit(wide, other):
    """One factor for all points measured from the bottom centre: [factor, largest deviation / drawing height, number of points]."""
    names = [n for n in wide if n in other]
    a = [v for n in names for v in wide[n]]
    b = [v for n in names for v in other[n]]
    k = sum(x * y for x, y in zip(a, b)) / sum(x * x for x in a)
    size = max(abs(v) for v in b)
    return k, max(abs(y - k * x) for x, y in zip(a, b)) / size, len(names)


def sizes_row(eid, vs):
    if eid == "SR-01.C15":
        far = {n: v["max_scroll"] for n, v in vs.items()}
        bars = {n: v["scrollbar"] for n, v in vs.items()}
        if any(max(q) > 2 for q in far.values()):
            return "FAIL", "the page scrolls", far
        still = all(max(q) == 0 for q in far.values()) and all(v["wheel_changed"] <= QUIET for v in vs.values()) and all(max(q) <= 0 for q in bars.values())
        return sure(still, "wheel and keys move nothing and there is no scroll bar at any of the three sizes", **far)
    pic = {n: v["picture"] for n, v in vs.items()}
    if eid == "SR-09.C5":
        off = {n: abs((q["house"]["left"] + q["house"]["right_end"]) / 2 - q["page"][0] / 2) / q["page"][0] for n, q in pic.items() if q.get("house")}
        off = {n: round(v, 4) for n, v in off.items()}
        return judge(len(off) == 3 and max(off.values()) <= .045, bool(off) and max(off.values()) >= .13, "the house is about in the middle at all three sizes", "the house is clearly off the middle", **off)
    if eid == "SR-09.C11":
        q = pic["narrow"]
        m, h = q["moon"]["box"], q["page"][1]
        tip = q["house"]["high"]["roof"]["tip"][1] + q["cut"]
        rows = q["sky"]["cloud_rows"]
        return sure(m[3] < .42 * h and rows[0] >= .1 and max(rows[4:]) <= .02 and tip - m[3] >= .08 * h, "moon and clouds at the top, sky between them and the house", moon=m, house_top=round(tip, 1), cloud_rows=rows)
    k = {n: fit(vs["wide"]["points"], vs[n]["points"]) if set(vs["wide"]["points"]) & set(vs[n]["points"]) else (0, 9, 0) for n in ("xwide", "narrow")}
    seen = {n: [round(v[0], 3), round(v[1], 4), v[2]] for n, v in k.items()}
    if eid == "SR-09.C9" and k["xwide"][2] >= 12 and k["xwide"][1] <= .02 and abs(k["xwide"][0] - 1) <= .01:
        return "FAIL", "the house keeps its size on a larger page", seen
    if min(v[2] for v in k.values()) < 12:
        return None
    together = all(v[1] <= .02 for v in k.values())
    if eid == "SR-09.C10":
        return sure(together, "all parts keep their places and stay at the page bottom", **seen)
    if eid == "SR-09.C9":
        moon = {n: width(pic[n]["moon"]["box"]) / width(pic["wide"]["moon"]["box"]) for n in k}
        return sure(together and k["xwide"][0] >= 1.08 and k["narrow"][0] <= .85 and all(abs(moon[n] / k[n][0] - 1) <= .05 for n in k), "house, post, fences, tomb and moon grow and shrink by one factor", moon={n: round(v, 3) for n, v in moon.items()}, **seen)


def dynamic_row(eid, facts):
    d = facts.get("dynamic")
    if not d:
        return None
    still = max(d["idle"])
    if eid == "DR-01.C1":
        return judge(still <= QUIET, still >= CHANGED, "all screenshots within 2 s are the same", "the page moves by itself", changed_px=d["idle"])
    if still > QUIET:
        return None
    worst = max([*d["hover"].values(), *d["more"].values(), *d["click"].values()], default=0)
    return judge(worst <= QUIET and len(d["places"]) >= 10, worst >= CHANGED, "pointing at and clicking on every part changes nothing", "the picture changes when pointed at or clicked", **{k: d[k] for k in ("places", "hover", "more", "click", "rules")})


ROWS = {"SR-01": sky_row, "SR-02": moon_row, "SR-03": ground_row, "SR-05": pole_row, "SR-06": fence_row, "SR-07": pumpkin_row, "SR-09": house_row, "SR-10": front_row,
        "SR-11": door_row, "SR-12": shared_row, "SR-13": right_row, "SR-14": high_row, "SR-15": balcony_row, "SR-16": pipe_row}


def decide_row(eid, facts):
    try:
        if eid in DYNAMIC:
            return dynamic_row(eid, facts)
        vs = facts["viewports"]
        if eid in SEVERAL_SIZES:
            return sizes_row(eid, vs) if set(vs) == set(VIEWPORTS) else None
        q, (group, c) = vs["wide"], eid.split(".")
        w, h = q["picture"]["page"]
        if group == "SR-04":
            return tomb_row(c, q["picture"], h, w, q["texts"])
        return ROWS[group](c, q["picture"], h, w)
    except Exception:
        return None   # a part is missing or drawn differently: the Judge decides


# ---- interface to the runtime: run the probe, replace the declared Judge slot ----
def _replace(row, verdict, reason, details, refs):
    original = [a for a in row.get("atoms", []) if a.get("atom_id") == "J1"]
    if len(original) != 1 or len(row["atoms"]) != 1:
        raise ValueError("Source-bound proof requires exactly the original declared J1 slot")
    atom = {"atom_id": "J1", "predicate": "source_bound_supplemental_fact",
            "property": original[0].get("property"), "verdict": verdict, "reason": reason,
            "decision_source": {"kind": "program", "implementation": VERSION},
            "original_declared_predicate": original[0].get("predicate"),
            "members": [], "observed": details, "evidence_refs": refs}
    row.update(verdict=verdict, reason=reason, atoms=[atom], judge_required=False,
               unresolved_atoms=["J1"] if verdict == "UNRESOLVED" else [], evidence_refs=refs,
               program_proof={"version": VERSION, "source": "subprocess probe of the subject HTML",
                              "details": details,
                              "judge_fallback": "uncertain measurements keep the Judge route; this row was certain"})


def _facts(packet):
    import json, subprocess, sys, tempfile
    from pathlib import Path
    work = Path(tempfile.mkdtemp(prefix="case272_px_"))
    request = {"html": packet["subject"]["output_path"], "viewports": VIEWPORTS,
               "environment": {"locale": "zh-CN", "timezone_id": "America/New_York"}}
    (work / "request.json").write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
    script = Path(__file__).resolve().parent / "case_page_facts.py"
    try:
        subprocess.run([sys.executable, "-I", str(script), str(work / "request.json"), str(work / "facts.json")],
                       check=True, timeout=300, capture_output=True)
        facts = json.loads((work / "facts.json").read_text(encoding="utf-8"))
        facts["work_dir"] = str(work)
        return facts
    except Exception:
        return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case272 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case272 proof source mismatch")
    result = copy.deepcopy(rows)
    if not any(r["evidence_id"] in PROGRAM_IDS for r in result):
        return result
    facts = _facts(packet)
    if facts is None:
        return result
    for row in result:
        eid = row["evidence_id"]
        if eid not in PROGRAM_IDS:
            continue
        outcome = decide_row(eid, facts)
        if outcome is None:
            continue
        verdict, reason, details = outcome
        details = dict(details, probe_version=facts.get("version"), work_dir=facts.get("work_dir"))
        _replace(row, verdict, reason, details, ["page_facts:" + eid])
    return result
