"""Conservative case-251 program proofs before Light Judge.

Adapted from case-244 (same transform interface, J1 slot replacement and subprocess
probe). A separate probe (case_page_facts.py) re-renders the subject HTML; it never uses
model selectors or class names. decide_row() returns PASS/FAIL only when the measurement
is certain; anything else keeps the row on its Judge route, and missing evidence never
becomes FAIL.

Program rows (6 of 120):
- SR-01.C1 photo background: the frozen photo file is the computed background of the root
  or body and was loaded -> PASS; the file name occurs nowhere in the HTML -> FAIL.
- SR-01.C5 KoHo: a KoHo face is loaded and at least 90 % of the visible text characters
  sit in elements whose first font family is KoHo -> PASS; no element names KoHo and no
  KoHo face exists -> FAIL.
- SR-02.C9 no horizontal scroll at 1280x900, 500x800, 375x667: scrollX stays 0 after
  trying to scroll right -> PASS; scrolls -> FAIL.
- DR-01.C1 still: changed-pixel share after 2 s idle.
- DR-01.C2 hover and click: changed-pixel share while the pointer rests over the card
  area and after clicking the cards (only when the page is still by itself).
- DR-01.C3 breakpoint switch: changed-pixel share between 50 ms and 1 s after resizing
  700 <-> 600 wide.
Every other condition stays with the Judge. Thresholds frozen 2026-12-22 before any
case-251 model output exists; GT was used only to check that the probe measures what it
should. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case251-program-proofs/1.0"
CASE_ID = "case-251"

KOHO_SHARE = 0.9                 # share of visible text characters in KoHo
STILL_MAX = 0.0005               # changed-pixel share treated as identical
MOVING_MIN = 0.01                # changed-pixel share treated as a clear change

PROGRAM_STATES = {"SR-01.C1": ("wide",), "SR-01.C5": ("wide",), "SR-02.C9": ("wide", "narrow", "phone"),
                  "DR-01.C1": ("dynamic",), "DR-01.C2": ("dynamic",), "DR-01.C3": ("dynamic",)}
PROGRAM_IDS = set(PROGRAM_STATES)
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "narrow": {"width": 500, "height": 800},
             "phone": {"width": 375, "height": 667}}
PHOTO = "kreator_rockharz_july_2018.jpg"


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
               program_proof={"version": VERSION, "source": "subprocess screenshot probe of the subject HTML",
                              "details": details,
                              "judge_fallback": "uncertain measurements keep the Judge route; this row was certain"})


def _facts(plan, packet):
    import json, subprocess, sys, tempfile
    from pathlib import Path
    work = Path(tempfile.mkdtemp(prefix="case251_px_"))
    request = {"html": packet["subject"]["output_path"], "viewports": VIEWPORTS, "dynamic": True,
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


def photo(facts):
    v = facts["viewports"]["wide"]
    bg = v["background"]
    used = any(PHOTO in (bg.get(k) or "") for k in ("root", "body"))
    loaded = any(PHOTO in r["url"] and r["ok"] for r in v["requests"])
    d = {"photo_in_source": facts["photo_in_source"], "root_or_body_background": used, "loaded": loaded, "background": bg}
    if used and loaded:
        return "PASS", "the given concert photo is the page background and loaded", d
    if not facts["photo_in_source"]:
        return "FAIL", "the given photo is not used anywhere in the page", d
    return None


def koho(v):
    fonts = v["text_fonts"]
    total = sum(f["chars"] for f in fonts)
    in_koho = sum(f["chars"] for f in fonts if f["first_family"] == "koho")
    loaded = "koho" in v["fonts_loaded"]
    d = {"koho_face_loaded": loaded, "text_chars": total, "koho_chars": in_koho,
         "families": sorted({f["first_family"] for f in fonts})}
    if total == 0:
        return None
    if loaded and in_koho / total >= KOHO_SHARE:
        return "PASS", "KoHo loaded and used for the visible text", d
    if in_koho == 0 and not loaded and not any("koho" in f["first_family"] for f in fonts):
        return "FAIL", "no text uses KoHo", d
    return None


def no_hscroll(vs):
    d = {k: vs[k]["scroll"] for k in ("wide", "narrow", "phone")}
    if any(x["scroll_x_after_try"] > 0 for x in d.values()):
        return "FAIL", "the page scrolls horizontally", d
    return "PASS", "no horizontal scrolling at 1280, 500 and 375 wide", d


def _still_verdict(share, what, d):
    if share >= MOVING_MIN:
        return "FAIL", "page changes " + what, d
    if share <= STILL_MAX:
        return "PASS", "no change " + what, d
    return None


def decide_row(eid, facts):
    try:
        dyn = facts.get("dynamic")
        if eid == "DR-01.C1":
            return _still_verdict(dyn["idle_2s_changed_share"], "while left idle for 2 s",
                                  {"changed_share": dyn["idle_2s_changed_share"]}) if dyn else None
        if eid in ("DR-01.C2", "DR-01.C3") and dyn and dyn["idle_2s_changed_share"] > STILL_MAX:
            return None   # the page changes by itself; a hover/resize change cannot be attributed
        if eid == "DR-01.C2":
            if not dyn:
                return None
            d = {"hover_max": dyn["hover_max_changed_share"], "click": dyn["click_changed_share"]}
            share = max(d.values())
            return _still_verdict(share, "on hover or click over the cards", d)
        if eid == "DR-01.C3":
            if not dyn:
                return None
            d = dyn["resize_changed_share"]
            return _still_verdict(max(d.values()), "after the breakpoint switch (transition)", d)
        vs = facts["viewports"]
        if any(st not in vs for st in PROGRAM_STATES[eid]):
            return None
        if eid == "SR-01.C1":
            return photo(facts)
        if eid == "SR-01.C5":
            return koho(vs["wide"])
        if eid == "SR-02.C9":
            return no_hscroll(vs)
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case251 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case251 proof source mismatch")
    result = copy.deepcopy(rows)
    if not any(r["evidence_id"] in PROGRAM_IDS for r in result):
        return result
    facts = _facts(plan, packet)
    if facts is None or "wide" not in facts["viewports"]:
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
