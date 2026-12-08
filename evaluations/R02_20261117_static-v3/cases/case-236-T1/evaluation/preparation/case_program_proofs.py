"""Conservative case-236 program proofs before Light Judge.

Adapted from case-230 (same transform interface, J1 slot replacement and
subprocess probe). A separate probe (case_page_facts.py) re-renders the subject
HTML and measures screenshots only, never model selectors or DOM structure.
decide() returns PASS/FAIL only when the measurement is certain; anything else
keeps the row on its Judge route, and missing evidence never becomes FAIL.

Program rows (4 of 37):
- SR-01.C1 background: uniform viewport edges and a pale mint colour (hue,
  saturation, value bands below). A non-uniform edge (gradient, texture, or
  content reaching the edge) stays with the Judge.
- SR-01.C2 centring: core content box (shadow halo excluded) centre against the
  viewport centre in desktop and short. A box touching a viewport edge is not
  measurable and stays with the Judge.
- SR-01.C3 short-side scaling: loose content box sizes across desktop, wide and
  short. FAIL is taken only from viewports whose box touches no edge.
- DR-01.C1 static view: changed-pixel share after 2 s idle, pointer move, drag
  and wheel, and core-box movement. A change without box movement (for example
  a hover tint), or a step whose background colour changed, stays with the Judge.
Thresholds frozen 2026-12-08 before any case-236 model output exists; GT was used
only to check that the probe measures what it should. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case236-program-proofs/1.0"
CASE_ID = "case-236"

# SR-01.C1 background
EDGE_UNIFORM = 3                 # max channel difference of every edge sample from the background pixel
MINT_HUE = (120, 175)            # degrees: green to blue-green
MINT_SAT = (0.08, 0.45)          # pale but not grey
MINT_VALUE_MIN = 0.70            # light
NOT_MINT_HUE = (90, 200)         # outside this hue band: clearly another hue
GREY_SAT_MAX = 0.05              # white or grey
DARK_VALUE_MAX = 0.45            # clearly dark
# SR-01.C2 centring (offset of the core box centre / viewport size)
CENTRE_PASS_X, CENTRE_PASS_Y = 0.06, 0.10
CENTRE_FAIL_X, CENTRE_FAIL_Y = 0.20, 0.25
# SR-01.C3 scaling (loose box ratios)
SAME_SIZE = 0.05                 # wide vs desktop: within 5 % in width and height
SAME_FAIL = 0.15                 # wide vs desktop: 15 % or more => scales with width, not the short side
SHORT_RATIO = 0.8                # 640 / 800
SHORT_PASS = (0.74, 0.86)
SHORT_FAIL_FIXED, SHORT_FAIL_SMALL = 0.95, 0.62
ASPECT_PASS, ASPECT_FAIL = 0.05, 0.15
# DR-01.C1 static view
STILL_MAX = 0.0005               # changed-pixel share treated as identical
MOVING_MIN = 0.01                # changed-pixel share treated as a clear change
BOX_SHIFT_PX, BOX_SHIFT_SHARE = 16, 0.08   # a box edge moving this far, together with a clear pixel change, is a view change

PROGRAM_STATES = {"SR-01.C1": ("desktop",), "SR-01.C2": ("desktop", "short"),
                  "SR-01.C3": ("desktop", "wide", "short"), "DR-01.C1": ("dynamic",)}
PROGRAM_IDS = set(PROGRAM_STATES)
VIEWPORTS = {"desktop": {"width": 1280, "height": 800}, "wide": {"width": 1600, "height": 800},
             "short": {"width": 1280, "height": 640}}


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
    work = Path(tempfile.mkdtemp(prefix="case236_px_"))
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


def _hsv(rgb):
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    return round(h * 360, 1), round(s, 3), round(v, 3)


def _touching(touches):
    return touches is None or any(touches.values())


def background(v):
    hue, sat, val = _hsv(v["background_pixel"])
    d = {"background_pixel": v["background_pixel"], "hsv": [hue, sat, val],
         "edge_max_channel_difference": v["edge_max_channel_difference"]}
    if v["edge_max_channel_difference"] > EDGE_UNIFORM:
        return None   # gradient, texture or content at the edge: Judge
    if sat <= GREY_SAT_MAX:
        return "FAIL", "uniform background is white or grey, not mint green", d
    if not NOT_MINT_HUE[0] <= hue <= NOT_MINT_HUE[1]:
        return "FAIL", "uniform background has another hue, not mint green", d
    if val <= DARK_VALUE_MAX:
        return "FAIL", "uniform background is dark, not a light mint", d
    if MINT_HUE[0] <= hue <= MINT_HUE[1] and MINT_SAT[0] <= sat <= MINT_SAT[1] and val >= MINT_VALUE_MIN:
        return "PASS", "uniform light mint-green background", d
    return None


def centring(v):
    box, W, H, t = v["core_box"], v["viewport"]["width"], v["viewport"]["height"], v["core_touches"]
    if box is None or t is None:
        return None
    sx = ((box["l"] + box["r"]) / 2 - W / 2) / W
    sy = ((box["t"] + box["b"]) / 2 - H / 2) / H
    d = {"core_box": box, "signed_offset_share": [round(sx, 4), round(sy, 4)], "touches": t}
    # A box clipped on one side only is offset at least as far as its visible part shows, in that
    # direction; a box clipped on both sides of an axis says nothing about that axis.
    for signed, low, high, limit, axis in ((sx, "left", "right", CENTRE_FAIL_X, "horizontally"),
                                           (sy, "top", "bottom", CENTRE_FAIL_Y, "vertically")):
        if t[low] and t[high]:
            continue
        toward_clip = (t[low] and signed < 0) or (t[high] and signed > 0) or not (t[low] or t[high])
        if toward_clip and abs(signed) >= limit:
            return "FAIL", "console box clearly off the viewport centre " + axis, d
    if not any(t.values()) and abs(sx) <= CENTRE_PASS_X and abs(sy) <= CENTRE_PASS_Y:
        return "PASS", "console box centre near the viewport centre", d
    return None


def scaling(vs):
    boxes = {k: vs[k]["loose_box"] for k in ("desktop", "wide", "short")}
    clear = {k: boxes[k] is not None and not _touching(vs[k]["loose_touches"]) for k in boxes}
    d = {"loose_boxes": boxes, "measurable": clear}
    if not clear["desktop"]:
        return None
    base = boxes["desktop"]
    aspect = base["w"] / base["h"]
    fails, passes = [], []
    if clear["wide"]:
        rw, rh = boxes["wide"]["w"] / base["w"], boxes["wide"]["h"] / base["h"]
        da = abs(boxes["wide"]["w"] / boxes["wide"]["h"] / aspect - 1)
        d["wide_ratio"] = [round(rw, 3), round(rh, 3), round(da, 3)]
        if abs(rw - 1) >= SAME_FAIL or abs(rh - 1) >= SAME_FAIL:
            fails.append("size differs between 1280x800 and 1600x800 although the short side is the same")
        elif da >= ASPECT_FAIL:
            fails.append("aspect ratio changes between 1280x800 and 1600x800")
        passes.append(abs(rw - 1) <= SAME_SIZE and abs(rh - 1) <= SAME_SIZE and da <= ASPECT_PASS)
    if clear["short"]:
        rw, rh = boxes["short"]["w"] / base["w"], boxes["short"]["h"] / base["h"]
        da = abs(boxes["short"]["w"] / boxes["short"]["h"] / aspect - 1)
        d["short_ratio"] = [round(rw, 3), round(rh, 3), round(da, 3)]
        if min(rw, rh) >= SHORT_FAIL_FIXED:
            fails.append("size does not shrink for the 640 short side")
        elif max(rw, rh) <= SHORT_FAIL_SMALL:
            fails.append("size shrinks far more than the short side")
        elif da >= ASPECT_FAIL:
            fails.append("aspect ratio changes at 1280x640")
        passes.append(SHORT_PASS[0] <= rw <= SHORT_PASS[1] and SHORT_PASS[0] <= rh <= SHORT_PASS[1]
                      and da <= ASPECT_PASS)
    if fails:
        return "FAIL", "; ".join(fails), d
    if all(clear.values()) and all(passes):
        return "PASS", "same size at the 800 short side, about 0.8x at 640, aspect ratio kept", d
    return None


def static_view(dyn):
    steps = dyn["steps"]
    base = steps["load"]["core_box"]
    d = {k: {"changed_share": s["changed_share_vs_load"], "core_box": s["core_box"],
             "background_pixel": s["background_pixel"]} for k, s in steps.items()}
    if base is None:
        return None

    def moved(box):
        if box is None:
            return True
        limit_x = max(BOX_SHIFT_PX, BOX_SHIFT_SHARE * base["w"])
        limit_y = max(BOX_SHIFT_PX, BOX_SHIFT_SHARE * base["h"])
        return (abs(box["l"] - base["l"]) > limit_x or abs(box["r"] - base["r"]) > limit_x
                or abs(box["t"] - base["t"]) > limit_y or abs(box["b"] - base["b"]) > limit_y)
    if steps["idle_2s"]["changed_share_vs_load"] >= MOVING_MIN:
        return "FAIL", "page changes while left idle for 2 s", d
    keys = ("idle_2s", "pointer_move", "drag", "wheel")
    labels = {"idle_2s": "idle", "pointer_move": "pointer move", "drag": "drag", "wheel": "wheel"}
    def same_background(key):
        return all(abs(a - b) <= EDGE_UNIFORM for a, b in zip(steps[key]["background_pixel"], steps["load"]["background_pixel"]))
    for key in keys:
        # All three needed: a box is compared only against the same background, because shadow
        # halos move a box edge when only the background tint changes; and the pixels must change clearly.
        if same_background(key) and moved(steps[key]["core_box"]) and steps[key]["changed_share_vs_load"] >= MOVING_MIN:
            return "FAIL", "console position or size changes after " + labels[key], d
    if all(steps[k]["changed_share_vs_load"] <= STILL_MAX and not moved(steps[k]["core_box"]) for k in keys):
        return "PASS", "screenshots identical after idle, pointer move, drag and wheel", d
    return None


def decide_row(eid, facts):
    try:
        if eid == "DR-01.C1":
            return static_view(facts["dynamic"]) if facts.get("dynamic") else None
        vs = facts["viewports"]
        if any(st not in vs for st in PROGRAM_STATES[eid]):
            return None
        if eid == "SR-01.C1":
            return background(vs["desktop"])
        if eid == "SR-01.C3":
            return scaling(vs)
        if eid == "SR-01.C2":
            outcomes = {st: centring(vs[st]) for st in PROGRAM_STATES[eid]}
            fails = {st: o for st, o in outcomes.items() if o and o[0] == "FAIL"}
            if fails:
                st, (_, reason, _) = next(iter(fails.items()))
                return "FAIL", f"{st}: {reason}", {"per_state": {k: (o[0], o[2]) if o else "JUDGE" for k, o in outcomes.items()}}
            if all(o and o[0] == "PASS" for o in outcomes.values()):
                return "PASS", "; ".join(f"{st}: {o[1]}" for st, o in outcomes.items()), \
                    {"per_state": {k: o[2] for k, o in outcomes.items()}}
            return None
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case236 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case236 proof source mismatch")
    result = copy.deepcopy(rows)
    if not any(r["evidence_id"] in PROGRAM_IDS for r in result):
        return result
    facts = _facts(plan, packet)
    if facts is None or "desktop" not in facts["viewports"]:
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
