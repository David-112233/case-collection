"""Conservative case-247 program proofs before Light Judge.

Copied in structure from case-243 (same transform interface, J1 slot replacement and subprocess probe
case_page_facts.py). decide_row() returns PASS/FAIL only when the measurement is certain; anything else keeps
the row on its Judge route, and missing evidence (no locator point, probe failure) never becomes FAIL.

Program rows (6 of 242), each a plain fact the rule text states:
- SR-01.C3 no scrolling at 1280x800 and 500x800 (as case-243): FAIL when either viewport shows a gutter or
  window.scrollTo moves the view; PASS when neither does and the document is no larger than the viewport.
- DR-01.C1 no animation while idle (default, night, zoom): PASS when each state's screenshots 2 s apart are
  identical; FAIL when any state keeps changing (at least 0.08% of pixels) over two consecutive 2 s windows (a one-off slow switch is
  DR-01.C3's matter, not this one). A state the locator could not reach leaves the row with the Judge unless
  another state already fails.
- DR-01.C2 no sound: PASS when no audio context was created, no media element was asked to play and speech
  synthesis was not used during load and the click sequence; FAIL when a media element is playing, unmuted,
  at the end; anything else stays with the Judge.
- DR-01.C3 instant switch: PASS when the screenshot 100 ms after clicking light and after clicking zoom is
  identical to the one 2 s after; FAIL when either differs clearly while the state 2 s -> 4 s is still.
- DR-03.C1 light toggles and returns, repeatably: PASS when the first click changes the view clearly, the
  second returns it to the load view (at most 0.5% of pixels differ), the third reproduces the first and the
  fourth returns again; FAIL when
  the first click changes nothing, or the second click leaves the view exactly as after the first.
- DR-03.C6 zoom toggles the same way (zoom, zoom back, zoom, zoom back), measured from the day view.
Thresholds frozen 2026-12-22 before any case-247 model output was read; GT and synthetic GT variants were
used only to check that the probe measures what it should. Never adds conditions.
"""
from __future__ import annotations

import copy

VERSION = "case247-program-proofs/1.0"
CASE_ID = "case-247"
STILL_MAX = 0.0005      # changed-pixel share treated as identical
MOVING_MIN = 0.01       # changed-pixel share treated as a clear change
IDLE_MOVING_MIN = 0.0008  # idle: a small object that keeps moving (a spinning plant in a GT variant changes ~0.1% per 2 s; GT idle changes 0%)
RETURN_MAX = 0.005      # back to the earlier view: GT returns from zoom with 0.14% of pixels resampled (3D texture scaling), far below a switch (~98%)
PROGRAM_IDS = {"SR-01.C3", "DR-01.C1", "DR-01.C2", "DR-01.C3", "DR-03.C1", "DR-03.C6"}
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
    work = Path(tempfile.mkdtemp(prefix="case247_px_"))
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
    for name in ("desktop", "narrow"):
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
           vs[n]["scroll"]["scroll"][1] > vs[n]["viewport"]["height"] + 1 for n in ("desktop", "narrow")):
        return None   # document larger than the viewport but clipped: not certain, Judge route
    return "PASS", "no scrollbar and no scroll range at 1280x800 and 500x800", d


def idle(dyn):
    p = dyn["pairs"]
    windows = {"default": ("d0->d2", "d2->d4"), "night": ("n2->n4", "n4->n6"), "zoom": ("z2->z4", "z4->z6")}
    d = {"pairs": {k: p.get(k) for w in windows.values() for k in w}, "points": dyn.get("points")}
    for name, (first, second) in windows.items():
        if first in p and second in p and p[first] >= IDLE_MOVING_MIN and p[second] >= IDLE_MOVING_MIN:
            return "FAIL", "the " + name + " view keeps changing while left idle (two consecutive 2 s windows)", d
    if all(first in p and p[first] <= STILL_MAX for first, _ in windows.values()):
        return "PASS", "default, night and zoomed views are identical over 2 s idle", d
    return None


def sound(snd):
    counts, media, contexts = snd.get("counts"), snd.get("media", []), snd.get("contexts", [])
    d = {"counts": counts, "media": media, "contexts": contexts}
    if any(not m["paused"] and not m["muted"] and m["volume"] > 0 and m["current_time"] > 0 and m["has_source"] for m in media):
        return "FAIL", "an audio or video element is playing with sound after the click sequence", d
    if counts and counts["audio_context"] == 0 and counts["media_play"] == 0 and counts["speech"] == 0 \
            and not any(m["autoplay"] for m in media):
        return "PASS", "no audio context, no media play() call, no autoplay element and no speech during load and the clicks", d
    return None


def instant(dyn):
    p = dyn["pairs"]
    keys = ("n100->n2", "z100->z2", "n2->n4", "z2->z4")
    d = {"pairs": {k: p.get(k) for k in keys}, "points": dyn.get("points")}
    if any(k not in p for k in keys):
        return None
    for early, settled, name in (("n100->n2", "n2->n4", "night"), ("z100->z2", "z2->z4", "zoom")):
        if p[early] >= MOVING_MIN and p[settled] <= STILL_MAX:
            return "FAIL", "100 ms after the click the " + name + " view still differs from its final state (a visible transition)", d
    if p["n100->n2"] <= STILL_MAX and p["z100->z2"] <= STILL_MAX:
        return "PASS", "100 ms after each click the view already equals its final state", d
    return None


def toggles(dyn, kind):
    p = dyn["pairs"]
    on, back, again, back2, stuck = ({"light": ("d4->n2", "d4->back1", "n2->n_again", "d4->back2", "n2->back1"),
                                      "zoom": ("d4->z2", "d4->zback1", "z2->z_again", "d4->zback2", "z2->zback1")}[kind])
    d = {"pairs": {k: p.get(k) for k in (on, back, again, back2, stuck)}, "points": dyn.get("points")}
    if on not in p:
        return None
    if p[on] <= STILL_MAX:
        return "FAIL", "clicking the " + kind + " button changes nothing on the page", d
    if p[on] < MOVING_MIN or back not in p:
        return None
    if p[back] >= MOVING_MIN and p.get(stuck, 1) <= STILL_MAX:
        return "FAIL", "clicking the " + kind + " button again leaves the page exactly as after the first click", d
    if p[back] <= RETURN_MAX and p.get(again, 1) <= RETURN_MAX and p.get(back2, 1) <= RETURN_MAX:
        return "PASS", "the " + kind + " button switches the view and back, twice", d
    return None


def decide_row(eid, facts):
    try:
        if eid == "SR-01.C3":
            return scroll(facts["viewports"])
        dyn = facts.get("dynamic")
        if eid == "DR-01.C2":
            return sound(facts["sound"]) if facts.get("sound") else None
        if not dyn:
            return None
        if eid == "DR-01.C1":
            return idle(dyn)
        if eid == "DR-01.C3":
            return instant(dyn)
        if eid == "DR-03.C1":
            return toggles(dyn, "light")
        if eid == "DR-03.C6":
            return toggles(dyn, "zoom")
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case247 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case247 proof source mismatch")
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
