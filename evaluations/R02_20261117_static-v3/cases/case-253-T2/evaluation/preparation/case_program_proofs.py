"""Conservative case-253 program proofs before Light Judge.

Copied in structure from case-243 (same transform interface, J1 slot replacement and subprocess
probe case_page_facts.py). decide() returns PASS/FAIL only when the measurement is certain; anything
else keeps the row on its Judge route, and missing evidence never becomes FAIL.

Program rows (8 of 80):
- SR-01.C6 fixed size: content box (pixels differing from the top-left pixel) at 1920x1080 against
  1280x800. Same size within 5 % => PASS; 15 % or more larger or smaller => FAIL; between => Judge.
  A box touching a viewport edge is not measurable and stays with the Judge.
- SR-01.C8 no scrollbars at 1280x800, 1920x1080 and 375x667: PASS when no viewport has a scrollbar gutter,
  window.scrollTo cannot move the view and the document is no larger than the viewport; FAIL when any
  viewport shows a gutter or scrolls; a clipped oversized document stays with the Judge.
- DR-01.C3 no transition: only when holding 5 changes the page. PASS when no animation runs right after
  keydown/keyup and the screenshots right after keydown/keyup equal the ones 0.3 s later; FAIL when an
  animation runs right after keydown or keyup, or a screenshot right after differs clearly from 0.3 s later.
- DR-01.C5 hold persists: only when holding 5 changes the page at 0.3 s. PASS when the 1.2 s screenshot
  equals the 0.3 s one; FAIL when the page is back to the default at 1.2 s while 5 is still held.
- DR-01.C7 release: only when holding 5 changes the page. PASS when 0.3 s after keyup the page equals the
  default; FAIL when it still differs clearly.
- DR-01.C8 other keys: holding A and Space. Both identical to the default => PASS; a clear change => FAIL.
- DR-02.C1 still view: load vs 2 s idle. Identical => PASS; a clear change => FAIL.
- DR-02.C2 hover/click: 2 s idle vs pointer on the page centre and vs after a click there.
  Both identical => PASS; a clear change => FAIL.
Anything in between stays with the Judge. Thresholds frozen 2026-12-22 before any case-253 model output
existed; GT was used only to check that the probe measures what it should. Never adds conditions.
"""
from __future__ import annotations

import copy

VERSION = "case253-program-proofs/1.0"
CASE_ID = "case-253"
STILL_MAX = 0.0005      # changed-pixel share treated as identical
MOVING_MIN = 0.01       # changed-pixel share treated as a clear page change
KEY_CHANGE_MIN = 0.002  # changed-pixel share treated as "holding 5 changed the page" (one keycap moving)
SAME_SIZE, SIZE_FAIL = 0.05, 0.15
PROGRAM_IDS = {"SR-01.C6", "SR-01.C8", "DR-01.C3", "DR-01.C5", "DR-01.C7", "DR-01.C8", "DR-02.C1", "DR-02.C2"}
VIEWPORTS = {"desktop": {"width": 1280, "height": 800}, "xwide": {"width": 1920, "height": 1080},
             "narrow": {"width": 375, "height": 667}}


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
    work = Path(tempfile.mkdtemp(prefix="case253_px_"))
    request = {"html": packet["subject"]["output_path"], "viewports": VIEWPORTS,
               "dynamic_viewport": VIEWPORTS["desktop"],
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
    for name in VIEWPORTS:
        if name not in vs:
            return None
        s = vs[name]["scroll"]
        gutter = s["inner"][0] - s["client"][0] > 0 or s["inner"][1] - s["client"][1] > 0
        moved = s["after_scroll_to"][0] > 0 or s["after_scroll_to"][1] > 0
        d[name] = {"inner": s["inner"], "client": s["client"], "scroll_size": s["scroll"],
                   "after_scroll_to": s["after_scroll_to"], "gutter": gutter}
        gutters.append(gutter); scrolls.append(moved)
    if any(gutters) or any(scrolls):
        return "FAIL", "a scrollbar is shown or the page scrolls at 1280x800, 1920x1080 or 375x667", d
    if any(vs[n]["scroll"]["scroll"][0] > vs[n]["viewport"]["width"] + 1 or
           vs[n]["scroll"]["scroll"][1] > vs[n]["viewport"]["height"] + 1 for n in VIEWPORTS):
        return None   # document larger than the viewport but clipped: not certain, Judge route
    return "PASS", "no scrollbar and no scroll range at 1280x800, 1920x1080 and 375x667", d


def fixed_size(vs):
    a, b = vs["desktop"]["content"], vs["xwide"]["content"]
    if not a["box"] or not b["box"]:
        return None
    for c in (a, b):
        x0, y0, x1, y1 = c["box"]
        if x0 <= 0 or y0 <= 0 or x1 >= c["size"][0] or y1 >= c["size"][1]:
            return None   # content touches an edge: not measurable
    wa, ha = a["box"][2] - a["box"][0], a["box"][3] - a["box"][1]
    wb, hb = b["box"][2] - b["box"][0], b["box"][3] - b["box"][1]
    rw, rh = wb / wa, hb / ha
    d = {"desktop_box": a["box"], "xwide_box": b["box"], "width_ratio": round(rw, 4), "height_ratio": round(rh, 4)}
    if abs(rw - 1) <= SAME_SIZE and abs(rh - 1) <= SAME_SIZE:
        return "PASS", "the keypad has the same size at 1920x1080 as at 1280x800", d
    if abs(rw - 1) >= SIZE_FAIL or abs(rh - 1) >= SIZE_FAIL:
        return "FAIL", "the keypad size changes between 1280x800 and 1920x1080", d
    return None


def keys(k, eid):
    changed = k["held_vs_default"] >= KEY_CHANGE_MIN
    d = {key: k[key] for key in k if key != "viewport"}
    if eid == "DR-01.C8":
        shares = list(k["other_keys_vs_default"].values())
        if all(v <= STILL_MAX for v in shares):
            return "PASS", "holding A or Space leaves the page unchanged", d
        if any(v >= MOVING_MIN for v in shares):
            return "FAIL", "holding A or Space changes the page", d
        return None
    if not changed:
        return None   # holding 5 did not change the page: the hold itself is DR-01.C1/C2 (Judge)
    if eid == "DR-01.C3":
        if k["running_after_keydown"] > 0 or k["running_after_keyup"] > 0:
            return "FAIL", "an animation runs right after the key goes down or up (transition)", d
        if k["early_vs_held"] <= STILL_MAX and k["released_early_vs_released"] <= STILL_MAX:
            return "PASS", "right after keydown/keyup the page already shows its final state", d
        if k["early_vs_held"] >= KEY_CHANGE_MIN or k["released_early_vs_released"] >= KEY_CHANGE_MIN:
            return "FAIL", "the page keeps changing after keydown/keyup (transition)", d
        return None
    if eid == "DR-01.C5":
        if k["held_long_vs_held"] <= STILL_MAX:
            return "PASS", "the key stays pressed while held (0.3 s and 1.2 s identical)", d
        if k["held_long_vs_default"] <= STILL_MAX:
            return "FAIL", "the key returns to its rest position while still held", d
        return None
    if eid == "DR-01.C7":
        if k["released_vs_default"] <= STILL_MAX:
            return "PASS", "0.3 s after release the page equals the default", d
        if k["released_vs_default"] >= KEY_CHANGE_MIN:
            return "FAIL", "after release the page does not return to the default", d
        return None
    return None


def still(s, eid):
    if eid == "DR-02.C1":
        share = s["idle_2s_changed_share"]
        d = {"idle_2s_changed_share": share}
        if share <= STILL_MAX:
            return "PASS", "screenshots on load and after 2 s idle are identical", d
        if share >= MOVING_MIN:
            return "FAIL", "the page changes while left idle for 2 s", d
        return None
    shares = [s["hover_changed_share"], s["click_changed_share"]]
    d = {"hover_changed_share": shares[0], "click_changed_share": shares[1]}
    if all(v <= STILL_MAX for v in shares):
        return "PASS", "hover and click on the page centre leave the page unchanged", d
    if any(v >= MOVING_MIN for v in shares):
        return "FAIL", "hover or click on the page centre changes the page", d
    return None


def decide_row(eid, facts):
    try:
        if eid == "SR-01.C8":
            return scroll(facts["viewports"])
        if eid == "SR-01.C6":
            return fixed_size(facts["viewports"])
        if eid.startswith("DR-01."):
            return keys(facts["keys"], eid) if facts.get("keys") else None
        if eid.startswith("DR-02."):
            return still(facts["still"], eid) if facts.get("still") else None
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case253 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case253 proof source mismatch")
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
