"""Conservative case-252 program proofs before Light Judge.

Adapted from case-244 (same transform interface, J1 slot replacement and
subprocess probe). A separate probe (case_page_facts.py) re-renders the subject
HTML and measures screenshots only, never model selectors or DOM structure.
decide_row() returns PASS/FAIL only when the measurement is certain; anything else
keeps the row on its Judge route, and missing evidence never becomes FAIL.

Program rows (8 of 98):
- SR-01.C1 background (wide and narrow members): uniform wide viewport edges with a
  light grey close to white; pure white, clearly grey/dark or coloured fails. The
  narrow member passes only when its top-left pixel matches the wide background.
- SR-01.C5 horizontal centring at 1280x640: core content box centre against the
  viewport centre.
- SR-01.C8 fixed size: core box width at 1280x640 against 1920x1080.
- SR-01.C10 width share at 1280x640 ("约占六成").
- SR-01.C11 one screen at 1280x640: no document scroll beyond the viewport and the
  content clear of the bottom edge; a document taller or wider than the viewport fails.
- SR-08.C16 no horizontal scroll at 375x667.
- DR-01.C1 still: changed-pixel share after 2 s idle.
- DR-01.C2 no interaction: changed-pixel share with the pointer over the banner
  column and after two clicks there.
Everything else stays with the Judge. Thresholds frozen 2026-12-22 before any case-252
model output exists; GT was used only to check that the probe measures what it should.
Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case252-program-proofs/1.0"
CASE_ID = "case-252"

# SR-01.C1 background
EDGE_UNIFORM = 3                 # max channel difference of every wide edge sample from the background pixel
LIGHT_GREY = (232, 252)          # min channel within this range: light grey close to white
PURE_WHITE_MIN = 254             # every channel at least this: pure white (the rule excludes it)
GREY_SAT_MAX = 0.05
NOT_LIGHT_VALUE_MAX = 0.85       # clearly grey or dark
NOT_GREY_SAT_MIN = 0.12          # clearly coloured
SAME_BG = 3                      # narrow top-left pixel against the wide background
# SR-01.C5 horizontal centring (offset of the core box centre / viewport width)
CENTRE_PASS, CENTRE_FAIL = 0.03, 0.12
# SR-01.C10 width share at 1280 ("约占六成")
WIDTH_PASS = (0.5, 0.7)
WIDTH_FAIL_LOW, WIDTH_FAIL_HIGH = 0.38, 0.85
# SR-01.C8 fixed size 1280 -> 1920
SAME_SIZE, GROWS = 0.03, 0.12
# scroll
OVERFLOW_PX = 4                  # document size beyond the viewport counted as a scrollbar / overflow
# DR-01
STILL_MAX = 0.0005               # changed-pixel share treated as identical
MOVING_MIN = 0.01                # changed-pixel share treated as a clear change

PROGRAM_STATES = {"SR-01.C1": ("wide", "narrow"), "SR-01.C5": ("wide",), "SR-01.C8": ("wide", "wide_xl"),
                  "SR-01.C10": ("wide",), "SR-01.C11": ("wide",), "SR-08.C16": ("narrow",),
                  "DR-01.C1": ("dynamic",), "DR-01.C2": ("dynamic",)}
PROGRAM_IDS = set(PROGRAM_STATES)
VIEWPORTS = {"wide": {"width": 1280, "height": 640}, "wide_xl": {"width": 1920, "height": 1080},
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
               program_proof={"version": VERSION, "source": "subprocess screenshot probe of the subject HTML",
                              "details": details,
                              "judge_fallback": "uncertain measurements keep the Judge route; this row was certain"})


def _facts(plan, packet):
    import json, subprocess, sys, tempfile
    from pathlib import Path
    work = Path(tempfile.mkdtemp(prefix="case252_px_"))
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


def _clear(touches, *sides):
    return touches is not None and not any(touches[x] for x in sides)


def background(vs):
    w, n = vs["wide"], vs["narrow"]
    bg = w["background_pixel"]
    hue, sat, val = _hsv(bg)
    nbg = n["background_pixel"]
    d = {"wide_background_pixel": bg, "hsv": [hue, sat, val], "wide_edge_max_channel_difference": w["edge_max_channel_difference"],
         "narrow_top_left_pixel": nbg}
    if w["edge_max_channel_difference"] > EDGE_UNIFORM:
        return None
    if min(bg) >= PURE_WHITE_MIN:
        return "FAIL", "uniform background is pure white, not light grey", d
    if sat >= NOT_GREY_SAT_MIN:
        return "FAIL", "uniform background is coloured, not light grey", d
    if val <= NOT_LIGHT_VALUE_MAX:
        return "FAIL", "uniform background is clearly grey or dark", d
    if LIGHT_GREY[0] <= min(bg) and max(bg) <= LIGHT_GREY[1] and sat <= GREY_SAT_MAX:
        if max(abs(a - b) for a, b in zip(bg, nbg)) <= SAME_BG:
            return "PASS", "uniform light grey background close to white, same in the narrow viewport", d
    return None


def h_centring(v):
    box, W, t = v["core_box"], v["viewport"]["width"], v["core_touches"]
    if box is None or not _clear(t, "left", "right"):
        return None
    sx = ((box["l"] + box["r"]) / 2 - W / 2) / W
    d = {"core_box": box, "signed_offset_share": round(sx, 4)}
    if abs(sx) <= CENTRE_PASS:
        return "PASS", "banner column centred horizontally", d
    if abs(sx) >= CENTRE_FAIL:
        return "FAIL", "banner column clearly off the horizontal centre", d
    return None


def width_share(v):
    box, W, t = v["core_box"], v["viewport"]["width"], v["core_touches"]
    if box is None or t is None:
        return None
    d = {"core_box": box}
    if t["left"] and t["right"]:
        return "FAIL", "content spans the whole 1280 wide page, far more than about sixty percent", d
    if t["left"] or t["right"]:
        return None
    share = box["w"] / W
    d["width_share"] = round(share, 4)
    if WIDTH_PASS[0] <= share <= WIDTH_PASS[1]:
        return "PASS", "banners take about sixty percent of the 1280 wide page", d
    if share <= WIDTH_FAIL_LOW:
        return "FAIL", "banners clearly narrower than about sixty percent of the page", d
    if share >= WIDTH_FAIL_HIGH:
        return "FAIL", "banners clearly wider than about sixty percent of the page", d
    return None


def fixed_size(vs):
    a, b = vs["wide"], vs["wide_xl"]
    if any(x["core_box"] is None or not _clear(x["core_touches"], "left", "right") for x in (a, b)):
        return None
    rw = b["core_box"]["w"] / a["core_box"]["w"]
    d = {"wide_box": a["core_box"], "wide_xl_box": b["core_box"], "width_ratio": round(rw, 4)}
    if abs(rw - 1) <= SAME_SIZE:
        return "PASS", "same banner width at 1280 and 1920 wide", d
    if rw - 1 >= GROWS:
        return "FAIL", "banners grow with the page width", d
    return None


def one_screen(v):
    W, H = v["viewport"]["width"], v["viewport"]["height"]
    sw, sh, t, box = v["doc"]["scroll_width"], v["doc"]["scroll_height"], v["core_touches"], v["core_box"]
    d = {"scroll_width": sw, "scroll_height": sh, "core_box": box, "touches": t}
    if sw > W + OVERFLOW_PX or sh > H + OVERFLOW_PX:
        return "FAIL", "the 1280x640 page scrolls: the document is larger than the viewport", d
    if box is not None and _clear(t, "bottom"):
        return "PASS", "no scrolling at 1280x640 and the content ends above the bottom edge", d
    return None


def narrow_no_hscroll(v):
    W, sw, t, box = v["viewport"]["width"], v["doc"]["scroll_width"], v["core_touches"], v["core_box"]
    d = {"scroll_width": sw, "core_box": box, "touches": t}
    if sw > W + OVERFLOW_PX:
        return "FAIL", "horizontal overflow at 375 wide", d
    if box is not None and _clear(t, "right"):
        return "PASS", "no horizontal overflow at 375 wide and the content ends before the right edge", d
    return None


def _steps(dyn, keys, labels):
    steps = dyn["steps"]
    d = {k: {"changed_share": steps[k]["changed_share_vs_load"]} for k in ("load",) + keys}
    if steps["load"]["core_box"] is None:
        return None
    for key in keys:
        if steps[key]["changed_share_vs_load"] >= MOVING_MIN:
            return "FAIL", "page changes " + labels[key], d
    if all(steps[k]["changed_share_vs_load"] <= STILL_MAX for k in keys):
        return "PASS", "screenshots identical " + " and ".join(labels[k] for k in keys), d
    return None


def still(dyn):
    return _steps(dyn, ("idle_2s",), {"idle_2s": "after 2 s idle"})


def no_interaction(dyn):
    return _steps(dyn, ("hover", "click"), {"hover": "with the pointer over the banners", "click": "after clicking the banners"})


def decide_row(eid, facts):
    try:
        if eid == "DR-01.C1":
            return still(facts["dynamic"]) if facts.get("dynamic") else None
        if eid == "DR-01.C2":
            return no_interaction(facts["dynamic"]) if facts.get("dynamic") else None
        vs = facts["viewports"]
        if any(st not in vs for st in PROGRAM_STATES[eid]):
            return None
        if eid == "SR-01.C1":
            return background(vs)
        if eid == "SR-01.C5":
            return h_centring(vs["wide"])
        if eid == "SR-01.C8":
            return fixed_size(vs)
        if eid == "SR-01.C10":
            return width_share(vs["wide"])
        if eid == "SR-01.C11":
            return one_screen(vs["wide"])
        if eid == "SR-08.C16":
            return narrow_no_hscroll(vs["narrow"])
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case252 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case252 proof source mismatch")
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
