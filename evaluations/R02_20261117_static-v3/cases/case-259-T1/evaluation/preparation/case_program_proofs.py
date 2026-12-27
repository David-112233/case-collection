"""Conservative case-259 program proofs before Light Judge.

decide_row() returns PASS/FAIL only when the measurement (case_page_facts.py: the picture and real scrolling, no
selectors) is certain; anything else keeps the row on its Judge route, and missing evidence never becomes FAIL.
A page without a readable weave grid (bands, holes) keeps every row except scrolling on the Judge route.

Program rows (25 of 74). "Shade" is the group of darker holes; the rules let the figure's outline be read from the
gaps or from the edge of the dark area, so rows about the figure's place may PASS on the shade but never FAIL on it.
- SR-01.C1 background hue 228-252, saturation .35-.8, value .35-.85 => PASS; hue outside 195-285 or grey => FAIL.
- SR-01.C2 all holes away from the figure have one colour (range <= 3, no texture inside a hole) => PASS.
- SR-01.C4 at all three viewports every edge strip holds .8-1.25 and every corner .7-1.35 of the page's band share => PASS.
- SR-01.C5 no scrolling at all three viewports: window does not move and a wheel changes nothing => PASS; window scrolls => FAIL.
- SR-01.C6 spacing follows the short side within 4% and the head keeps its width in cells within 1.5 cells => PASS;
  the spacing is the same (within 2%) at all three viewports => FAIL.
- SR-01.C7 at 1920x1080 and 500x800 the head centre is within 7% of the middle and the head top where a centred figure
  has it (large .04-.16, narrow .15-.33 of the height) => PASS.
- SR-02.C2 even spacing in both directions (largest minus smallest gap <= 12% of the gap) => PASS.
- SR-02.C3 spacing across / down within 6% => PASS; ratio beyond 1.4 => FAIL.
- SR-02.C4 26-34 horizontal bands => PASS; < 15 or > 60 => FAIL.
- SR-02.C5 same width both ways (within 15%) and along the page (10th-90th percentile <= 2 px or 20%) => PASS.
- SR-02.C6 hole side 1.4-2.7 times the band width => PASS; > 6 or < .3 => FAIL.
- SR-04.C4 head centre within 6% of the page middle; C5 head top at .04-.15 of the height; C7 head width .33-.47 of the
  page width; C8 the shade reaches the last row; C9 its width there .42-.58; C10 its centre there at .32-.48; => PASS.
- SR-04.C11 at 500x800 the shade ends at least 1.5 cells above the bottom while the weave goes on => PASS.
- SR-07.C1 one dark group of 12-60% of the holes, not touching sides or top => PASS; all holes the same colour => FAIL.
- SR-07.C3 shade hue within 10 of the outside, both saturated, shade darker => PASS; C4 difference 4-32 of 255 => PASS,
  >= 110 => FAIL; C5 colour range inside <= 5 => PASS; C6 >= 80% of the row crossings have an in-between hole => PASS;
  C7 median of at most 3 in-between holes => PASS (with C6).
- SR-07.C8 band colours (dark, middle, light percentile) inside and outside the shade within 5 => PASS; middle and light
  both darker inside by > 12 => FAIL.
Thresholds written 2026-12-27 before any case-259 model output existed. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case259-program-proofs/1.0"
CASE_ID = "case-259"
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "large": {"width": 1920, "height": 1080}, "narrow": {"width": 500, "height": 800}}
PROGRAM_IDS = ({"SR-01.C%d" % i for i in (1, 2, 4, 5, 6, 7)} | {"SR-02.C%d" % i for i in (2, 3, 4, 5, 6)}
               | {"SR-04.C%d" % i for i in (4, 5, 7, 8, 9, 10, 11)} | {"SR-07.C%d" % i for i in (1, 3, 4, 5, 6, 7, 8)})


def hsv(rgb):
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    return h * 360, s, v


def grid(fact):
    """(spacing down the page, spacing across) when the picture has a readable weave, else None."""
    a, b = fact.get("horizontal"), fact.get("vertical")
    return (a["pitch"], b["pitch"]) if a and b and min(a["count"], b["count"]) >= 6 else None


def figure(fact):
    """Head and base measured on the shade when it is one clear figure-sized group, else None. The head is every row
    above the narrowest row between 35% and 92% of the group's height (the neck)."""
    group = (fact.get("shade") or {}).get("group")
    if not group or not 0.12 <= group["share"] <= 0.6 or group["touches_sides_or_top"] or group["other_dark_holes"] > 0.1 * group["holes"]:
        return None
    pitch, rows = fact["horizontal"]["pitch"], group["outline"]
    top, bottom = rows[0][0] - pitch / 2, rows[-1][0] + pitch / 2
    middle = [r for r in rows if 0.35 <= (r[0] - top) / (bottom - top) <= 0.92]
    neck = min(middle, key=lambda r: r[2] - r[1])
    head = [r for r in rows if r[0] < neck[0]]
    left, right = min(r[1] for r in head), max(r[2] for r in head)
    if neck[2] - neck[1] > 0.8 * (right - left):       # no neck: not measurable as head and shoulders
        return None
    return {"top": top, "bottom": bottom, "left": left, "right": right, "neck_y": neck[0], "neck": neck[2] - neck[1], "base": rows[-1][1:]}


def decide_row(eid, facts):
    try:
        vs = facts["viewports"]
        if set(vs) != set(VIEWPORTS):
            return None
        wide, large, narrow = vs["wide"], vs["large"], vs["narrow"]
        d = {name: {k: v for k, v in f.items() if k != "shade"} for name, f in vs.items()}
        if eid == "SR-01.C5":
            if any(max(f["max_scroll"]) > 0 for f in vs.values()):
                return "FAIL", "the page scrolls", d
            if not any(f["wheel_changed"] or f["moving"] for f in vs.values()):
                return "PASS", "wheel and keyboard scroll nothing at the three viewports", d
            return None
        if not grid(wide) or (wide.get("clean_holes") or 0) < 0.98:
            return None
        (down, across), (w, h) = grid(wide), wide["size"]
        shade = wide["shade"]
        group = shade.get("group")
        d["shade"] = shade
        if eid == "SR-01.C1":
            hue, sat, val = hsv(shade["outside"])
            d["outside_hsv"] = [round(hue, 1), round(sat, 3), round(val, 3)]
            if 228 <= hue <= 252 and 0.35 <= sat <= 0.8 and 0.35 <= val <= 0.85:
                return "PASS", "the background in the holes is blue-violet", d
            if not 195 <= hue <= 285 or sat < 0.1:
                return "FAIL", "the background in the holes is clearly not blue-violet", d
            return None
        if eid == "SR-01.C2":
            if group and group["outside_holes"] >= 100 and group["outside_range"] <= 3 and group["hole_noise"] <= 1.5:
                return "PASS", "every hole away from the figure has the same plain colour", d
            return None
        if eid == "SR-01.C4":
            if all(grid(f) and min(f["edge_ratio"]) >= 0.8 and max(f["edge_ratio"]) <= 1.25
                   and min(f["corner_ratio"]) >= 0.7 and max(f["corner_ratio"]) <= 1.35 for f in vs.values()):
                return "PASS", "the weave runs through all four edges and corners at the three viewports", d
            return None
        if eid == "SR-01.C6":
            if not grid(large) or not grid(narrow):
                return None
            change = {n: [p / q for p, q in zip(grid(vs[n]), (down, across))] for n in ("large", "narrow")}
            wanted = {"large": 1080 / 900, "narrow": 500 / 900}
            d["spacing_change"], d["wanted"] = change, wanted
            if all(abs(x - 1) <= 0.02 for xs in change.values() for x in xs):
                return "FAIL", "the bands keep the same size at every page size", d
            people = [figure(f) for f in vs.values()]
            if not all(people):
                return None
            cells = [(p["right"] - p["left"]) / grid(f)[1] for p, f in zip(people, vs.values())]
            d["head_width_in_cells"] = cells
            if all(abs(x / wanted[n] - 1) <= 0.04 for n, xs in change.items() for x in xs) and max(cells) - min(cells) <= 1.5:
                return "PASS", "bands and figure scale together with the short side", d
            return None
        if eid == "SR-01.C7":
            people = {n: figure(vs[n]) for n in ("large", "narrow")}
            if not all(people.values()):
                return None
            middle = {n: (p["left"] + p["right"]) / 2 / vs[n]["size"][0] for n, p in people.items()}
            top = {n: p["top"] / vs[n]["size"][1] for n, p in people.items()}
            d["head_centre"], d["head_top"] = middle, top
            if all(abs(m - 0.5) <= 0.07 for m in middle.values()) and 0.04 <= top["large"] <= 0.16 and 0.15 <= top["narrow"] <= 0.33:
                return "PASS", "the figure stays in the middle at the other page sizes", d
            return None
        if eid == "SR-02.C2":
            if max(wide["horizontal"]["spread"], wide["vertical"]["spread"]) <= 0.12:
                return "PASS", "the bands are evenly spaced in both directions", d
            return None
        if eid == "SR-02.C3":
            ratio = d["spacing_ratio"] = max(down / across, across / down)
            if ratio <= 1.06:
                return "PASS", "horizontal and vertical bands have the same spacing", d
            if ratio >= 1.4:
                return "FAIL", "the spacing of horizontal and vertical bands clearly differs", d
            return None
        if eid == "SR-02.C4":
            count = d["bands"] = round(h / down, 2)
            if 26 <= count <= 34:
                return "PASS", "about thirty horizontal bands from top to bottom", d
            if count < 15 or count > 60:
                return "FAIL", "clearly not about thirty horizontal bands", d
            return None
        if eid in ("SR-02.C5", "SR-02.C6"):
            (a10, a, a90), (b10, b, b90) = wide["band_width_vertical"], wide["band_width_horizontal"]
            if min(a, b) <= 0:
                return None
            if eid == "SR-02.C5":
                if max(a / b, b / a) <= 1.15 and a90 - a10 <= max(2, 0.2 * a) and b90 - b10 <= max(2, 0.2 * b):
                    return "PASS", "all bands have the same width", d
                return None
            ratios = d["hole_to_band"] = [round(across / a - 1, 3), round(down / b - 1, 3)]
            if min(ratios) >= 1.4 and max(ratios) <= 2.7:
                return "PASS", "a hole is about twice as wide as a band", d
            if wide["clean_holes"] == 1 and (min(ratios) > 6 or max(ratios) < 0.3):
                return "FAIL", "the bands are clearly far too thin or too wide", d
            return None
        if eid.startswith("SR-04."):
            if eid == "SR-04.C11":
                p = figure(narrow)
                if p and grid(narrow):
                    left = d["cells_below_figure"] = round((narrow["size"][1] - p["bottom"]) / grid(narrow)[0], 2)
                    if left >= 1.5 and min(narrow["edge_ratio"]) >= 0.8:
                        return "PASS", "at 500x800 plain weave shows below the figure", d
                return None
            p = figure(wide)
            if not p:
                return None
            head, base = (p["left"] + p["right"]) / 2 / w, p["base"]
            d["figure"] = p
            value, low, high, text = {
                "SR-04.C4": (head, 0.44, 0.56, "the head is in the middle of the page width"),
                "SR-04.C5": (p["top"] / h, 0.04, 0.15, "the top of the head is at about a twelfth of the page height"),
                "SR-04.C7": ((p["right"] - p["left"]) / w, 0.33, 0.47, "the head is about two fifths of the page width"),
                "SR-04.C8": (float(group["touches_last_row"]), 1, 1, "the shoulders run into the bottom edge of the page"),
                "SR-04.C9": ((base[1] - base[0]) / w, 0.42, 0.58, "the shoulders are about half the page width at the bottom"),
                "SR-04.C10": ((base[0] + base[1]) / 2 / w, 0.32, 0.48, "the shoulders sit left of the middle at the bottom"),
            }[eid]
            d["measured"] = round(value, 4)
            if eid in ("SR-04.C9", "SR-04.C10") and not group["touches_last_row"]:
                return None
            return ("PASS", text, d) if low <= value <= high else None
        if eid == "SR-07.C1" and group is None and shade["largest_difference"] <= 1:
            return "FAIL", "every hole on the page has the same colour: nothing is darker inside the figure", d
        if not group or not group["core_holes"] or not figure(wide):
            return None
        if eid == "SR-07.C1":
            return "PASS", "the background inside the figure is darker than outside", d
        if eid == "SR-07.C3":
            (h0, s0, v0), (h1, s1, v1) = hsv(shade["outside"]), hsv(group["core"])
            if abs(h0 - h1) <= 10 and min(s0, s1) >= 0.3 and v1 < v0 and 220 <= h1 <= 260:
                return "PASS", "the shade is the same blue-violet, a little darker", d
            return None
        if eid == "SR-07.C4":
            if 4 <= group["difference"] <= 32:
                return "PASS", "the shade differs only slightly from the outside", d
            if group["difference"] >= 110:
                return "FAIL", "the shade is clearly far darker than the outside", d
            return None
        if eid == "SR-07.C5":
            return ("PASS", "the shade has one even colour inside", d) if group["core_holes"] >= 60 and group["core_range"] <= 5 else None
        if eid == "SR-07.C6":
            return ("PASS", "the shade fades out softly", d) if group["soft_crossings_share"] >= 0.8 else None
        if eid == "SR-07.C7":
            return ("PASS", "the shade fades out within about one cell", d) if group["soft_crossings_share"] >= 0.8 and group["edge_steps_median"] <= 3 else None
        if eid == "SR-07.C8":
            inside, outside = wide["band_colour"]["inside"], wide["band_colour"]["outside"]
            change = d["band_change"] = [max(abs(x - y) for x, y in zip(p, q)) for p, q in zip(inside, outside)]
            if max(change) <= 5:
                return "PASS", "the bands have the same colours inside and outside the figure", d
            if all(min(y - x for x, y in zip(inside[k], outside[k])) > 12 for k in (1, 2)):
                return "FAIL", "the bands inside the figure are darker too", d
            return None
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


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
    work = Path(tempfile.mkdtemp(prefix="case259_px_"))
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
        raise ValueError("Case259 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case259 proof source mismatch")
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
