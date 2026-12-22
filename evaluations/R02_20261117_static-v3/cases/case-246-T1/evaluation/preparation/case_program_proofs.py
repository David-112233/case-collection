"""Conservative case-246 program proofs before Light Judge.

Copied from case-243 (same transform interface, J1 slot replacement and subprocess probe
case_page_facts.py). decide_row() returns PASS/FAIL only when the measurement is certain; anything else
keeps the row on its Judge route, and missing evidence never becomes FAIL.

Program rows (3 of 78):
- SR-01.C8 no scrollbars at 500x800, 1280x900 and 1920x1080: PASS when no viewport has a scrollbar gutter,
  window.scrollTo cannot move the view and the document is no larger than the viewport; FAIL when any
  viewport shows a gutter or scrolls; a clipped oversized document stays with the Judge.
- DR-01.C1 still view: changed-pixel share between load and 2 s idle. Identical => PASS; a clear change
  => FAIL; anything in between stays with the Judge.
- DR-01.C2 no hover or click effect: changed-pixel share against the 2 s idle screenshot while the pointer
  rests on fixed points (middle of the page, upper corners) and after clicks there. Only decided when the
  page was still while idle; all identical => PASS; any clear change => FAIL; otherwise Judge.
Thresholds frozen 2026-12-22 before any case-246 model output was read; GT was used only to check that
the probe measures what it should. Never adds conditions.
"""
from __future__ import annotations

import copy

VERSION = "case246-program-proofs/1.0"
CASE_ID = "case-246"
STILL_MAX = 0.0005      # changed-pixel share treated as identical
MOVING_MIN = 0.01       # changed-pixel share treated as a clear change
PROGRAM_IDS = {"SR-01.C8", "DR-01.C1", "DR-01.C2"}
VIEWPORTS = {"narrow": {"width": 500, "height": 800}, "wide": {"width": 1280, "height": 900},
             "xwide": {"width": 1920, "height": 1080}}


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
    work = Path(tempfile.mkdtemp(prefix="case246_px_"))
    request = {"html": packet["subject"]["output_path"], "viewports": VIEWPORTS,
               "dynamic_viewport": VIEWPORTS["wide"],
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


def scroll(vs):
    d, gutters, scrolls = {}, [], []
    for name in ("narrow", "wide", "xwide"):
        if name not in vs:
            return None
        s = vs[name]["scroll"]
        gutter = s["inner"][0] - s["client"][0] > 0 or s["inner"][1] - s["client"][1] > 0
        moved = s["after_scroll_to"][0] > 0 or s["after_scroll_to"][1] > 0
        d[name] = {"inner": s["inner"], "client": s["client"], "scroll_size": s["scroll"],
                   "after_scroll_to": s["after_scroll_to"], "gutter": gutter}
        gutters.append(gutter); scrolls.append(moved)
    if any(gutters) or any(scrolls):
        return "FAIL", "a scrollbar is shown or the page scrolls at 500x800, 1280x900 or 1920x1080", d
    if any(vs[n]["scroll"]["scroll"][0] > vs[n]["viewport"]["width"] + 1 or
           vs[n]["scroll"]["scroll"][1] > vs[n]["viewport"]["height"] + 1 for n in ("narrow", "wide", "xwide")):
        return None   # document larger than the viewport but clipped: not certain, Judge route
    return "PASS", "no scrollbar and no scroll range at 500x800, 1280x900 and 1920x1080", d


def still(dyn):
    share = dyn["idle_2s_changed_share"]
    d = {"idle_2s_changed_share": share}
    if share <= STILL_MAX:
        return "PASS", "screenshots on load and after 2 s idle are identical", d
    if share >= MOVING_MIN:
        return "FAIL", "the page changes while left idle for 2 s", d
    return None


def no_interaction(dyn):
    idle = dyn["idle_2s_changed_share"]
    shares = list(dyn["hover_changed_shares"]) + [dyn["after_click_changed_share"]]
    d = {"idle_2s_changed_share": idle, "hover_changed_shares": dyn["hover_changed_shares"],
         "after_click_changed_share": dyn["after_click_changed_share"]}
    if idle > STILL_MAX:
        return None   # the page moves by itself: hover/click changes cannot be told apart, Judge route
    if any(x >= MOVING_MIN for x in shares):
        return "FAIL", "the page changes when the pointer rests on it or after a click", d
    if all(x <= STILL_MAX for x in shares):
        return "PASS", "no change while hovering over the page or after clicking it", d
    return None


def decide_row(eid, facts):
    try:
        if eid == "DR-01.C1":
            return still(facts["dynamic"]) if facts.get("dynamic") else None
        if eid == "DR-01.C2":
            return no_interaction(facts["dynamic"]) if facts.get("dynamic") else None
        if eid == "SR-01.C8":
            return scroll(facts["viewports"])
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case246 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case246 proof source mismatch")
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
