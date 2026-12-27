"""Conservative case-258 program proofs before Light Judge.

Adapted from case-254 (same transform interface, J1 slot replacement and subprocess probe case_page_facts.py).
decide_row() returns PASS/FAIL only when the measurement is certain; anything else keeps the row on its Judge route,
and missing evidence never becomes FAIL.

Program rows (12 of 95). The picture rows need a black page (dark corners), otherwise they stay with the Judge:
- SR-01.C3 centred: lit area centre within 6% of the page centre at all three viewports => PASS; else Judge.
- SR-01.C4 lit width 62-88% of the page => PASS; under 50% or edge to edge => FAIL; else Judge.
- SR-01.C5 lit height 15-50% of the page => PASS; over 65% => FAIL; else Judge.
- SR-01.C6 coral box width 3.5-7% of the page => PASS; else Judge (a lighting or colour error can disturb the box).
- SR-01.C7 lit width 1920/1280 within 2% => PASS; larger by 15% or more => FAIL; else Judge
  (also when the lit area is cut off by the page edge at 1280, because its size is then unknown).
- SR-01.C8 lit width and height at 500x800 both scale by 500/1280 within 15%, with the same proportions, and the
  orange-yellow and coral boxes keep their place inside the lit area => PASS; else Judge.
- SR-01.C9 no gutter and real wheel/keys do not move the page at any viewport => PASS; gutter or movement => FAIL.
- SR-03.C6 / SR-03.C7 edge angles from a straight fit (rms <= 2 px): within 4 / 5 degrees of the input => PASS; upper
  at most 3 or over 20 degrees, lower under 12 or over 30 degrees => FAIL; else Judge
  (also when the floor is cut off by the top or bottom page edge).
- SR-08.C2 orange-yellow pixels' centroid at 30-50% of the page width => PASS; over 55% or under 15% => FAIL; else Judge.
- DR-01.C1 still view; DR-01.C2 no interaction (as case-254; the points are found from the picture).
The FAIL limits only restate the limits written in the condition. Thresholds set 2026-12-27 before any case-258 model
output existed; GT was used only to check that the probe measures what it should. Never adds conditions.
"""
from __future__ import annotations

import copy

VERSION = "case258-program-proofs/1.0"
CASE_ID = "case-258"
STILL_MAX = 0.0005      # changed-pixel share treated as identical
MOVING_MIN = 0.01       # changed-pixel share treated as a clear change
PROGRAM_IDS = {"SR-01.C3", "SR-01.C4", "SR-01.C5", "SR-01.C6", "SR-01.C7", "SR-01.C8", "SR-01.C9",
               "SR-03.C6", "SR-03.C7", "SR-08.C2", "DR-01.C1", "DR-01.C2"}
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080},
             "narrow": {"width": 500, "height": 800}}
BLACK_MAX = 8           # brightest corner channel of a black page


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
    work = Path(tempfile.mkdtemp(prefix="case258_px_"))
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
    d, bad = {}, []
    for name in VIEWPORTS:
        s = vs[name]["scroll"]
        gutter = s["inner"][0] - s["client"][0] > 0 or s["inner"][1] - s["client"][1] > 0
        moved = any(v != 0 for v in s["after_wheel"] + s["after_keys"])
        d[name] = {k: s[k] for k in ("inner", "client", "scroll", "after_wheel", "after_keys")}
        if gutter or moved:
            bad.append(name)
    if bad:
        return "FAIL", "a scrollbar is shown or the page scrolls by wheel or keys at: " + ", ".join(bad), d
    return "PASS", "no scrollbar, and the mouse wheel and keys do not move the page at the three viewports", d


def lit(vs, name):
    """Lit area as page fractions and pixels, or None when the page is not black or nothing is lit."""
    a = vs[name]["lit"]
    if a["corner_max"] > BLACK_MAX or not a["box"]:
        return None
    (W, H), (x0, y0, x1, y1) = a["size"], a["box"]
    return {"box": a["box"], "w_px": x1 - x0, "h_px": y1 - y0, "w": round((x1 - x0) / W, 4), "h": round((y1 - y0) / H, 4),
            "cx": round((x0 + x1) / 2 / W, 4), "cy": round((y0 + y1) / 2 / H, 4)}


def layout(eid, vs):
    a = {name: lit(vs, name) for name in VIEWPORTS}
    wide = a["wide"]
    if eid == "SR-01.C3":
        if all(a.values()) and all(abs(v["cx"] - .5) <= .06 and abs(v["cy"] - .5) <= .06 for v in a.values()):
            return "PASS", "the lit floor is centred at the three viewports", {"lit": a}
    elif wide is None:
        return None
    elif eid == "SR-01.C4":
        if .62 <= wide["w"] <= .88:
            return "PASS", "the lit floor spans about three quarters of the page width", {"lit": wide}
        if wide["w"] < .5 or wide["w"] >= .995:
            return "FAIL", "the lit floor spans less than half of the page width or reaches both page edges", {"lit": wide}
    elif eid == "SR-01.C5":
        if .15 <= wide["h"] <= .5:
            return "PASS", "the lit floor is less than half of the page height", {"lit": wide}
        if wide["h"] > .65:
            return "FAIL", "the lit floor is clearly taller than half of the page", {"lit": wide}
    elif eid == "SR-01.C7" and a["xwide"]:
        ratio = round(a["xwide"]["w_px"] / wide["w_px"], 4)
        d = {"lit": {k: a[k] for k in ("wide", "xwide")}, "width_ratio": ratio}
        if abs(ratio - 1) <= .02:
            return "PASS", "the scene keeps its size when the page grows to 1920x1080", d
        if ratio >= 1.15 and wide["box"][0] > 0 and wide["box"][2] < VIEWPORTS["wide"]["width"]:
            return "FAIL", "the scene grows with the page", d
    elif eid == "SR-01.C8" and a["narrow"]:
        expected = 500 / 1280
        rw, rh = a["narrow"]["w_px"] / wide["w_px"], a["narrow"]["h_px"] / wide["h_px"]
        places = {}
        for name in ("wide", "narrow"):
            x0, y0, x1, y1 = a[name]["box"]
            for colour, c in vs[name]["coloured"].items():
                if c:
                    places[name, colour] = ((c["centroid"][0] - x0) / (x1 - x0), (c["centroid"][1] - y0) / (y1 - y0))
        kept = all((n, c) in places for n in ("wide", "narrow") for c in ("yellow", "coral")) and all(
            abs(places["wide", c][i] - places["narrow", c][i]) <= .03 for c in ("yellow", "coral") for i in (0, 1))
        if kept and abs(rw / expected - 1) <= .15 and abs(rw / rh - 1) <= .05:
            return "PASS", "the scene shrinks in proportion with the page", {
                "lit": {k: a[k] for k in ("wide", "narrow")}, "width_scale": round(rw, 4), "height_scale": round(rh, 4)}
    return None


def edges(eid, vs):
    e = vs["wide"].get("edges")
    area = lit(vs, "wide")
    if area is None or not e or area["box"][1] <= 0 or area["box"][3] >= VIEWPORTS["wide"]["height"]:
        return None
    side, target, tolerance, low, high = (("upper", 12, 4, 3, 20) if eid == "SR-03.C6" else ("lower", 19, 5, 12, 30))
    m = e[side]
    if m["fit_rms_px"] > 2:
        return None
    if abs(m["rise_deg"] - target) <= tolerance:
        return "PASS", f"the {side} long edge rises about {target} degrees to the right", {side: m}
    if m["rise_deg"] <= low or m["rise_deg"] > high:
        return "FAIL", f"the {side} long edge is outside the limits in the condition", {side: m}
    return None


def boxes(eid, vs):
    c = vs["wide"]["coloured"]
    width = vs["wide"]["lit"]["size"][0]
    if eid == "SR-01.C6" and c["coral"]:
        share = round((c["coral"]["box"][2] - c["coral"]["box"][0]) / width, 4)
        if .035 <= share <= .07:
            return "PASS", "the coral box is about one twentieth of the page width", {"coral": c["coral"], "width_share": share}
    if eid == "SR-08.C2" and c["yellow"]:
        x = round(c["yellow"]["centroid"][0] / width, 4)
        d = {"yellow": c["yellow"], "x_share": x}
        if .3 <= x <= .5:
            return "PASS", "the orange-yellow box is slightly left of the page centre", d
        if x > .55 or x < .15:
            return "FAIL", "the orange-yellow box is in the right half or next to the left page edge", d
    return None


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
    d = {k: dyn[k] for k in ("hover_changed_shares", "click_changed_shares", "idle_2s_changed_share", "points")}
    if dyn["idle_2s_changed_share"] > STILL_MAX:
        return None   # the page moves by itself (DR-01.C1); hover/click changes cannot be separated, Judge route
    if hover >= MOVING_MIN or click >= MOVING_MIN:
        return "FAIL", "the page changes on hover or click", d
    if hover <= STILL_MAX and click <= STILL_MAX:
        return "PASS", "screenshots identical after hovering and clicking the boxes and the floor", d
    return None


def decide_row(eid, facts):
    try:
        if eid == "DR-01.C1":
            return still(facts["dynamic"]) if facts.get("dynamic") else None
        if eid == "DR-01.C2":
            return interaction(facts["dynamic"]) if facts.get("dynamic") else None
        if eid == "SR-01.C9":
            return scroll(facts["viewports"])
        if eid.startswith("SR-03."):
            return edges(eid, facts["viewports"])
        if eid in ("SR-01.C6", "SR-08.C2"):
            return boxes(eid, facts["viewports"])
        if eid in PROGRAM_IDS:
            return layout(eid, facts["viewports"])
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case258 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case258 proof source mismatch")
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
