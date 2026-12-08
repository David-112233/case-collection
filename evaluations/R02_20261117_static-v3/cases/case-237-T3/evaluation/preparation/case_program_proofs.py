"""Conservative case-237 program proofs before Light Judge.

Adapted from case-236 (same transform interface, J1 slot replacement and
subprocess probe). The probe (case_page_facts.py) re-renders the subject HTML and
measures document extents and screenshots only, never model selectors or DOM
structure. decide_row() returns PASS/FAIL only when the measurement is certain;
anything else keeps the row on its Judge route, and missing evidence never becomes FAIL.

Program rows (2 of 39), both plain facts stated by the rule text itself:
- SR-01.C4 no scrollbar: FAIL when the 1280x800 viewport scrolls (a classic
  scrollbar takes space, overflow is scroll, or the document is larger and the
  viewport overflow lets it scroll; headless Chromium draws overlay scrollbars, so
  space alone is not enough); PASS when the document fits and nothing forces a
  scrollbar. A larger document with scrolling hidden stays with the Judge.
- DR-03.C1 no running animation: PASS when the default state is pixel-identical
  after 2 s idle and the playing state is identical between 1 s and 3 s after the
  click. FAIL only when a state keeps changing over two consecutive 2 s windows
  (so a one-off transition that outlasts 1 s is not a FAIL). No power point, or
  anything in between, stays with the Judge.
Written 2026-12-08 after the rules freeze; the three outputs had been generated
earlier on the user's instruction, so the thresholds are the rule's own words
(identical / keeps changing), not values tuned on any output.
"""
from __future__ import annotations

import copy

VERSION = "case237-program-proofs/1.0"
CASE_ID = "case-237"

STILL_MAX = 0.0005      # changed-pixel share treated as identical (anti-aliasing noise)
MOVING_MIN = 0.002      # changed-pixel share treated as a clear change

PROGRAM_IDS = {"SR-01.C4", "DR-03.C1"}
VIEWPORT = {"width": 1280, "height": 800}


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


def _facts(plan, packet):
    import json, subprocess, sys, tempfile
    from pathlib import Path
    work = Path(tempfile.mkdtemp(prefix="case237_px_"))
    request = {"html": packet["subject"]["output_path"], "viewport": VIEWPORT,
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


def scrollbars(doc):
    d = {k: doc[k] for k in ("scroll_width", "scroll_height", "client_width", "client_height",
                             "vertical_scrollbar_px", "horizontal_scrollbar_px", "viewport_overflow")}
    ov = doc["viewport_overflow"]
    wide, tall = doc["scroll_width"] > doc["client_width"], doc["scroll_height"] > doc["client_height"]
    scrolls = lambda v: v in ("auto", "scroll")
    if (doc["vertical_scrollbar_px"] > 0 or doc["horizontal_scrollbar_px"] > 0
            or (wide and scrolls(ov["x"])) or (tall and scrolls(ov["y"])) or "scroll" in (ov["x"], ov["y"])):
        return "FAIL", "the 1280x800 viewport scrolls (the document is larger and the page lets it scroll)", d
    if not wide and not tall:
        return "PASS", "no scrollbar and the document fits the 1280x800 viewport", d
    return None   # larger document with scrolling hidden: Judge


def idle(facts):
    pairs = facts["pairs"]
    d = {"pairs": pairs, "power_point": facts.get("power_point")}
    if pairs["default_0->default_2s"] >= MOVING_MIN and pairs["default_2s->default_4s"] >= MOVING_MIN:
        return "FAIL", "default state keeps changing while left idle", d
    if not facts.get("power_point") or "power_on_1s->power_on_3s" not in pairs:
        return None
    if pairs["power_on_1s->power_on_3s"] >= MOVING_MIN and pairs["power_on_3s->power_on_5s"] >= MOVING_MIN:
        return "FAIL", "playing state keeps changing while left idle", d
    if pairs["default_0->default_2s"] <= STILL_MAX and pairs["power_on_1s->power_on_3s"] <= STILL_MAX:
        return "PASS", "default and playing screenshots identical over 2 s idle", d
    return None


def decide_row(eid, facts):
    try:
        if eid == "SR-01.C4":
            return scrollbars(facts["document"]) if facts.get("document") else None
        if eid == "DR-03.C1":
            return idle(facts["idle"]) if facts.get("idle") else None
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case237 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case237 proof source mismatch")
    result = copy.deepcopy(rows)
    if not any(r["evidence_id"] in PROGRAM_IDS for r in result):
        return result
    facts = _facts(plan, packet)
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
