"""Conservative case-262 program proofs before Light Judge.

decide_row() returns PASS/FAIL only when the measurement (case_page_facts.py: picture, rendered text lines, real scrolling) is certain;
anything else keeps the row on its Judge route, and missing evidence never becomes FAIL. Each measure has a PASS band around the
wording of the condition and a FAIL band well outside it; between the two the Judge decides. The bands are listed in BANDS.

- SR-01: page colour, poster position, ratio, size at the four viewports, scrolling, poster colour, corners, border.
- SR-02 to SR-04: only when the picture holds exactly the three expected parts (poster_picture.parts): stem widths, gaps, heights.
- SR-05 and SR-06: colour of the a, where its black shows inside the stems and where it must not show.
- SR-07 and SR-08: only when all eight expected lines are found as rendered text; otherwise the Judge reads them.
What the letters look like (sans-serif, arcs, notches, form of the a, outlines, shadows) always goes to the Judge.
Bands written 2026-12-27 before any case-262 model output existed. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy
import re

VERSION = "case262-program-proofs/1.0"
CASE_ID = "case-262"
VIEWPORTS = {"wide": {"width": 1280, "height": 800}, "tall": {"width": 1920, "height": 1080},
             "big": {"width": 2560, "height": 1440}, "narrow": {"width": 500, "height": 800}}
LINES = [["47 promotions presents", "the jam"], ["friday / july 15, 1977", "from 9:00 pm to 1:00am"],
         ["at clouds disco", "west tollcross, edinburgh"], ["with special guests", "the rezillos & the jolt / \u00a31.50"]]
# value: (PASS from, PASS to, FAIL below, FAIL above); None = never FAIL on that side
BANDS = {
    "SR-01.C4": (1.33, 1.49, 1.15, 1.75),       # height / width of the poster, "about 1.4 times"
    "SR-02.C3": (0.118, 0.172, 0.09, 0.215),    # stem / poster width, "about one seventh"
    "SR-02.C4": (1.0, 1.10, None, 1.35),        # widest / narrowest stem
    "SR-02.C10": (0.42, 0.80, 0.12, 1.10),      # gap / stem, "a little over half"
    "SR-02.C11": (0.0, 0.012, None, 0.05),      # difference of the stem tops / poster height
    "SR-03.C3": (0.92, 1.08, 0.70, 1.40),       # dot / stem width
    "SR-03.C4": (0.0, 0.06, None, 0.30),        # sideways shift of the dot / stem
    "SR-03.C5": (0.18, 0.29, 0.14, 0.36),       # top of the dot, "nearly a quarter down"
    "SR-03.C6": (0.45, 0.88, 0.08, 1.20),       # space under the dot / dot height, "about two thirds"
    "SR-03.C7": (0.38, 0.80, 0.04, 1.20),       # left margin / stem, "about half a stem and a bit"
    "SR-03.C9": (0.35, 0.45, 0.30, 0.54),       # top of the j stem, "about two fifths down"
    "SR-03.C12": (0.006, 0.06, None, 0.17),     # red under the hook, "only a narrow strip"
    "SR-04.C2": (0.25, 0.355, 0.17, 0.44),      # left end of the m, "about three tenths"
    "SR-04.C3": (0.38, 0.52, 0.30, 0.65),       # height of the m, "a little over two fifths"
    "SR-04.C4": (0.78, 0.885, 0.71, 0.985),     # bottom of the m, "about five sixths down"
    "SR-04.C6": (1.2, 1.85, 0.95, 2.3),         # space between the stems / stem, "about one and a half"
    "SR-04.C10": (0.004, 0.03, -0.012, 0.09),   # arch above the left stem / poster height, "slightly higher"
    "SR-05.C11": (0.0, 0.11, None, 0.40),       # a from the left edge of the j stem / stem, "almost touches"
    "SR-07.C4": (0.0, 0.006, None, 0.05),       # spread of the right ends / poster width
    "SR-07.C5": (0.038, 0.08, 0.008, 0.13),     # right margin, "about one eighteenth"
    "SR-07.C7": (1.0, 1.25, None, 1.8),         # larger / smaller space between the first three groups
    "SR-07.C8": (1.3, 3.0, 0.5, 5.0),           # space between the groups / line, "about two lines"
    "SR-07.C9": (0.06, 0.14, 0.015, 0.20),      # space above group 1, "about a tenth"
    "SR-08.C8": (1.0, 1.03, None, 1.2),         # largest / smallest line size
    "SR-08.C9": (1 / 62, 1 / 39, 1 / 90, 1 / 27),  # font size / poster height, "about a fiftieth"
}
PICTURE = {"SR-01.C1", "SR-01.C2", "SR-01.C3", "SR-01.C5", "SR-01.C6", "SR-01.C7", "SR-01.C8", "SR-01.C10", "SR-01.C11", "SR-01.C12",
           "SR-01.C13", "SR-01.C14", "SR-02.C5", "SR-02.C6", "SR-02.C9", "SR-03.C1", "SR-03.C2", "SR-03.C11", "SR-04.C5", "SR-04.C7",
           "SR-04.C12", "SR-05.C2", "SR-05.C3", "SR-06.C1", "SR-06.C3", "SR-06.C6", "SR-06.C7", "SR-06.C9", "SR-06.C10", "SR-06.C12"}
TEXT = {"SR-07.C1", "SR-07.C2", "SR-07.C3", "SR-07.C6", "SR-07.C10", "SR-07.C11", "SR-08.C1", "SR-08.C2", "SR-08.C3", "SR-08.C4",
        "SR-08.C5", "SR-08.C7", "SR-08.C10"}
PROGRAM_IDS = set(BANDS) | PICTURE | TEXT


def band(eid, value, what):
    good_low, good_high, bad_low, bad_high = BANDS[eid]
    detail = {what: round(value, 4), "band": BANDS[eid]}
    if good_low <= value <= good_high:
        return "PASS", what + " fits the condition", detail
    if (bad_low is not None and value < bad_low) or (bad_high is not None and value > bad_high):
        return "FAIL", what + " is clearly off", detail
    return None


def sure(flag, reason, **detail):
    return ("PASS", reason, detail) if flag else None


def hsv(colour):
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in colour))
    return h * 360, s, v


def page_row(eid, vs):
    wide, tall, big, narrow = (vs[k] for k in ("wide", "tall", "big", "narrow"))
    if eid == "SR-01.C10":
        moved = {k: f["max_scroll"] for k, f in vs.items()}
        used = [vs[k] for k in ("wide", "tall", "narrow")]
        if any(max(f["max_scroll"]) > 0 for f in used):
            return "FAIL", "the page scrolls", moved
        return sure(not any(f["wheel_changed"] or f["moving"] for f in used), "wheel and keyboard scroll nothing", **moved)
    boxes = {k: f["poster"] for k, f in vs.items()}
    if eid == "SR-01.C1":
        if not boxes["tall"] or tall["outside_px"] < 1000:
            return None
        colour, worst = tall["page_colour"], tall["outside_worst"]
        if max(colour) <= 6 and worst <= 6:
            return "PASS", "everything around the poster is black", {"colour": colour, "worst": worst}
        return ("FAIL", "the page around the poster is clearly not black", {"colour": colour}) if max(colour) >= 48 else None
    size = lambda k: (boxes[k][2] - boxes[k][0], boxes[k][3] - boxes[k][1])
    if eid in ("SR-01.C2", "SR-01.C3"):
        axis, names = (0, ("wide", "tall", "narrow")) if eid == "SR-01.C2" else (1, ("tall", "narrow"))
        if not all(boxes[k] for k in names):
            return None
        # measured against the first screen and against the whole page: they differ only when the page scrolls
        shift = lambda k, whole: round(abs((boxes[k][axis] + boxes[k][axis + 2]) / 2 - whole / 2) / whole, 4)
        off = {k: [shift(k, list(VIEWPORTS[k].values())[axis]), shift(k, vs[k]["size"][axis])] for k in names}
        if max(max(v) for v in off.values()) <= 0.012:
            return "PASS", "the poster is centred", off
        return ("FAIL", "the poster is clearly not centred", off) if max(min(v) for v in off.values()) >= 0.06 else None
    if eid == "SR-01.C4":
        if not all(boxes[k] for k in ("wide", "tall", "narrow")):
            return None
        found = [band(eid, size(k)[1] / size(k)[0], "height to width at " + k) for k in ("wide", "tall", "narrow")]
        failed = [f for f in found if f and f[0] == "FAIL"]
        return failed[0] if failed else found[0] if all(found) else None
    if eid == "SR-01.C5" and boxes["wide"]:
        top, bottom, reach = boxes["wide"][1], boxes["wide"][3], wide["size"][1]
        d = {"top": top, "bottom": bottom, "page_height": reach}
        if top <= 2 and bottom >= 798 and reach <= 802:
            return "PASS", "the poster fills the page height exactly", d
        return ("FAIL", "the poster clearly does not fill the page height exactly", d) if top >= 24 or bottom <= 776 or bottom >= 840 else None
    if eid == "SR-01.C6" and boxes["tall"]:
        low = min(boxes["tall"][1], 1080 - boxes["tall"][3]) / 1080
        high = max(boxes["tall"][1], 1080 - boxes["tall"][3]) / 1080
        d = {"smaller": round(low, 4), "larger": round(high, 4)}
        if low >= 0.008 and high <= 0.075:
            return "PASS", "a narrow black strip shows above and below", d
        return ("FAIL", "no strip, or a very wide one", d) if low <= 0.001 or high >= 0.16 else None
    if eid == "SR-01.C7" and boxes["tall"] and boxes["big"]:
        growth = size("big")[1] / size("tall")[1] - 1
        if abs(growth) <= 0.01:
            return "PASS", "the poster keeps its size on a larger page", {"growth": round(growth, 4)}
        return ("FAIL", "the poster grows with the page", {"growth": round(growth, 4)}) if growth >= 0.08 else None
    if eid == "SR-01.C8" and boxes["narrow"]:
        ratio, d = size("narrow")[1] / size("narrow")[0], {"box": boxes["narrow"], "max_scroll": narrow["max_scroll"]}
        if narrow["max_scroll"][0] > 8:
            return "FAIL", "the poster is wider than the page", d
        return sure(narrow["max_scroll"][0] == 0 and 1.33 <= ratio <= 1.49 and size("narrow")[0] <= 500, "the whole poster fits the page width", **d)
    if eid == "SR-01.C11" and boxes["wide"]:
        hue, sat, val = hsv(wide["poster_colour"])
        d = {"colour": wide["poster_colour"], "hsv": [round(hue, 1), round(sat, 3), round(val, 3)]}
        if (hue >= 352 or hue <= 6) and sat >= 0.88 and val >= 0.86:
            return "PASS", "the poster is a vivid pure red", d
        return ("FAIL", "the poster is clearly not a vivid pure red", d) if 20 < hue < 335 or sat < 0.6 or val < 0.55 else None
    if eid == "SR-01.C12" and boxes["wide"]:
        worst = wide["letters"]["poster_even"]
        return sure(worst is not None and worst <= 4, "the red is one even colour", worst=worst)
    if eid == "SR-01.C13" and boxes["tall"]:
        return sure(all(tall["corners_filled"]), "all four corners are filled to the tip", corners=tall["corners_filled"])
    if eid == "SR-01.C14" and boxes["tall"]:
        return sure(max(tall["ring_differs"]) <= 0.05 and min(tall["ring_poster_share"]) >= 0.75 and tall["outside_worst"] <= 6,
                    "the outer ring of the poster is the poster itself", ring=tall["ring_differs"], share=tall["ring_poster_share"])
    return None


def letter_row(eid, wide):
    letters = wide.get("letters") or {}
    light, dark = letters.get("light") or [None, None], letters.get("dark") or [None, None]
    if eid == "SR-02.C5" and light[0] and letters["light_share"] > 0.08:
        hue, sat, val = hsv(light[0])
        d = {"colour": light[0], "hsv": [round(hue, 1), round(sat, 3), round(val, 3)]}
        if 0.80 <= val <= 0.955 and (sat <= 0.03 or (sat <= 0.10 and 65 <= hue <= 170)):
            return "PASS", "a very light grey-white, at most slightly green", d
        return ("FAIL", "pure white", d) if min(light[0]) >= 252 else None
    if eid == "SR-02.C6":
        return sure(light[1] is not None and light[1] <= 4 and letters["light_share"] > 0.08, "one even colour", worst=light[1])
    if eid == "SR-05.C2":
        return sure(dark[0] is not None and max(dark[0]) <= 30 and letters["dark_share"] > 0.03, "the third letter is black", colour=dark[0])
    if eid == "SR-05.C3":
        return sure(dark[1] is not None and dark[1] <= 6 and letters["dark_share"] > 0.03, "one even colour", worst=dark[1])
    p = letters.get("parts")
    if not p or p["m_feet"] < 2 or "m_stems" not in p:
        return None
    (jl, jr), (al, ar), (bl, br) = p["j_stem"], *p["m_stems"][:2]
    j, a, b = jr - jl, ar - al, br - bl
    stem = (j + a + b) / 3
    dot = p["dot"]
    value = {
        "SR-02.C4": (max(j, a, b) / min(j, a, b), "widest to narrowest stem"),
        "SR-02.C10": ((al - jr) / stem, "gap in stems"),
        "SR-02.C11": (abs(p["j_top"] - p["m_stem_top"]), "difference of the stem tops"),
        "SR-03.C3": ((dot[2] - dot[0]) / j, "dot in stems"),
        "SR-03.C4": (abs((dot[0] + dot[2]) / 2 - (jl + jr) / 2) / j, "sideways shift of the dot in stems"),
        "SR-03.C5": (dot[1], "top of the dot"),
        "SR-03.C6": ((p["j_top"] - dot[3]) / (dot[3] - dot[1]), "space under the dot in dot heights"),
        "SR-03.C7": (jl / j, "left margin in stems"),
        "SR-03.C9": (p["j_top"], "top of the j stem"),
        "SR-03.C12": (1 - p["j_bottom"], "red under the hook"),
        "SR-04.C2": (p["m_left"], "left end of the m"),
        "SR-04.C3": (p["m_bottom"] - p["m_top"], "height of the m"),
        "SR-04.C4": (p["m_bottom"], "bottom of the m"),
        "SR-04.C6": ((bl - ar) / stem, "space between the stems in stems"),
        "SR-04.C10": (p["m_stem_top"] - p["m_arch1_top"], "arch above the left stem"),
    }.get(eid)
    if value:
        if eid == "SR-03.C12" and p["j_bottom"] >= 0.999:
            return None
        return band(eid, *value)
    if eid == "SR-02.C3":
        found = [band(eid, width, "stem to poster width, " + name) for name, width in (("j", j), ("m left", a), ("m middle", b))]
        failed = [f for f in found if f and f[0] == "FAIL"]
        return failed[0] if failed else found[0] if all(found) else None
    if eid == "SR-02.C9":
        return sure(p["gap_red"] and al - jr > 0.015, "j left, m right, red between them", gap=round(al - jr, 4))
    if eid == "SR-03.C1":
        return sure(True, "a separate dot stands above the stem", dot=dot)
    if eid == "SR-03.C2":
        w, h = p["dot_px"]
        return sure(p["dot_fill"] >= 0.985 and 0.86 <= w / h <= 1.16, "the dot fills its box and is nearly square", px=[w, h], fill=p["dot_fill"])
    clean = wide["outside_worst"] <= 6
    if eid == "SR-03.C11":
        return sure(p["j_left_px"] <= 1 and p["j_edge_height"] >= 0.03 and clean, "the hook reaches the left poster edge and ends there",
                    height_at_edge=p["j_edge_height"])
    if eid == "SR-04.C5":
        return sure(max(p["m_feet_flat_px"]) <= 1, "both stems end in a level line", px=p["m_feet_flat_px"])
    if eid == "SR-04.C7":
        return sure(p["m_stem_top_flat_px"] <= 1, "the left stem starts with a level line up to its corner", px=p["m_stem_top_flat_px"])
    if eid == "SR-04.C12":
        top, bottom = p["m_edge"]
        if p["m_feet"] >= 3:
            return "FAIL", "a third stem shows", {"feet": p["m_feet"]}
        return sure(p["m_arch2_top"] is not None and bottom - top >= 0.03 and top - p["m_arch2_top"] <= 0.03 and bottom <= p["m_top"] + 0.45 * (p["m_bottom"] - p["m_top"]) and clean,
                    "the second arch is cut at the right poster edge just after its top, no third stem", edge=p["m_edge"], arch=p["m_arch2_top"])
    if not dark[0] or letters["dark_share"] <= 0.03:
        return None
    if eid == "SR-05.C11" and p["dark_from_j_left"] is not None:
        return band(eid, p["dark_from_j_left"], "distance of the a from the left edge of the j stem, in stems")
    if eid == "SR-06.C1":
        return sure(p["gap_red"] and p["counter_red"], "the gap and the space under the first arch are all red")
    in_j, in_m, light_ok = p["dark_in_j"], p["dark_in_m"], p["light_between"]
    if eid == "SR-06.C3":
        return sure(all(len(r) == 2 for r in in_j) and len(light_ok["j"]) == 4 and all(light_ok["j"]), "two black pieces with grey-white between them", rows=in_j)
    if eid == "SR-06.C6" and all(len(r) == 2 for r in in_j):
        shares = [(r[1][1] - r[1][0]) / (r[0][1] - r[0][0]) for r in in_j]
        return sure(min(shares) >= 1.25, "the lower piece is clearly larger", lower_to_upper=[round(v, 2) for v in shares])
    if eid == "SR-06.C7":
        return sure(all(len(r) == 3 for r in in_m) and len(light_ok["m"]) == 4 and all(light_ok["m"]), "three black pieces with grey-white between them", rows=in_m)
    if eid == "SR-06.C9":
        return sure(p["foot_left_dark"] >= 0.9 and p["foot_right_light"] >= 0.9, "the foot is black at the left and grey-white in the right corner")
    if eid == "SR-06.C10":
        return sure(0.36 <= p["arch1_dark_share"] <= 0.64 and p["arch1_left_dark"] >= 0.6 and p["arch1_right_dark"] <= 0.4,
                    "the left half of the first arch is black, the right half grey-white", share=p["arch1_dark_share"])
    if eid == "SR-06.C12":
        return sure(not any(p["dark_px_elsewhere"].values()), "no black in the dot, hook, middle stem and second arch", **p["dark_px_elsewhere"])
    return None


def plain(text):
    return re.sub(r"\s+", " ", text).strip()


def found_lines(wide):
    """The eight expected lines as really shown, or None when one is missing, doubled or without ink."""
    out = []
    for text in (t for group in LINES for t in group):
        same = [l for l in wide.get("lines", []) if plain(l["text"]).casefold() == text and l["ink"] >= 0.05]
        if len(same) != 1:
            return None
        out.append(same[0])
    return out


def text_row(eid, wide):
    if re.fullmatch(r"SR-08\.C[1-4]", eid):
        for text in LINES[int(eid[-1]) - 1]:
            if sum(plain(l["text"]).casefold() == text and l["ink"] >= 0.05 for l in wide.get("lines", [])) != 1:
                return None
        return "PASS", "both lines are shown word for word", {"lines": LINES[int(eid[-1]) - 1]}
    lines, box = found_lines(wide), wide["poster"]
    if not lines or not box:
        return None
    x0, y0, w, h = box[0], box[1], box[2] - box[0], box[3] - box[1]
    boxes, sizes = [l["box"] for l in lines], [l["size"] for l in lines]
    middle = [(b[1] + b[3]) / 2 for b in boxes]
    if any(not middle[i] < middle[i + 1] for i in range(7)):
        return None                                            # not in reading order: the Judge looks at the layout
    inner = [middle[i + 1] - middle[i] for i in (0, 2, 4, 6)]
    outer = [middle[i + 1] - middle[i] for i in (1, 3)]
    line = sum(inner) / 4
    d = {"line_distance": [round(v, 2) for v in inner], "group_distance": [round(v, 2) for v in outer]}
    if eid == "SR-07.C1":
        return sure(min([*outer, middle[6] - middle[5]]) >= 1.5 * max(inner), "four separate groups of two lines", **d)
    if eid == "SR-07.C4":
        rights = [b[2] for b in boxes]
        return band(eid, (max(rights) - min(rights)) / w, "spread of the right ends")
    if eid == "SR-07.C5":
        return band(eid, (x0 + w - sorted(b[2] for b in boxes)[4]) / w, "right margin")
    size = max(max(s) for s in sizes)
    if eid == "SR-07.C6":
        if max(inner) <= 1.75 * size and min(outer) >= 1.5 * max(inner):
            return "PASS", "the lines of a group stand close together", d
        return ("FAIL", "the lines of a group stand as far apart as the groups", d) if max(inner) >= min(outer) else None
    spaces = [v - line for v in outer]
    if eid == "SR-07.C7" and min(spaces) > 0:
        return band(eid, max(spaces) / min(spaces), "larger to smaller space")
    if eid == "SR-07.C8" and min(spaces) > 0:
        found = [band(eid, v / line, "space in lines") for v in spaces]
        failed = [f for f in found if f and f[0] == "FAIL"]
        return failed[0] if failed else found[0] if all(found) else None
    above, below = (middle[0] - size / 2 - y0) / h, (y0 + h - middle[7] - size / 2) / h
    if eid == "SR-07.C9":
        return band(eid, above, "space above the first group")
    if eid == "SR-07.C10":
        d = {"above": round(above, 4), "below": round(below, 4)}
        if 0.025 <= below <= above - 0.004:
            return "PASS", "a little less space below the last group than above the first", d
        return ("FAIL", "clearly more space below than above", d) if below >= 1.3 * above else None
    letters = wide.get("letters") or {}
    if eid in ("SR-07.C2", "SR-07.C3"):
        p = letters.get("parts")
        if not p:
            return None
        right = all((b[0] + b[2]) / 2 > x0 + 0.5 * w for b in boxes)
        if eid == "SR-07.C2":
            return sure(right and boxes[5][3] <= y0 + p["m_top"] * h, "the first three groups stand in order at the upper right, above the m")
        return sure(right and boxes[6][1] >= y0 + p["m_bottom"] * h, "the last group stands at the lower right, below the m")
    if eid == "SR-07.C11":
        hit = [i for i, b in enumerate(boxes) for q in letters.get("ink_boxes_px", [])
               if b[0] < x0 + q[2] and b[2] > x0 + q[0] and b[1] < y0 + q[3] and b[3] > y0 + q[1]]
        return sure(letters.get("ink_boxes_px") and not hit and all(b[0] >= x0 and b[2] <= x0 + w for b in boxes), "no line touches the box of a big letter part")
    if eid == "SR-08.C5":
        shown = [plain(l["text"]) for l in lines]
        if any(re.search("[A-Z]", t) for t in shown):
            return "FAIL", "capital letters show", {"lines": shown}
        return sure(all(set(l["caps"]) == {"normal"} for l in lines), "every line is shown in small letters")
    if eid == "SR-08.C7":
        weights = [v for l in lines for v in l["weight"]]
        if min(weights) >= 600:
            return "PASS", "every line has a bold or semibold weight", {"weights": weights}
        return ("FAIL", "a line has regular or lighter weight", {"weights": weights}) if min(weights) <= 400 else None
    if eid == "SR-08.C8":
        return band(eid, max(max(s) for s in sizes) / min(min(s) for s in sizes), "largest to smallest line size")
    if eid == "SR-08.C9":
        return band(eid, sorted(max(s) for s in sizes)[4] / h, "font size to poster height")
    if eid == "SR-08.C10":
        rgb = [[float(v) for v in re.findall(r"[\d.]+", c)] for l in lines for c in l["color"]]
        if any(len(c) < 3 or (len(c) > 3 and c[3] < 1) for c in rgb) or any(set(l["opacity"]) != {1} or l["clip"] != ["border-box"] for l in lines):
            return None
        if max(max(c[:3]) for c in rgb) <= 30:
            return "PASS", "every line is black", {"colours": sorted({tuple(c) for c in rgb})}
        return ("FAIL", "a line is clearly not black", {"colours": sorted({tuple(c) for c in rgb})}) if max(max(c[:3]) for c in rgb) >= 110 else None
    return None


def decide_row(eid, facts):
    try:
        vs = facts["viewports"]
        if set(vs) != set(VIEWPORTS):
            return None
        if eid.startswith("SR-01."):
            return page_row(eid, vs)
        if not vs["wide"]["poster"]:
            return None
        return (text_row if eid[:5] in ("SR-07", "SR-08") else letter_row)(eid, vs["wide"])
    except Exception:
        return None   # probe shape surprise -> keep Judge route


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
    work = Path(tempfile.mkdtemp(prefix="case262_px_"))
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
        raise ValueError("Case262 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case262 proof source mismatch")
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
