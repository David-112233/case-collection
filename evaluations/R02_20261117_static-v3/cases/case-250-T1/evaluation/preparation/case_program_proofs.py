"""Conservative case-250 program proofs before Light Judge.

Adapted from case-244 (itself from case-236: same transform interface, J1 slot replacement and
subprocess probe). A separate probe (case_page_facts.py) re-renders the subject
HTML and measures screenshots and scroll reach only, never model selectors or DOM structure.
decide_row() returns PASS/FAIL only when the measurement is certain; anything else
keeps the row on its Judge route, and missing evidence never becomes FAIL.

Program rows (9 of 122):
- SR-01.C1 background: uniform viewport edges and a white colour at 1280x900.
- SR-01.C3 no horizontal scrolling at the six sampled widths: the window cannot scroll sideways.
- SR-01.C4 1280x900 fits one screen: no vertical scroll and the content box clear of the edges.
- SR-01.C5 1280x640: content clear of the edges, or the window scrolls and the content ends
  above the bottom edge once scrolled; cut content that cannot be scrolled to fails.
- SR-02.C8 horizontal centring at 1280x900: core content box centre against the viewport centre.
- SR-05.C15 fixed size: core box size at 1280x900 against 1920x1080.
- SR-11.C1 narrow 400x900: the banners fill the width (core box touches both side edges);
  clear side margins fail.
- DR-01.C1 hover and click over the content box, DR-01.C2 2 s idle: changed-pixel share.
Every other condition stays with the Judge.
Thresholds frozen 2026-12-22 before any case-250 model output was read; GT was used
only to check that the probe measures what it should. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case250-program-proofs/1.0"
CASE_ID = "case-250"

# SR-01.C1 background
EDGE_UNIFORM = 3                 # max channel difference of every edge sample from the background pixel
WHITE_MIN = 245                  # every channel at least this: white
GREY_SAT_MAX = 0.05
NOT_WHITE_VALUE_MAX = 0.88       # clearly grey or dark
NOT_WHITE_SAT_MIN = 0.12         # clearly coloured
# SR-01.C3/C4/C5 scrolling
SCROLL_PX = 4                    # scroll reach beyond this counts as scrolling
# SR-02.C8 horizontal centring (offset of the core box centre / viewport width)
CENTRE_PASS, CENTRE_FAIL = 0.03, 0.12
# SR-05.C15 fixed size 1280 -> 1920
SAME_SIZE, GROWS = 0.03, 0.12
# SR-11.C1 narrow full width: side margin share treated as clearly not full width
MARGIN_FAIL = 0.05
# DR-01
STILL_MAX = 0.0005               # changed-pixel share treated as identical
MOVING_MIN = 0.01                # changed-pixel share treated as a clear change

H_STATES = ("wide_xl", "wide", "wide_low", "mid", "narrow", "tiny")
PROGRAM_STATES = {"SR-01.C1": ("wide",), "SR-01.C3": H_STATES, "SR-01.C4": ("wide",), "SR-01.C5": ("wide_short",),
                  "SR-02.C8": ("wide",), "SR-05.C15": ("wide", "wide_xl"), "SR-11.C1": ("narrow",),
                  "DR-01.C1": ("dynamic",), "DR-01.C2": ("dynamic",)}
PROGRAM_IDS = set(PROGRAM_STATES)
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "wide_xl": {"width": 1920, "height": 1080},
             "wide_low": {"width": 720, "height": 900}, "wide_short": {"width": 1280, "height": 640},
             "mid": {"width": 560, "height": 900}, "narrow": {"width": 400, "height": 900},
             "tiny": {"width": 200, "height": 600}}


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
    work = Path(tempfile.mkdtemp(prefix="case250_px_"))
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


def no_side_scroll(vs):
    d = {k: {"scroll_reach_x": vs[k]["scroll_reach"]["x"], "scroll_width": vs[k]["doc"]["scroll_width"]} for k in H_STATES}
    scrolled = [k for k in H_STATES if vs[k]["scroll_reach"]["x"] > SCROLL_PX]
    if scrolled:
        return "FAIL", "the page scrolls sideways at " + ", ".join(scrolled), d
    return "PASS", "the page cannot scroll sideways at any sampled width", d


def one_screen(v):
    t, box, y = v["core_touches"], v["core_box"], v["scroll_reach"]["y"]
    d = {"scroll_reach_y": y, "scroll_height": v["doc"]["scroll_height"], "core_box": box, "touches": t}
    if y > SCROLL_PX:
        return "FAIL", "the page scrolls vertically at 1280x900", d
    if box is not None and t is not None and not any(t.values()):
        return "PASS", "everything inside one 1280x900 screen, no scrolling", d
    return None


def short_window(v):
    t, box, y = v["core_touches"], v["core_box"], v["scroll_reach"]["y"]
    d = {"scroll_reach_y": y, "scroll_height": v["doc"]["scroll_height"], "core_box": box, "touches": t,
         "bottom_core_touches": v.get("bottom_core_touches")}
    if box is None or t is None:
        return None
    if not any(t.values()):
        return "PASS", "content fits the 1280x640 window", d
    if y > SCROLL_PX:
        bt = v.get("bottom_core_touches")
        if bt is not None and not bt["bottom"]:
            return "PASS", "the window scrolls and the content ends above the bottom edge", d
        return None
    if t["bottom"]:
        return "FAIL", "content runs past the bottom edge at 1280x640 and the window cannot scroll", d
    return None


def h_centring(v):
    box, W, t = v["core_box"], v["viewport"]["width"], v["core_touches"]
    if box is None or t is None or t["left"] or t["right"]:
        return None
    sx = ((box["l"] + box["r"]) / 2 - W / 2) / W
    d = {"core_box": box, "signed_offset_share": round(sx, 4)}
    if abs(sx) <= CENTRE_PASS:
        return "PASS", "content box centred horizontally", d
    if abs(sx) >= CENTRE_FAIL:
        return "FAIL", "content box clearly off the horizontal centre", d
    return None


def fixed_size(vs):
    a, b = vs["wide"], vs["wide_xl"]
    if any(x["core_box"] is None or x["core_touches"] is None or any(x["core_touches"].values()) for x in (a, b)):
        return None
    rw, rh = b["core_box"]["w"] / a["core_box"]["w"], b["core_box"]["h"] / a["core_box"]["h"]
    d = {"wide_box": a["core_box"], "wide_xl_box": b["core_box"], "ratio": [round(rw, 4), round(rh, 4)]}
    if abs(rw - 1) <= SAME_SIZE and abs(rh - 1) <= SAME_SIZE:
        return "PASS", "same size at 1280 and 1920 wide", d
    if rw - 1 >= GROWS:
        return "FAIL", "the banners grow with the page width", d
    return None


def full_width(v):
    box, W, t = v["core_box"], v["viewport"]["width"], v["core_touches"]
    d = {"core_box": box, "touches": t}
    if box is None or t is None:
        return None
    if t["left"] and t["right"]:
        return "PASS", "content spans the full 400 px width", d
    if box["l"] / W >= MARGIN_FAIL and (W - box["r"]) / W >= MARGIN_FAIL:
        return "FAIL", "clear empty margins on both sides at 400 px", d
    return None


def changed(dyn, keys, labels):
    steps = dyn["steps"]
    d = {k: {"changed_share": steps[k]["changed_share_vs_load"]} for k in steps}
    if steps["load"]["core_box"] is None:
        return None
    for key in keys:
        if steps[key]["changed_share_vs_load"] >= MOVING_MIN:
            return "FAIL", "page changes " + labels[key], d
    if all(steps[k]["changed_share_vs_load"] <= STILL_MAX for k in keys):
        return "PASS", "screenshots identical " + " and ".join(labels[k] for k in keys), d
    return None


def decide_row(eid, facts):
    try:
        if eid == "DR-01.C1":
            return changed(facts["dynamic"], ("hover", "click"),
                           {"hover": "with the pointer over the banners", "click": "after clicking the banners"}) if facts.get("dynamic") else None
        if eid == "DR-01.C2":
            return changed(facts["dynamic"], ("idle_2s",), {"idle_2s": "while left idle for 2 s"}) if facts.get("dynamic") else None
        vs = facts["viewports"]
        if any(st not in vs for st in PROGRAM_STATES[eid]):
            return None
        if eid == "SR-01.C1":
            return background(vs["wide"])
        if eid == "SR-01.C3":
            return no_side_scroll(vs)
        if eid == "SR-01.C4":
            return one_screen(vs["wide"])
        if eid == "SR-01.C5":
            return short_window(vs["wide_short"])
        if eid == "SR-02.C8":
            return h_centring(vs["wide"])
        if eid == "SR-05.C15":
            return fixed_size(vs)
        if eid == "SR-11.C1":
            return full_width(vs["narrow"])
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case250 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case250 proof source mismatch")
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
