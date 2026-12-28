"""Conservative case-271 program proofs before Light Judge.

decide_row() returns PASS/FAIL only when the measurement (case_page_facts.py: picture, real scrolling, pointing and clicking, no
selectors) is certain; anything else keeps the row on its Judge route, and missing evidence never becomes FAIL.

Program rows (19 of 49): the 13 that the rules give to the program and 6 "program first, else Judge" ones.
- SR-01.C1 magenta-pink background: hue 318-342, saturation >= .75, value >= .8 => PASS; hue outside 290-355, pale or dark => FAIL.
- SR-01.C2 plain background: no pixel away from the box differs from the background => PASS; else Judge.
- SR-01.C4 no scrolling at the three viewports => PASS; the window scrolls => FAIL; an inner scroller or a moving page => Judge.
- SR-02.C3 centred at the three viewports: worst offset <= 3.5% of the page width => PASS, >= 10% => FAIL.
- SR-02.C4 box in the upper half: its lower end at <= 52% of the page height => PASS; its middle at >= 45% => FAIL.
- SR-02.C5 box width a little under a third of the page: .22-.36 => PASS; >= .45 or <= 1/6 => FAIL.
- SR-02.C6 same size at 1280 and 1920 wide: within 2% => PASS, >= 10% => FAIL.
- SR-02.C7 same distance from the top at 1280x900 and 1920x1080: within 4 px => PASS, >= 40 px => FAIL.
- SR-02.C8 phone width: smaller than at 1280, same shape within 4%, room on both sides => PASS; cut off or touching a side => FAIL.
The rest needs the corners of the box (box_picture.read_box); an outline that is not that box stays with the Judge:
- SR-02.C10 walls lean in a little: both by 2-13% of their height => PASS; both parallel (<= .3%), one leaning out, or > 50% => FAIL.
- SR-02.C11 front edge against body width: .50-.67 => PASS; >= .85 or <= 1/3 => FAIL.
- SR-03.C1 both bottom edges slope down to the front corner by >= .15 => PASS.
- SR-03.C2 right wall against left wall: .60-.95 => PASS; >= .985 or < .5 => FAIL.
- SR-04.C1 mouth height against mouth width: .12-.45 => PASS; >= .8 or <= .04 => FAIL.
- SR-06.C2 tops of the two back flaps: within 5% of the box height => PASS, >= 25% => FAIL.
- SR-06.C3 upper edge of both back flaps highest at the inner end by >= 3% of the box height => PASS.
- SR-07.C2 front flaps beyond the walls: each .15-.38 of the body width => PASS; one > .5 => FAIL.
- DR-01.C1 opening screenshots all alike => PASS; one clearly different => FAIL.
- DR-01.C2 pointing at and clicking every part changes nothing => PASS; a clear change => FAIL (only when the page itself is still).
Rows about the box need one clear box: anything else on the page below 5% of its pixels. Thresholds written 2026-12-28 before any
case-271 model output existed. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case271-program-proofs/1.0"
CASE_ID = "case-271"
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080}, "narrow": {"width": 375, "height": 667}}
OUTLINE_IDS = {"SR-02.C10", "SR-02.C11", "SR-03.C1", "SR-03.C2", "SR-04.C1", "SR-06.C2", "SR-06.C3", "SR-07.C2"}
PROGRAM_IDS = {"SR-01.C1", "SR-01.C2", "SR-01.C4", "SR-02.C3", "SR-02.C4", "SR-02.C5", "SR-02.C6", "SR-02.C7", "SR-02.C8",
               "DR-01.C1", "DR-01.C2"} | OUTLINE_IDS
QUIET, MOVED = 12, 150    # changed px: surely still / surely changed


def verdict(good, bad, what, details):
    if good:
        return "PASS", what, details
    if bad:
        return "FAIL", "clearly not: " + what, details
    return None


def box_of(fact, inside=True):
    """The box when it is clearly the one object on the page (and, unless asked otherwise, touches no page edge)."""
    b, (w, h) = fact["box"], fact["size"]
    if not b or fact["other_share"] >= 0.05 or min(b[2] - b[0], b[3] - b[1]) < 20:
        return None
    if inside and (b[0] <= 0 or b[1] <= 0 or b[2] >= w or b[3] >= h):
        return None
    return b


def outline_row(eid, c):
    left, right, back, front = c["mouth_left"], c["mouth_right"], c["mouth_back"], c["mouth_front"]
    body, height = right[0] - left[0], c["bottom"][1] - min(c["peak_left"][1], c["peak_right"][1])
    if eid == "SR-02.C10":
        lean = [round((c["bottom_left"][0] - c["joint_left"][0]) / (c["bottom_left"][1] - c["joint_left"][1]), 4),
                round((c["joint_right"][0] - c["bottom_right"][0]) / (c["bottom_right"][1] - c["joint_right"][1]), 4)]
        return verdict(all(.02 <= v <= .13 for v in lean), max(map(abs, lean)) <= .003 or min(lean) <= -.03 or max(lean) > .5,
                       "both outer wall edges lean in slightly towards the bottom", {"lean": lean})
    if eid == "SR-03.C1":
        slopes = [round((c["bottom"][1] - c[k][1]) / abs(c["bottom"][0] - c[k][0]), 3) for k in ("bottom_left", "bottom_right")]
        return verdict(min(slopes) >= .15, False, "both bottom edges slope down to one lowest front corner", {"slopes": slopes})
    if eid == "SR-03.C2":
        share = round((c["bottom_right"][0] - c["bottom"][0]) / (c["bottom"][0] - c["bottom_left"][0]), 3)
        return verdict(.60 <= share <= .95, share >= .985 or share < .5, "the right wall is a little narrower than the left wall", {"right_to_left": share})
    if eid == "SR-06.C2":
        off = round(abs(c["peak_left"][1] - c["peak_right"][1]) / height, 4)
        return verdict(off <= .05, off >= .25, "the tops of the two back flaps are about level", {"offset_share": off})
    if eid == "SR-06.C3":
        drop = [round((c["outer_" + s][1] - c["peak_" + s][1]) / height, 4) for s in ("left", "right")]
        return verdict(min(drop) >= .03, False, "the upper edges of both back flaps are highest at the inner end", {"drop_share": drop})
    if eid == "SR-07.C2":
        out = [round((left[0] - c["tip_left"][0]) / body, 3), round((c["tip_right"][0] - right[0]) / body, 3)]
        return verdict(all(.15 <= v <= .38 for v in out), max(out) > .5, "each front flap reaches about a quarter of the body width beyond the wall", {"beyond_share": out})
    if front is None:
        return None
    if eid == "SR-02.C11":
        share = round((c["bottom"][1] - front[1]) / body, 3)
        return verdict(.50 <= share <= .67, share >= .85 or share <= 1 / 3, "the front edge is a little more than half as high as the body is wide", {"edge_to_width": share})
    if eid == "SR-04.C1":
        share = round((front[1] - back[1]) / body, 3)
        return verdict(.12 <= share <= .45, share >= .8 or share <= .04, "the mouth is a wide, flat diamond", {"height_to_width": share})
    return None


def decide_row(eid, facts):
    try:
        vs = facts["viewports"]
        if set(vs) != set(VIEWPORTS):
            return None
        wide = vs["wide"]
        if eid == "SR-01.C1":
            hue, sat, val = colorsys.rgb_to_hsv(*(v / 255 for v in wide["background"]))
            hue *= 360
            return verdict(318 <= hue <= 342 and sat >= .75 and val >= .8, not 290 <= hue <= 355 or sat < .35 or val < .45,
                           "the background is a vivid magenta pink", {"background": wide["background"], "hsv": [round(hue, 1), round(sat, 3), round(val, 3)]})
        if eid == "SR-01.C2":
            return verdict(wide["stray_share"] == 0 and bool(box_of(wide)), False, "every pixel away from the box has the background colour", {"stray_share": wide["stray_share"]})
        if eid == "SR-01.C4":
            seen = {k: [f["max_scroll"], f["wheel_changed_px"], f["moving_px"]] for k, f in vs.items()}
            return verdict(all(max(s) <= 0 and w <= QUIET and m <= QUIET for s, w, m in seen.values()),
                           any(max(s) > 2 for s, _, _ in seen.values()), "wheel and keyboard scroll nothing at the three viewports", {"scroll_wheel_moving": seen})
        if eid == "DR-01.C1":
            worst = max(facts["opening_changed_px"])
            return verdict(worst <= QUIET, worst >= MOVED, "the picture is the same from the moment the page opens", {"changed_px": facts["opening_changed_px"]})
        if eid == "DR-01.C2":
            if max(facts["opening_changed_px"][-2:]) > QUIET or wide["moving_px"] > QUIET or not box_of(wide):
                return None                       # a page that moves by itself says nothing about the pointer
            hover, click = facts["hover_changed_px"], facts["click_changed_px"]
            worst = max([*hover.values(), *click.values()])
            return verdict(worst <= QUIET, worst >= MOVED, "pointing at and clicking every part changes nothing", {"hover": hover, "click": click})
        if eid in OUTLINE_IDS:
            return outline_row(eid, facts["corners"]) if facts["corners"] and box_of(wide) else None
        if eid == "SR-02.C8":
            a, b, (w, _) = box_of(wide), box_of(vs["narrow"], inside=False), vs["narrow"]["size"]
            if not a or not b:
                return None
            sides = [b[0], w - b[2]]
            shape = round((b[2] - b[0]) / (b[3] - b[1]) / ((a[2] - a[0]) / (a[3] - a[1])) - 1, 4)
            return verdict(b[2] - b[0] < a[2] - a[0] and min(sides) >= 4 and abs(shape) <= .04, min(sides) <= 0,
                           "at phone width the box is smaller, keeps its shape and leaves room on both sides", {"sides_px": sides, "shape_change": shape})
        boxes = {k: box_of(f) for k, f in vs.items()}
        a, (w, h) = boxes["wide"], wide["size"]
        if not a:
            return None
        if eid == "SR-02.C3":
            # a box far off centre can run off a narrow page: it fails on the pages where it is whole, but passes only when whole on all
            off = {k: round(abs((b[0] + b[2]) / 2 / vs[k]["size"][0] - .5), 4) for k, b in boxes.items() if b}
            return verdict(all(boxes.values()) and max(off.values()) <= .035, max(off.values()) >= .10, "the box is centred left to right at the three viewports", {"offset_share": off})
        if eid == "SR-02.C4":
            low, middle = round(a[3] / h, 4), round((a[1] + a[3]) / 2 / h, 4)
            return verdict(low <= .52 and middle < .45, middle >= .45, "the box is in the upper half of the page", {"lower_end": low, "middle": middle})
        if eid == "SR-02.C5":
            share = round((a[2] - a[0]) / w, 4)
            return verdict(.22 <= share <= .36, share >= .45 or share <= 1 / 6, "the box is a little under a third of the page wide", {"width_share": share})
        b = boxes["xwide"]
        if not b:
            return None
        if eid == "SR-02.C6":
            change = round(max(abs((b[2] - b[0]) / (a[2] - a[0]) - 1), abs((b[3] - b[1]) / (a[3] - a[1]) - 1)), 4)
            return verdict(change <= .02, change >= .10, "the box keeps its size on a larger page", {"size_change": change})
        if eid == "SR-02.C7":
            return verdict(abs(b[1] - a[1]) <= 4, abs(b[1] - a[1]) >= 40, "the box keeps its distance from the top of the page", {"top_px": [a[1], b[1]]})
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
    work = Path(tempfile.mkdtemp(prefix="case271_px_"))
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
        raise ValueError("Case271 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case271 proof source mismatch")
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
