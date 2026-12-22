"""Conservative case-244 program proofs before Light Judge.

Adapted from case-236 (same transform interface, J1 slot replacement and
subprocess probe). A separate probe (case_page_facts.py) re-renders the subject
HTML and measures screenshots only, never model selectors or DOM structure.
decide_row() returns PASS/FAIL only when the measurement is certain; anything else
keeps the row on its Judge route, and missing evidence never becomes FAIL.

Program rows (6 of 27):
- SR-01.C1 background: uniform viewport edges and a white colour. A non-uniform
  edge (gradient, texture or content at the edge) stays with the Judge.
- SR-01.C3 horizontal centring at 1280x800: core content box centre against the
  viewport centre.
- SR-01.C5 total width at 1280x800: core box width / page width ("比半个页面宽一点";
  clearly narrower than half, or nearly full width, fails).
- SR-01.C6 fixed size: core box size at 1280x800 against 1600x900.
- SR-01.C7 narrow display at 500x800: horizontal document overflow fails; a box clear
  of both side edges with no overflow passes; anything else (clipped content) stays
  with the Judge.
- DR-01.C1 still page, no interaction: changed-pixel share after 2 s idle, pointer
  resting over the rings area and two clicks there.
SR-01.C8 (proportional shrink) and every ring/crossing condition stay with the Judge.
Thresholds frozen 2026-12-22 before any case-244 model output exists; GT was used
only to check that the probe measures what it should. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case244-program-proofs/1.0"
CASE_ID = "case-244"

# SR-01.C1 background
EDGE_UNIFORM = 3                 # max channel difference of every edge sample from the background pixel
WHITE_MIN = 245                  # every channel at least this: white
GREY_SAT_MAX = 0.05
NOT_WHITE_VALUE_MAX = 0.88       # clearly grey or dark
NOT_WHITE_SAT_MIN = 0.12         # clearly coloured
# SR-01.C3 horizontal centring (offset of the core box centre / viewport width)
CENTRE_PASS, CENTRE_FAIL = 0.03, 0.12
# SR-01.C5 total width share at 1280
WIDTH_PASS = (0.48, 0.72)
WIDTH_FAIL_LOW, WIDTH_FAIL_HIGH = 0.38, 0.92
# SR-01.C6 fixed size 1280 -> 1600
SAME_SIZE, GROWS = 0.03, 0.12
# SR-01.C7 narrow
OVERFLOW_PX = 4                  # scroll width beyond the viewport counted as horizontal overflow
# DR-01.C1
STILL_MAX = 0.0005               # changed-pixel share treated as identical
MOVING_MIN = 0.01                # changed-pixel share treated as a clear change

PROGRAM_STATES = {"SR-01.C1": ("wide",), "SR-01.C3": ("wide",), "SR-01.C5": ("wide",),
                  "SR-01.C6": ("wide", "wider"), "SR-01.C7": ("narrow",), "DR-01.C1": ("dynamic",)}
PROGRAM_IDS = set(PROGRAM_STATES)
VIEWPORTS = {"wide": {"width": 1280, "height": 800}, "wider": {"width": 1600, "height": 900},
             "narrow": {"width": 500, "height": 800}}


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
    work = Path(tempfile.mkdtemp(prefix="case244_px_"))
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


def _hsv(rgb):
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    return round(h * 360, 1), round(s, 3), round(v, 3)


def _touching(touches):
    return touches is None or any(touches.values())


def background(v):
    bg = v["background_pixel"]
    hue, sat, val = _hsv(bg)
    d = {"background_pixel": bg, "hsv": [hue, sat, val], "edge_max_channel_difference": v["edge_max_channel_difference"]}
    if v["edge_max_channel_difference"] > EDGE_UNIFORM:
        return None
    if min(bg) >= WHITE_MIN:
        return "PASS", "uniform white background", d
    if sat >= NOT_WHITE_SAT_MIN:
        return "FAIL", "uniform background is coloured, not white", d
    if sat <= GREY_SAT_MAX and val <= NOT_WHITE_VALUE_MAX:
        return "FAIL", "uniform background is grey or dark, not white", d
    return None


def h_centring(v):
    box, W, t = v["core_box"], v["viewport"]["width"], v["core_touches"]
    if box is None or t is None or t["left"] or t["right"]:
        return None
    sx = ((box["l"] + box["r"]) / 2 - W / 2) / W
    d = {"core_box": box, "signed_offset_share": round(sx, 4)}
    if abs(sx) <= CENTRE_PASS:
        return "PASS", "rings box centred horizontally", d
    if abs(sx) >= CENTRE_FAIL:
        return "FAIL", "rings box clearly off the horizontal centre", d
    return None


def width_share(v):
    box, W, t = v["core_box"], v["viewport"]["width"], v["core_touches"]
    if box is None or t is None or t["left"] or t["right"]:
        return None
    share = box["w"] / W
    d = {"core_box": box, "width_share": round(share, 4)}
    if WIDTH_PASS[0] <= share <= WIDTH_PASS[1]:
        return "PASS", "rings a little wider than half the page", d
    if share <= WIDTH_FAIL_LOW:
        return "FAIL", "rings clearly narrower than half the page", d
    if share >= WIDTH_FAIL_HIGH:
        return "FAIL", "rings nearly fill the page width", d
    return None


def fixed_size(vs):
    a, b = vs["wide"], vs["wider"]
    if any(x["core_box"] is None or x["core_touches"] is None or any(x["core_touches"].values()) for x in (a, b)):
        return None
    rw, rh = b["core_box"]["w"] / a["core_box"]["w"], b["core_box"]["h"] / a["core_box"]["h"]
    d = {"wide_box": a["core_box"], "wider_box": b["core_box"], "ratio": [round(rw, 4), round(rh, 4)]}
    if abs(rw - 1) <= SAME_SIZE and abs(rh - 1) <= SAME_SIZE:
        return "PASS", "same size at 1280 and 1600 wide", d
    if rw - 1 >= GROWS:
        return "FAIL", "rings grow with the page width", d
    return None


def narrow_fit(v):
    W, sw, t, box = v["viewport"]["width"], v["doc"]["scroll_width"], v["core_touches"], v["core_box"]
    d = {"scroll_width": sw, "core_box": box, "touches": t}
    if sw > W + OVERFLOW_PX:
        return "FAIL", "horizontal overflow at 500 wide", d
    if box is not None and t is not None and not t["left"] and not t["right"]:
        return "PASS", "rings fully inside the 500 wide viewport with side margins, no horizontal overflow", d
    return None


def still(dyn):
    steps = dyn["steps"]
    d = {k: {"changed_share": s["changed_share_vs_load"], "background_pixel": s["background_pixel"]} for k, s in steps.items()}
    if steps["load"]["core_box"] is None:
        return None
    labels = {"idle_2s": "while left idle for 2 s", "hover": "with the pointer over the rings", "click": "after clicking the rings"}
    for key in ("idle_2s", "hover", "click"):
        if steps[key]["changed_share_vs_load"] >= MOVING_MIN:
            return "FAIL", "page changes " + labels[key], d
    if all(steps[k]["changed_share_vs_load"] <= STILL_MAX for k in labels):
        return "PASS", "screenshots identical after idle, hover and click", d
    return None


def decide_row(eid, facts):
    try:
        if eid == "DR-01.C1":
            return still(facts["dynamic"]) if facts.get("dynamic") else None
        vs = facts["viewports"]
        if any(st not in vs for st in PROGRAM_STATES[eid]):
            return None
        if eid == "SR-01.C1":
            return background(vs["wide"])
        if eid == "SR-01.C3":
            return h_centring(vs["wide"])
        if eid == "SR-01.C5":
            return width_share(vs["wide"])
        if eid == "SR-01.C6":
            return fixed_size(vs)
        if eid == "SR-01.C7":
            return narrow_fit(vs["narrow"])
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case244 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case244 proof source mismatch")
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
