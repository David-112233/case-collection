"""Conservative case-264 program proofs before Light Judge.

decide_row() returns PASS/FAIL only when the measurement (case_page_facts.py: hole edges, paper colours, shadows and brand text read from the
screenshots, visible text, real scrolling, real hovering and clicking) is certain; anything else keeps the row on its Judge route, and missing
evidence never becomes FAIL.
- BANDS: each measure has a PASS band around the wording of the condition and a FAIL band clearly outside the limit that the condition itself
  names; between the two the Judge decides.
- The conditions that the rules give to the Judge alone (decider "judge") are never decided here; SR-01.C3 and SR-06.C6 also stay with the Judge.
- Conditions about a numbered hole need exactly eight hole edges in the picture. With another count they stay with the Judge.
Bands written 2026-12-27 before any case-264 model output existed. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case264-program-proofs/1.0"
CASE_ID = "case-264"
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080}, "narrow": {"width": 500, "height": 800}}
# value: (PASS from, PASS to, FAIL below, FAIL above); None = never FAIL on that side
BANDS = {
    "SR-03.C10": (.23, .34, .185, .42),      # innermost hole / page width, "a little over a quarter"; limits 1/5 and 2/5
    "SR-03.C11": (.28, .42, .23, .52),       # innermost hole / page height, "about a third"; limits 1/4 and 1/2
    "SR-06.C7": (.4, .6, .32, .69),          # first text row / page width, "about half"; limits 1/3 and 2/3
    "SR-07.C6": (.85, 1.3, .6, 1.7),         # icon / letter E height, "about the same"
    "SR-07.C7": (0, .15, None, .45),         # icon middle from the middle of the E, in heights of the E
    "SR-07.C8": (.3, .75, .06, 1.08),        # space / icon width, "about half"; limits touching and one icon width
    "SR-08.C2": (.165, .4, None, None),      # stem of the E / its height, "bold"
    "SR-08.C3": (-1, .17, None, .36),        # middle space between the letters / height of the E, "rather tight"
    "SR-09.C3": (.15, .6, None, None),       # middle space between the letters / their height, "clearly spaced"
    "SR-09.C4": (.4, .62, .31, .78),         # tagline / letter E height, "about half"; limits 1/3 and 3/4
    "SR-09.C5": (.08, .88, 0, 1.06),         # space under the name / tagline height, "less than its height"; limits 0 and 1
}
PAPERS = {"SR-02.C1", "SR-02.C2", "SR-02.C3", "SR-02.C4", "SR-03.C1", "SR-03.C2", "SR-03.C7", "SR-03.C8", "SR-03.C9", "SR-03.C12", "SR-03.C13",
          "SR-03.C14", "SR-03.C15", "SR-03.C16", "SR-03.C17", "SR-04.C1", "SR-04.C2", "SR-04.C3", "SR-04.C4", "SR-04.C5", "SR-05.C1", "SR-05.C3", "SR-05.C5"}
BRAND = {"SR-06.C1", "SR-06.C2", "SR-06.C3", "SR-06.C8", "SR-07.C4", "SR-08.C4", "SR-08.C5"}
TEXT = {"SR-08.C1": "Enrichr", "SR-09.C1": "BUILT IN LAYERS"}
SEVERAL_SIZES = {"SR-01.C1", "SR-01.C2", "SR-06.C4", "SR-06.C5", "SR-06.C11", "SR-06.C12"}
DYNAMIC = {"DR-01.C1", "DR-01.C2"}
PROGRAM_IDS = set(BANDS) | PAPERS | BRAND | set(TEXT) | SEVERAL_SIZES | DYNAMIC
QUIET = 6          # changed px that still count as the same picture
MOVED = 60         # changed px that are surely a change


def hsv(c):
    h, s, v = colorsys.rgb_to_hsv(*(max(0, min(255, x)) / 255 for x in c))
    return h * 360, s, v


def green(c):
    h, s, v = hsv(c)
    return 100 <= h <= 175 and s >= .3


def band(eid, value, what):
    low, high, bad_low, bad_high = BANDS[eid]
    detail = {what: round(value, 4), "band": list(BANDS[eid])}
    if low <= value <= high:
        return "PASS", what + " is inside the band of the condition", detail
    if (bad_low is not None and value < bad_low) or (bad_high is not None and value > bad_high):
        return "FAIL", what + " is clearly outside the limits of the condition", detail
    return None


def middle(values):
    v = sorted(values)
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


# ------------------------------------------------------------------ papers and floor, 1280x900
def ladder(p):
    """The eight edges were found and followed, so hole k is holes[k - 1]."""
    return p.get("count") == 8 and p["ordered"] and sum(v == 8 for v in p["count_by_diagonal"]) >= 3 and p["count_rays"] >= 3


def extent(p, k):
    e = p["holes"][k - 1]
    return e["extent"] if e.get("extent") and e.get("fit_error_px", 99) <= .012 * p["page"][0] else None


def papers(eid, p):
    count, holes, layers, shade = p.get("count"), p["holes"], p.get("layers"), p.get("shade")
    if not count or not layers:
        return None
    W, H = p["page"]
    floor, paper = layers[0], layers[1:]
    eight = ladder(p)
    if eid == "SR-02.C1" and floor and paper[0]:
        a, b = floor["colour"], paper[0]["colour"]
        far = max(abs(x - y) for x, y in zip(a, b))
        if far >= 30 and holes[0]["seen_share"] >= .5:
            return "PASS", "a floor of another colour lies inside the innermost hole edge", {"floor": a, "innermost_paper": b, "difference": far}
    elif eid == "SR-02.C2" and floor and count >= 3:
        if 110 <= hsv(floor["colour"])[0] <= 172 and hsv(floor["colour"])[1] >= .3:
            return "PASS", "the floor is green", {"floor": floor["colour"], "hue": round(hsv(floor["colour"])[0], 1)}
    elif eid == "SR-02.C3" and floor and count >= 3 and all(paper[:3]):
        v, inner = hsv(floor["colour"])[2], [hsv(q["colour"])[2] for q in paper[:3]]
        if v >= max(inner) + .12 and v >= 1.8 * max(inner[:2]):
            return "PASS", "the floor is clearly lighter than the three inner papers", {"floor_value": round(v, 3), "paper_values": [round(x, 3) for x in inner]}
        if v <= min(inner) and eight:          # with another count the middle of the page may lie on a paper and not on the floor
            return "FAIL", "the floor is darker than all three inner papers", {"floor_value": round(v, 3), "paper_values": [round(x, 3) for x in inner]}
    elif eid == "SR-02.C4" and floor and count >= 3:
        v = hsv(floor["colour"])[2]
        if v <= .62:
            return "PASS", "the floor is not a glaring green", {"floor": floor["colour"], "value": round(v, 3)}
    elif eid == "SR-03.C1":
        nested = [h for h in holes if h["seen_share"] >= .25]
        if count >= 5 and p["ordered"] and len(nested) >= 5:
            return "PASS", "five or more hole edges lie one around the other", {"edges": count, "seen_share": [h["seen_share"] for h in holes]}
    elif eid == "SR-03.C2":
        d = {k: p[k] for k in ("count", "count_rays", "count_by_diagonal")}
        if eight:
            return "PASS", "eight hole edges can be counted", d
        # one edge more or less can be a very faint border between two papers: that stays with the Judge
        if (count <= 6 or count >= 10) and p["count_rays"] >= 8 and p["ordered"] and all(v == count for v in p["count_by_diagonal"]):
            return "FAIL", "the same number of hole edges, clearly not eight, is counted towards all four corners", d
    elif eid in ("SR-04.C1", "SR-04.C2", "SR-04.C3", "SR-04.C4", "SR-04.C5"):
        if count < 5 or not all(paper):
            return None
        colours = [q["colour"] for q in paper]
        value = [hsv(c)[2] for c in colours]
        d = {"papers_from_inside": colours}
        if eid == "SR-04.C1" and all(green(c) or max(c) <= 24 for c in colours) and sum(green(c) for c in colours) >= count - 1:
            return "PASS", "all papers are green, the innermost may be nearly black", d
        if eid == "SR-04.C2":
            steps = [round(255 * (b - a), 1) for a, b in zip(value, value[1:])]
            if min(steps) >= 1.5:
                return "PASS", "every paper is lighter than the one inside it", dict(d, steps=steps)
            if max(steps) <= -1.5 or max(abs(s) for s in steps) < .75:
                return "FAIL", "the papers get lighter towards the inside or all have one colour", dict(d, steps=steps)
        if eid == "SR-04.C3" and green(colours[-1]):
            h, s, v = hsv(colours[-1])
            if .2 <= v <= .5 and s >= .5:
                return "PASS", "the outermost paper is a clear dark green", d
            if v < .1:
                return "FAIL", "the outermost paper is nearly black", d
        if eid == "SR-04.C4":
            if value[0] <= .16:
                return "PASS", "the innermost paper is nearly black", d
            if green(colours[0]) and value[0] >= .3 and max(value) - min(value) > .06:
                return "FAIL", "the innermost paper is clearly green", d
        if eid == "SR-04.C5" and max(q["grain"] for q in paper) <= 1.6:
            return "PASS", "no texture: brightness changes evenly along every paper", {"grain": [q["grain"] for q in paper]}
    elif eid.startswith("SR-05."):
        if not all(shade) or not eight:
            return None
        look = lambda k, name: (shade[k] or {}).get(name)
        if eid == "SR-05.C1":
            dark = [max([look(k, n)["darkening"] for n in ("upper", "lower") if look(k, n)], default=None) for k in range(8)]
            if None not in dark and min(dark) >= .3:
                return "PASS", "the picture is clearly darker just inside all eight hole edges", {"darkening": dark}
        if eid == "SR-05.C3":
            under = [q["colour"] for q in layers[:8]]
            c = [(look(k, "upper") or look(k, "lower") or {}).get("colour") for k in range(8)]
            if None not in c and all(all(x <= y + 3 for x, y in zip(a, b)) and max(a) < .8 * max(b) for a, b in zip(c, under)):
                return "PASS", "the shadow only darkens the layer under it, without a colour of its own", {"shadow": c, "layer": under}
        if eid == "SR-05.C5":
            pairs = [(look(k, "top")["darkening"], look(k, "bottom")["darkening"]) for k in range(6) if look(k, "top") and look(k, "bottom")]
            if len(pairs) >= 4:
                d = {"darkening_top_bottom": pairs}
                if all(a >= b + .12 for a, b in pairs):
                    return "PASS", "the shadow is clearly deeper under the upper edges than above the lower ones", d
                if all(a <= b + .01 for a, b in pairs):
                    return "FAIL", "the shadow is not deeper under the upper edges", d
    elif eid in ("SR-03.C10", "SR-03.C11"):          # only the innermost hole
        e = extent(p, 1) if count >= 3 and p["ordered"] else None
        if e and eid == "SR-03.C10":
            return band(eid, (e[2] - e[0]) / W, "innermost_width_share")
        if e:
            return band(eid, (e[3] - e[1]) / H, "innermost_height_share")
    elif eight:
        return numbered(eid, p, W, H)
    return None


def numbered(eid, p, W, H):
    """Conditions about hole 1, 2, ... 8 counted from the inside."""
    holes = p["holes"]
    e = {k: extent(p, k) for k in range(1, 9)}
    if eid == "SR-03.C7":
        off = []
        for k in range(1, 7):
            b = e[k] or (holes[5]["seen_box"] if k == 6 and holes[5].get("seen_box") else None)
            if not b:
                return None
            off.append([round((b[0] + b[2]) / 2 / W - .5, 4), round((b[1] + b[3]) / 2 / H - .5, 4)])
        if all(abs(x) <= .055 and abs(y) <= .055 for x, y in off):
            return "PASS", "the inner six holes are centred on the page", {"offset_share": off}
    elif eid in ("SR-03.C8", "SR-03.C9"):
        width = []
        for s in p["spaces"]:
            v = [s[n] / full for n, full in (("horizontal", W), ("vertical", H)) if s[n]]
            if not v:
                return None
            width.append(round(sum(v) / len(v), 4))
        across = [s["horizontal"] / W for s in p["spaces"] if s["horizontal"]]
        d = {"ring_widths_page_share": width, "smallest_px": [s["smallest"] for s in p["spaces"]]}
        if eid == "SR-03.C8" and max(width) <= 1.9 * min(width) and min(s["smallest"] for s in p["spaces"]) >= .012 * W:
            return "PASS", "the ring widths are similar and no edges touch", d
        if eid == "SR-03.C9" and len(across) >= 6:
            d["horizontal_page_share"] = [round(v, 4) for v in across]
            if sum(.032 <= v <= .08 for v in across) >= len(across) - 1:
                return "PASS", "the rings are about a twentieth of the page width", d
            if sum(v < .021 for v in across) >= 5 or sum(v > .115 for v in across) >= 5:
                return "FAIL", "most rings are clearly outside the limits of the condition", d
    elif eid == "SR-03.C12":
        if all(e[k] and e[k][0] > .002 * W and e[k][1] > .002 * H and e[k][2] < .998 * W and e[k][3] < .998 * H for k in range(2, 6)):
            return "PASS", "holes two to five lie completely inside the page", {"extents": {k: e[k] for k in range(2, 6)}}
    elif eid == "SR-03.C13":
        h = holes[5]
        b = h.get("seen_box")
        if not b:
            return None
        d = {"box": b, "off_page_rays": len(h["off_page_deg"])}
        if b[1] <= .02 * H and b[3] >= .98 * H and b[0] >= .03 * W and b[2] <= .985 * W and h["seen_left"] and len(h["off_page_deg"]) <= 36:
            return "PASS", "the sixth hole just reaches the upper and lower page edge and keeps clear of the sides", d
        if e[6] and e[6][1] > .08 * H and e[6][3] < .92 * H:
            return "FAIL", "the sixth hole stays far from the upper and lower page edge", d
    elif eid in ("SR-03.C14", "SR-03.C15", "SR-03.C16"):
        seven, eighth = holes[6], holes[7]
        inside = [bool(e[k] and e[k][1] > .01 * H and e[k][3] < .99 * H) for k in (7, 8)]
        d = {"seventh": seven.get("seen_box"), "eighth": eighth.get("seen_box"), "right_gap": [seven.get("right_gap"), eighth.get("right_gap")]}
        if eid == "SR-03.C16":
            if any(inside):
                return "FAIL", "the seventh or eighth hole lies completely inside the page height", d
            if all(q.get("seen_box") and not q["seen_up"] and not q["seen_down"] and q["seen_box"][1] <= .04 * H and q["seen_box"][3] >= .96 * H for q in (seven, eighth)):
                return "PASS", "the seventh and eighth hole are cut off by the upper and lower page edge", d
        elif eid == "SR-03.C14" and seven.get("seen_box"):
            if seven["seen_left"] and seven["seen_box"][0] > .01 * W and seven["seen_box"][2] >= .985 * W and seven["right_gap"] is not None and seven["right_gap"] <= .42:
                return "PASS", "the seventh hole shows its left arc and reaches the right page edge", d
        elif eid == "SR-03.C15" and eighth.get("seen_box"):
            if eighth["seen_left"] and all(eighth["right_corners"]) and eighth["right_gap"] is not None and eighth["right_gap"] >= .5:
                return "PASS", "the eighth hole shows its left arc and, on the right, only the two corners", d
    return None


def narrow_shape(p):
    """SR-03.C17 at 500x800: height / width of the inner holes that lie inside the page."""
    if not p.get("count") or p["count"] < 3 or not p["ordered"]:
        return None
    ratio = [round((e[3] - e[1]) / (e[2] - e[0]), 3) for e in (extent_loose(p, k) for k in range(1, min(5, p["count"]) + 1)) if e]
    if len(ratio) < 2:
        return None
    if min(ratio) >= 1.2:
        return "PASS", "in the narrow page the holes are clearly taller than wide", {"height_to_width": ratio}
    if max(ratio) <= 1.03:
        return "FAIL", "in the narrow page the holes are not taller than wide", {"height_to_width": ratio}
    return None


def extent_loose(p, k):
    e = p["holes"][k - 1]
    return e["extent"] if e.get("extent") and e.get("fit_error_px", 99) <= .02 * p["page"][0] else None


# ------------------------------------------------------------------ brand text
def whole(b):
    return b["name"] and b["name"].get("E") and b["icon"] and b["tag"] and b["lemon_rows"] == 2


def brand(eid, b, text):
    name, icon, tag = b["name"], b["icon"], b["tag"]
    if eid == "SR-06.C1":
        if whole(b) and "enrichr" in text.lower() and "built in layers" in " ".join(text.lower().split()):
            return "PASS", "icon, name and tagline are there", {"icon": icon["box"], "name": name["box"], "tag": tag["box"]}
        return None
    if not whole(b):
        return None
    N, I, T, E = name["box"], icon["box"], tag["box"], name["E"]["box"]
    eh = E[3] - E[1]
    if T[3] < E[1] + 1 and eid.startswith("SR-09."):
        return None                    # tagline above the name: SR-06.C2 owns that
    if eid == "SR-06.C2":
        if T[1] > max(E[3], I[3]) - 1:
            return "PASS", "icon and name share a row, the tagline is a row below them", {"icon": I, "name": N, "tag": T}
        if T[3] < min(N[1], I[1]) + 1:
            return "FAIL", "the tagline is above the name", {"icon": I, "name": N, "tag": T}
    elif eid == "SR-06.C3":
        if I[2] <= N[0]:
            return "PASS", "the icon is left of the name", {"icon": I, "name": N}
        if I[0] >= N[2]:
            return "FAIL", "the icon is right of the name", {"icon": I, "name": N}
    elif eid == "SR-06.C7":
        return band(eid, (max(N[2], I[2]) - min(N[0], I[0])) / VIEWPORTS["wide"]["width"], "row_width_share")
    elif eid == "SR-06.C8":
        d = {"icon": icon["colour"], "tag": tag["colour"]}
        if all(60 <= hsv(q["colour"])[0] <= 80 and hsv(q["colour"])[1] >= .5 and hsv(q["colour"])[2] >= .8 for q in (icon, tag)):
            return "PASS", "icon and tagline are bright lemon", d
    elif eid == "SR-07.C4":
        if icon["spread"] <= 3 and icon["fill"] >= .45:
            return "PASS", "the inside of the icon has one colour", {"spread": icon["spread"], "fill": icon["fill"]}
    elif eid == "SR-07.C6":
        return band(eid, (I[3] - I[1]) / eh, "icon_to_letter_height")
    elif eid == "SR-07.C7":
        return band(eid, abs((I[1] + I[3]) / 2 - (E[1] + E[3]) / 2) / eh, "icon_middle_off")
    elif eid == "SR-07.C8" and I[2] <= N[0]:
        return band(eid, (N[0] - I[2]) / (I[2] - I[0]), "space_to_icon_width")
    elif eid == "SR-08.C2" and name["E"]["stem"]:
        return band(eid, name["E"]["stem"] / eh, "stem_to_letter_height")
    elif eid == "SR-08.C3" and name["column_runs"] in (6, 7):
        return band(eid, middle(name["letter_gaps"]) / eh, "letter_space_to_height")
    elif eid in ("SR-08.C4", "SR-08.C5"):
        c = name["E"]["colours"]
        d = {"from_top_to_foot": c, "sideways_change": name.get("sideways_change")}
        top, foot = c[0], c[-1]
        if eid == "SR-08.C4":
            if min(top) >= 222 and 0 <= max(top) - min(top) <= 34 and top[0] >= top[2] - 2:
                return "PASS", "the top of the name is off-white", d
        else:
            value = [max(q) for q in c]
            if (all(a >= b - 1 for a, b in zip(value, value[1:])) and value[0] - value[-1] >= 30 and 90 <= hsv(foot)[0] <= 180 and .05 <= hsv(foot)[1] <= .4
                    and value[-1] >= 90 and (name.get("sideways_change") or 0) <= 6):
                return "PASS", "the name turns evenly into a greyish green towards its foot", d
            if value[0] - value[-1] <= 3 and (name.get("sideways_change") or 0) <= 3 and max(abs(x - y) for x, y in zip(top, foot)) <= 5:
                return "FAIL", "the name has the same colour at the top and at the foot", d
    elif eid == "SR-09.C3" and len(tag["gaps"]) >= 8:
        return band(eid, middle(tag["gaps"]) / (T[3] - T[1]), "letter_space_to_height")
    elif eid == "SR-09.C4":
        return band(eid, (T[3] - T[1]) / eh, "tagline_to_letter_height")
    elif eid == "SR-09.C5":
        return band(eid, (T[1] - E[3]) / (T[3] - T[1]), "space_to_tagline_height")
    return None


# ------------------------------------------------------------------ several page sizes, movement
def sizes(eid, vs):
    names = list(VIEWPORTS)
    if eid == "SR-01.C2":
        d = {n: {"max_scroll": vs[n]["max_scroll"], "gutter": vs[n]["gutter"]} for n in names}
        if any(max(v["max_scroll"]) > 2 or max(v["gutter"]) > 0 for v in d.values()):
            return "FAIL", "a scrollbar is shown or real wheel and key input moves the page", d
        return "PASS", "no scrollbar, and real wheel and key input does not move the page at the three sizes", d
    if eid == "SR-01.C1":
        wide = vs["wide"]["picture"]
        p = wide["papers"]
        if not ladder(p) or not p["layers"][8]:
            return None
        outer = p["layers"][8]["colour"]
        d = {n: {"corners": vs[n]["picture"]["border"]["corners"], "brightest": max(vs[n]["picture"]["border"][k]["brightest"] for k in ("top", "bottom", "left", "right"))} for n in names}
        if all(all(max(abs(x - y) for x, y in zip(c, outer)) <= 10 for c in v["corners"]) and v["brightest"] <= max(outer) + 10 for v in d.values()):
            return "PASS", "the outermost paper fills the corners and nothing lighter shows along the page edges at the three sizes", dict(d, outermost_paper=outer)
        return None
    b = {n: vs[n]["picture"]["brand"] for n in names}
    if not all(whole(v) for v in b.values()):
        return None
    if eid in ("SR-06.C4", "SR-06.C5"):
        d, worst = {}, 0
        for n in names:
            W, H = VIEWPORTS[n]["width"], VIEWPORTS[n]["height"]
            N, I, T = (b[n][k]["box"] for k in ("name", "icon", "tag"))
            row = [min(N[0], I[0]), max(N[2], I[2])]
            if eid == "SR-06.C4":
                off = [round((row[0] + row[1]) / 2 / W - .5, 4), round((T[0] + T[2]) / 2 / W - .5, 4)]
            else:
                off = [round((min(N[1], I[1]) + max(T[3], I[3])) / 2 / H - .5, 4)]
            d[n] = off
            worst = max(worst, *(abs(v) for v in off))
        good, bad = (.02, .07) if eid == "SR-06.C4" else (.04, .12)
        if worst <= good:
            return "PASS", "centred at the three sizes", {"offset_share": d}
        if worst >= bad:
            return "FAIL", "clearly off the centre", {"offset_share": d}
        return None
    wide, narrow = b["wide"], b["narrow"]
    W = VIEWPORTS["narrow"]["width"]
    size = {n: {"row": max(v["name"]["box"][2], v["icon"]["box"][2]) - min(v["name"]["box"][0], v["icon"]["box"][0]), "tag": v["tag"]["box"][2] - v["tag"]["box"][0],
                "E": v["name"]["E"]["box"][3] - v["name"]["E"]["box"][1], "tag_height": v["tag"]["box"][3] - v["tag"]["box"][1]} for n, v in (("wide", wide), ("narrow", narrow))}
    boxes = [narrow[k]["box"] for k in ("name", "icon", "tag")]
    if eid == "SR-06.C11":
        if size["narrow"]["E"] < .8 * size["wide"]["E"] and size["narrow"]["tag_height"] < .8 * size["wide"]["tag_height"] and all(q[0] >= 2 and q[2] <= W - 2 for q in boxes):
            return "PASS", "the text is smaller in the narrow page and both rows lie inside it", {"sizes": size, "narrow_boxes": boxes}
        return None
    if eid == "SR-06.C12":
        same = [size[n]["row"] / size[n]["E"] for n in ("wide", "narrow")]
        tag = [size[n]["tag"] / size[n]["tag_height"] for n in ("wide", "narrow")]
        d = {"row_to_letter": same, "tag_to_height": tag, "narrow_boxes": boxes}
        # a wrapped row would lose about half of its length against its letter height
        if .8 <= same[1] / same[0] <= 1.25 and .8 <= tag[1] / tag[0] <= 1.6 and narrow["tag"]["box"][1] >= narrow["name"]["E"]["box"][3] - 1:
            return "PASS", "both rows keep their proportions in the narrow page, nothing is wrapped", d
    return None


def movement(eid, dyn):
    if eid == "DR-01.C1":
        d = {k: dyn[k] for k in ("idle_steps",)}
        if max(dyn["idle_steps"]) <= QUIET:
            return "PASS", "screenshots over two seconds are the same", d
        if max(dyn["idle_steps"]) >= MOVED:
            return "FAIL", "the page changes while nothing is done", d
        return None
    d = {k: dyn[k] for k in ("places", "hover_changed_px", "click_changed_px", "idle_steps")}
    if max(dyn["idle_steps"]) > QUIET:
        return None                    # moves by itself (DR-01.C1); a reaction cannot be told apart
    changed = max(dyn["hover_changed_px"] + dyn["click_changed_px"])
    if changed <= QUIET:
        return "PASS", "nothing changes when the pointer moves, rests or clicks", d
    if changed >= MOVED:
        return "FAIL", "the page changes when the pointer moves or clicks", d
    return None


def _decide(eid, facts):
    try:
        if eid in DYNAMIC:
            return movement(eid, facts["dynamic"]) if facts.get("dynamic") else None
        vs = facts["viewports"]
        if eid in SEVERAL_SIZES:
            return sizes(eid, vs)
        if eid == "SR-03.C17":
            return narrow_shape(vs["narrow"]["picture"]["papers"])
        wide = vs["wide"]
        if eid in TEXT:
            lines = [" ".join(line.split()) for line in wide["text"].splitlines()]
            if any(TEXT[eid] == line or TEXT[eid] in line for line in lines) and whole(wide["picture"]["brand"]):
                return "PASS", "the page shows exactly this text", {"text": TEXT[eid], "lines": lines[:12]}
            return None
        if eid in BRAND or eid.split(".")[0] in ("SR-06", "SR-07", "SR-08", "SR-09"):
            return brand(eid, wide["picture"]["brand"], wide["text"])
        if eid in PROGRAM_IDS:
            return papers(eid, wide["picture"]["papers"])
    except Exception:
        return None   # facts in an unexpected shape -> keep the Judge route
    return None


def decide_row(eid, facts):
    """_decide(), but in a page that scrolls (SR-01.C2) the window shows only a part: a place or size measured in it never becomes FAIL here."""
    outcome = _decide(eid, facts)
    if outcome and outcome[0] == "FAIL" and eid != "SR-01.C2" and eid not in DYNAMIC and any(max(v["max_scroll"]) > 2 for v in facts["viewports"].values()):
        return None
    return outcome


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
               program_proof={"version": VERSION, "source": "subprocess probe of the subject HTML", "details": details,
                              "judge_fallback": "uncertain measurements keep the Judge route; this row was certain"})


def _facts(packet):
    import json, subprocess, sys, tempfile
    from pathlib import Path
    work = Path(tempfile.mkdtemp(prefix="case264_px_"))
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
        raise ValueError("Case264 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case264 proof source mismatch")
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
