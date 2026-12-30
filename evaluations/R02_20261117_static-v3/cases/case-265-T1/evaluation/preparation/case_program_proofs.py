"""Conservative case-265 program proofs before Light Judge.

decide_row() returns PASS/FAIL only when the measurement (case_page_facts.py: screenshots at four page sizes, real scrolling, pointing and
clicking) is certain; anything else keeps the row on its Judge route, and missing evidence never becomes FAIL. BANDS holds, for every
measured size, a PASS range around the wording of the condition and FAIL limits well outside it; between them the Judge decides.
Conditions the rules give to the Judge alone are never decided here. Left to the Judge as well, although a program may decide them:
SR-01.C3 (what counts as an extra thing), SR-03.C6 (how the arc of the third layer runs), SR-06.C4 and SR-07.C8 (partly hidden trees
compared), SR-08.C1 (is it a deer), SR-08.C14 (which part is antler) and SR-09.C1 (shadows of the shapes).
Bands written 2026-12-28 before any case-265 model output existed. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case265-program-proofs/1.0"
CASE_ID = "case-265"
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080}, "narrow": {"width": 500, "height": 800}, "short": {"width": 844, "height": 390}}
BANDS = {   # value: (PASS from, PASS to, FAIL below, FAIL above); None = never FAIL on that side
    "SR-02.C3": (1.30, 1.52, 1.12, 1.80),       # width / height of the papercut, "about 1.4"
    "SR-02.C4w": (0.50, 0.62, 0.38, 0.80),      # papercut / page width at 1280x900, "a little over half"
    "SR-02.C4h": (0.50, 0.65, 0.38, 0.85),      # papercut / page height
    "SR-03.C8w": (0.60, 0.75, 0.45, 0.88),      # innermost layer / papercut width, "about two thirds"
    "SR-03.C8h": (0.62, 0.78, 0.45, 0.90),      # innermost layer / papercut height, "about seven tenths"
    "SR-04.C2x": (0.27, 0.42, 0.15, 0.55),      # middle of the moon from the left, "about a third"
    "SR-04.C2y": (0.25, 0.43, 0.10, 0.55),      # middle of the moon from the top, "about a third"
    "SR-04.C4": (0.115, 0.175, 0.06, 0.28),     # moon / papercut width, "about one seventh"
    "SR-06.C5": (0.58, 0.76, 0.42, 0.92),       # dark tree / papercut height, "about two thirds"
    "SR-06.C6": (0.010, 0.10, -0.010, 0.25),    # left tip above the right one / papercut height, "a little higher"
    "SR-07.C7h": (0.62, 0.79, 0.48, 0.95),      # right white tree / papercut height, "about seven tenths"
    "SR-07.C7w": (0.22, 0.35, 0.13, 0.50),      # right white tree / papercut width, "a little over a quarter"
    "SR-08.C4": (0.42, 0.60, 0.28, 0.76),       # deer with antlers / papercut height, "about half"
}
PROGRAM_IDS = {k.rstrip("whxy") for k in BANDS} | {
    "SR-01.C1", "SR-01.C2", "SR-01.C4", "SR-02.C2", "SR-02.C5", "SR-02.C6", "SR-02.C7", "SR-02.C8", "SR-03.C1", "SR-03.C3", "SR-03.C7", "SR-03.C9",
    "SR-03.C10", "SR-03.C11", "SR-03.C12", "SR-03.C13", "SR-03.C14", "SR-03.C16", "SR-04.C1", "SR-04.C3", "SR-04.C5", "SR-05.C1", "SR-05.C4", "SR-05.C5",
    "SR-05.C6", "SR-06.C1", "SR-06.C2", "SR-06.C3", "SR-06.C7", "SR-07.C1", "SR-07.C6", "SR-07.C9", "SR-07.C10", "SR-08.C2", "SR-08.C3", "SR-08.C5",
    "DR-01.C1", "DR-01.C2"}
QUIET, MOVED = 6, 16          # changed px: still the same picture / surely another picture


def hsv(c):
    h, s, v = colorsys.rgb_to_hsv(*(float(x) / 255 for x in c))
    return h * 360, s, v


def light(c):
    return .299 * c[0] + .587 * c[1] + .114 * c[2]


def band(values):
    """All values inside their PASS range -> PASS, one beyond its FAIL limit -> FAIL, otherwise the Judge."""
    detail, good = {}, True
    for key, (value, what) in values.items():
        lo, hi, bad_lo, bad_hi = BANDS[key]
        detail[what] = [round(value, 4), BANDS[key]]
        if (bad_lo is not None and value < bad_lo) or (bad_hi is not None and value > bad_hi):
            return "FAIL", what + " is clearly off", detail
        good &= lo <= value <= hi
    return ("PASS", "the measured size fits the condition", detail) if good else None


def sure(flag, reason, **detail):
    return ("PASS", reason, detail) if flag else None


def either(good, bad, reason, wrong, **detail):
    return ("PASS", reason, detail) if good else ("FAIL", wrong, detail) if bad else None


def whole(pic):
    p = pic.get("paper")
    return bool(p and p["box"] and p["fill"] >= .6 and p["others"] <= .002 * (p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1]))


def css_box(v):
    return [c / v["scale"] for c in v["picture"]["paper"]["box"]]


def page_row(eid, vs):
    if eid == "SR-01.C4":
        moved = {k: vs[k].get("max_scroll") for k in ("wide", "xwide", "narrow")}
        if any(m is None for m in moved.values()):
            return None
        return either(all(max(m) == 0 for m in moved.values()), any(max(m) > 2 for m in moved.values()), "wheel and keys move nothing at any of the three sizes", "the page scrolls", **moved)
    p = vs["wide"]["picture"]["paper"]
    if not p:
        return None
    if eid == "SR-01.C1":
        h, s, v = hsv(p["page"])
        good = 212 <= h <= 250 and .08 <= s <= .30 and v >= .93
        bad = s <= .02 or v <= .65 or s >= .6 or (s > .08 and not 185 <= h <= 285)
        return either(good, bad, "a very light blue-violet page", "the page has another colour", colour=p["page"])
    if eid == "SR-01.C2" and whole(vs["wide"]["picture"]):
        return sure(p["page_worst"] <= 3, "everything around the papercut has one colour", worst=p["page_worst"])
    return None


def size_row(eid, vs):
    use = {"SR-02.C2": ("wide", "xwide", "narrow"), "SR-02.C5": ("wide", "xwide"), "SR-02.C6": ("wide", "narrow", "short"), "SR-02.C7": ("wide", "narrow", "short"), "SR-02.C8": ("narrow",)}.get(eid, ("wide",))
    if eid == "SR-02.C2":            # clearly off centre at one size is enough, also when another size shows no whole papercut
        seen = [k for k in use if whole(vs[k]["picture"])]
    elif not all(whole(vs[k]["picture"]) for k in use):
        return None
    else:
        seen = list(use)
    every, use = seen == list(use), seen
    if not use:
        return None
    box = {k: css_box(vs[k]) for k in use}
    size = {k: (b[2] - b[0], b[3] - b[1]) for k, b in box.items()}
    page = {k: (vs[k]["viewport"]["width"], vs[k]["viewport"]["height"]) for k in use}
    if eid == "SR-02.C2":
        off = {k: [round(abs((b[i] + b[i + 2]) / 2 - page[k][i] / 2) / page[k][i], 4) for i in (0, 1)] for k, b in box.items()}
        worst = max(max(v) for v in off.values())
        return either(every and worst <= .012, worst >= .07, "the papercut is centred at all three sizes", "the papercut is clearly not centred", **off)
    if eid == "SR-02.C3":
        return band({"SR-02.C3": (size["wide"][0] / size["wide"][1], "width to height")})
    if eid == "SR-02.C4":
        return band({"SR-02.C4w": (size["wide"][0] / 1280, "papercut to page width"), "SR-02.C4h": (size["wide"][1] / 900, "papercut to page height")})
    if eid == "SR-02.C5":
        grow = size["xwide"][0] / size["wide"][0]
        return either(abs(grow - 1) <= .012, grow >= 1.08 or grow <= .92, "same size on the larger page", "the papercut changes its size with the page", growth=round(grow, 3))
    ratio = {k: s[0] / s[1] for k, s in size.items()}
    if eid == "SR-02.C6":
        # a papercut that is cut by the page edge touches it and has lost its proportions
        cut = {k: [i for i in range(4) if (box[k][i] <= .6 if i < 2 else box[k][i] >= page[k][i - 2] - .6)] for k in ("narrow", "short")}
        wrong = [k for k in cut if cut[k] and abs(ratio[k] / ratio["wide"] - 1) >= .06]
        if wrong:
            return "FAIL", "the page edge cuts the papercut off", {"box": box, "ratio": ratio}
        return sure(all(abs(ratio[k] / ratio["wide"] - 1) <= .015 and size[k][0] <= page[k][0] and size[k][1] <= page[k][1] for k in cut), "the whole papercut fits the small pages", box=box)
    if eid == "SR-02.C7":
        bend = {k: ratio[k] / ratio["wide"] for k in ("narrow", "short")}
        if any(abs(b - 1) >= .15 for b in bend.values()) and not any(box[k][i] <= .6 or box[k][i + 2] >= page[k][i] - .6 for k in bend for i in (0, 1)):
            return "FAIL", "the papercut is stretched in one direction", bend
        over = {k: vs[k].get("differs_from_wide") for k in bend}
        return sure(all(o is not None and o <= .02 for o in over.values()) and all(abs(b - 1) <= .015 for b in bend.values()), "scaled to the same size, the papercuts cover each other", **over)
    if eid == "SR-02.C8":
        left, right = box["narrow"][0], 500 - box["narrow"][2]
        return either(min(left, right) >= 4 and max(left, right) <= 90, min(left, right) <= .6, "a little space stays left and right", "the papercut touches the page edge", left=left, right=right)
    return None


def layer_row(eid, pic):
    p, lay = pic["paper"], pic["layers"]
    if eid == "SR-03.C3":
        a, b = p["left_at"], p["right_at"]
        return either(a <= .46 and b >= .54, a >= .56 and b <= .44, "left end above, right end below the middle", "the outer shape leans the other way", left=round(a, 3), right=round(b, 3))
    if not lay or lay["count"] != 4 or lay["count_share"] < .9 or "flat" not in lay:
        return None
    flat, tones = lay["flat"], [hsv(c) for c in lay["flat"]]
    if eid == "SR-03.C1":
        return sure(lay["count_share"] >= .95 and lay["nested"] >= .4, "four borders one inside the other wherever nothing stands in front", rays=len(lay["full_rays"]), count=4)
    inner = lay["inner"]
    if eid == "SR-03.C7" and inner:
        return sure(inner["off"] <= .02 and inner["width"] * p_ratio(p) >= 1.12 * inner["height"] and inner["eighths_seen"] >= 5, "a level ellipse passes through its visible border", **inner)
    if eid == "SR-03.C8" and inner and inner["off"] <= .05:
        return band({"SR-03.C8w": (inner["width"], "innermost layer to papercut width"), "SR-03.C8h": (inner["height"], "innermost layer to papercut height")})
    if eid == "SR-03.C9":
        h, s, v = tones[0]
        return either(212 <= h <= 235 and s >= .6 and v >= .74, not 190 <= h <= 262 or s <= .3 or v <= .42, "a bright royal blue", "the first layer has another colour", colour=flat[0])
    if eid == "SR-03.C10":
        steps, blue = [light(a) - light(b) for a, b in zip(flat, flat[1:])], all(200 <= t[0] <= 250 and t[1] >= .3 for t in tones)
        return either(blue and min(steps) >= 9, min(steps) <= -8, "all blue, each layer darker than the one around it", "a layer is lighter than the one around it", steps=[round(v, 1) for v in steps], flat=flat)
    if eid == "SR-03.C11":
        h, s, v = tones[3]
        return either(205 <= h <= 250 and s >= .4 and .12 <= v <= .40, v >= .62 or (v >= .2 and s <= .1), "a dark navy close to black", "the innermost layer is not a dark navy", colour=flat[3])
    rims = lay["top_rims"]
    if eid == "SR-03.C12" and rims:
        return sure(min(rims) >= .025 and max(rims) <= .085 and max(rims) / min(rims) <= 1.5, "three narrow rims of like width at the top", rims=[round(v, 4) for v in rims])
    if eid == "SR-03.C13":
        f = lay["first_rim"]
        if f["upper_right"] is None or f["upper_left"] is None or f["right"] is None:
            return None
        wide = [f[k] for k in ("upper_left", "right", "lower_right") if f[k] is not None]
        return sure(min(wide) >= 2 * f["upper_right"], "the first rim is wide at the upper left and right and narrow at the upper right", **f)
    drop, reach = lay["shadow_drop"], lay["shadow_reach"]
    if eid == "SR-03.C14":
        return sure(min(drop) >= 5, "right inside its border every layer is darker than further in", darker_by=[round(v, 1) for v in drop])
    if eid == "SR-03.C16" and all(r is not None for r in reach) and min(drop) >= 5:
        return sure(reach[3] >= 1.5 * max(reach[:3]), "the shadow of the innermost layer reaches furthest", reach=[round(v, 4) for v in reach])
    return None


def p_ratio(p):
    return (p["box"][2] - p["box"][0]) / (p["box"][3] - p["box"][1])


def part_row(eid, pic):
    p, white, dark, snow, lay = pic["paper"], pic["white"], pic["dark"], pic["snow"], pic["layers"]
    W, H = p["box"][2] - p["box"][0], p["box"][3] - p["box"][1]
    if eid.startswith("SR-04"):
        m = white["moon"]
        if not m or white["rounds"] != 1:
            return None
        x, y = m["middle"][0] / W, m["middle"][1] / H
        if eid == "SR-04.C1":
            return sure(.1 < x < .5 and y < .5 and m["filled"] >= .7, "one white disc in the upper left of the night sky", at=[round(x, 3), round(y, 3)])
        if eid == "SR-04.C2":
            return band({"SR-04.C2x": (x, "middle of the moon from the left"), "SR-04.C2y": (y, "middle of the moon from the top")})
        if eid == "SR-04.C3":
            return sure(m["off"] <= .015 and m["sticks_out"] <= .025 and m["height_fit"] >= .97, "its free border lies on one circle", off=round(m["off"], 4))
        if eid == "SR-04.C4":
            return band({"SR-04.C4": (2 * m["r"] / W, "moon to papercut width")})
        if eid == "SR-04.C5":
            return either(min(m["colour"]) >= 250, max(m["colour"]) - min(m["colour"]) >= 28, "pure white", "the moon is tinted", colour=m["colour"])
    if eid.startswith("SR-05"):
        dots = [d for d in snow or [] if .7 <= d["square"] <= 1.43]
        if len(dots) < 8:
            return None
        if eid == "SR-05.C1":
            return sure(len(dots) <= 30, "a dozen or two of clear dots in the free sky", clear_dots=len(dots))
        sizes, strong = [d["size"] for d in dots], [d["share"] for d in dots if d["size"] >= .005]
        if eid == "SR-05.C4":
            return sure(max(sizes) >= 1.7 * min(sizes), "small and larger dots", smallest=min(sizes), largest=max(sizes))
        if eid == "SR-05.C5":
            return sure(max(d["tint"] for d in dots) <= .06, "every dot is white or white let through", tint=max(d["tint"] for d in dots))
        if eid == "SR-05.C6" and len(strong) >= 5:
            return sure(max(strong) >= .8 and min(strong) <= .6, "bright and faint dots", strongest=max(strong), faintest=min(strong))
    if eid.startswith("SR-06"):
        g = (dark or {}).get("groups") or []
        if eid == "SR-06.C7" and dark and len(g) == 2:
            h, s, v = hsv(dark["colour"])
            return either(222 <= h <= 262 and .35 <= s <= .85 and .3 <= v <= .66, 45 <= h <= 195 and s > .15 or s <= .08, "a dark blue-violet", "the trees at the back have another colour", colour=dark["colour"])
        if len(g) != 2 or any(b["box"][3] - b["box"][1] < .4 * H for b in g):
            return None
        (a, b), m = [q["box"] for q in g], white["moon"]
        if eid == "SR-06.C1":
            return sure(all(q["area"] >= .02 * W * H for q in g) and a[2] < .5 * W and b[0] > .4 * W, "two tall dark shapes in front of the sky", boxes=[a, b])
        if eid == "SR-06.C2" and m:
            x0, x1 = m["middle"][0] - m["r"], m["middle"][0] + m["r"]
            return either(a[0] < x0 - .02 * W and x0 - .02 * W <= a[2] <= m["middle"][0] + .3 * m["r"] and (a[0] + a[2]) / 2 < x0 + .1 * m["r"], a[0] >= x1, "the left dark tree stands right beside the moon", "the left dark tree stands right of the moon", tree=[a[0], a[2]], moon=[round(x0), round(x1)])
        if eid == "SR-06.C3" and white["deer"]:
            d, mid = white["deer"]["box"], (b[0] + b[2]) / 2
            return sure(.52 <= mid / W <= .74 and b[0] < d[2] and b[2] > (d[0] + d[2]) / 2 and b[1] < d[1] and b[3] > d[1] + .5 * (d[3] - d[1]), "the right dark tree stands right of the middle, behind the deer", tree=b, deer=d)
        if eid == "SR-06.C5":
            got = [band({"SR-06.C5": ((q[3] - q[1]) / H, "height of the %s dark tree" % n)}) for n, q in (("left", a), ("right", b))]
            bad = [r for r in got if r and r[0] == "FAIL"]
            return bad[0] if bad else got[0] if all(got) else None
        if eid == "SR-06.C6":
            return band({"SR-06.C6": ((b[1] - a[1]) / H, "left tip above the right one")})
    if eid.startswith("SR-07"):
        l, r = white["left"], white["right"]
        if not l or not r:
            return None
        lb, rb = l["box"], r["box"]
        if eid == "SR-07.C1":
            return sure(white["big"] <= 3, "one white tree at each side", left=lb, right=rb)
        if eid == "SR-07.C6" and dark and len(dark["groups"]) == 2:
            q = dark["groups"][0]["box"]
            slim, broad = (q[2] - q[0]) / (q[3] - q[1]), (rb[2] - rb[0]) / (rb[3] - rb[1])
            return sure(broad >= 1.15 * slim and rb[2] - rb[0] >= 1.2 * (q[2] - q[0]), "the white tree is broader than the dark one", dark=round(slim, 3), white=round(broad, 3))
        if eid == "SR-07.C7":
            return band({"SR-07.C7h": ((rb[3] - rb[1]) / H, "height of the right white tree"), "SR-07.C7w": ((rb[2] - rb[0]) / W, "width of the right white tree")})
        if eid == "SR-07.C9":
            up = (lb[1] - rb[1]) / H
            return either(up >= .012, up <= -.004, "the right tip is higher", "the right tip is not higher", higher_by=round(up, 4))
        if eid == "SR-07.C10":
            return either(min(l["colour"] + r["colour"]) >= 250, any(max(c) - min(c) >= 25 for c in (l["colour"], r["colour"])), "both pure white", "a front tree is tinted", left=l["colour"], right=r["colour"])
    if eid.startswith("SR-08"):
        d = white["deer"]
        if not d:
            return None
        box = d["box"]
        if eid == "SR-08.C2" and white["right"]:
            r, mid = white["right"]["box"], (box[0] + box[2]) / 2 / W
            gap = (r[0] - box[2]) / W
            return either(.51 <= mid <= .72 and -.03 <= gap <= .06, mid <= .42, "right of the middle, close to the right white tree", "the deer stands in the left half", middle=round(mid, 3), gap=round(gap, 3))
        if eid == "SR-08.C3" and pic.get("feet_to_border"):
            low, usual = pic["feet_to_border"]
            return sure(low <= .025 and usual <= .05 and lay and lay["count"] == 4, "the hooves end at the lower edge of the second layer", nearest=round(low, 4), usual=round(usual, 4))
        if eid == "SR-08.C4":
            return band({"SR-08.C4": ((box[3] - box[1]) / H, "deer with antlers to papercut height")})
        if eid == "SR-08.C5":
            return either(min(d["colour"]) >= 250, max(d["colour"]) - min(d["colour"]) >= 25, "pure white", "the deer is tinted", colour=d["colour"])
    return None


def dynamic_row(eid, facts):
    d = facts.get("dynamic")
    if not d:
        return None
    still = max(d["idle_changed_px"])
    if eid == "DR-01.C1":
        return either(still <= QUIET, still >= MOVED, "all screenshots within 2 s are the same", "the page moves by itself", changed_px=still)
    if still > QUIET:
        return None
    worst = max([*d["hover_changed_px"].values(), *d["click_changed_px"].values()])
    return either(worst <= QUIET, worst >= MOVED, "pointing at and clicking every part changes nothing", "the picture changes when pointed at or clicked", hover=d["hover_changed_px"], click=d["click_changed_px"])


def decide_row(eid, facts):
    try:
        vs = facts["viewports"]
        if set(vs) != set(VIEWPORTS) or eid not in PROGRAM_IDS:
            return None
        if eid.startswith("DR-01"):
            return dynamic_row(eid, facts)
        if eid.startswith("SR-01"):
            return page_row(eid, vs)
        if eid.startswith("SR-02"):
            return size_row(eid, vs)
        pic = vs["wide"]["picture"]
        if not whole(pic):
            return None
        return (layer_row if eid.startswith("SR-03") else part_row)(eid, pic)
    except Exception:
        return None   # a reading in an unexpected shape: the Judge route stays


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
    work = Path(tempfile.mkdtemp(prefix="case265_px_"))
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
        raise ValueError("Case265 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case265 proof source mismatch")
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
