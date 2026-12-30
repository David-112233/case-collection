"""Conservative case-269 program proofs before Light Judge.

decide_row() returns PASS/FAIL only when the measurement (case_page_facts.py, picture and real scrolling, no selectors) is
certain; anything else keeps the row on its Judge route, and missing evidence never becomes FAIL.

Program rows (12 of 101):
- SR-01.C1 white page: every channel >= 250 => PASS; clearly coloured, or brightness below .9 => FAIL; else Judge.
- SR-01.C3 square picture: sides within 3% => PASS, 25% or more apart => FAIL, else Judge.
- SR-01.C6 no border, no shadow: nothing around the picture and the same colour at the edge as further in => PASS; else Judge.
- SR-01.C7 centred left-right at all three viewports: off by <= 3% of the page width => PASS, any >= 12% => FAIL, else Judge.
- SR-01.C8 close to the top: gap 1 px to 4% of the page height => PASS, >= 12% => FAIL, else Judge (also no gap at all).
- SR-01.C9 same size at 1920 and 375 wide: within 2% => PASS, any side off by >= 10% => FAIL, else Judge.
- SR-01.C10 side about a third of the page height: .27-.40 => PASS, >= .50 or < .15 => FAIL, else Judge.
- SR-01.C11 no scrolling at all three viewports: window does not move and a wheel changes nothing => PASS; the window
  scrolls => FAIL; else Judge.
- SR-02.C1 darker above, lighter below, blue: never clearly darker again on the way down and lighter by >= 15 => PASS; no change, or darker
  downwards => FAIL; else Judge.
- SR-02.C2 medium blue at the top: hue 200-222, saturation >= .55, value .6-.9 => PASS; hue outside 180-250 => FAIL; else Judge.
- SR-02.C3 the upper half keeps its colour: the first tenth of the change comes at 38-70% of the sky => PASS; else Judge.
- SR-02.C4 light sky blue near the sea: hue 195-222, saturation .2-.6, value >= .8 => PASS; else Judge.
The sky is read in a band right of the chimneys; a band row with two colours (cloud, bird) sends the sky rows to the Judge.
Rows about the picture need one clear picture: almost nothing else on the page and a box that does not touch the page
edge. Thresholds written 2026-12-28 before any case-269 model output existed. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case269-program-proofs/1.0"
CASE_ID = "case-269"
PROGRAM_IDS = {"SR-01.C1", "SR-01.C3", "SR-01.C6", "SR-01.C7", "SR-01.C8", "SR-01.C9", "SR-01.C10", "SR-01.C11",
               "SR-02.C1", "SR-02.C2", "SR-02.C3", "SR-02.C4"}
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080}, "narrow": {"width": 375, "height": 667}}


def picture_of(fact):
    """The picture box when it is clearly the one thing on the page, else None."""
    box, (w, h) = fact["picture_box"], fact["size"]
    if not box or fact["outside_share"] > 0.002 or box[0] <= 0 or box[1] <= 0 or box[2] >= w or box[3] >= h:
        return None
    return box if min(box[2] - box[0], box[3] - box[1]) >= 60 else None


def hsv(colour):
    hue, sat, val = colorsys.rgb_to_hsv(*(c / 255 for c in colour))
    return round(hue * 360, 1), round(sat, 3), round(val, 3)


def banded(value, good, bad, reason, details):
    """PASS up to `good`, FAIL from `bad`, otherwise the Judge."""
    if value <= good:
        return "PASS", reason, details
    if value >= bad:
        return "FAIL", "clearly not: " + reason, details
    return None


def decide_row(eid, facts):
    try:
        vs = facts["viewports"]
        if set(vs) != set(VIEWPORTS):
            return None
        wide, d = vs["wide"], {name: dict(f) for name, f in vs.items()}
        if eid == "SR-01.C1":
            hue, sat, val = d["background_hsv"] = hsv(wide["background"])
            if min(wide["background"]) >= 250 and picture_of(wide):
                return "PASS", "the page around the picture is white", d
            if picture_of(wide) and (sat > 0.15 or val < 0.9):
                return "FAIL", "the page around the picture is clearly not white", d
            return None
        if eid == "SR-01.C11":
            if any(max(f["max_scroll"]) > 0 for f in vs.values()):
                return "FAIL", "the page scrolls", d
            if not any(f["wheel_changed"] or f["moving"] for f in vs.values()):
                return "PASS", "wheel and keyboard scroll nothing at any viewport", d
            return None
        box = picture_of(wide)
        if not box:
            return None
        h = wide["viewport"]["height"]          # a page that scrolls is longer; shares are of the window
        width, height = box[2] - box[0], box[3] - box[1]
        if eid == "SR-01.C3":
            off = d["side_difference"] = round(abs(width - height) / max(width, height), 4)
            return banded(off, 0.03, 0.25, "the picture is square", d)
        if eid == "SR-01.C6":
            if wide["glow"] <= 2 and wide["edge_step"] <= 6:
                return "PASS", "nothing around the picture and no differently coloured edge", d
            return None
        if eid == "SR-01.C8":
            gap = d["top_gap_share"] = round(box[1] / h, 4)
            return banded(gap, 0.04, 0.12, "only a narrow gap above the picture", d)
        if eid == "SR-01.C10":
            share = d["height_share"] = round(height / h, 4)
            if 0.27 <= share <= 0.40:
                return "PASS", "the picture is about a third of the page height", d
            if share >= 0.50 or share < 0.15:
                return "FAIL", "the picture is clearly not about a third of the page height", d
            return None
        if eid in ("SR-01.C7", "SR-01.C9"):
            boxes = {name: picture_of(f) for name, f in vs.items()}
            if not all(boxes.values()):
                return None
            if eid == "SR-01.C7":
                off = d["offset_x_share"] = round(max(abs((b[0] + b[2]) / 2 - vs[n]["size"][0] / 2) / vs[n]["size"][0] for n, b in boxes.items()), 4)
                return banded(off, 0.03, 0.12, "the picture is centred left to right", d)
            change = d["size_change"] = round(max(max(abs((b[2] - b[0]) / width - 1), abs((b[3] - b[1]) / height - 1)) for b in boxes.values()), 4)
            return banded(change, 0.02, 0.10, "the picture keeps its size", d)
        s = wide["sky"]
        if not s["clean"] or not 0.35 <= s["share"] <= 0.8:
            return None
        top, bottom = d["sky_top_hsv"], d["sky_bottom_hsv"] = hsv(s["top"]), hsv(s["bottom"])
        blue = all(180 <= c[0] <= 250 and c[1] >= 0.15 for c in (top, bottom))
        if eid == "SR-02.C1":
            if blue and s["lighter_by"] >= 15 and s["drop"] >= -3:
                return "PASS", "a blue sky, darker above and lighter below", d
            if abs(s["lighter_by"]) < 1 and s["drop"] > -1:
                return "FAIL", "the sky is one single colour", d
            if s["lighter_by"] <= -15:
                return "FAIL", "the sky gets darker downwards", d
            return None
        if eid == "SR-02.C2":
            if 200 <= top[0] <= 222 and top[1] >= 0.55 and 0.6 <= top[2] <= 0.9:
                return "PASS", "the top of the sky is a medium blue", d
            if top[1] >= 0.2 and not 180 <= top[0] <= 250:
                return "FAIL", "the top of the sky is clearly not blue", d
            return None
        if eid == "SR-02.C3":
            if blue and s["lighter_by"] >= 15 and s["drop"] >= -3 and s["hold"] is not None and 0.38 <= s["hold"] <= 0.70:
                return "PASS", "about the upper half of the sky keeps its colour, then it gets lighter", d
            return None
        if eid == "SR-02.C4" and 195 <= bottom[0] <= 222 and 0.2 <= bottom[1] <= 0.6 and bottom[2] >= 0.8:
            return "PASS", "the sky is a light sky blue near the sea", d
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
    work = Path(tempfile.mkdtemp(prefix="case269_px_"))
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
        raise ValueError("Case269 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case269 proof source mismatch")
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
