"""Conservative case-249 program proofs before Light Judge.

Copied from case-246 (same transform interface, J1 slot replacement and subprocess probe case_page_facts.py).
decide_row() returns PASS/FAIL only when the measurement is certain; anything else keeps the row on its Judge
route, and missing evidence never becomes FAIL. The play key is clicked at the point given by the case-frozen
locator (locators/locate_play.js); no point means the dynamic rows stay with the Judge (and become UNRESOLVED
there when the screenshots cannot show them).

Program rows (6 of 184):
- SR-01.C3 no scrollbar and no scrolling at 1280x800 and 500x800: PASS when neither viewport has a gutter, scrollTo
  cannot move the view and the document is no larger than the viewport; FAIL on a gutter or a scroll; a clipped
  oversized document stays with the Judge.
- DR-01.C1 still in both states: changed-pixel share between screenshots 2 s apart in the default and in the
  playing state. Both identical => PASS; either clearly changed => FAIL; otherwise Judge.
- DR-01.C2 drag does not turn the walkman: press at the middle of the page, drag 200 px, release. Decided only when
  the page is still while idle and the drag did not toggle the playing state: mid-drag and after-release identical
  to before => PASS; the view stays clearly changed after release => FAIL; otherwise Judge.
- DR-01.C3 no sound: recorded media play/playing events and Web Audio source start() over load, play and restore.
  None recorded and the play key was clicked => PASS; a media element reaching playing, a source start() or speech
  => FAIL; a bare play() call or AudioContext without either stays with the Judge.
- DR-01.C4 instant switch: screenshots started 60-300 ms after the first click compared with the playing state 1 s
  after the click. Decided only when the click changes the page clearly and both states are still: all
  identical => PASS; any clearly different => FAIL (a transition or a late switch); otherwise Judge.
- DR-02.C1 toggles repeatedly: the click sequence play, back, play, back. Every step changes the page
  (share >= 0.001) => PASS; the first click changes it but a later click leaves the page as it was => FAIL;
  otherwise Judge.
Thresholds frozen 2026-12-22 before any case-249 model output was read; GT was used only to check that the probe
measures what it should. Never adds conditions.
"""
from __future__ import annotations

import copy

VERSION = "case249-program-proofs/1.0"
CASE_ID = "case-249"
STILL_MAX = 0.0005      # changed-pixel share treated as identical
MOVING_MIN = 0.01       # changed-pixel share treated as a clear change
TOGGLE_MIN = 0.001      # a click that changes at least this share changed the page (a pressed key alone is small)
PROGRAM_IDS = {"SR-01.C3", "DR-01.C1", "DR-01.C2", "DR-01.C3", "DR-01.C4", "DR-02.C1"}
VIEWPORTS = {"desktop": {"width": 1280, "height": 800}, "narrow": {"width": 500, "height": 800}}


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
    work = Path(tempfile.mkdtemp(prefix="case249_px_"))
    here = Path(__file__).resolve().parent
    request = {"html": packet["subject"]["output_path"], "viewports": VIEWPORTS,
               "dynamic_viewport": VIEWPORTS["desktop"], "locator": str(here / "locators/locate_play.js"),
               "environment": {"locale": "zh-CN", "timezone_id": "America/New_York"}}
    (work / "request.json").write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
    try:
        subprocess.run([sys.executable, "-I", str(here / "case_page_facts.py"), str(work / "request.json"),
                        str(work / "facts.json")], check=True, timeout=300, capture_output=True)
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
        return "FAIL", "a scrollbar is shown or the page scrolls at 1280x800 or 500x800", d
    if any(vs[n]["scroll"]["scroll"][0] > vs[n]["viewport"]["width"] + 1 or
           vs[n]["scroll"]["scroll"][1] > vs[n]["viewport"]["height"] + 1 for n in VIEWPORTS):
        return None   # document larger than the viewport but clipped: not certain, Judge route
    return "PASS", "no scrollbar and no scroll range at 1280x800 and 500x800", d


def still(dyn):
    default, playing = dyn.get("idle_default_share"), dyn.get("idle_playing_share")
    d = {"idle_default_share": default, "idle_playing_share": playing, "locator_found": bool(dyn.get("locator"))}
    if default is not None and default >= MOVING_MIN:
        return "FAIL", "the default state changes while left idle for 2 s", d
    if playing is not None and playing >= MOVING_MIN:
        return "FAIL", "the playing state changes while left idle for 2 s", d
    if default is not None and playing is not None and default <= STILL_MAX and playing <= STILL_MAX:
        return "PASS", "screenshots 2 s apart are identical in the default and in the playing state", d
    return None


def drag(dyn):
    g = dyn.get("drag")
    if not g or dyn.get("idle_default_share") is None or dyn["idle_default_share"] > STILL_MAX:
        return None
    d = dict(g, idle_default_share=dyn["idle_default_share"])
    if g.get("after_vs_playing") is not None and g["after_vs_playing"] <= STILL_MAX:
        return None   # the press toggled the playing state; rotation cannot be told apart
    if g["mid_vs_before"] <= STILL_MAX and g["after_vs_before"] <= STILL_MAX:
        return "PASS", "pressing and dragging across the walkman leaves the view unchanged", d
    if g["after_vs_before"] >= MOVING_MIN and (g.get("after_vs_playing") is None or g["after_vs_playing"] >= MOVING_MIN):
        return "FAIL", "the view stays changed after a press-and-drag across the walkman", d
    return None


def sound(dyn):
    events = dyn.get("sound_events")
    if events is None:
        return None
    d = {"sound_events": events[:20], "locator_found": bool(dyn.get("locator"))}
    if any(e.get("kind") in ("media_playing", "source_start", "speech") for e in events):
        return "FAIL", "the page plays sound (media playing, Web Audio source start or speech)", d
    if not events and dyn.get("locator") and dyn.get("toggle"):
        return "PASS", "no media playback or Web Audio source over load, play and restore", d
    return None


def switching(dyn):
    t, frames = dyn.get("toggle"), dyn.get("switching")
    if not t or not frames or t["default_vs_playing"] < MOVING_MIN or dyn.get("idle_playing_share") is None \
            or dyn["idle_playing_share"] > STILL_MAX or (dyn.get("idle_default_share") or 0) > STILL_MAX:
        return None
    window = [f for f in frames if 60 <= f["started_ms"] <= 300]
    d = {"frames": frames, "default_vs_playing": t["default_vs_playing"]}
    if not window:
        return None
    if all(f["vs_playing"] <= STILL_MAX for f in window):
        return "PASS", "screenshots started 60-300 ms after the click already equal the playing state", d
    if any(f["vs_playing"] >= MOVING_MIN for f in window):
        return "FAIL", "a screenshot started 60-300 ms after the click still differs clearly from the playing state", d
    return None


def toggle(dyn):
    t = dyn.get("toggle")
    if not t:
        return None
    steps = [t["default_vs_playing"], t["playing_vs_back"], t["back_vs_playing_b"], t["playing_b_vs_back_b"]]
    d = dict(t)
    if all(x >= TOGGLE_MIN for x in steps):
        return "PASS", "each of four clicks on the play key changes the page (play, back, play, back)", d
    if steps[0] >= TOGGLE_MIN and any(x <= STILL_MAX for x in steps[1:]):
        return "FAIL", "the first click changes the page but a later click leaves it as it was", d
    return None


def decide_row(eid, facts):
    try:
        if eid == "SR-01.C3":
            return scroll(facts["viewports"])
        dyn = facts.get("dynamic")
        if not dyn:
            return None
        return {"DR-01.C1": still, "DR-01.C2": drag, "DR-01.C3": sound, "DR-01.C4": switching,
                "DR-02.C1": toggle}[eid](dyn)
    except Exception:
        return None   # probe shape surprise -> keep Judge route


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case249 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case249 proof source mismatch")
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
