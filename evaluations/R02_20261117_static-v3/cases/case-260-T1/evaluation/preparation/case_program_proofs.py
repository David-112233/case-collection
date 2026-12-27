"""Conservative case-260 program proofs before Light Judge.

decide_row() returns PASS/FAIL only when the measurement (case_page_facts.py, picture and real scrolling, no selectors) is
certain; anything else keeps the row on its Judge route, and missing evidence never becomes FAIL.

Program rows (9 of 59):
- SR-01.C1 bright yellow-green background: hue 62-92, saturation >= .35, value >= .72 => PASS; hue outside 40-130,
  nearly grey or dark (value < .5) => FAIL; else Judge.
- SR-01.C2 plain background: no pixel away from the frame differs from the background => PASS; else Judge.
- SR-01.C4 centred left-right: centre off by <= 3% of the page width => PASS, >= 12% => FAIL, else Judge.
- SR-01.C5 roughly centred up-down: off by <= 8% of the page height => PASS, >= 20% => FAIL, else Judge.
- SR-01.C6 frame height close to half the page height at 1280x900: .38-.55 => PASS, < .28 or > .75 => FAIL, else Judge.
- SR-01.C7 same frame size at 1280 and 768 wide: width and height within 2% => PASS, either off by >= 10% => FAIL, else Judge.
- SR-01.C8 no scrolling at both viewports: the window does not move and a wheel changes nothing => PASS; the window
  scrolls => FAIL; else Judge (an inner container or a page that moves by itself).
- SR-02.C3, C4 regular hexagon, corners up and down: the frame's hull fills that hexagon to >= .97 => PASS both; else Judge.
Rows about the frame need one clear frame: anything else on the page below 5% of the frame's pixels, and a frame that
does not touch the page edge. Thresholds written 2026-12-27 before any case-260 model output existed. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case260-program-proofs/1.0"
CASE_ID = "case-260"
PROGRAM_IDS = {"SR-01.C1", "SR-01.C2", "SR-01.C4", "SR-01.C5", "SR-01.C6", "SR-01.C7", "SR-01.C8", "SR-02.C3", "SR-02.C4"}
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "narrow": {"width": 768, "height": 1024}}


def frame_of(fact):
    """The frame box when it is clearly the one object on the page, else None."""
    box, (w, h) = fact["frame_box"], fact["size"]
    if not box or fact["other_share"] >= 0.05 or box[0] <= 0 or box[1] <= 0 or box[2] >= w or box[3] >= h:
        return None
    return box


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
            hue, sat, val = colorsys.rgb_to_hsv(*(c / 255 for c in wide["background"]))
            hue *= 360
            d["background_hsv"] = [round(hue, 1), round(sat, 3), round(val, 3)]
            if 62 <= hue <= 92 and sat >= 0.35 and val >= 0.72:
                return "PASS", "the background is a bright yellow-green", d
            if not 40 <= hue <= 130 or sat < 0.12 or val < 0.5:
                return "FAIL", "the background is clearly not a bright yellow-green", d
            return None
        if eid == "SR-01.C2":
            if wide["not_plain_share"] == 0 and frame_of(wide):
                return "PASS", "every pixel away from the frame has the background colour", d
            return None
        if eid == "SR-01.C8":
            if any(max(f["max_scroll"]) > 0 for f in vs.values()):
                return "FAIL", "the page scrolls", d
            if not any(f["wheel_changed"] or f["moving"] for f in vs.values()):
                return "PASS", "wheel and keyboard scroll nothing at either viewport", d
            return None
        box = frame_of(wide)
        if not box:
            return None
        (w, h), width, height = wide["size"], box[2] - box[0], box[3] - box[1]
        if eid == "SR-01.C4":
            off = d["offset_x_share"] = round(abs((box[0] + box[2]) / 2 - w / 2) / w, 4)
            return banded(off, 0.03, 0.12, "the frame is centred left to right", d)
        if eid == "SR-01.C5":
            off = d["offset_y_share"] = round(abs((box[1] + box[3]) / 2 - h / 2) / h, 4)
            return banded(off, 0.08, 0.20, "the frame is roughly centred top to bottom", d)
        if eid == "SR-01.C6":
            share = d["height_share"] = round(height / h, 4)
            if 0.38 <= share <= 0.55:
                return "PASS", "the frame is close to half the page height", d
            if share < 0.28 or share > 0.75:
                return "FAIL", "the frame is clearly not close to half the page height", d
            return None
        if eid == "SR-01.C7":
            other = frame_of(vs["narrow"])
            if not other:
                return None
            change = d["size_change"] = round(max(abs((other[2] - other[0]) / width - 1), abs((other[3] - other[1]) / height - 1)), 4)
            return banded(change, 0.02, 0.10, "the frame keeps its size when the page is narrower", d)
        if eid in ("SR-02.C3", "SR-02.C4") and wide["hexagon_fit"] >= 0.97:
            return "PASS", "the frame's outline is a regular hexagon with a corner at the top and at the bottom", d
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
    work = Path(tempfile.mkdtemp(prefix="case260_px_"))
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
        raise ValueError("Case260 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case260 proof source mismatch")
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
