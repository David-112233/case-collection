"""Conservative case-263 program proofs before Light Judge.

decide_row() returns PASS/FAIL only when the measurement (case_page_facts.py: flat colours and borders in the screenshots, real scrolling,
real hovering and clicking) is certain; anything else keeps the row on its Judge route, and missing evidence never becomes FAIL.
- BANDS: each measure has a PASS band around the wording of the condition and a FAIL band well outside it; between the two the Judge decides.
- The conditions that the rules give to the Judge alone (decider "judge", 36) are never decided here.
- A part that the picture reader does not find (another drawing style, a missing part) gives no verdict here at all.
Bands written 2026-12-27 before any case-263 model output existed. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case263-program-proofs/1.0"
CASE_ID = "case-263"
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080}, "narrow": {"width": 500, "height": 800}}
# value: (PASS from, PASS to, FAIL below, FAIL above); None = never FAIL on that side
BANDS = {
    "SR-02.C5": (1.15, 2.0, .9, 3.0),        # road / grass height, "about one and a half times"
    "SR-02.C8": (.75, 1.35, .45, 2.0),       # path / door width, "about as wide"
    "SR-03.C4": (1.0, 1.06, None, 1.3),      # larger / smaller tree
    "SR-03.C5": (.38, .58, .27, .75),        # tree / main wall height, "nearly half", FAIL needs the floor line to agree
    "SR-04.C2": (.19, .36, .08, .5),         # roof / wall height, "about a quarter"
    "SR-04.C9": (0, .3, None, .9),           # outer chimney from the dormer middle, in dormer widths
    "SR-05.C7": (0, .09, None, .21),         # dormer from the middle of its wall piece, in widths of that piece
    "SR-06.C3": (1.0, 1.06, None, 1.35),     # largest / smallest tall window
    "SR-06.C5": (0, .08, None, .5),          # sideways shift between the floors, in window widths
    "SR-06.C6": (0, .15, None, .9),          # middle window from the dormer middle, in window widths
    "SR-06.C7": (1.65, 2.4, 1.15, 3.0),      # height / width of a tall window, "about twice"
    "SR-07.C4": (.095, .16, .0625, .2),      # tower / building width, "about an eighth"
    "SR-07.C5": (1.04, 1.26, .98, 1.5),      # tower wall / main wall height with its eave, "slightly higher"
    "SR-07.C9": (0, .025, None, .12),        # tower floor lines from the main ones, in wall heights
    "SR-08.C2": (0, .05, None, .22),         # big window from the tower middle, in tower widths
    "SR-08.C3": (.88, 1.14, .7, 1.45),       # height / width of a big window, "nearly square"
    "SR-08.C4": (.5, .66, .36, .85),         # big window / tower width, "a little over half"
    "SR-09.C1": (0, .015, None, .08),        # small tower from the middle, in building widths
    "SR-09.C5": (.14, .27, .1, 1 / 3),       # small tower / portico width, "about a fifth"
    "SR-10.C2": (.26, .42, .2, .5),          # portico / building width, "about a third"
    "SR-10.C4": (.2, .345, None, .5),        # pediment height / base, "less than about a third"
    "SR-10.C13": (.34, .52, .25, .6),        # clock / pediment height, "a good four tenths"
    "SR-10.C16": (1.0, 1.16, None, 1.6),     # longer / shorter hand
    "SR-11.C5": (0, .04, None, .3),          # spread of the spaces between the columns / their mean
    "SR-11.C10": (.31, .48, .12, .55),       # darker part of the shaft, "about four tenths"
    "SR-11.C13": (1.25, 2.0, 1.03, None),    # capital and base / shaft width, "about one and a half times"
    "SR-12.C3": (0, .05, None, .16),         # arched window foot from the feet of the second-floor windows, in wall heights
    "SR-12.C5": (1.8, 2.9, 1.5, 3.5),        # arched window height / width, "a good twice"
    "SR-12.C9": (.68, .97, .5, 1.12),        # door / first floor height, "slightly lower"
    "SR-12.C13": (.4, .6, .25, .75),         # height of the knobs in the door
    "SR-14.C7": (.57, .76, .5, 5 / 6),       # building / page width, "about two thirds"
    "SR-14.C8": (.4, .6, 1 / 3, 2 / 3),      # height to the flag top / building width, "about half"
}
PICTURE = {
    "SR-01.C1", "SR-01.C2", "SR-01.C3", "SR-02.C1", "SR-02.C2", "SR-02.C3", "SR-02.C4", "SR-02.C7", "SR-02.C9",
    "SR-03.C1", "SR-03.C2", "SR-03.C3", "SR-03.C6", "SR-03.C7", "SR-03.C8", "SR-03.C10", "SR-03.C13", "SR-03.C14", "SR-03.C15", "SR-03.C16", "SR-03.C17",
    "SR-04.C3", "SR-04.C5", "SR-04.C6", "SR-04.C8", "SR-04.C10", "SR-04.C11", "SR-04.C12",
    "SR-05.C1", "SR-05.C2", "SR-05.C3", "SR-05.C4", "SR-05.C5", "SR-05.C6", "SR-05.C9", "SR-05.C11", "SR-05.C12",
    "SR-06.C1", "SR-06.C2", "SR-06.C4", "SR-06.C8", "SR-06.C9", "SR-06.C11", "SR-06.C12", "SR-06.C13", "SR-06.C14", "SR-06.C15",
    "SR-07.C1", "SR-07.C2", "SR-07.C6", "SR-07.C7", "SR-07.C8", "SR-07.C11", "SR-07.C12", "SR-07.C14", "SR-07.C15", "SR-08.C1", "SR-08.C5", "SR-08.C8",
    "SR-09.C3", "SR-09.C4", "SR-09.C6", "SR-09.C7", "SR-09.C9", "SR-09.C10", "SR-09.C11", "SR-09.C12", "SR-09.C13", "SR-09.C14", "SR-09.C15", "SR-09.C16",
    "SR-10.C1", "SR-10.C5", "SR-10.C6", "SR-10.C7", "SR-10.C8", "SR-10.C10", "SR-10.C11", "SR-10.C12", "SR-10.C17",
    "SR-11.C1", "SR-11.C2", "SR-11.C3", "SR-11.C4", "SR-11.C6", "SR-11.C7", "SR-11.C8", "SR-11.C9", "SR-11.C12", "SR-11.C14", "SR-11.C17",
    "SR-12.C1", "SR-12.C2", "SR-12.C6", "SR-12.C7", "SR-12.C10", "SR-12.C11", "SR-12.C12", "SR-12.C14",
    "SR-13.C1", "SR-13.C3", "SR-13.C5", "SR-13.C6", "SR-13.C7", "SR-13.C8", "SR-13.C9", "SR-13.C10", "SR-13.C11",
    "SR-14.C5", "SR-14.C6"}
SEVERAL_SIZES = {"SR-01.C4", "SR-14.C4", "SR-14.C9", "SR-14.C10"}
QUIET = 6          # changed px that still count as the same picture
MOVED = 16         # changed px that are surely a change (the flag is about 23 x 12 px)
DYNAMIC = {"DR-01.C1", "DR-01.C2"}
PROGRAM_IDS = set(BANDS) | PICTURE | SEVERAL_SIZES | DYNAMIC


def band(eid, value, what):
    low, high, bad_low, bad_high = BANDS[eid]
    detail = {what: round(value, 4), "band": list(BANDS[eid])}
    if low <= value <= high:
        return "PASS", what + " fits the condition", detail
    if (bad_low is not None and value < bad_low) or (bad_high is not None and value > bad_high):
        return "FAIL", what + " is clearly off", detail
    return None


def bands(eid, values, what):
    """Several members, one verdict: PASS when all fit, FAIL when one is clearly off."""
    found = [band(eid, v, what) for v in values]
    failed = [f for f in found if f and f[0] == "FAIL"]
    if failed:
        return failed[0]
    return ("PASS", what + " fits the condition for every member", {what: [round(v, 4) for v in values], "band": list(BANDS[eid])}) if found and all(found) else None


def sure(flag, reason, **detail):
    return ("PASS", reason, detail) if flag else None


def either(good, bad, reason, wrong, **detail):
    return ("PASS", reason, detail) if good else ("FAIL", wrong, detail) if bad else None


def hsv(c):
    h, s, v = colorsys.rgb_to_hsv(*(min(255, max(0, x)) / 255 for x in c))
    return h * 360, s, v


light = lambda c: .299 * c[0] + .587 * c[1] + .114 * c[2]
apart = lambda a, b: max(abs(x - y) for x, y in zip(a, b))
mid = lambda b: (b[0] + b[1]) / 2
midx = lambda b: (b[0] + b[2]) / 2
grey = lambda c, low, high: hsv(c)[1] <= .12 and low <= light(c) <= high
cream = lambda c: 34 <= hsv(c)[0] <= 62 and .06 <= hsv(c)[1] <= .4 and hsv(c)[2] >= .78


def whole(s):
    """The foot of the walls was read over the whole building; a pale wall on a pale sky, for example, would give only a piece of it."""
    return bool(s) and s["base"][1] - s["base"][0] >= .88 * (s["box"][2] - s["box"][0])


def ground_row(eid, p):
    g, s = p["ground"], p.get("silhouette")
    page_w, page_h = g["page"]
    hue, sat, val = hsv(g["sky"])
    if eid == "SR-01.C1":
        full = s and s["sky_even"] >= .999 and not s["others"] and apart(g["foot_of_sky"], g["sky"]) <= 25
        return either(158 <= hue <= 184 and .22 <= sat <= .6 and val >= .7 and full, sat < .06 or hue < 120 or hue > 230 or val < .4,
                      "light blue-green sky down to the ground", "the sky has clearly another colour", colour=g["sky"])
    if eid == "SR-01.C2":
        return sure(s and s["sky_even"] >= .9995, "the sky is one even colour", share=s and s["sky_even"])
    if eid == "SR-01.C3":
        flag = (p.get("small_tower") or {}).get("flag")
        same = s and flag and abs(flag["box"][1] - s["box"][1]) <= 3 and g["road_even"] >= .999 and len(g["grass_gaps"]) <= 4
        return sure(same and not s["others"] and s["box"][0] > s["base"][0] - .04 * p["B"] and s["box"][2] < s["base"][1] + .04 * p["B"],
                    "nothing stands beside or above the building", box=s and s["box"])
    if not g.get("grass"):
        return None
    grass, road = g["road_top"] - g["grass_top"], page_h - g["road_top"]
    if eid == "SR-02.C1":
        share = grass / page_h
        return either(.008 <= share <= .06, share > .15, "a narrow strip of grass runs from edge to edge", "a large lawn", share=round(share, 4))
    if eid == "SR-02.C2":
        h, sa, v = hsv(g["grass"])
        return either(54 <= h <= 82 and sa >= .4 and v >= .5, h > 100 or h < 40 or sa < .12, "yellow-green grass", "the grass has clearly another colour", colour=g["grass"])
    if eid == "SR-02.C3":
        return sure(g["road_same_everywhere"] and road >= 6 and g["road_even"] > .97, "the road follows directly below the grass and reaches the page foot", road_px=road)
    if eid == "SR-02.C4":
        return either(grey(g["road"], 50, 115), light(g["road"]) < 25 or light(g["road"]) > 165 or hsv(g["road"])[1] > .35, "dark grey road", "the road has clearly another colour", colour=g["road"])
    if eid == "SR-02.C5":
        return band(eid, road / grass, "road to grass height")
    door = p.get("door")
    if len(g["path"]) != 1 or not door:
        return None
    path, dw = g["path"][0], door["box"][2] - door["box"][0]
    if eid == "SR-02.C7":
        return sure(abs(mid(path) - midx(door["box"])) <= .15 * dw, "one path joins the door to the road", path=path, door=door["box"])
    if eid == "SR-02.C8":
        return band(eid, (path[1] - path[0]) / dw, "path to door width")
    if eid == "SR-02.C9":
        return sure(True, "path and road are the same colour without a border", path=path)          # the path is found by the road's colour across the border
    return None


def tree_row(eid, p):
    trees, g = p.get("trees") or [], p["ground"]
    if eid == "SR-03.C1":
        return either(len(trees) == 2 and all(t.get("trunk") for t in trees), False, "two trees with trunks stand in front of the building", "", boxes=[t["box"] for t in trees])
    if len(trees) != 2:
        return None
    left, right = trees
    cols, door = p.get("columns") or [], p.get("door")
    trunk = [t.get("trunk") for t in trees]
    if eid in ("SR-03.C2", "SR-03.C3"):
        if len(cols) != 4 or not door or not all(trunk):
            return None
        x = midx(trunk[0 if eid == "SR-03.C2" else 1]["box"])
        if eid == "SR-03.C2":
            a, b = cols[0]["x"], cols[1]["x"]
            return either(a[1] - 2 <= x <= b[0] + 2, x < a[0] - .05 * p["B"] or x > door["box"][0], "the left tree stands between the first two columns", "the left tree stands clearly elsewhere", trunk=x, columns=[a, b])
        c, d = cols[3]["x"], midx(door["box"])
        far = x - d > d - midx(trunk[0]["box"]) + .015 * p["B"] if x > d else False
        return either(mid(c) < x <= c[1] + .02 * p["B"] and far, x < cols[2]["x"][1] or x > c[1] + .1 * p["B"], "the right tree stands before the last column, a little to its right, farther from the door",
                      "the right tree stands clearly elsewhere", trunk=x, column=c)
    size = [(t["box"][2] - t["box"][0], t["box"][3] - t["box"][1]) for t in trees]
    if eid == "SR-03.C4":
        return band(eid, max(max(size[0][k], size[1][k]) / min(size[0][k], size[1][k]) for k in (0, 1)), "larger to smaller tree")
    if eid == "SR-03.C5" and all(trunk) and p.get("H"):
        tall = [(t["trunk"]["box"][3] - t["box"][1]) / p["H"] for t in trees]
        lines = p["wall"]["lines"]
        at_line = len(lines) == 2 and all(abs(t["box"][1] - mid(lines[1])) <= .06 * p["H"] for t in trees)
        found = bands(eid, tall, "tree to wall height")
        return found if found and (found[0] == "FAIL" or at_line) else None
    if eid in ("SR-03.C6", "SR-03.C7", "SR-03.C8"):
        if not all(trunk):
            return None
        if eid == "SR-03.C6":
            thin = [(k["box"][2] - k["box"][0]) / s[0] for k, s in zip(trunk, size)]
            centred = [abs(midx(k["box"]) - midx(t["box"])) / s[0] for k, t, s in zip(trunk, trees, size)]
            return sure(max(thin) <= .2 and max(centred) <= .1 and all(k["fill"] > .85 for k in trunk), "a short thin trunk stands under the middle of each crown", width=thin, offset=centred)
        if eid == "SR-03.C7":
            c = [hsv(k["colour"]) for k in trunk]
            return sure(all((h <= 35 or h >= 350) and .15 <= v <= .5 and s >= .15 for h, s, v in c), "dark brown trunks", colours=[k["colour"] for k in trunk])
        foot = [k["box"][3] for k in trunk]
        return either(all(g["grass_top"] + 3 <= f <= g["road_top"] + 1 for f in foot), any(f > g["road_top"] + .3 * (g["page"][1] - g["road_top"]) for f in foot),
                      "both trunks end on the grass", "a trunk ends on the road", feet=foot, grass=[g["grass_top"], g["road_top"]])
    found = [t.get("discs") for t in trees]
    if not all(found) or any(min(d["agree"]) < .955 for d in found):
        return None
    a, b = found[0]["colours"], found[1]["colours"]
    if eid == "SR-03.C10":
        round_ = [(d["right_box"][2] - d["right_box"][0]) / (d["right_box"][3] - d["right_box"][1]) for d in found]
        return sure(all(.97 <= r <= 1.03 for r in round_), "redrawing three equal full circles gives the same crown", agree=[d["agree"] for d in found])
    green = lambda c, low, high: 95 <= hsv(c)[0] <= 175 and hsv(c)[1] >= .25 and low <= light(c) <= high
    la, lb = {k: light(c) for k, c in a.items()}, {k: light(c) for k, c in b.items()}
    d = {"left": a, "right": b}
    if eid == "SR-03.C13":
        return sure(green(a["top"], 85, 165) and hsv(a["top"])[1] >= .45 and la["top"] >= max(la["left"], la["right"]) + 15, "the back disc of the left tree is the brightest, a fresh green", **d)
    if eid == "SR-03.C14":
        return sure(all(green(c, 25, 75) for c in (a["left"], b["top"])) and la["left"] <= min(la["top"], la["right"]) - 10 and lb["top"] <= min(lb["left"], lb["right"]) - 10,
                    "very dark green, the darkest disc of each tree", **d)
    if eid == "SR-03.C15":
        return sure(green(a["right"], 55, 115) and la["left"] + 10 <= la["right"] <= la["top"] - 10, "medium dark green, between the other two", **d)
    if eid == "SR-03.C16":
        h = hsv(b["left"])[0]
        return sure(green(b["left"], 55, 110) and 143 <= h <= 178 and h >= hsv(a["right"])[0] + 3, "bluish dark green", **d)
    if eid == "SR-03.C17":
        return sure(green(b["right"], 115, 190) and lb["right"] >= max(lb["left"], lb["top"]) + 20, "light green, the lightest disc of the right tree", **d)
    return None


def roof_row(eid, p):
    wall, chim, dorm = p["wall"], p.get("chimneys"), p.get("dormers")
    H, roof = p["H"], wall["roof_colour"]
    if eid == "SR-04.C2":
        return band(eid, (wall["roof"][1] - wall["roof"][0]) / H, "roof to wall height")
    if eid == "SR-04.C3":
        return sure(grey(roof, 45, 105), "dark grey roof", colour=roof)
    if not chim:
        return None
    boxes = all(3 <= len(c["pieces"]) <= 4 for c in chim) and all((c["x"][1] - c["x"][0]) < .08 * p["B"] for c in chim)
    if eid == "SR-04.C5":
        return either(len(chim) == 4 and boxes, len(chim) in (1, 2, 3, 5, 6, 8) and boxes and p.get("middle_above_roof", 1) <= .1, "four chimneys", "another number of chimneys", x=[c["x"] for c in chim])
    if len(chim) != 4 or not boxes:
        return None
    c0 = chim[0]["pieces"]
    if eid == "SR-04.C6":
        same = all(len(c["pieces"]) == len(c0) and all(apart(q[2], r[2]) <= 4 and abs((q[1] - q[0]) - (r[1] - r[0])) <= 2 and abs((q[4] - q[3]) - (r[4] - r[3])) <= 3 for q, r in zip(c["pieces"], c0)) for c in chim)
        return sure(same, "all four are built of the same pieces", pieces=c0)
    tower = (p.get("small_tower") or {}).get("body")
    if eid == "SR-04.C8" and tower:
        return sure(chim[1]["x"][1] < tower["x"][0] - 2 and chim[2]["x"][0] > tower["x"][1] + 2, "one chimney stands free on each side of the small tower", inner=[chim[1]["x"], chim[2]["x"]], tower=tower["x"])
    if eid == "SR-04.C9" and dorm:
        return bands(eid, [abs(mid(c["x"]) - mid(d["face"])) / (d["face"][1] - d["face"][0]) for c, d in zip((chim[0], chim[3]), dorm)], "chimney from the dormer middle")
    if any(len(c["pieces"]) != 3 for c in chim):
        return None
    cap, body, foot = zip(*(c["pieces"] for c in chim))
    wide = lambda q: q[4] - q[3]
    if eid == "SR-04.C10":
        return sure(all(wide(q) >= wide(b) + 3 and wide(q) <= 1.6 * wide(b) and light(q[2]) >= light(b[2]) + 5 and q[1] - q[0] < b[1] - b[0] for q, b in zip(cap, body)), "a wider and lighter strip on top", cap=cap[0], body=body[0])
    if eid == "SR-04.C11":
        return sure(all(grey(b[2], 80, 170) and light(b[2]) >= light(roof) + 12 for b in body), "medium grey body, lighter than the roof", body=body[0][2], roof=roof)
    if eid == "SR-04.C12":
        return sure(all(wide(f) >= wide(b) + 3 and wide(f) <= 1.6 * wide(b) and apart(f[2], roof) <= 4 for f, b in zip(foot, body)), "a wider strip in the roof colour at the foot", foot=foot[0], body=body[0])
    return None


def wall_row(eid, p):
    wall, H, dorm = p["wall"], p["H"], p.get("dormers")
    lines, lit = wall["lines"], wall["lit"]
    if eid == "SR-05.C1":
        return sure(p.get("eave_gaps") and all(len(g) == 1 for g in p["eave_gaps"]) and wall["both_sides"] and wall["white"] and min(wall["white"][1] - wall["white"][0], 99) >= 4,
                    "a white strip runs along the wall, interrupted only by the dormers", gaps=p.get("eave_gaps"))
    if eid == "SR-05.C2" and wall["pale"]:
        c = wall["pale"][2]
        return sure(light(lit) + 12 < light(c) < 245 and 25 <= hsv(c)[0] <= 55 and .15 <= hsv(c)[1] < .55, "white above, a pale strip with the wall showing through below", pale=wall["pale"])
    if eid == "SR-05.C3":
        h, s, v = hsv(lit)
        return sure(30 <= h <= 46 and s >= .6 and v >= .85, "orange-yellow wall", colour=lit)
    good = len(lines) == 2 and wall["agree"] >= 6
    if eid == "SR-05.C4":
        return sure(good and wall["both_sides"], "two floor lines divide the wall into three floors", lines=lines)
    if not good:
        return None
    if eid == "SR-05.C5":
        c = [l[2] for l in lines]
        return sure(all(hsv(x)[1] >= .6 and 6 <= light(lit) - light(x) <= 60 and 20 <= hsv(x)[0] <= 44 for x in c), "deeper orange lines", lines=c, wall=lit)
    if eid == "SR-05.C6":
        top, g = wall["wall_top"], p["ground"]["grass_top"]
        f3, f2, f1 = mid(lines[0]) - top, mid(lines[1]) - mid(lines[0]), g - mid(lines[1])
        return either(f3 <= .8 * min(f1, f2) and max(f1, f2) <= 1.12 * min(f1, f2), f3 >= .95 * max(f1, f2), "the top floor is clearly lower, the other two are equal",
                      "the top floor is not lower than the others", floors=[round(v / H, 3) for v in (f3, f2, f1)])
    if not dorm:
        return None
    inner, port, cols = p["inner"], p["portico_x"], p["columns"]
    if eid == "SR-05.C7":
        # the wall piece ends at the outer column or at the beam above it: either reading of "the portico" may hold
        off = []
        for d, edges in zip(dorm, ((inner[0], (port[0], cols[0]["x"][0])), (inner[1], (port[1], cols[-1]["x"][1])))):
            off.append(min(abs(mid(d["face"]) - (edges[0] + e) / 2) / abs(edges[0] - e) for e in edges[1]))
        return bands(eid, off, "dormer from the middle of its wall piece")
    if eid == "SR-05.C9":
        return sure(all(apart(d["colour"], lit) <= 6 and "cover" in d for d in dorm), "the dormer fronts have the wall colour up into the gable", dormers=[d["colour"] for d in dorm], wall=lit)
    if not all("cover_x" in d for d in dorm):
        return None
    if eid == "SR-05.C11":
        return sure(all(grey(d["cover"], 80, 170) and light(d["cover"]) >= light(wall["roof_colour"]) + 12 for d in dorm), "a grey cover, lighter than the main roof, lies on the gables", cover=[d["cover"] for d in dorm])
    if eid == "SR-05.C12":
        over = [v / (d["face"][1] - d["face"][0]) for d in dorm for v in (d["face"][0] - d["cover_x"][0], d["cover_x"][1] - d["face"][1])]
        return sure(all(.02 <= v <= .25 for v in over), "the covers stand out a little on both sides", over=[round(v, 3) for v in over])
    return None


def sorted_windows(p):
    """Tall and small windows of the main wall by floor (1 to 3), only when the wall has its three floors."""
    w, lines, H = p.get("windows"), p["wall"]["lines"], p["H"]
    if not w or len(lines) != 2 or len(p.get("columns") or []) != 4 or len(w["bays"]) != 3 or w["left"] is None or w["right"] is None:
        return None
    groups = {"left": w["left"], "bay1": w["bays"][0], "bay2": w["bays"][1], "bay3": w["bays"][2], "right": w["right"]}
    tall, small, hidden = {1: [], 2: []}, [], []
    for name, found in groups.items():
        for q in found:
            x0, y0, x1, y1 = q["box"]
            y, h, wd = (y0 + y1) / 2, y1 - y0, x1 - x0
            floor = 3 if y < mid(lines[0]) else 2 if y < mid(lines[1]) else 1
            if q["tree"]:
                hidden.append((name, floor, q))
            elif not q.get("panes") or q["edge"]:
                continue
            elif floor == 3 and h < .2 * H:
                small.append((name, q))
            elif floor < 3 and h >= .15 * H and name != "bay2":
                tall[floor].append((name, q))
    return tall, small, hidden


def window_row(eid, p):
    found = sorted_windows(p)
    if not found:
        return None
    tall, small, hidden = found
    trees = [t["box"] for t in p.get("trees") or []]
    every = [q for f in (1, 2) for _, q in tall[f]]
    dorm = p.get("dormers") or []
    in_dormers = [d["windows"] for d in dorm]
    dw = [w[0] for w in in_dormers if len(w) == 1 and w[0].get("panes") and not w[0]["edge"]]
    size = lambda q: (q["box"][2] - q["box"][0], q["box"][3] - q["box"][1])
    # a first-floor window may stand behind a tree: every second-floor window has a partner below it or a tree in its place
    partner = lambda q: next((r for _, r in tall[1] if abs(midx(r["box"]) - midx(q["box"])) <= .3 * size(q)[0]), None)
    covered = lambda q: any(t[0] < q["box"][2] and t[2] > q["box"][0] for t in trees)
    second = [q for _, q in tall[2]]
    complete = len(second) == 8 and all(partner(q) or covered(q) for q in second) and len(tall[1]) >= 5 and all(any(partner(q) is r for q in second) for _, r in tall[1])
    pattern = [sum(1 for n, _ in tall[2] if n == k) for k in ("left", "bay1", "bay3", "right")]
    if eid == "SR-06.C1":
        return either(complete, len(second) <= 4 and len(second) > 0 and len(tall[1]) <= 4 and not hidden, "eight tall windows on each floor (some may stand behind a tree)", "clearly fewer windows", second=len(second), first=len(tall[1]))
    if eid == "SR-06.C2":
        good = len(dw) == 2 and all(abs(midx(w["box"]) - mid(d["face"])) <= .06 * (d["face"][1] - d["face"][0]) and size(w)[1] > 1.4 * size(w)[0] for w, d in zip(dw, dorm))
        return sure(good, "one tall window in the middle of each dormer", boxes=[w["box"] for w in dw])
    if eid == "SR-06.C4":
        return sure(complete and pattern == [3, 1, 1, 3], "three, one, one, three on both floors", second=pattern)
    if eid in ("SR-06.C3", "SR-06.C5", "SR-06.C6", "SR-06.C7") and complete and len(dw) == 2:
        if eid == "SR-06.C3":
            sizes = [size(q) for q in every + dw]
            return band(eid, max(max(s[k] for s in sizes) / min(s[k] for s in sizes) for k in (0, 1)), "largest to smallest tall window")
        if eid == "SR-06.C5":
            return bands(eid, [abs(midx(partner(q)["box"]) - midx(q["box"])) / size(q)[0] for q in second if partner(q)], "shift between the floors")
        if eid == "SR-06.C6" and pattern == [3, 1, 1, 3]:
            out = []
            for side, d in zip(("left", "right"), dorm):
                three = sorted((q for n, q in tall[2] if n == side), key=lambda q: q["box"][0])
                out.append(abs(midx(three[1]["box"]) - mid(d["face"])) / size(three[1])[0])
            return bands(eid, out, "middle window from the dormer middle")
        if eid == "SR-06.C7":
            return bands(eid, [size(q)[1] / size(q)[0] for q in every + dw], "height to width")
    big = [w for k in ("tower_windows_left", "tower_windows_right") for w in p.get(k) or [] if w.get("panes") and size(w)[1] > .15 * p["H"]]
    arch = arched(p)
    if eid in ("SR-06.C8", "SR-06.C9"):
        group = every + dw + big + ([arch] if arch else [])
        if not complete or len(dw) != 2 or len(big) != 6 or not arch:
            return None
        if eid == "SR-06.C8":
            thick = [min(q["thick"]) / size(q)[0] for q in group]
            return sure(all(cream(c) for q in group for c in q["frame_sides"]) and min(thick) >= .05, "cream frames everywhere (greyer in the shadow)", thinnest=round(min(thick), 3), colours=sorted({tuple(q["frame"]) for q in group}))
        return sure(all(grey(q["glass"], 40, 115) for q in group), "dark grey panes everywhere", colours=sorted({tuple(q["glass"]) for q in group}))
    names = [n for n, _ in small]
    if eid == "SR-06.C11":
        level = small and max(q["box"][1] for _, q in small) - min(q["box"][1] for _, q in small) <= 4
        return either(len(small) == 6 and level, 0 < len(small) <= 4 and level and not hidden, "six small windows in one row on the top floor", "clearly fewer small windows", number=len(small))
    if eid == "SR-06.C12":
        good = sorted(names) == ["bay1", "bay3", "left", "left", "right", "right"] and len(dorm) == 2
        for side, d in zip(("left", "right"), dorm):
            x = sorted(midx(q["box"]) for n, q in small if n == side)
            good = good and len(x) == 2 and x[0] < d["face"][0] and x[1] > d["face"][1]
        return sure(good, "one beside each side of the dormers, one in each outer bay", names=names)
    tiny = [q for _, q in small] + [w for k in ("roof_windows_left", "roof_windows_right") for w in p.get(k) or []] + (p.get("small_tower_windows") or [])
    if len(small) != 6 or len(tiny) != 9 or not all(q.get("panes") for q in tiny) or not every:
        return None
    if eid == "SR-06.C13":
        height = sorted(size(q)[1] for q in every)[len(every) // 2]
        return sure(all(1.08 * size(q)[0] <= size(q)[1] <= .5 * height for q in tiny), "small upright boxes, lower than half a tall window", sizes=[size(q) for q in tiny], tall=height)
    if eid == "SR-06.C14":
        return sure(all(cream(c) and min(q["thick"]) >= 1.5 for q in tiny for c in q["frame_sides"]), "thin pale yellow frames", colours=sorted({tuple(q["frame"]) for q in tiny}))
    if eid == "SR-06.C15":
        ok = lambda c: 35 <= light(c) <= 120 and (hsv(c)[1] <= .12 or (15 <= hsv(c)[0] <= 60 and hsv(c)[1] <= .5))
        return sure(all(ok(q["glass"]) for q in tiny), "dark grey-brown panes", colours=sorted({tuple(q["glass"]) for q in tiny}))
    return None


def tower_row(eid, p):
    t, wall, H, B = [p["tower_left"], p["tower_right"]], p.get("wall"), p.get("H"), p["B"]
    top = p["ground"]["grass_top"]
    if eid == "SR-07.C4" and abs(t[0]["width"] - t[1]["width"]) <= 4 and all("wall_top" in x for x in t):
        return bands(eid, [x["width"] / B for x in t], "tower to building width")
    if not wall or not all("wall_top" in x for x in t):
        return None
    kinds = [[q[0] for q in x["column"]] for x in t]
    same = all(abs(t[0][k] - t[1][k]) <= 4 for k in ("width", "wall_top", "tip")) and apart(t[0]["colour"], t[1]["colour"]) <= 3
    lighter = all(light(x["colour"]) >= light(wall["lit"]) + 4 for x in t)
    if eid == "SR-07.C1":
        return sure(same and all(x["wall_top"] < wall["wall_top"] for x in t) and lighter, "a tower stands at each end", widths=[x["width"] for x in t])
    if eid == "SR-07.C2":
        wins = [p.get(k) or [] for k in ("tower_windows_left", "tower_windows_right")]
        alike = [len(w) for w in wins] == [3, 3] and all(max(abs((a["box"][k] - a["box"][k - 2]) - (b["box"][k] - b["box"][k - 2])) for k in (2, 3)) <= 3 and abs(a["box"][1] - b["box"][1]) <= 3 and a["panes"] == b["panes"] for a, b in zip(*wins))
        mirrored = alike and all(abs((a["box"][0] - p["silhouette"]["base"][0]) - (p["silhouette"]["base"][1] - b["box"][2])) <= 4 for a, b in zip(*wins))
        return sure(same and mirrored and kinds[0] == kinds[1] and apart(t[0]["roof_colour"], t[1]["roof_colour"]) <= 3, "both towers have the same measures, colours and windows")
    if eid == "SR-07.C5":
        return bands(eid, [(top - x["wall_top"]) / (top - wall["top"]) for x in t], "tower wall to main wall height")
    if eid == "SR-07.C6":
        return sure(all(30 <= hsv(x["colour"])[0] <= 50 and hsv(x["colour"])[1] >= .5 for x in t) and lighter, "orange-yellow, a little lighter than the main wall", towers=[x["colour"] for x in t], wall=wall["lit"])
    if eid == "SR-07.C7":
        good = all(k[-2:] == ["line", "roof"] and light(x["colour"]) - light(x["column"][-2][3]) >= 10 for k, x in zip(kinds, t))
        return sure(good, "a deeper orange strip under each tower roof", strips=[x["column"][-2] for x in t])
    lines = [[q for q in x["column"][:-1] if q[0] == "line" and q[1] > x["wall_top"] + 3] for x in t]
    if eid == "SR-07.C8":
        return sure(all(len(l) == 2 for l in lines) and all(.01 * H < q[2] - q[1] < .1 * H for l in lines for q in l), "two deeper orange lines divide each tower into three floors", lines=lines)
    if eid == "SR-07.C9" and all(len(l) == 2 for l in lines) and len(wall["lines"]) == 2:
        return bands(eid, [abs((q[1] + q[2]) / 2 - mid(m)) / H for l in lines for q, m in zip(reversed(l), wall["lines"])], "tower line from main line")
    if eid == "SR-07.C11":
        return sure(all(grey(x["roof_colour"], 80, 165) and light(x["roof_colour"]) >= light(wall["roof_colour"]) + 12 for x in t), "medium grey, lighter than the main roof", towers=[x["roof_colour"] for x in t], main=wall["roof_colour"])
    if eid == "SR-07.C12":
        over = [v / x["width"] for x in t for v in x["roof_over"]]
        return either(all(.015 <= v <= .14 for v in over), all(v > .3 for v in over), "the roof foot stands out a little on both sides", "the roof foot stands out very far", over=[round(v, 3) for v in over])
    if eid == "SR-07.C14":
        tips = [x["tip"] for x in t]
        return either(all(v < wall["roof"][0] - 4 for v in tips), any(v > wall["roof"][0] + 6 for v in tips), "the tower tips rise above the main roof", "a tower tip stays below the main roof", tips=tips, roof=wall["roof"][0])
    if eid == "SR-07.C15":
        w = [p.get(k) or [] for k in ("roof_windows_left", "roof_windows_right")]
        x0, x1 = p["silhouette"]["base"]
        middle = [x0 + t[0]["width"] / 2, x1 - t[1]["width"] / 2]
        return sure(all(len(v) == 1 and v[0].get("panes") and abs(midx(v[0]["box"]) - m) <= .1 * x["width"] for v, m, x in zip(w, middle, t)), "one small window in the middle of each tower roof", boxes=[v[0]["box"] for v in w if v])
    big = [[w for w in p.get(k) or [] if w.get("panes")] for k in ("tower_windows_left", "tower_windows_right")]
    if eid == "SR-08.C1":
        good = all(len(b) == 3 for b in big) and all(len(l) == 2 for l in lines)
        for b, l in zip(big, lines):
            cut = sorted((q[1] + q[2]) / 2 for q in l)
            good = good and all(sum(w["box"][3] < c for w in b) == k + 1 and not any(w["box"][1] < c < w["box"][3] for w in b) for k, c in enumerate(cut))
        return sure(good, "three big windows on each tower, one per floor")
    if any(len(b) != 3 for b in big):
        return None
    group = big[0] + big[1]
    x0, x1 = p["silhouette"]["base"]
    if eid == "SR-08.C2":
        off = [abs(midx(w["box"]) - (x0 + t[0]["width"] / 2)) / t[0]["width"] for w in big[0]] + [abs(midx(w["box"]) - (x1 - t[1]["width"] / 2)) / t[1]["width"] for w in big[1]]
        return bands(eid, off, "window from the tower middle")
    if eid == "SR-08.C3":
        return bands(eid, [(w["box"][3] - w["box"][1]) / (w["box"][2] - w["box"][0]) for w in group], "height to width")
    if eid == "SR-08.C4":
        return bands(eid, [(w["box"][2] - w["box"][0]) / t[k // 3]["width"] for k, w in enumerate(group)], "window to tower width")
    if eid == "SR-08.C5":
        n = [w["panes"] for w in group]
        return either(all(v == [4, 4] for v in n), all(v in ([1, 1], [2, 2], [2, 1], [1, 2]) for v in n), "four by four panes", "clearly fewer panes", panes=n)
    if eid == "SR-08.C8":
        good, counts = True, []
        for w in group:
            for d in w.get("dots") or [[], []]:
                counts.append(len(d))
                steps = [b - a for a, b in zip(d, d[1:])]
                good = good and 5 <= len(d) <= 7 and max(steps) - min(steps) <= .12 * sum(steps) / len(steps)
        return sure(good, "about six dots per side, evenly spaced", dots=counts)
    return None


def small_tower_row(eid, p):
    s, B, wall, H = p.get("small_tower") or {}, p["B"], p["wall"], p["H"]
    body, bar, roof, mast, flag = (s.get(k) for k in ("body", "bar", "roof", "mast", "flag"))
    if not body or body["even_width"] < .95:
        return None
    w = body["width"]
    if eid == "SR-09.C1":
        return band(eid, abs(mid(body["x"]) - p["centre"]) / B, "small tower from the middle")
    tips = [p[k].get("tip") for k in ("tower_left", "tower_right")]
    if eid == "SR-09.C3" and roof and all(tips):
        return either(roof["y"][0] < min(tips) - .04 * H, roof["y"][0] > max(tips) + .04 * H, "its roof is the highest", "its roof is lower than the towers", roof=roof["y"][0], towers=tips)
    if eid == "SR-09.C4":
        h, sa, v = hsv(body["colour"])
        return either(40 <= h <= 58 and v >= .85 and light(body["colour"]) >= light(wall["lit"]) + 10, light(body["colour"]) <= light(wall["lit"]) - 6, "light yellow, lighter than the main wall", "not lighter than the main wall", colour=body["colour"], wall=wall["lit"])
    if eid == "SR-09.C5" and p.get("portico_x"):
        cols = p["columns"]
        return bands(eid, [w / (p["portico_x"][1] - p["portico_x"][0]), w / (cols[-1]["x"][1] - cols[0]["x"][0])], "small tower to portico width")
    if bar and bar["y"][1] <= body["y"][0] + .1 * H:
        if eid == "SR-09.C6":
            return sure(roof and roof["y"][1] <= bar["y"][0] + 3 and bar["rows"] >= 4, "a white strip lies between roof and body", bar=bar)
        if eid == "SR-09.C7":
            over = [body["x"][0] - bar["x"][0], bar["x"][1] - body["x"][1]]
            return either(all(.03 <= v / w <= .3 for v in over), all(abs(v) <= 1 for v in over), "the strip is a little wider than the body", "the strip ends with the body", over=over)
    if roof and roof["straight"] <= 2.5 and roof["y"][1] - roof["y"][0] >= .03 * H:
        tall = roof["y"][1] - roof["tip"] if roof["tip"] else roof["y"][1] - roof["y"][0]
        if eid == "SR-09.C9":
            return either(roof["width"] >= 1.35 * tall, roof["width"] < .85 * tall, "a flat triangle, wider than high", "a triangle that is higher than wide", width=roof["width"], height=tall)
        if eid == "SR-09.C10":
            return sure(grey(roof["colour"], 45, 110), "dark grey roof", colour=roof["colour"])
        if eid == "SR-09.C11" and bar:
            return sure(.88 <= roof["width"] / w <= 1.12 and roof["width"] <= bar["width"] + 1, "the roof foot is as wide as the body", roof=roof["width"], body=w, strip=bar["width"])
    if eid == "SR-09.C12":
        q = [v for v in p.get("small_tower_windows") or [] if v.get("panes")]
        return sure(len(q) == 1 and abs(midx(q[0]["box"]) - mid(body["x"])) <= .13 * w and abs((q[0]["box"][1] + q[0]["box"][3]) / 2 - sum(body["y"]) / 2) <= .25 * (body["y"][1] - body["y"][0]), "one small window near the middle of the body", box=[v["box"] for v in q])
    if eid == "SR-09.C13" and mast and roof:
        return sure(mast["width"] <= .1 * w and abs(mast["x"] - mid(roof["x"])) <= .05 * w and abs(mast["y"][1] - roof["y"][0]) <= 4 and mast["y"][1] - mast["y"][0] >= .03 * H and light(mast["colour"]) <= 125 and hsv(mast["colour"])[1] <= .3,
                    "a thin dark pole stands on the tip of the roof", mast=mast)
    if not flag:
        return None
    x0, y0, x1, y1 = flag["box"]
    if eid == "SR-09.C14" and mast and roof:
        return sure(abs(x0 - mast["x"]) <= 6 and y0 <= p["silhouette"]["box"][1] + 4 and y1 - y0 <= .65 * (roof["y"][0] - y0), "the flag hangs to the right of the upper end of the pole", box=flag["box"], mast=mast["x"])
    if eid == "SR-09.C15":
        h, sa, v = hsv(flag["colour"])
        return sure((h >= 352 or h <= 6) and sa >= .85 and v >= .85, "pure red", colour=flag["colour"])
    if eid == "SR-09.C16":
        return sure(flag["fill"] >= .95 and 1.6 <= (x1 - x0) / (y1 - y0) <= 2.6, "a full rectangle about twice as wide as high", size=[x1 - x0, y1 - y0], fill=flag["fill"])
    return None


def pediment_row(eid, p):
    q, B, wall, H = p.get("pediment"), p["B"], p["wall"], p["H"]
    if not q or max(q["straight"]) > 3:
        return None
    x0, x1 = q["base"]
    h, w, cx = q["low"] - q["tip"][1], x1 - x0, (x0 + x1) / 2
    even = abs(q["tip"][0] - cx) <= .02 * w
    cols = p.get("columns") or []
    if eid == "SR-10.C1":
        return sure(even and abs(cx - p["centre"]) <= .015 * B and len(cols) == 4 and p.get("beam"), "pediment, beam and columns stand in front of the middle of the building", base=q["base"])
    if eid == "SR-10.C2" and p.get("portico_x"):
        found = band(eid, (p["portico_x"][1] - p["portico_x"][0]) / B, "portico to building width")
        return found if found and (found[0] == "FAIL" or band(eid, w / B, "pediment to building width")) else None
    if not even:
        return None
    white, yellow = (lambda c: min(c) >= 248), (lambda c: 36 <= hsv(c)[0] <= 58 and hsv(c)[1] >= .5 and hsv(c)[2] >= .85)
    row, up = q["across"], [u for u in q["upwards"] if u]
    # its own white lower edge is visible: the foot of the triangle is not hidden behind the beam or the columns
    if eid in ("SR-10.C4", "SR-10.C5") and not (len(up) == 4 and all(len(u) > 1 and white(u[-1][0]) and u[-1][1] >= 3 and yellow(u[-2][0]) for u in up)):
        return None
    if eid == "SR-10.C4":
        return band(eid, h / w, "pediment height to base")
    if eid == "SR-10.C5":
        off = (q["low"] - wall["roof"][1]) / H
        third = (mid(wall["lines"][0]) - wall["wall_top"]) / H if wall["lines"] else .2
        return either(-.09 <= off <= .09, off > .5 * third + .05 or q["low"] < wall["roof"][0], "the foot of the pediment lies at the lower edge of the main roof", "the foot of the pediment lies clearly elsewhere", offset=round(off, 3))
    if eid == "SR-10.C6":
        tips = [p[k].get("tip") for k in ("tower_left", "tower_right")]
        tip = q["tip"][1]
        good = tip < wall["roof"][0] - 4 and all(tips) and all(-.12 <= (tip - t) / H <= .12 for t in tips)
        return either(good, tip > wall["roof"][0] + 6, "its tip rises above the roof, about as high as the towers", "its tip stays below the top of the roof", tip=tip, towers=tips, roof=wall["roof"][0])
    if eid == "SR-10.C7":
        return sure(all(r and white(r[0]) and white(r[-1]) and yellow(r[1]) and yellow(r[-2]) for r in row) and len(up) == 4 and all(white(u[-1][0]) and u[-1][1] >= 4 and yellow(u[-2][0]) for u in up), "white on all three sides")
    if eid == "SR-10.C8":
        good = all(len(r) >= 5 and yellow(r[1]) and yellow(r[2]) and apart(r[1], r[-2]) <= 4 and apart(r[2], r[-3]) <= 4 and light(r[2]) >= light(r[1]) + 5 for r in row)
        return sure(good, "gold outside, a lighter yellow inside", colours=row[1][1:3])
    c = q.get("clock")
    if not c or q.get("rings") != 1:
        return None
    a0, b0, a1, b1 = c["box"]
    d = ((a1 - a0) + (b1 - b0)) / 2
    if eid == "SR-10.C10":
        # "middle": sideways exactly, upwards anywhere between the half height and the centre of the triangle
        return sure(abs((a0 + a1) / 2 - cx) <= .02 * w and .42 <= ((b0 + b1) / 2 - q["tip"][1]) / h <= .72, "the clock sits in the middle of the pediment", box=c["box"])
    ring = c["round"] and c["ring_gaps"] == 0 and c["round"][1] - c["round"][0] <= .05 * d and .95 <= (a1 - a0) / (b1 - b0) <= 1.05
    if eid == "SR-10.C11":
        return sure(ring and min(c["face"]) >= 245 and c["face_share"] >= .6, "a round white face", face=c["face"], round=c["round"])
    if eid == "SR-10.C12":
        return sure(ring and .015 * d <= c["ring"] <= .16 * d and grey(c["ring_colour"], 40, 120), "a thin dark grey ring", ring=c["ring"], colour=c["ring_colour"])
    if eid == "SR-10.C13" and ring:
        return band(eid, d / h, "clock to pediment height")
    hands = c.get("hands") or []
    if len(hands) != 2 or min(v["slim"] for v in hands) < 1.8 or not ring:
        return None
    if eid == "SR-10.C16":
        return band(eid, max(v["length"] for v in hands) / min(v["length"] for v in hands), "longer to shorter hand")
    if eid == "SR-10.C17":
        a, b = sorted(hands, key=lambda v: v["axis"])
        inside = lambda v, low, high: low <= v["axis"] <= high and low - 6 <= v["tip"] <= high + 6
        far = lambda v, low, high: all(x < low - 20 or x > high + 20 for x in (v["axis"], v["tip"]))
        return either(inside(a, 93, 117) and inside(b, 213, 237), far(a, 90, 120) or far(b, 210, 240), "one hand between three and four, one between seven and eight", "a hand points clearly elsewhere", hands=hands)
    return None


def column_row(eid, p):
    cols, beam, B, q = p.get("columns") or [], p.get("beam"), p["B"], p.get("pediment")
    if eid == "SR-11.C1" and beam and q:
        return sure(beam[1] - beam[0] <= .06 * p["H"] and abs(beam[0] - q["low"]) <= 4 and grey(beam[2], 200, 243), "a thin light grey strip under the pediment", beam=beam)
    if eid == "SR-11.C2" and beam and q and len(cols) == 4:
        w = q["base"][1] - q["base"][0]
        over = [(q["base"][0] - beam[3]) / w, (beam[4] - q["base"][1]) / w]
        return sure(all(.005 <= v <= .12 for v in over) and beam[3] <= cols[0]["x"][0] and beam[4] >= cols[3]["x"][1], "the strip is a little wider than the pediment and covers all columns", over=[round(v, 3) for v in over])
    alike = len(cols) >= 2 and max(c["x"][1] - c["x"][0] for c in cols) <= 1.25 * min(c["x"][1] - c["x"][0] for c in cols)
    if eid == "SR-11.C3":
        return either(len(cols) == 4 and alike, len(cols) in (2, 3, 5, 6) and alike and beam, "four columns", "another number of columns", x=[c["x"] for c in cols])
    if len(cols) != 4 or not alike:
        return None
    width = [c["x"][1] - c["x"][0] for c in cols]
    if eid == "SR-11.C4":
        return sure(max(width) - min(width) <= 4 and all(len(c["tones"]) == len(cols[0]["tones"]) and all(apart(a[2], b[2]) <= 3 for a, b in zip(c["tones"], cols[0]["tones"])) for c in cols), "same width and colours", widths=width)
    if eid == "SR-11.C5":
        gaps = [b["x"][0] - a["x"][1] for a, b in zip(cols, cols[1:])]
        return band(eid, (max(gaps) - min(gaps)) / (sum(gaps) / 3), "spread of the spaces")
    top, H = p["ground"]["grass_top"], p["H"]
    capital = [c["above"][1] if len(c["above"]) > 1 else None for c in cols]
    # the lowest pieces above the grass, seen only where no tree stands in front
    trees = [t["box"] for t in p.get("trees") or []]
    free = [c for c in cols if not any(t[0] - 2 <= c["x"][1] and t[2] + 2 >= c["x"][0] for t in trees)]
    feet = [[r for r in c["below"] if r[1] <= top + 2 and min(r[2]) >= 200 and hsv(r[2])[1] <= .08] for c in cols]
    if eid == "SR-11.C6":
        above = all(k and beam and any(abs(r[0] - beam[0]) <= 2 and apart(r[2], beam[2]) <= 3 for r in c["above"]) for c, k in zip(cols, capital))
        return sure(above and all(f and abs(f[-1][1] - top) <= 3 for f in feet), "every column reaches from the strip to the grass")
    if eid == "SR-11.C7" and p.get("door") and beam:
        d = p["door"]["box"]
        w = beam[4] - beam[3]
        return sure(cols[0]["x"][0] - beam[3] <= .1 * w and beam[4] - cols[3]["x"][1] <= .1 * w and cols[1]["x"][1] <= d[0] + .1 * (d[2] - d[0]) and cols[2]["x"][0] >= d[2] - .1 * (d[2] - d[0]), "two at the ends, two beside the door")
    if eid == "SR-11.C8":
        return sure(all(max(c["widths"][:3]) - min(c["widths"][:3]) <= 2 and H / w >= 4 for c, w in zip(cols, width)) and all(max(c["widths"]) - min(c["widths"]) <= 2 for c in free) and len(free) >= 1, "slim shafts of constant width", widths=[c["widths"] for c in cols])
    two = all(len(c["tones"]) == 2 and c["tones"][1][0] - c["tones"][0][1] <= 2 for c in cols)
    if not two and eid in ("SR-11.C9", "SR-11.C10"):
        return None
    if eid == "SR-11.C9":
        good = all(22 <= hsv(a[2])[0] <= 50 and .15 <= hsv(a[2])[1] <= .45 and 28 <= hsv(b[2])[0] <= 55 and .04 <= hsv(b[2])[1] <= .25 and light(b[2]) >= light(a[2]) + 7 for a, b in (c["tones"] for c in cols))
        return sure(good, "pale apricot on the left, a lighter cream on the right", tones=[t[2] for t in cols[0]["tones"]])
    if eid == "SR-11.C10":
        return bands(eid, [(c["tones"][0][1] - c["tones"][0][0]) / w for c, w in zip(cols, width)], "darker part of the shaft")
    wide = lambda r: r[4] - r[3]
    # width of a capital: the white piece on its own (it may touch the white eave behind it)
    caps = [wide(k) / w for k, w in zip(capital, width) if k and wide(k) < 3 * w]
    bases = [max(wide(r) for r in f) / w for c, f, w in zip(cols, feet, width) if f and c in free]
    if eid == "SR-11.C12":
        good = all(k and min(k[2]) >= 225 and hsv(k[2])[1] <= .06 and .015 * H <= k[1] - k[0] <= .15 * H for k in capital) and len(caps) >= 2 and min(caps) >= 1.15
        return sure(good and all(f for f in feet) and bases and min(bases) >= 1.15, "each column has a block at the top and at the foot", capitals=[round(v, 2) for v in caps], bases=[round(v, 2) for v in bases])
    if eid == "SR-11.C13" and len(caps) >= 2 and bases:
        return bands(eid, caps + bases, "block to shaft width")
    if eid == "SR-11.C14":
        return sure(all(k and min(k[2]) >= 250 and k[1] - k[0] >= .025 * H for k in capital), "white capitals", colours=[k[2] for k in capital if k])
    if eid == "SR-11.C17":
        whole = [f for f in feet if len(f) == 2]          # behind a tree only the lower strip may be seen
        good = len(whole) >= 2 and all(min(f[0][2]) >= 250 and f[0][1] - f[0][0] > f[1][1] - f[1][0] for f in whole) and all(f and len(f) <= 2 and grey(f[-1][2], 200, 243) for f in feet)
        return sure(good, "white bases with a light grey strip at the foot", feet=[[r[2] for r in f] for f in feet])
    return None


def arched(p):
    w = p.get("windows")
    if not w or len(w["bays"]) != 3:
        return None
    found = [q for q in w["bays"][1] if q.get("panes") and q["box"][3] - q["box"][1] > .25 * p["H"]]
    return found[0] if len(found) == 1 else None


def door_row(eid, p):
    lines, H, top = p["wall"]["lines"], p["H"], p["ground"]["grass_top"]
    cols, a, d = p.get("columns") or [], arched(p), p.get("door")
    if len(cols) != 4 or len(lines) != 2:
        return None
    bay = [cols[1]["x"][1], cols[2]["x"][0]]
    if eid in ("SR-12.C1", "SR-12.C2", "SR-12.C3", "SR-12.C5", "SR-12.C6"):
        if not a:
            return None
        x0, y0, x1, y1 = a["box"]
        if eid == "SR-12.C1":
            return sure(d and abs(midx(a["box"]) - mid(bay)) <= .06 * (bay[1] - bay[0]) and abs(midx(a["box"]) - midx(d["box"])) <= .06 * (bay[1] - bay[0]) and y1 < d["box"][1], "one window above the door between the middle columns", box=a["box"])
        if eid == "SR-12.C2":
            return sure(y0 < lines[0][0] - .05 * H and y1 > lines[0][1] + .1 * H and y1 < lines[1][0] + 2, "it reaches from the second into the third floor over the line between them", box=[y0, y1], line=lines[0][:2])
        if eid == "SR-12.C3":
            found = sorted_windows(p)
            feet = sorted(q["box"][3] for _, q in found[0][2]) if found else []
            return band(eid, abs(y1 - feet[len(feet) // 2]) / H, "foot from the feet of the windows beside it") if len(feet) >= 4 else None
        if eid == "SR-12.C5":
            return band(eid, (y1 - y0) / (x1 - x0), "height to width")
        return either(a["panes"] == [2, 4], a["panes"] in ([1, 1], [2, 1], [1, 2], [2, 2]), "two columns and four rows of panes", "clearly fewer panes", panes=a["panes"])
    if not d:
        return None
    x0, y0, x1, y1 = d["box"]
    h, w = y1 - y0, x1 - x0
    middle = abs((x0 + x1) / 2 - mid(bay)) <= .05 * (bay[1] - bay[0])
    real = middle and w >= .5 * (bay[1] - bay[0]) and h >= .8 * w and d["area"] >= .6 * h * w
    if eid == "SR-12.C7":
        path = p["ground"]["path"]
        return sure(real and y1 >= top - 2 and len(path) == 1 and path[0][0] <= (x0 + x1) / 2 <= path[0][1], "the door stands on the ground between the middle columns, the path follows", box=d["box"])
    if not real:
        return None
    if eid == "SR-12.C9":
        return band(eid, h / (top - mid(lines[1])), "door to first floor height")
    if eid == "SR-12.C10":
        hue, s, v = hsv(d["colour"])
        return sure(38 <= hue <= 60 and .15 <= s <= .55 and v >= .9, "light yellow door", colour=d["colour"])
    one = len(d["line"]) == 1 and abs(mid(d["line"][0]) - (x0 + x1) / 2) <= .03 * w
    if eid == "SR-12.C11":
        return sure(one and d["line"][0][1] - d["line"][0][0] <= .06 * w and light(d["line_colour"]) <= 130 and hsv(d["line_colour"])[1] <= .25 and d["line_top"] <= .12, "one thin dark line divides the door", line=d["line"], colour=d.get("line_colour"))
    k = d.get("knobs") or []
    round_ = all(.7 <= (b[2] - b[0]) / (b[3] - b[1]) <= 1.45 and b[2] - b[0] <= .25 * w for b in (v["box"] for v in k))
    pair = one and len(k) == 2 and round_ and abs(midx(k[0]["box"]) + midx(k[1]["box"]) - 2 * mid(d["line"][0])) <= .05 * w and abs(k[0]["box"][1] - k[1]["box"][1]) <= 3
    if eid == "SR-12.C12":
        return sure(pair, "two dark knobs mirror each other", knobs=[v["box"] for v in k])
    if eid == "SR-12.C13" and pair:
        return band(eid, ((k[0]["box"][1] + k[0]["box"][3]) / 2 - y0) / h, "height of the knobs")
    if eid == "SR-12.C14":
        rim = d["rim"]
        return sure(all(r and min(r[0]) >= 205 and hsv(r[0])[1] <= .05 and .02 * w <= r[1] <= .2 * w for r in rim) and any(min(r[0]) >= 250 for r in rim if r), "a white edge follows the arch", rim=rim)
    return None


def shadow_row(eid, p):
    s, wall, H, B = p.get("shadows") or {}, p["wall"], p["H"], p["B"]
    lines, cols, top = s.get("lines") or [], p.get("columns") or [], p["ground"]["grass_top"]
    if len(lines) != 3 or [l["kind"] for l in lines] != ["LD", "DL", "LD"] or s["stray_LD"] > 12 or s["stray_DL"] > 12 or len(cols) != 4:
        return None
    first, second, third = lines
    at_y, at_x = (lambda l, y: l["m"] * y + l["n"]), (lambda l, x: (x - l["n"]) / l["m"])
    level = lambda y: (y - wall["wall_top"]) / H              # 0 = under the eave, 1 = foot of the wall
    if eid == "SR-13.C1":
        return sure(s["one_tone"] >= .9, "two slanted shadows of one tone", lines=lines)
    if eid == "SR-13.C3":
        return sure(all(-1.2 <= l["m"] <= -.83 for l in lines), "all borders rise to the right at about 45 degrees", slopes=[l["m"] for l in lines])
    if eid == "SR-13.C5":
        return sure(.7 <= s["factor"] <= .93, "the shaded wall is a deeper orange-brown", colour=s["colour"], factor=s["factor"])
    if any(l["m"] > -.5 for l in lines):
        return None
    inner = p["inner"]
    if eid == "SR-13.C6":
        wide = at_y(second, (wall["wall_top"] + top) / 2) - at_y(first, (wall["wall_top"] + top) / 2)
        return sure(abs(first["m"] - second["m"]) <= .06 and .18 * B <= wide <= .45 * B, "a wide band with parallel sides crosses the left half and the portico", width=round(wide / B, 3))
    if eid == "SR-13.C7":
        a, b = level(at_x(first, inner[0])), level(at_x(first, cols[0]["x"][0]))
        return sure(.7 <= a <= 1.1 and -.15 <= b <= .35, "from the foot of the wall by the left tower to the upper part of the first column", start=round(a, 3), end=round(b, 3))
    if eid == "SR-13.C8":
        d, trees = p.get("door"), p.get("trees") or []
        if not d or len(trees) != 2 or not trees[0].get("trunk"):
            return None
        a, b = level(at_x(second, mid(cols[3]["x"]))), abs(at_x(second, midx(d["box"])) - d["box"][1]) / H
        foot = abs(at_y(second, top) - midx(trees[0]["trunk"]["box"])) / B
        return sure(-.15 <= a <= .35 and b <= .12 and foot <= .04, "from the upper last column over the top of the door to the foot of the left tree", start=round(a, 3), door=round(b, 3), foot=round(foot, 3))
    if eid == "SR-13.C9":
        start = (inner[1] - at_y(third, wall["wall_top"])) / B
        foot = at_y(third, top)
        return sure(-.02 <= start <= .06 and cols[2]["x"][1] - .01 * B <= foot <= cols[3]["x"][0] + .01 * B, "from the eave by the right tower behind the last column to the foot of the wall between the last two", start=round(start, 3), foot=round(foot), columns=[cols[2]["x"], cols[3]["x"]])
    if eid == "SR-13.C10":
        return sure(s["lit_after_last"] <= .003, "no lit wall is left between this border and the right tower", lit=s["lit_after_last"])
    if eid == "SR-13.C11":
        w = p.get("windows")
        group = [q for q in [*(w["left"] or []), *(w["right"] or []), *w["bays"][0], *w["bays"][2]] if q.get("panes") and not q["tree"] and not q["edge"]] if w else []
        dark, lit = [q for q in group if q.get("light") == 2 and q["box"][3] - q["box"][1] > .15 * H], [q for q in group if q.get("light") == 1 and q["box"][3] - q["box"][1] > .15 * H]
        # tall windows deep in each shadow: left of the second border and right of the third
        in_first = [q for q in dark if midx(q["box"]) < at_y(second, q["box"][1])]
        in_second = [q for q in dark if midx(q["box"]) > at_y(third, q["box"][1])]
        frame = lambda q: light(q["frame"])
        good = lit and in_first and in_second and max(frame(q) for q in dark) <= .95 * min(frame(q) for q in lit) and all(20 <= hsv(q["frame"])[0] <= 65 and hsv(q["frame"])[1] <= .4 for q in dark)
        return sure(good, "the frames inside both shadows are darker as well", dark=[q["frame"] for q in dark][:3], lit=[q["frame"] for q in lit][:2])
    return None


def page_row(eid, p):
    s, g = p["silhouette"], p["ground"]
    page_w, page_h = g["page"]
    if not whole(s):
        return None
    if eid == "SR-14.C5":
        first, foot = s["box"][1] / page_h, g["grass_top"] / page_h
        return either(first >= .42 and foot >= .88, foot < .6 or first < .12, "the building stands in the lower half under a large empty sky", "the building stands clearly too high", top=round(first, 3), foot=round(foot, 3))
    if eid == "SR-14.C6":
        return sure(s["touches_grass"], "the foot of the walls meets the grass along the whole building")
    if eid == "SR-14.C7":
        return band(eid, (s["base"][1] - s["base"][0]) / page_w, "building to page width")
    if eid == "SR-14.C8" and (p.get("small_tower") or {}).get("flag"):
        return band(eid, (g["grass_top"] - s["box"][1]) / (s["base"][1] - s["base"][0]), "height to building width")
    return None


def sizes_row(eid, vs):
    if eid == "SR-01.C4":
        moved = {k: v["max_scroll"] for k, v in vs.items()}
        if any(max(m) > 2 for m in moved.values()):
            return "FAIL", "the page scrolls", moved
        return sure(not any(max(v["wheel_changed"], v["moving"]) > QUIET for v in vs.values()) and all(max(m) == 0 for m in moved.values()), "wheel and keys move nothing at any of the three sizes", **moved)
    box = {k: v["picture"].get("silhouette") for k, v in vs.items()}
    if eid == "SR-14.C9" and whole(box["wide"]) and whole(box["xwide"]):
        w, x = ([(b["base"][1] - b["base"][0]) / vs[k]["scale"], (b["box"][3] - b["box"][1]) / vs[k]["scale"]] for k, b in (("wide", box["wide"]), ("xwide", box["xwide"])))
        if all(abs(q / p - 1) <= .01 for p, q in zip(w, x)):
            return "FAIL", "the building keeps its size on a larger page", {"wide": w, "xwide": x}
    if not all(whole(b) for b in box.values()):
        return None
    css = {k: [c / vs[k]["scale"] for c in b["base"]] for k, b in box.items()}
    if eid == "SR-14.C4":
        off = {k: round(abs(mid(css[k]) - vs[k]["viewport"]["width"] / 2) / vs[k]["viewport"]["width"], 4) for k in css}
        return either(max(off.values()) <= .012, max(off.values()) >= .08, "the building is centred at all three sizes", "the building is clearly not centred", **off)
    width = {k: c[1] - c[0] for k, c in css.items()}
    height = {k: (box[k]["base"][1] and (vs[k]["picture"]["ground"]["grass_top"] - box[k]["box"][1]) / vs[k]["scale"]) for k in css}
    ground = {k: (vs[k]["picture"]["ground"]["page"][1] - vs[k]["picture"]["ground"]["grass_top"]) / vs[k]["scale"] for k in css}
    grow = {k: [round(m[k] / m["wide"], 3) for m in (width, height, ground)] for k in ("xwide", "narrow")}
    if eid == "SR-14.C9":
        if any(max(abs(v - 1) for v in grow[k][:2]) <= .01 for k in grow):
            return "FAIL", "the building keeps its size on another page size", grow
        if any(max(grow[k][:2]) / min(grow[k][:2]) >= 1.15 for k in grow):
            return "FAIL", "the building is stretched in one direction", grow
        cut = css["narrow"][0] <= 1 and css["narrow"][1] >= 499
        good = all(max(v) / min(v) <= 1.05 for v in grow.values()) and min(grow["xwide"]) >= 1.08 and max(grow["narrow"]) <= .85 and not cut
        trees = {k: [t[2] - t[0] for t in (vs[k]["picture"].get("trees") or [])] for k in ("xwide", "narrow")}
        base = [t["box"][2] - t["box"][0] for t in vs["wide"]["picture"].get("trees") or []]
        same = base and all(len(trees[k]) == len(base) and all(abs(a / vs[k]["scale"] / (b / vs["wide"]["scale"]) - grow[k][0]) <= .05 for a, b in zip(trees[k], base)) for k in trees)
        return sure(good and same, "building, trees and ground grow and shrink together", **grow)
    if eid == "SR-14.C10":
        d = {k: vs[k].get("differs_from_wide") for k in ("xwide", "narrow")}
        return sure(all(v is not None and v <= .012 for v in d.values()) and all(max(v[:2]) / min(v[:2]) <= 1.03 for v in grow.values()), "scaled to the same size, the drawings cover each other", **d)
    return None


def dynamic_row(eid, facts):
    d = facts.get("dynamic")
    if not d:
        return None
    still = d["idle_2s_changed_px"]
    if eid == "DR-01.C1":
        return either(still <= QUIET, still >= MOVED, "all screenshots within 2 s are identical", "the page moves by itself", changed_px=still)
    if still > QUIET:
        return None
    worst = max(d["hover_changed_px"] + d["click_changed_px"])
    return either(worst <= QUIET, worst >= MOVED, "pointing and clicking on every part changes nothing", "the picture changes when pointed at or clicked",
                  places=d["places"], hover=d["hover_changed_px"], click=d["click_changed_px"])


ROWS = {"SR-01": ground_row, "SR-02": ground_row, "SR-03": tree_row, "SR-04": roof_row, "SR-05": wall_row, "SR-06": window_row, "SR-07": tower_row, "SR-08": tower_row,
        "SR-09": small_tower_row, "SR-10": pediment_row, "SR-11": column_row, "SR-12": door_row, "SR-13": shadow_row, "SR-14": page_row}


def decide_row(eid, facts):
    try:
        if eid in DYNAMIC:
            return dynamic_row(eid, facts)
        vs = facts["viewports"]
        if set(vs) != set(VIEWPORTS):
            return None
        if eid in SEVERAL_SIZES:
            return sizes_row(eid, vs)
        return ROWS[eid[:5]](eid, vs["wide"]["picture"])
    except Exception:
        return None   # a part is missing or looks different: keep the Judge route


# ---- same interface as every case: run the probe, replace the declared Judge slot ----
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
    work = Path(tempfile.mkdtemp(prefix="case263_px_"))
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
        raise ValueError("Case263 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case263 proof source mismatch")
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
