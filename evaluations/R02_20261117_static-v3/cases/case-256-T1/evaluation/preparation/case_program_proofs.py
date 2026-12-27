"""Conservative case-256 program proofs before Light Judge.

Adapted from case-254 (same transform interface, J1 slot replacement and subprocess probe
case_page_facts.py). decide_row() returns PASS/FAIL only when the measurement is certain; anything else keeps
the row on its Judge route, and missing evidence never becomes FAIL.

Program rows (7 of 79), all from the full-page screenshot (cut to what a person can reach) and the
scroll range of real wheel/keyboard input, no selectors:
- SR-01.C1 poster fills the width: the border colour starts at the left, right and top page edge at both
  viewports => PASS; otherwise Judge.
- SR-01.C2 height about 1.4 times the width: only when the border colour also reaches the page's bottom edge
  (page end = poster end); 1.3-1.5 at both viewports => PASS, below 1.15 or above 1.75 => FAIL, else Judge.
- SR-01.C4 vertical scrolling at 1280x900 down to the poster's bottom edge: the window scrolls, and at the reachable
  end the border colour touches the bottom edge or the reachable page has the poster's 1.3-1.5 height ratio => PASS
  (a poster cut off by a page of fixed height stays with the Judge); it cannot scroll and a mouse wheel changes
  nothing => FAIL; else Judge.
- SR-01.C5 no horizontal scrolling at both viewports: PASS / FAIL from real input.
- SR-02.C2 border touches all four page edges => PASS; otherwise Judge.
- SR-02.C3 four sides equally thick: largest/smallest <= 1.1 => PASS, >= 1.3 => FAIL, else Judge.
- SR-02.C4 thickness about 1/13 of the width: every side 0.06-0.095 => PASS; every side below 0.02 or
  above 0.16 => FAIL; else Judge.
A border is only measured when each side shows one clear thickness below 20% of the width.
Thresholds written 2026-12-27 before any case-256 model output existed. Never adds conditions.
"""
from __future__ import annotations

import copy

VERSION = "case256-program-proofs/1.2"
CASE_ID = "case-256"
PROGRAM_IDS = {"SR-01.C1", "SR-01.C2", "SR-01.C4", "SR-01.C5", "SR-02.C2", "SR-02.C3", "SR-02.C4"}
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "narrow": {"width": 768, "height": 1024}}
SIDES = ("top", "bottom", "left", "right")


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
    work = Path(tempfile.mkdtemp(prefix="case256_px_"))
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


def _touches(fact, sides):
    """The border colour starts at these page edges, with one clear thickness below 20% of the width."""
    b = fact["border"]
    return all(b["sides"][k]["edge_share"] >= 0.5 and b["sides"][k]["thickness_share"] >= 0.25
               and b["sides"][k]["thickness_px"] < 0.2 * b["size"][0] for k in sides)


def _details(vs):
    return {name: {"page": f["border"]["size"], "colour": f["border"]["colour"], "sides": f["border"]["sides"],
                   "max_scroll": f["scroll"]["max_scroll"], "wheel_changed_share": f["wheel_changed_share"]}
            for name, f in vs.items()}


def decide_row(eid, facts):
    try:
        vs = facts["viewports"]
        if set(vs) != set(VIEWPORTS):
            return None
        wide, d = vs["wide"], _details(vs)
        if eid == "SR-01.C1":
            if all(_touches(f, ("top", "left", "right")) for f in vs.values()):
                return "PASS", "the poster's border starts at the left, right and top page edge at both viewports", d
        elif eid == "SR-01.C2":
            if all(_touches(f, SIDES) for f in vs.values()):
                ratios = [f["border"]["size"][1] / f["border"]["size"][0] for f in vs.values()]
                d["height_over_width"] = [round(r, 3) for r in ratios]
                if all(1.3 <= r <= 1.5 for r in ratios):
                    return "PASS", "the poster's height is about 1.4 times its width at both viewports", d
                if any(r < 1.15 or r > 1.75 for r in ratios):
                    return "FAIL", "the poster's height is clearly not about 1.4 times its width", d
        elif eid == "SR-01.C4":
            w, h = wide["border"]["size"]
            if wide["scroll"]["max_scroll"][1] >= 50 and (_touches(wide, ("bottom",)) or 1.3 <= h / w <= 1.5):
                return "PASS", "the page scrolls vertically at 1280x900 down to the poster's bottom edge", d
            if wide["scroll"]["max_scroll"][1] == 0 and wide["wheel_changed_share"] == 0:
                return "FAIL", "the page cannot scroll vertically at 1280x900", d
        elif eid == "SR-01.C5":
            if any(f["scroll"]["max_scroll"][0] > 0 for f in vs.values()):
                return "FAIL", "the page scrolls horizontally", d
            return "PASS", "the page cannot scroll horizontally at either viewport", d
        elif eid in ("SR-02.C2", "SR-02.C3", "SR-02.C4") and _touches(wide, SIDES):
            t = [wide["border"]["sides"][k]["thickness_px"] for k in SIDES]
            shares = [x / wide["border"]["size"][0] for x in t]
            d["thickness_over_width"] = [round(x, 4) for x in shares]
            if eid == "SR-02.C2":
                return "PASS", "the border reaches all four page edges", d
            if eid == "SR-02.C3":
                if max(t) / min(t) <= 1.1:
                    return "PASS", "the four sides are equally thick", d
                if max(t) / min(t) >= 1.3:
                    return "FAIL", "the four sides are clearly not equally thick", d
            if eid == "SR-02.C4":
                if all(0.06 <= x <= 0.095 for x in shares):
                    return "PASS", "the border is about one thirteenth of the poster's width", d
                if all(x < 0.02 for x in shares) or all(x > 0.16 for x in shares):
                    return "FAIL", "the border is clearly not about one thirteenth of the poster's width", d
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case256 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case256 proof source mismatch")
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
