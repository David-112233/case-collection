"""Conservative case-230 program proofs before Light Judge.

A separate probe (case_page_facts.py) re-renders the subject HTML at 1280x900;
letters are located by their visible G/L/E/N text, pixel facts from the
viewport screenshot, never by model selectors. decide() returns PASS/FAIL only
when the measurement is certain; anything else keeps the row on its Judge
route, and missing evidence never becomes FAIL. Pixel-box rows (centring, top
space, size, clipping) apply only when the title is the only painted content. The three-layer paper effect,
colours, gradient, shadows, spacing and letter consistency stay with the Judge.
Tolerances frozen 2026-11-24 before any case-230 model output was read; GT was
used only to check that the probe finds its elements. Never adds conditions.
1.1 (2026-12-01, before the regenerated outputs exist; user-approved plan): SR-04.C1 paper colour and
SR-04.C2/C3 horizontal gradient from the paper-layer pixel statistics; uncertain => Judge.
"""
from __future__ import annotations

import copy
import re

VERSION = "case230-program-proofs/1.1"
CASE_ID = "case-230"
TITLE = "GLENN"

# Frozen tolerances (2026-11-24, before model outputs were read).
WHITE_MIN = 250            # background pixel channels: pure white
NOT_WHITE_MAX = 230        # any channel at or below: clearly not white
CONTENT_SHARE_MAX = 0.6    # ink box above this share of the viewport => not "only a title on white"
CENTER_PASS = 0.02         # |left margin - right margin| / viewport width
CENTER_FAIL = 0.15
TOP_PASS = 0.10            # ink top / viewport height: clearly visible space above
TOP_FAIL_PX = 8            # ink starts within 8px of the top: no space
HUGE_PASS_PX, HUGE_FAIL_PX = 80, 30   # ink height of the title
BOLD_MIN = 600
EDGE_PX = 2                # ink this close to a viewport edge counts as touching it
# 1.1 paper rows (2026-12-01, before the regenerated outputs exist)
PAPER_WHITE_MIN = 236      # paper fill mode at or above: white to very light grey
PAPER_GREY_MAX = 220       # paper fill mode at or below: clearly grey
PAPER_SHARE_MIN = 0.08     # the fill band must cover this share of the title ink box
RUNS_MIN = 10              # profiled horizontal paper runs needed
GRAD_PASS = 3.0            # |median left-right difference| (grey levels) for a visible gradient
GRAD_FLAT = 1.0            # |median| below this, with most runs nearly flat: no gradient
RUN_AGREE = 0.7            # share of runs that must agree
SANS = ("arial", "helvetica", "liberation sans", "nimbus sans", "dejavu sans", "segoe ui", "roboto", "inter",
        "open sans", "noto sans", "verdana", "tahoma", "montserrat", "poppins", "lato", "source sans",
        "microsoft yahei", "bahnschrift", "calibri", "trebuchet", "futura", "avenir", "gill sans",
        "franklin gothic", "oswald", "raleway", "nunito", "work sans", "archivo", "manrope", "dm sans")
SERIF = ("times", "georgia", "liberation serif", "dejavu serif", "noto serif", "simsun", "songti", "garamond",
         "cambria", "book antiqua", "palatino", "baskerville", "playfair", "merriweather", "lora")

PROGRAM_STATES = {eid: ("wide",) for eid in (
    "SR-01.C1", "SR-01.C2", "SR-01.C3", "SR-02.C1", "SR-02.C2", "SR-02.C4", "SR-02.C5", "SR-02.C6",
    "SR-02.C7", "SR-07.C1", "SR-04.C1", "SR-04.C2", "SR-04.C3")}
PROGRAM_IDS = set(PROGRAM_STATES)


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
               program_proof={"version": VERSION, "source": "subprocess DOM/CDP/pixel probe of the subject HTML",
                              "details": details,
                              "judge_fallback": "uncertain measurements keep the Judge route; this row was certain"})


def _facts(plan, packet):
    import json, subprocess, sys, tempfile
    from pathlib import Path
    viewports = {}
    for name, template in plan["state_templates"].items():
        vp = plan["scenarios"][template["scenario"]].get("viewport")
        if vp:
            viewports[name] = {"width": vp["width"], "height": vp["height"]}
    work = Path(tempfile.mkdtemp(prefix="case230_px_"))
    request = {"html": packet["subject"]["output_path"], "viewports": viewports,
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


# ---------- helpers ----------
def _title_nodes(nodes):
    """Visible text nodes made only of title letters (G/L/E/N, any case, spaces)."""
    return [n for n in nodes if re.fullmatch(r"[GLENgln\s]+", n["text"]) and re.search(r"[A-Za-z]", n["text"])]


def _rendered_upper(n):
    return n["text"] == n["text"].upper() or n["text_transform"] == "uppercase"


def _compact(nodes):
    return re.sub(r"\s+", "", "".join(n["text"] for n in nodes))


def _primary_font(entry):
    if not isinstance(entry, list) or not entry:
        return None
    return max(entry, key=lambda f: f.get("glyphs") or 0)["family"].lower()


def decide(eid, v, state):
    W, H = v["viewport"]["width"], v["viewport"]["height"]
    px = v["pixels"]
    ink = px["ink_box"]
    nodes = v["nodes"]
    title = _title_nodes(nodes)
    chars = [c for n in title for c in n["chars"]]

    if eid == "SR-01.C1":
        bg = px["background_pixel"]
        d = {"background_pixel": bg, "corners": px["corner_pixels"], "ink_box": ink}
        if any(ch <= NOT_WHITE_MAX for ch in bg):
            return "FAIL", "page background pixel is clearly not white", d
        if (all(ch >= WHITE_MIN for ch in bg) and all(all(ch >= WHITE_MIN for ch in c) for c in px["corner_pixels"])
                and ink and ink["w"] * ink["h"] <= CONTENT_SHARE_MAX * W * H):
            return "PASS", "white background; all non-white pixels lie in a compact title area", d
        return None

    if eid in ("SR-01.C2", "SR-01.C3"):
        visible = _compact(nodes)
        d = {"visible_text": visible[:80], "title_nodes": len(title), "heading_count": v["heading_count"],
             "headings": v["headings"]}
        if eid == "SR-01.C2":
            if visible.upper() == TITLE and title and all(_rendered_upper(n) for n in title):
                return "PASS", "the only visible text reads G L E N N in capitals", d
            return None   # layered copies, split letters, images: Judge
        if visible.upper() == TITLE and v["heading_count"] <= 1:
            return "PASS", "visible text is only GLENN and there is at most one heading", d
        return None

    if eid == "SR-02.C1":
        if len(chars) < 5:
            return None
        tops = [c["box"]["t"] for c in chars]
        bottoms = [c["box"]["b"] for c in chars]
        h = max(c["box"]["h"] for c in chars)
        d = {"letters": len(chars), "top_range": [min(tops), max(tops)], "max_letter_height": h}
        if max(tops) - min(tops) <= 0.5 * h and max(bottoms) - min(bottoms) <= 0.5 * h:
            return "PASS", "all title letters on one line", d
        if max(tops) >= min(bottoms):
            return "FAIL", "title letters wrap onto more than one line", d
        return None

    # Pixel-box rows measure the title only when nothing else is painted: every visible
    # text node is a title node and there is no visible raster media. Otherwise Judge.
    only_title = bool(title) and len(title) == len(nodes) and not any(m["tag"] in ("img", "canvas", "video") for m in v["media"])
    pixel_row = eid in ("SR-02.C2", "SR-02.C4", "SR-02.C5", "SR-07.C1", "SR-04.C1", "SR-04.C2", "SR-04.C3")
    if pixel_row and (ink is None or not only_title):
        return None
    left, right = (ink["l"], W - ink["r"]) if ink else (None, None)
    if eid == "SR-02.C2":
        d = {"ink_box": ink, "left_margin": left, "right_margin": right, "viewport_width": W}
        off = abs(left - right) / W
        if off <= CENTER_PASS:
            return "PASS", "left and right margins of the title nearly equal", d
        if off >= CENTER_FAIL:
            return "FAIL", "title clearly off-centre horizontally", d
        return None

    if eid == "SR-02.C4":
        d = {"ink_top": ink["t"], "viewport_height": H}
        if ink["t"] >= TOP_PASS * H:
            return "PASS", "clear blank space above the title", d
        if ink["t"] <= TOP_FAIL_PX:
            return "FAIL", "title starts at the top edge of the page", d
        return None

    if eid == "SR-02.C5":
        d = {"ink_height": ink["h"], "font_sizes": sorted({n["font_size"] for n in title})}
        if ink["h"] >= HUGE_PASS_PX:
            return "PASS", "title is very large", d
        if ink["h"] <= HUGE_FAIL_PX:
            return "FAIL", "title is not large", d
        return None

    if eid == "SR-02.C6":
        if not title:
            return None
        weights = [n["font_weight"] for n in title]
        d = {"weights": sorted(set(weights))}
        if all(w >= BOLD_MIN for w in weights):
            return "PASS", "title letters use a bold weight", d
        return None

    if eid == "SR-02.C7":
        if not title or v.get("font_request_failures"):
            return None
        fonts = v["platform_fonts"]
        families = [_primary_font(fonts[n["node_index"]]) for n in title if n["node_index"] < len(fonts)]
        d = {"rendered_families": sorted(set(f for f in families if f))}
        if not families or any(f is None for f in families):
            return None
        if all(any(s in f for s in SANS) for f in families):
            return "PASS", "title rendered in a sans-serif font", d
        if all(any(s in f for s in SERIF) for f in families):
            return "FAIL", "title rendered in a serif font", d
        return None

    if eid in ("SR-04.C1", "SR-04.C2", "SR-04.C3"):
        return _paper(eid, px.get("paper"))

    if eid == "SR-07.C1":
        d = {"ink_box": ink, "scroll_width": v["doc"]["scroll_width"], "viewport_width": W,
             "letter_boxes_x": [min((c["box"]["l"] for c in chars), default=None), max((c["box"]["r"] for c in chars), default=None)]}
        inside = ink["l"] >= EDGE_PX and ink["r"] <= W - EDGE_PX
        if inside and v["doc"]["scroll_width"] <= W + 1 and chars:
            return "PASS", "whole title inside the viewport, no horizontal scrolling", d
        if chars and (min(c["box"]["l"] for c in chars) < 0 or max(c["box"]["r"] for c in chars) > W):
            return "FAIL", "title letters extend past the viewport edge", d
        return None
    return None


def _paper(eid, paper):
    if not paper:
        return None
    mode, share, drops = paper["mode_grey"], paper["mode_share"], paper["drops"]
    d = {"paper_mode_grey": mode, "mode_share": share, "runs": paper["runs"]}
    if share < PAPER_SHARE_MIN:
        return None            # no dominant fill: white paper indistinguishable from background, or noise
    if eid == "SR-04.C1":
        if mode >= PAPER_WHITE_MIN:
            return "PASS", "paper fill is white to very light grey", d
        if mode <= PAPER_GREY_MAX and paper["runs"] >= RUNS_MIN:
            return "FAIL", "paper fill is clearly grey", d
        return None
    if len(drops) < RUNS_MIN:
        return None
    med = sorted(drops)[len(drops) // 2]
    sign = 1 if med > 0 else -1
    agree = sum(1 for x in drops if x * sign >= 1.5) / len(drops)
    flat = sum(1 for x in drops if abs(x) < 2) / len(drops)
    d.update(median_left_minus_right=med, agree_share=round(agree, 3), flat_share=round(flat, 3))
    no_gradient = abs(med) < GRAD_FLAT and flat >= RUN_AGREE
    if eid == "SR-04.C2":
        if abs(med) >= GRAD_PASS and agree >= RUN_AGREE:
            return "PASS", "paper shows a consistent horizontal light-to-grey gradient", d
        if no_gradient:
            return "FAIL", "paper fill is flat horizontally: no visible gradient", d
        return None
    if med >= GRAD_PASS and agree >= RUN_AGREE:
        return "PASS", "right side of the paper is greyer than the left", d
    if no_gradient:
        return "FAIL", "no horizontal gradient, so the right side is not greyer (DEC-029)", d
    if med <= -GRAD_PASS and agree >= RUN_AGREE:
        return "FAIL", "gradient runs the other way: left side greyer", d
    return None


def decide_row(eid, facts):
    states = PROGRAM_STATES[eid]
    outcomes = {}
    for st in states:
        v = facts["viewports"].get(st)
        if v is None:
            return None
        try:
            outcomes[st] = decide(eid, v, st)
        except Exception:
            outcomes[st] = None   # probe shape surprise -> keep Judge route
    fails = {st: o for st, o in outcomes.items() if o and o[0] == "FAIL"}
    if fails:
        st, (_, reason, details) = next(iter(fails.items()))
        return "FAIL", f"{st}: {reason}", {"per_state": {k: (o[0], o[2]) if o else "JUDGE" for k, o in outcomes.items()}}
    if all(o and o[0] == "PASS" for o in outcomes.values()):
        return "PASS", "; ".join(f"{st}: {o[1]}" for st, o in outcomes.items()), \
            {"per_state": {k: o[2] for k, o in outcomes.items()}}
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case230 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case230 proof source mismatch")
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
