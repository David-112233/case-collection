"""Conservative case-245 program proofs before Light Judge.

Adapted from case-244 (same transform interface, J1 slot replacement and subprocess probe). A
separate probe (case_page_facts.py) re-renders the subject HTML with the SwiftShader flags and
measures screenshots and scrollability only, never model selectors or DOM structure. decide_row()
returns PASS/FAIL only when the measurement is certain; anything else keeps the row on its Judge
route, and missing evidence never becomes FAIL.

Program rows (10 of 75):
- SR-01.C1 background: uniform viewport edges and a dark charcoal colour.
- SR-01.C4 centring in all five viewports: core content box centre against the viewport centre.
- SR-01.C5 aspect ratio at 1280x900: core box width / height ("宽约为高的 1.36 倍").
- SR-01.C6 width share at 1280x900 ("宽度占屏幕的九成多").
- SR-01.C7 no growth at 1920x1080: core box size against 1280x900.
- SR-01.C9 complete display in the three small viewports: a core box clear of every edge passes;
  anything else stays with the Judge.
- SR-01.C10 shrink just to fit: one direction has only a narrow margin passes; all four margins
  wide (shrunk far more than needed) fails.
- SR-01.C14 no scrolling: a scroll attempt that moves the page fails, none in all five passes.
- DR-01.C1 still: changed-pixel share after 2 s idle.
- DR-01.C2 no interaction: changed-pixel share with the pointer over the pattern and after clicks.
SR-01.C8 (proportional shrink) and every cell condition stay with the Judge.
Thresholds frozen 2026-12-22 before reading any case-245 model output; GT was used only to check
that the probe measures what it should. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case245-program-proofs/1.0"
CASE_ID = "case-245"

# SR-01.C1 background
EDGE_UNIFORM = 3
DARK_MAX = 50                    # every channel at most this: near black / dark charcoal
WARM_MAX = 6                     # red may exceed blue by at most this (charcoal with a slight blue-grey cast)
LIGHT_VALUE_MIN = 0.45           # clearly light
COLOUR_SAT_MIN = 0.35            # clearly coloured (with value above COLOUR_VALUE_MIN)
COLOUR_VALUE_MIN = 0.25
# SR-01.C4 centring (offset of the core box centre / viewport size)
CENTRE_PASS, CENTRE_FAIL = 0.03, 0.12
# SR-01.C5 aspect ratio
RATIO_PASS = (1.25, 1.47)
RATIO_FAIL_LOW, RATIO_FAIL_HIGH = 1.12, 1.7
# SR-01.C6 width share at 1280x900
WIDTH_PASS = (0.86, 0.965)
WIDTH_FAIL_LOW = 0.75
# SR-01.C7 no growth 1280x900 -> 1920x1080
SAME_SIZE, GROWS = 0.03, 0.08
# SR-01.C10 shrink to fit
TIGHT_X_PX, TIGHT_Y_PX = 90, 60  # a margin at most this wide counts as a narrow edge
LOOSE_SHARE = 0.15               # every margin wider than this share of its dimension: shrunk too far
# DR-01
STILL_MAX = 0.0005
MOVING_MIN = 0.01

ALL = ("wide", "large", "short", "tablet", "phone")
SMALL = ("short", "tablet", "phone")
PROGRAM_STATES = {"SR-01.C1": ("wide",), "SR-01.C4": ALL, "SR-01.C5": ("wide",), "SR-01.C6": ("wide",),
                  "SR-01.C7": ("wide", "large"), "SR-01.C9": SMALL, "SR-01.C10": SMALL, "SR-01.C14": ALL,
                  "DR-01.C1": ("dynamic",), "DR-01.C2": ("dynamic",)}
PROGRAM_IDS = set(PROGRAM_STATES)
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "large": {"width": 1920, "height": 1080},
             "short": {"width": 1280, "height": 800}, "tablet": {"width": 768, "height": 1024},
             "phone": {"width": 375, "height": 667}}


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
    work = Path(tempfile.mkdtemp(prefix="case245_px_"))
    request = {"html": packet["subject"]["output_path"], "viewports": VIEWPORTS,
               "dynamic_viewport": VIEWPORTS["wide"],
               "environment": {"locale": "zh-CN", "timezone_id": "America/New_York"}}
    (work / "request.json").write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
    script = Path(__file__).resolve().parent / "case_page_facts.py"
    try:
        subprocess.run([sys.executable, "-I", str(script), str(work / "request.json"), str(work / "facts.json")],
                       check=True, timeout=600, capture_output=True)
        facts = json.loads((work / "facts.json").read_text(encoding="utf-8"))
        facts["work_dir"] = str(work)
        return facts
    except Exception:
        return None


def _hsv(rgb):
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    return round(h * 360, 1), round(s, 3), round(v, 3)


def _clear(v):
    t = v["core_touches"]
    return v["core_box"] is not None and t is not None and not any(t.values())


def background(v):
    bg = v["background_pixel"]
    hue, sat, val = _hsv(bg)
    d = {"background_pixel": bg, "hsv": [hue, sat, val], "edge_max_channel_difference": v["edge_max_channel_difference"]}
    if v["edge_max_channel_difference"] > EDGE_UNIFORM:
        return None
    if max(bg) <= DARK_MAX and bg[0] - bg[2] <= WARM_MAX:
        return "PASS", "uniform dark charcoal background", d
    if val >= LIGHT_VALUE_MIN:
        return "FAIL", "uniform background is light, not dark charcoal", d
    if sat >= COLOUR_SAT_MIN and val >= COLOUR_VALUE_MIN:
        return "FAIL", "uniform background is clearly coloured, not dark charcoal", d
    return None


def centring(vs):
    # PASS needs every viewport clear and centred; one clear viewport clearly off centre is enough to FAIL.
    d, worst, all_clear = {}, 0.0, True
    for name in ALL:
        v = vs[name]
        if not _clear(v):
            all_clear = False
            d[name] = {"core_box": v["core_box"], "touches": v["core_touches"]}
            continue
        box, W, H = v["core_box"], v["viewport"]["width"], v["viewport"]["height"]
        sx = ((box["l"] + box["r"]) / 2 - W / 2) / W
        sy = ((box["t"] + box["b"]) / 2 - H / 2) / H
        d[name] = {"core_box": box, "offset_share": [round(sx, 4), round(sy, 4)]}
        worst = max(worst, abs(sx), abs(sy))
    if worst >= CENTRE_FAIL:
        return "FAIL", "pattern clearly off centre in at least one viewport", d
    if all_clear and worst <= CENTRE_PASS:
        return "PASS", "pattern centred in all five viewports", d
    return None


def aspect(v):
    if not _clear(v):
        return None
    ratio = v["core_box"]["w"] / v["core_box"]["h"]
    d = {"core_box": v["core_box"], "ratio": round(ratio, 4)}
    if RATIO_PASS[0] <= ratio <= RATIO_PASS[1]:
        return "PASS", "pattern about 1.36 times as wide as high", d
    if ratio <= RATIO_FAIL_LOW or ratio >= RATIO_FAIL_HIGH:
        return "FAIL", "pattern aspect ratio clearly not about 1.36", d
    return None


def width_share(v):
    box, W, t = v["core_box"], v["viewport"]["width"], v["core_touches"]
    if box is None or t is None:
        return None
    share = box["w"] / W
    d = {"core_box": box, "width_share": round(share, 4), "touches": t}
    if t["left"] and t["right"]:
        return "FAIL", "pattern fills the whole viewport width", d
    if _clear(v) and WIDTH_PASS[0] <= share <= WIDTH_PASS[1]:
        return "PASS", "pattern a little over nine tenths of the 1280 viewport width", d
    if not t["left"] and not t["right"] and share <= WIDTH_FAIL_LOW:
        return "FAIL", "pattern clearly narrower than nine tenths of the viewport", d
    return None


def no_growth(vs):
    a, b = vs["wide"], vs["large"]
    if not (_clear(a) and _clear(b)):
        return None
    rw, rh = b["core_box"]["w"] / a["core_box"]["w"], b["core_box"]["h"] / a["core_box"]["h"]
    d = {"wide_box": a["core_box"], "large_box": b["core_box"], "ratio": [round(rw, 4), round(rh, 4)]}
    if abs(rw - 1) <= SAME_SIZE and abs(rh - 1) <= SAME_SIZE:
        return "PASS", "same size at 1280x900 and 1920x1080", d
    if rw - 1 >= GROWS or rh - 1 >= GROWS:
        return "FAIL", "pattern grows in the larger viewport", d
    return None


def complete(vs):
    d = {n: {"core_box": vs[n]["core_box"], "touches": vs[n]["core_touches"]} for n in SMALL}
    if all(_clear(vs[n]) for n in SMALL):
        return "PASS", "pattern fully inside the three small viewports with a margin on every side", d
    return None


def fit(vs):
    d, verdicts = {}, []
    for n in SMALL:
        v = vs[n]
        if not _clear(v):
            d[n] = {"core_box": v["core_box"], "touches": v["core_touches"]}
            verdicts.append(None)
            continue
        box, W, H = v["core_box"], v["viewport"]["width"], v["viewport"]["height"]
        m = {"left": box["l"], "right": W - box["r"], "top": box["t"], "bottom": H - box["b"]}
        d[n] = {"core_box": box, "margins": m}
        tight = max(m["left"], m["right"]) <= TIGHT_X_PX or max(m["top"], m["bottom"]) <= TIGHT_Y_PX
        loose = min(m["left"], m["right"]) > LOOSE_SHARE * W and min(m["top"], m["bottom"]) > LOOSE_SHARE * H
        verdicts.append("PASS" if tight else "FAIL" if loose else None)
    # A clear viewport with wide margins on every side is enough to FAIL; PASS needs all three tight.
    if all(x == "PASS" for x in verdicts):
        return "PASS", "shrunk just to fit: narrow margins on the constrained side in all three", d
    if any(x == "FAIL" for x in verdicts):
        return "FAIL", "shrunk far more than needed: wide margins on every side", d
    return None


def no_scroll(vs):
    d = {n: vs[n]["scroll"] for n in ALL}
    moved = [n for n in ALL if any(vs[n]["scroll"]["after"])]
    if moved:
        return "FAIL", "page scrolls in " + ", ".join(moved), d
    return "PASS", "page does not scroll in any of the five viewports", d


def still(dyn, keys, labels):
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


LABELS = {"idle_2s": "after 2 s idle", "hover": "with the pointer over the pattern", "click": "after clicking the pattern"}


def decide_row(eid, facts):
    try:
        if eid == "DR-01.C1":
            return still(facts["dynamic"], ("idle_2s",), LABELS) if facts.get("dynamic") else None
        if eid == "DR-01.C2":
            return still(facts["dynamic"], ("hover", "click"), LABELS) if facts.get("dynamic") else None
        vs = facts["viewports"]
        if any(st not in vs for st in PROGRAM_STATES[eid]):
            return None
        if eid == "SR-01.C1":
            return background(vs["wide"])
        if eid == "SR-01.C4":
            return centring(vs)
        if eid == "SR-01.C5":
            return aspect(vs["wide"])
        if eid == "SR-01.C6":
            return width_share(vs["wide"])
        if eid == "SR-01.C7":
            return no_growth(vs)
        if eid == "SR-01.C9":
            return complete(vs)
        if eid == "SR-01.C10":
            return fit(vs)
        if eid == "SR-01.C14":
            return no_scroll(vs)
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case245 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case245 proof source mismatch")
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
