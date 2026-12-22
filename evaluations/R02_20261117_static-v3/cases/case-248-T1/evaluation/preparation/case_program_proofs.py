"""Conservative case-248 program proofs before Light Judge.

Adapted from case-244 (same transform interface, J1 slot replacement and
subprocess probe). A separate probe (case_page_facts.py) re-renders the subject
HTML and measures screenshots, scroll positions and the generic image list
(document.images and CSS background images carrying the input's three URLs); never
model selectors or class names. decide_row() returns PASS/FAIL only when the
measurement is certain; anything else keeps the row on its Judge route, and missing
evidence never becomes FAIL.

Program rows (10 of 62):
- SR-01.C1 background: uniform viewport edges and a light salmon colour (hue, saturation,
  value); a non-uniform edge (gradient, texture, content at the edge) stays with the Judge.
- SR-01.C10 fixed size: widths of the original and poster images at 1280 against 375.
- SR-01.C11 vertical scroll at 1280: the document is taller than the viewport and the
  mouse wheel scrolls it; images below the viewport with no scrolling fail.
- SR-01.C13 horizontal scroll at 375: content wider than the viewport and the mouse
  wheel scrolls the page sideways.
- SR-02.C3 alt text: the alt attribute of each original (leftmost element per URL) equals
  the input wording exactly; an original drawn as a CSS background has no alt (FAIL).
- SR-02.C4 equal width of the three originals.
- SR-02.C5 / SR-03.C9 aspect ratio of the originals / the poster images: rendered box
  ratio against the natural ratio (equal ratio means neither cropped nor stretched).
- DR-01.C1 still page: changed-pixel share after 2 s idle.
- DR-01.C2 no interaction: changed-pixel share with the pointer over the first row's
  two images and after clicking them; a navigation or new tab is a change. When the page
  already changes while idle (DR-01.C1's fact), the row stays with the Judge, so one
  animation is not counted twice.
Every other condition (layout relations, paper, fading, creases, bands, shadows) stays
with the Judge. Thresholds frozen 2026-12-22 before any case-248 model output exists;
GT was used only to check that the probe measures what it should. Never adds conditions.
"""
from __future__ import annotations

import colorsys
import copy

VERSION = "case248-program-proofs/1.0"
CASE_ID = "case-248"
URLS = ["https://assets.codepen.io/1025350/schitts-creek.png",
        "https://assets.codepen.io/1025350/newfoundglory.png",
        "https://assets.codepen.io/1025350/paper-heart.png"]
ALTS = ["the cast of Schitt’s Creek", "New Found Glory tour poster: 20 years of pop punk",
        "movie poster for Charlyne Yi’s Paper Heart"]

# SR-01.C1 background (light salmon, GT #ffa07a: hue 17, saturation 0.52, value 1.0)
EDGE_UNIFORM = 3
HUE_PASS, SAT_PASS, VAL_PASS = (5, 30), (0.30, 0.70), 0.88
HUE_FAIL_OUTSIDE = (0, 45)       # clearly another hue family (only when clearly coloured)
SAT_GREY = 0.12                  # white / grey: clearly not salmon
# SR-01.C10 fixed size
SAME_W, SHRINK = 0.02, 0.10
# SR-01.C11 / C13 scroll
SCROLL_MIN = 20                  # px actually scrolled
OVERFLOW_PX = 4
# SR-02.C4 equal width
EQUAL_W, UNEQUAL_W = 0.02, 0.08
# SR-02.C5 / SR-03.C9 ratio
RATIO_SAME, RATIO_OFF = 0.02, 0.08
# DR-01
STILL_MAX = 0.0005
MOVING_MIN = 0.01

PROGRAM_STATES = {"SR-01.C1": ("wide",), "SR-01.C10": ("wide", "narrow"), "SR-01.C11": ("wide",),
                  "SR-01.C13": ("narrow",), "SR-02.C3": ("wide",), "SR-02.C4": ("wide",),
                  "SR-02.C5": ("wide",), "SR-03.C9": ("wide",), "DR-01.C1": ("dynamic",),
                  "DR-01.C2": ("dynamic",)}
PROGRAM_IDS = set(PROGRAM_STATES)
VIEWPORTS = {"wide": {"width": 1280, "height": 800}, "narrow": {"width": 375, "height": 812}}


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


def _facts(plan, packet):
    import json, subprocess, sys, tempfile
    from pathlib import Path
    work = Path(tempfile.mkdtemp(prefix="case248_px_"))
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
    if HUE_PASS[0] <= hue <= HUE_PASS[1] and SAT_PASS[0] <= sat <= SAT_PASS[1] and val >= VAL_PASS:
        return "PASS", "uniform light salmon background", d
    if sat <= SAT_GREY:
        return "FAIL", "uniform background is white or grey, not salmon", d
    if sat >= 0.25 and not (HUE_FAIL_OUTSIDE[0] <= hue <= HUE_FAIL_OUTSIDE[1]):
        return "FAIL", "uniform background is another colour family", d
    return None


def groups(v):
    """Per input URL: visible <img> elements and CSS-background elements, sorted left to right."""
    imgs = [dict(i, kind="img") for i in v["images"]["imgs"]
            if i["visible"] and i["box"]["w"] > 1 and i["box"]["h"] > 1]
    out = []
    for url in URLS:
        same = [i for i in imgs if i["src"] == url]
        bg = [dict(b, kind="bg") for b in v["images"]["bg"] if b["url"] == url and b["box"]["w"] > 1]
        out.append({"url": url, "items": sorted(same + bg, key=lambda i: i["box"]["x"])})
    return out


def originals(v):
    """The leftmost item of each URL, only when every one is an <img>."""
    g = groups(v)
    if any(not x["items"] or x["items"][0]["kind"] != "img" for x in g):
        return None
    return [x["items"][0] for x in g]


def posters(v):
    """The rightmost item of each URL, only when every URL has two or more and the rightmost is an <img>."""
    g = groups(v)
    if any(len(x["items"]) < 2 or x["items"][-1]["kind"] != "img" for x in g):
        return None
    return [x["items"][-1] for x in g]


def fixed_size(vs):
    pairs = []
    for pick in (originals, posters):
        a, b = pick(vs["wide"]), pick(vs["narrow"])
        if a is None or b is None:
            return None
        pairs += [(x["box"]["w"], y["box"]["w"]) for x, y in zip(a, b)]
    ratios = [round(n / w, 4) for w, n in pairs]
    d = {"narrow_over_wide_widths": ratios}
    if all(abs(r - 1) <= SAME_W for r in ratios):
        return "PASS", "original and poster images keep their width at 375 wide", d
    if any(r <= 1 - SHRINK for r in ratios):
        return "FAIL", "images shrink with the page width", d
    return None


def v_scroll(v):
    doc = v["doc"]
    boxes = [i["box"] for i in v["images"]["imgs"] if i["visible"]] + [b["box"] for b in v["images"]["bg"]]
    content_bottom = max((b["y"] + b["h"] for b in boxes), default=0)
    d = {k: doc[k] for k in ("scroll_height", "inner_height", "max_scroll_y")}
    d["content_bottom"] = round(content_bottom, 1)
    if doc["scroll_height"] > doc["inner_height"] + SCROLL_MIN and doc["max_scroll_y"] >= SCROLL_MIN:
        return "PASS", "page scrolls vertically under the mouse wheel", d
    if content_bottom > doc["inner_height"] + 200 and doc["max_scroll_y"] < 1:
        return "FAIL", "images extend below the viewport but the page does not scroll", d
    return None


def h_scroll(v):
    doc = v["doc"]
    W = v["viewport"]["width"]
    d = {k: doc[k] for k in ("scroll_width", "inner_width", "max_scroll_x")}
    if doc["scroll_width"] > W + OVERFLOW_PX and doc["max_scroll_x"] >= SCROLL_MIN:
        return "PASS", "content wider than the 375 viewport and the page scrolls sideways", d
    if doc["scroll_width"] <= W + OVERFLOW_PX or doc["max_scroll_x"] < 1:
        return "FAIL", "no horizontal scrolling at 375 wide", d
    return None


def alt_text(v):
    g = groups(v)
    d = {"members": []}
    verdicts = []
    for x, want in zip(g, ALTS):
        if not x["items"]:
            return None      # image absent or not on the given URL: existence is judged elsewhere
        first = x["items"][0]
        if first["kind"] == "bg":
            d["members"].append({"url": x["url"], "alt": None, "css_background_only": True, "match": False})
            verdicts.append(False)
        else:
            ok = first["alt"] == want
            d["members"].append({"url": x["url"], "alt": first["alt"], "match": ok})
            verdicts.append(ok)
    if all(verdicts):
        return "PASS", "all three originals carry the exact alt text", d
    return "FAIL", "alt text missing or reworded on " + str(verdicts.count(False)) + " of 3 originals", d


def equal_width(v):
    o = originals(v)
    if o is None:
        return None
    ws = [i["box"]["w"] for i in o]
    spread = (max(ws) - min(ws)) / max(ws)
    d = {"widths": [round(w, 1) for w in ws], "spread": round(spread, 4)}
    if spread <= EQUAL_W:
        return "PASS", "three originals have the same width", d
    if spread >= UNEQUAL_W:
        return "FAIL", "the originals differ in width", d
    return None


def ratio(images):
    if images is None:
        return None
    d = {"members": []}
    states = []
    for i in images:
        nw, nh = i["natural"]
        if not i["complete"] or nw <= 0 or nh <= 0:
            return None
        r = (i["box"]["w"] / i["box"]["h"]) / (nw / nh)
        d["members"].append({"src": i["src"], "box_over_natural_ratio": round(r, 4), "object_fit": i["object_fit"]})
        if abs(r - 1) <= RATIO_SAME:
            states.append("same")
        elif abs(r - 1) >= RATIO_OFF and i["object_fit"] in ("fill", "cover"):
            states.append("off")
        else:
            states.append("unsure")
    if all(s == "same" for s in states):
        return "PASS", "images shown at their natural aspect ratio", d
    if "off" in states:
        return "FAIL", "an image is stretched or cropped", d
    return None


def still(dyn):
    steps = dyn["steps"]
    d = {k: s["changed_share_vs_load"] for k, s in steps.items()}
    if steps["idle_2s"]["changed_share_vs_load"] >= MOVING_MIN:
        return "FAIL", "page changes while left idle for 2 s", d
    if steps["idle_2s"]["changed_share_vs_load"] <= STILL_MAX:
        return "PASS", "screenshots identical after 2 s idle", d
    return None


def no_interaction(dyn):
    steps = dyn["steps"]
    d = {k: s["changed_share_vs_load"] for k, s in steps.items()}
    d["navigated_after_click"] = dyn["navigated_after_click"]
    d["points"] = dyn["points"]
    if dyn["navigated_after_click"]:
        return "FAIL", "clicking an image navigates or opens a page", d
    if steps["idle_2s"]["changed_share_vs_load"] > STILL_MAX:
        return None      # the page already changes by itself (DR-01.C1); hover/click effects cannot be separated
    for key, label in (("hover", "with the pointer over the images"), ("click", "after clicking the images")):
        if steps[key]["changed_share_vs_load"] >= MOVING_MIN:
            return "FAIL", "page changes " + label, d
    if all(steps[k]["changed_share_vs_load"] <= STILL_MAX for k in ("hover", "click")):
        return "PASS", "screenshots identical with hover and after clicks", d
    return None


def decide_row(eid, facts):
    try:
        if eid in ("DR-01.C1", "DR-01.C2"):
            if not facts.get("dynamic"):
                return None
            return still(facts["dynamic"]) if eid == "DR-01.C1" else no_interaction(facts["dynamic"])
        vs = facts["viewports"]
        if any(st not in vs for st in PROGRAM_STATES[eid]):
            return None
        if eid == "SR-01.C1":
            return background(vs["wide"])
        if eid == "SR-01.C10":
            return fixed_size(vs)
        if eid == "SR-01.C11":
            return v_scroll(vs["wide"])
        if eid == "SR-01.C13":
            return h_scroll(vs["narrow"])
        if eid == "SR-02.C3":
            return alt_text(vs["wide"])
        if eid == "SR-02.C4":
            return equal_width(vs["wide"])
        if eid == "SR-02.C5":
            return ratio(originals(vs["wide"]))
        if eid == "SR-03.C9":
            return ratio(posters(vs["wide"]))
    except Exception:
        return None   # probe shape surprise -> keep Judge route
    return None


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case248 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case248 proof source mismatch")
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
