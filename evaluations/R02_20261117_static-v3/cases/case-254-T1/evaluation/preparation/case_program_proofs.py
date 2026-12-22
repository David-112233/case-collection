"""Conservative case-254 program proofs before Light Judge.

Adapted from case-243 (itself from case-236: same transform interface, J1 slot replacement and
subprocess probe case_page_facts.py). decide() returns PASS/FAIL only when the measurement is certain; anything
else keeps the row on its Judge route, and missing evidence never becomes FAIL.

Program rows (3 of 188):
- SR-01.C9 no scrollbar and no scrolling at 1280x900 and 1600x900: PASS when neither viewport has a
  scrollbar gutter and window.scrollTo cannot move the view (a larger document clipped by overflow:hidden
  is neither scrollable nor shows a scrollbar, which is what the condition asks); FAIL when either viewport
  shows a gutter or scrolls.
- DR-01.C1 still view: changed-pixel share between load and 2 s idle. Identical => PASS; a clear change
  => FAIL; anything in between stays with the Judge.
- DR-01.C2 no interaction: changed-pixel share against the idle screenshot after the pointer rests on the
  lighthouse, beam, moon and boat points (one screenshot each), and after two clicks. All identical =>
  PASS; any clear change => FAIL; a page that already changes while idle, or anything in between, stays
  with the Judge.
The other four rules marked program-first (SR-01.C8, SR-05.C2, SR-10.C3, SR-10.C4) need the objects located
in the picture; no model selectors are used, so they stay with the Judge.
Thresholds frozen 2026-12-22 before any case-254 model output was read; GT was used only to check that
the probe measures what it should. Never adds conditions.
"""
from __future__ import annotations

import copy

VERSION = "case254-program-proofs/1.0"
CASE_ID = "case-254"
STILL_MAX = 0.0005      # changed-pixel share treated as identical
MOVING_MIN = 0.01       # changed-pixel share treated as a clear change
PROGRAM_IDS = {"SR-01.C9", "DR-01.C1", "DR-01.C2"}
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "wide2": {"width": 1600, "height": 900}}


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
    work = Path(tempfile.mkdtemp(prefix="case254_px_"))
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
    for name in ("wide", "wide2"):
        if name not in vs:
            return None
        s = vs[name]["scroll"]
        gutter = s["inner"][0] - s["client"][0] > 0 or s["inner"][1] - s["client"][1] > 0
        moved = s["after_scroll_to"][0] > 0 or s["after_scroll_to"][1] > 0
        d[name] = {"inner": s["inner"], "client": s["client"], "scroll_size": s["scroll"],
                   "after_scroll_to": s["after_scroll_to"], "gutter": gutter}
        gutters.append(gutter); scrolls.append(moved)
    if any(gutters) or any(scrolls):
        return "FAIL", "a scrollbar is shown or the page scrolls at 1280x900 or 1600x900", d
    return "PASS", "no scrollbar and the view cannot scroll at 1280x900 and 1600x900", d


def still(dyn):
    share = dyn["idle_2s_changed_share"]
    d = {"idle_2s_changed_share": share}
    if share <= STILL_MAX:
        return "PASS", "screenshots on load and after 2 s idle are identical", d
    if share >= MOVING_MIN:
        return "FAIL", "the page changes while left idle for 2 s", d
    return None


def interaction(dyn):
    hover, click = dyn["hover_changed_share"], dyn["click_changed_share"]
    d = {"hover_changed_share": hover, "hover_changed_shares": dyn.get("hover_changed_shares"),
         "click_changed_share": click, "idle_2s_changed_share": dyn["idle_2s_changed_share"],
         "hover_points": dyn.get("hover_points"), "click_points": dyn.get("click_points")}
    if dyn["idle_2s_changed_share"] > STILL_MAX:
        return None   # the page moves by itself (DR-01.C1); hover/click changes cannot be separated, Judge route
    if hover >= MOVING_MIN or click >= MOVING_MIN:
        return "FAIL", "the page changes on hover or click", d
    if hover <= STILL_MAX and click <= STILL_MAX:
        return "PASS", "screenshots identical after hovering the lighthouse, beam, moon and boat and after clicking", d
    return None


def decide_row(eid, facts):
    try:
        if eid == "DR-01.C1":
            return still(facts["dynamic"]) if facts.get("dynamic") else None
        if eid == "DR-01.C2":
            return interaction(facts["dynamic"]) if facts.get("dynamic") else None
        if eid == "SR-01.C9":
            return scroll(facts["viewports"])
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case254 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case254 proof source mismatch")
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
