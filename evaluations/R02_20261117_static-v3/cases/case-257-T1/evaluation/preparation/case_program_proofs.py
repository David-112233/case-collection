"""Conservative case-257 program proofs before Light Judge.

The transform interface and the J1 slot replacement are the ones every R02 case uses; what is measured and the limits
are written for this case's SR-01.
decide_row() returns PASS/FAIL only when the pixel measurement is certain; anything else keeps the row on its
Judge route, and missing evidence never becomes FAIL.

Program rows (8 of 164), all page-level facts of SR-01 read from full-page screenshots:
- C1 light beige background, C2 uniform background;
- C5 near the top, C6 roughly centred horizontally (1280x900 and 1920x1080);
- C7 about 5/6 of the page width, C8 height a bit over half the width (1280x900);
- C9 same size at 1920 wide; C10 the whole picture shrinks in proportion at 500 wide.
C5-C10 need the content box to be certainly the house: the tight and the loose colour tolerance give the same box
and its largest connected piece spans that whole box, with some background in its corners. Otherwise (soft shadow, ground,
extra text, a panel behind the house) the Judge decides.
Every other rule marked program-first needs parts of the house located in the picture; no model selectors are
used, so they stay with the Judge.
Thresholds set 2026-12-27 from the wording of the rules, before any case-257 model output exists; GT was used only
to check that the probe measures what it should. Never adds conditions.
"""
from __future__ import annotations

import copy

VERSION = "case257-program-proofs/1.1"
CASE_ID = "case-257"
PROGRAM_IDS = {"SR-01." + c for c in ("C1", "C2", "C5", "C6", "C7", "C8", "C9", "C10")}
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080},
             "narrow": {"width": 500, "height": 800}}
BOX_AGREE_PX = 4         # tight and loose content boxes must agree this closely
PIECE_AGREE_PX = 10      # the largest connected piece must span the whole content box (4 px cells)
BACKGROUND_IN_BOX_MIN = 0.08   # a sloped house leaves background in its box corners; a card or panel does not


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
    work = Path(tempfile.mkdtemp(prefix="case257_px_"))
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


def background_colour(v):
    r, g, b = v["corners"][0]
    d = {"corners": v["corners"]}
    if any(max(abs(x - y) for x, y in zip(c, v["corners"][0])) > 3 for c in v["corners"]):
        return None
    light = (r + g + b) / 3
    if r >= g >= b and 8 <= r - b <= 60 and light >= 215:
        return "PASS", "the background is a light warm beige", d
    if light < 128 or min(r, g, b) >= 253:
        return "FAIL", "the background is dark or pure white", d
    return None


def background_uniform(v):
    d = {"corners": v["corners"], "ring_max_difference": v["ring_max_difference"], "content_box": v["box_tight"]}
    if any(max(abs(x - y) for x, y in zip(c, v["corners"][0])) > 8 for c in v["corners"]):
        return "FAIL", "the four corners of the page have different colours", d
    if v["ring_max_difference"] <= 1 and house_box(v):
        return "PASS", "the page edge has one colour and nothing faint surrounds the house", d
    return None


def house_box(v):
    """The content box when it is certainly the house alone and not cut by the page edge, else None."""
    t, l = v["box_tight"], v["box_loose"]
    if not t or not l or max(abs(a - b) for a, b in zip(t, l)) > BOX_AGREE_PX or max(abs(a - b) for a, b in zip(t, v["main_piece_box"])) > PIECE_AGREE_PX \
            or v["background_share_in_box"] < BACKGROUND_IN_BOX_MIN:
        return None
    w, h = v["viewport"]["width"], v["size"][1]   # beyond the viewport width the house is cut off at rest
    if t[0] < 2 or t[1] < 2 or t[2] > w - 2 or t[3] > h - 2:
        return None
    return t


def _dims(box):
    return box[2] - box[0], box[3] - box[1]


def near_top(vs):
    boxes = {k: house_box(vs[k]) for k in ("wide", "xwide")}
    if not all(boxes.values()):
        return None
    share = {k: round(b[1] / VIEWPORTS[k]["height"], 4) for k, b in boxes.items()}
    d = {"content_boxes": boxes, "top_gap_share_of_viewport": share}
    if max(share.values()) <= 0.10:
        return "PASS", "only a small gap is left above the roof in both viewports", d
    if share["wide"] >= 0.15 and share["xwide"] >= 0.20:
        return "FAIL", "the house sits in the middle or lower part of the page", d
    return None


def centred(vs):
    boxes = {k: house_box(vs[k]) for k in ("wide", "xwide")}
    if not all(boxes.values()):
        return None
    share = {k: round((b[0] + b[2]) / 2 / VIEWPORTS[k]["width"], 4) for k, b in boxes.items()}
    d = {"content_boxes": boxes, "centre_share_of_page_width": share}
    if all(0.40 <= s <= 0.52 for s in share.values()):
        return "PASS", "the house is roughly centred or slightly to the left in both viewports", d
    if share["xwide"] >= 0.60 or share["xwide"] <= 0.33:
        return "FAIL", "the house is clearly to one side at 1920 wide", d
    return None


def width_share(vs):
    box = house_box(vs["wide"])
    if not box:
        return None
    share = round(_dims(box)[0] / VIEWPORTS["wide"]["width"], 4)
    d = {"content_box": box, "width_share": share}
    if 0.78 <= share <= 0.89:
        return "PASS", "the house takes about five sixths of the page width", d
    if share < 0.66:
        return "FAIL", "the house takes less than two thirds of the page width", d
    return None


def aspect(vs):
    box = house_box(vs["wide"])
    if not box:
        return None
    w, h = _dims(box)
    d = {"content_box": box, "height_over_width": round(h / w, 4)}
    if 0.50 <= h / w <= 0.64:
        return "PASS", "the total height is a bit over half the total width", d
    if h / w < 0.39 or h / w > 0.85:
        return "FAIL", "the picture is clearly too flat or close to square", d
    return None


def fixed_size(vs):
    a, b = house_box(vs["wide"]), house_box(vs["xwide"])
    if not a or not b:
        return None
    ratio = [round(q / p, 4) for p, q in zip(_dims(a), _dims(b))]
    d = {"wide_box": a, "xwide_box": b, "size_ratio_1920_over_1280": ratio}
    if all(abs(r - 1) <= 0.01 for r in ratio):
        return "PASS", "the house has the same size at 1280 and 1920 wide", d
    if min(ratio) > 1.05:
        return "FAIL", "the house grows with the page", d
    return None


def shrinks(facts):
    vs = facts["viewports"]
    a, b = house_box(vs["wide"]), house_box(vs["narrow"])
    if not a or not vs["narrow"]["box_tight"]:
        return None
    (wa, ha), (wb, hb) = _dims(a), _dims(b or vs["narrow"]["main_piece_box"])
    d = {"wide_box": a, "narrow_box": vs["narrow"]["box_tight"],
         "narrow_main_piece_box": vs["narrow"]["main_piece_box"], "narrow_page_size": vs["narrow"]["size"],
         "shrink_mean_difference": facts["shrink_mean_difference"]}
    if b:
        share_a, share_b = wa / VIEWPORTS["wide"]["width"], wb / VIEWPORTS["narrow"]["width"]
        d.update(width_share_1280=round(share_a, 4), width_share_500=round(share_b, 4),
                 aspect_1280=round(ha / wa, 4), aspect_500=round(hb / wb, 4))
        if (abs(share_b / share_a - 1) <= 0.06 and abs((hb / wb) / (ha / wa) - 1) <= 0.03
                and facts["shrink_mean_difference"] <= 10):
            return "PASS", "the narrow page shows the same whole picture scaled with the width", d
    if hb >= 0.97 * ha and wa > 600:
        return "FAIL", "the picture keeps its 1280 size on the 500 wide page and does not fit", d
    return None


def decide_row(eid, facts):
    try:
        vs = facts["viewports"]
        return {"SR-01.C1": lambda: background_colour(vs["wide"]), "SR-01.C2": lambda: background_uniform(vs["wide"]),
                "SR-01.C5": lambda: near_top(vs), "SR-01.C6": lambda: centred(vs),
                "SR-01.C7": lambda: width_share(vs), "SR-01.C8": lambda: aspect(vs),
                "SR-01.C9": lambda: fixed_size(vs), "SR-01.C10": lambda: shrinks(facts)}[eid]()
    except Exception:
        return None   # probe shape surprise -> keep Judge route


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case257 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case257 proof source mismatch")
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
