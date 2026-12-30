"""Case-267 program proofs before Light Judge: closed and spread sandwich, bubble, shadow, pointer behaviour.

decide_row() answers PASS or FAIL only when the measurement is certain; None keeps the row on its Judge route, and
missing evidence never becomes FAIL. The rules give 19 conditions to the program alone and 50 to "program, then Judge";
the 45 conditions the rules give to the Judge are never decided here. Not measured at all and always sent to the Judge:
the wording (SR-03.C1), the crust line (SR-07.C10) and the seeds (DR-06.C9).

Every measurement has a range that certainly satisfies the rule text and a range that certainly does not; what lies
between goes to the Judge. The ranges (BANDS) come from the limits written in the rules ("less than a third", "over a
fifth", ...), widened towards the Judge. A layer is recognised by its colour, so a sandwich painted in other colours is
left to the Judge as a whole. Written 2026-12-28 before any case-267 model output existed; GT was used only to check
that the probe measures what it should.
"""
from __future__ import annotations

import copy

VERSION = "case267-program-proofs/1.0"
CASE_ID = "case-267"
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080}, "narrow": {"width": 375, "height": 667}}
STILL_PX, MOVED_PX, SPREAD_PX = 60, 400, 3000       # changed pixels at 1280x900 (a few stray shadow pixels are allowed by DR-01.C4)
RULE_PROGRAM = {"SR-01.C3", "SR-02.C3", "SR-02.C4", "SR-02.C6", "SR-03.C5", "SR-05.C1", "SR-05.C2", "SR-05.C3", "SR-05.C4", "SR-06.C8",
                "DR-01.C2", "DR-01.C3", "DR-01.C4", "DR-01.C5", "DR-02.C2", "DR-03.C2", "DR-04.C2", "DR-05.C9", "DR-06.C3"}
CERTAIN_ONLY = {"SR-01.C1", "SR-01.C2", "SR-02.C1", "SR-02.C2", "SR-02.C5", "SR-02.C7", "SR-02.C9", "SR-02.C10", "SR-03.C2", "SR-03.C4",
                "SR-04.C1", "SR-04.C2", "SR-04.C3", "SR-04.C4", "SR-04.C5", "SR-05.C5", "SR-06.C1", "SR-06.C4", "SR-06.C7",
                "SR-07.C1", "SR-07.C4", "SR-07.C5", "SR-07.C8", "SR-07.C9", "SR-07.C11", "SR-07.C12", "SR-07.C14", "SR-08.C2",
                "SR-09.C2", "SR-09.C3", "SR-09.C4", "SR-10.C2", "SR-10.C7", "SR-10.C8", "SR-10.C12", "DR-01.C1", "DR-02.C1", "DR-03.C1",
                "DR-04.C1", "DR-04.C3", "DR-05.C2", "DR-05.C6", "DR-05.C8", "DR-06.C2", "DR-06.C6", "DR-07.C1", "DR-07.C2"}
PROGRAM_IDS = RULE_PROGRAM | CERTAIN_ONLY
# (fails below, satisfied from, satisfied to, fails above); None = no certain failure on that side
BANDS = {
    "SR-02.C3": (-.45, -.05, .42, .6),        # bubble's lower edge below the sandwich's highest point, share of its height
    "SR-02.C4": (.19, .24, .46, .52),         # bubble width / sandwich width
    "SR-02.C6": (1.03, 1.18, 1.75, 2.05),     # bubble width / height
    "SR-03.C5": (.31, .36, .68, .86),         # writing width / bubble width
    "SR-04.C4": (.01, .05, .27, .37),         # shadow beyond the bread on the right / bread width
    "SR-05.C2": (.16, .18, .37, .41),         # sandwich width / page width
    "SR-05.C3": (.12, .14, .3, .345),         # sandwich height / page height
    "SR-07.C4": (.95, 1.35, 3.2, 4.3),        # front-left side / front-right side
    "SR-07.C5": (.03, .06, .17, .22),         # thickness / bread width
    "SR-09.C2": (.47, .56, .82, .95),         # tomato width / bread width
    "SR-10.C2": (.005, .03, .2, .28),           # cheese beyond the bread on the left / bread width
    "DR-03.C2": (1.35, 1.5, 2.8, 3.1),        # spread height / closed height
    "DR-05.C2": (.65, .85, 1.25, 1.5),        # cheese width / bread width
    "DR-05.C9": (.09, .12, .3, .35),          # largest hole / cheese width
    "DR-07.C1": (.65, .85, 1.2, 1.45),        # lettuce width / bread width
}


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
    work = Path(tempfile.mkdtemp(prefix="case267_px_"))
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


# ---- small helpers ----------------------------------------------------------------------------------------------
def say(ok, good, bad, d):
    return None if ok is None else ("PASS", good, d) if ok else ("FAIL", bad, d)


def band(eid, value, d, low_text="too small", high_text="too large"):
    a, b, c, e = BANDS[eid]
    d = dict(d, measured=round(value, 3), satisfied_range=[b, c], fails_outside=[a, e])
    if b <= value <= c:
        return "PASS", "within the range of the rule", d
    if a is not None and value < a:
        return "FAIL", low_text, d
    return ("FAIL", high_text, d) if e is not None and value > e else None


def hue(c):
    r, g, b = c; top, low = max(c), min(c); k = max(1, top - low)
    return 60 * ((g - b) / k % 6 if top == r else (b - r) / k + 2 if top == g else (r - g) / k + 4)


def sat(c):
    return max(c) - min(c)


def tone(c):
    return sum(c) / 3


def off(c, d):
    return max(abs(x - y) for x, y in zip(c, d))


def size(b):
    return b[2] - b[0], b[3] - b[1]


def clear(scene):
    """A sandwich recognised by its colours: every kind of layer is there, at a plausible size, in one stack."""
    b = scene.get("sandwich")
    return bool(b and size(b)[0] >= 60 and all(scene["layers"][k]["box"] for k in ("yellow", "red", "green", "tan")) and scene["unnamed_share"] <= .02)


def both_slices(rows):
    """One merged condition about two slices: satisfied when both are, not satisfied when either is certainly not."""
    bad = [r for r in rows if r and r[0] == "FAIL"]
    return bad[0] if bad else rows[0] if all(rows) else None


def spread_ok(look):
    """The spread sandwich is understood: two separate slices, and cheese, tomato, lettuce between them in this order."""
    s = look["spread"]
    if not clear(s) or not s.get("upper") or not s.get("lower"):
        return False
    y = [(s["layers"][k]["box"][1] + s["layers"][k]["box"][3]) / 2 for k in ("yellow", "red", "green")]
    top, foot = ((s[k]["box"][1] + s[k]["box"][3]) / 2 for k in ("upper", "lower"))
    return top < y[0] < y[1] < y[2] < foot


# ---- page, bubble -----------------------------------------------------------------------------------------------
def page_rows(eid, views):
    s = views["wide"]["scene"]
    if eid == "SR-01.C1":
        d = {"border_colour": s["background"], "largest_difference_elsewhere": s["background_off"]}
        if s["background_off"] is None:
            return None
        return say(True if min(s["background"]) >= 253 and s["background_off"] <= 8 else False if min(s["background"]) <= 235 else None, "even white", "the page is not white", d)
    if eid == "SR-01.C2":
        return ("PASS", "nothing but the bubble, the sandwich and its shadow", {"other_px": s["other_px"]}) if s["bubbles"] <= 1 and s["other_px"] <= 10 and s["sandwich"] else None
    d = {n: {"scroll": v["scroll"], "moved_px": v["moved"], "scrollbar_px": v["gutter"]} for n, v in views.items()}
    if any(abs(x) > 2 for v in views.values() for p in v["scroll"].values() for x in p) or any(max(v["gutter"]) > 0 for v in views.values()):
        return "FAIL", "the page scrolls or shows a scrollbar", d
    return ("PASS", "no scrollbar; wheel and keys move nothing at the three sizes", d) if max(m for v in views.values() for m in v["moved"].values()) <= STILL_PX else None


def bubble_rows(eid, s):
    b, w = s["bubble"], s["sandwich"]      # one body on the page beside the sandwich, and the sandwich
    if eid == "SR-02.C1":
        if b:
            return ("PASS", "one bubble with writing", {"box": b["box"]}) if b.get("writing") and b["oval_filled"] >= .95 else None
        return ("FAIL", "nothing but the sandwich on the page", {"other_px": s["other_px"]}) if s["bubbles"] == 0 and s["other_px"] <= 10 and w and s["grey_above_px"] <= 60 else None
    if not b:
        return None
    d = {"bubble": b["box"], "sandwich": w}; bw, bh = b["body"]
    if eid in ("SR-02.C2", "SR-02.C3", "SR-02.C4"):
        if not w or s["pieces"] > 1:
            return None
        W, H = size(w); cx, cy = b["body_centre"]
        left_above = b["box"][2] <= w[0] + .1 * W and cy < (w[1] + w[3]) / 2 - .15 * H
        if eid == "SR-02.C2":
            return say(True if left_above and w[0] - b["box"][2] >= 2 else False if cx >= (w[0] + w[2]) / 2 else None, "left of the sandwich and above its middle", "not on the left of the sandwich", d)
        if eid == "SR-02.C4":
            return band(eid, bw / W, d, "much narrower than a third", "wider than half the sandwich")
        return band(eid, (b["box"][3] - w[1]) / H, d, "the bubble floats far above the sandwich", "the bubble hangs down to the lower half") if cx < (w[0] + w[2]) / 2 else None
    if eid == "SR-02.C6":
        return band(eid, bw / bh, d, "round or upright", "over twice as wide as high") if b["oval_filled"] >= .95 else None
    if eid == "SR-02.C5":
        d.update(oval_filled=b["oval_filled"], outside_the_oval=b["tails"])
        return ("PASS", "fills an oval; only the small tail lies outside", d) if b["oval_filled"] >= .985 and sum(b["tails"]) <= .06 and len(b["tails"]) <= 2 else None
    if eid == "SR-02.C7":
        d["outside_the_oval"] = b["tails"]
        real = [t for t in b["tails"] if t >= .004]
        if b["oval_filled"] < .985:
            return None
        return ("PASS", "one small tail", d) if len(real) == 1 and real[0] <= .06 else ("FAIL", "a plain oval without a tail", d) if not b["tails"] else None
    c = b["colour"]; d["colour"] = c
    if eid == "SR-02.C9":
        if b["flat_share"] < .97:
            return None
        return say(True if sat(c) <= 6 and 212 <= tone(c) <= 245 else False if sat(c) >= 45 or tone(c) <= 130 or tone(c) >= 253 else None, "even light grey", "not light grey", d)
    if eid == "SR-02.C10":
        d.update(colour_change_at_the_edge=b["edge_colour_off"], grey_around=b["around_max"])
        return ("PASS", "one flat colour up to the edge and nothing around it", d) if b["edge_colour_off"] <= 3 and b["around_max"] <= 3 else None
    t = b.get("writing")
    if not t:
        return None
    x0, y0, x1, y1 = t["box"]; d["writing"] = t
    if eid == "SR-03.C2":
        dx, dy = abs((x0 + x1) / 2 - b["body_centre"][0]) / bw, abs((y0 + y1) / 2 - b["body_centre"][1]) / bh
        d["offset_share"] = [round(dx, 3), round(dy, 3)]
        return say(True if dx <= .05 and dy <= .1 else False if dx >= .15 or dy >= .25 else None, "centred", "clearly off the middle", d)
    if eid == "SR-03.C4":
        c = t["colour"]
        if sat(c) >= 14 and sat(c) <= 60 and 95 <= tone(c) <= 175 and (hue(c) <= 40 or hue(c) >= 345):
            return "PASS", "grey brown", d
        return ("FAIL", "black, plain grey or a bright colour", d) if tone(c) <= 45 or sat(c) >= 130 else None
    return band(eid, (x1 - x0) / bw, d, "narrower than a third of the bubble", "nearly fills the bubble")


# ---- closed sandwich --------------------------------------------------------------------------------------------
def place_rows(eid, views):
    s = {k: v["scene"] for k, v in views.items()}; w = s["wide"]["sandwich"]
    if not w or s["wide"]["pieces"] > 1:
        return None
    W, H = size(w); PW, PH = s["wide"]["size"]
    centre = lambda v: (((v["sandwich"][0] + v["sandwich"][2]) / 2 / v["size"][0] - .5), ((v["sandwich"][1] + v["sandwich"][3]) / 2 / v["size"][1] - .5))
    dx, dy = map(abs, centre(s["wide"])); d = {"sandwich": w}
    if eid == "SR-05.C1":
        d["offset_share"] = [round(dx, 3), round(dy, 3)]
        return say(True if dx <= .06 and dy <= .09 else False if dx >= .15 or dy >= .22 else None, "in the middle of the page", "clearly away from the middle", d)
    if eid == "SR-05.C2":
        return band(eid, W / PW, d, "under a sixth of the page width", "over two fifths of the page width")
    if eid == "SR-05.C3":
        return band(eid, H / PH, d, "under an eighth of the page height", "over a third of the page height")
    other = s["xwide" if eid == "SR-05.C4" else "narrow"]; v = other["sandwich"]
    if not v or not s["wide"]["bubble"]:
        return None
    if not other["bubble"]:
        gone = eid == "SR-05.C5" and size(v)[0] >= .97 * W and other["bubbles"] == 0 and other["other_px"] <= 10 and other["grey_above_px"] <= 60
        return ("FAIL", "the sandwich keeps its size and the bubble is off the page", dict(d, narrow=v)) if gone else None
    a, b = s["wide"]["bubble"], other["bubble"]
    ks, kb = size(v)[0] / W, b["body"][0] / a["body"][0]
    d.update(other_size=other["size"], sandwich_scale=round(ks, 3), bubble_scale=round(kb, 3), offset_share=[round(c, 3) for c in centre(other)])
    if eid == "SR-05.C4":
        if max(abs(ks - 1), abs(kb - 1)) >= .1:
            return "FAIL", "the size changes with the page", d
        ex, ey = map(abs, centre(other))
        if max(dx, dy) <= .09 and (ex >= .15 or ey >= .22):
            return "FAIL", "no longer in the middle at 1920x1080", d
        return ("PASS", "same size and still in the middle", d) if max(abs(ks - 1), abs(kb - 1)) <= .02 and ex <= .06 and ey <= .09 else None
    edge = any(q[0] <= 0 or q[2] >= other["size"][0] for q in (v, b["box"]))
    apart = [((b["body_centre"][i] - v[i]) / size(v)[i]) - ((a["body_centre"][i] - w[i]) / (W, H)[i]) for i in (0, 1)]
    d["shift_of_the_bubble"] = [round(x, 3) for x in apart]
    if edge:
        return "FAIL", "cut off by the edge of the page", d
    if ks < .9 and abs(kb / ks - 1) <= .05 and max(map(abs, apart)) <= .06:
        return "PASS", "both shrink alike and keep their places", d
    return ("FAIL", "bubble and sandwich do not shrink together", d) if abs(kb / ks - 1) >= .3 else None


def shadow_rows(eid, s):
    q = s.get("shadow")
    if not q or s["pieces"] > 1:
        return None
    if eid == "SR-04.C1" and (q["px"] <= 30 or q.get("touching") == 0 and q["below"] <= .01):
        return "FAIL", "nothing below the sandwich", {k: v for k, v in q.items() if k != "fades"}
    if q.get("touching", 0) < .3 and max(q.get(k, 0) for k in ("below", "left", "right")) <= .08:
        return None                              # no shadow below: SR-04.C1's fact
    if "right" not in q:
        return None
    d = {k: q[k] for k in ("right", "left", "below", "darkest", "colour_sat", "touching")}
    if eid == "SR-04.C1":
        return ("PASS", "grey right under the lower outline of the bread", d) if q["touching"] >= .8 and q["below"] >= .02 else None
    if eid in ("SR-04.C2", "SR-04.C4") and q["cut_by_the_page"]:
        return None
    if eid == "SR-04.C2":
        return say(True if q["right"] >= 1.8 * max(q["left"], .01) and q["below"] >= .03 else False if q["left"] >= q["right"] + .03 else None, "reaches down and to the right, hardly to the left", "leans to the left", d)
    if eid == "SR-04.C3":
        good = [f for f in q["fades"] if f[0] >= 8 and f[1] <= 3 and f[2] <= 14]
        d["columns_fading"] = [len(good), len(q["fades"])]
        return ("PASS", "fades out steadily below the bread", d) if len(q["fades"]) >= 12 and len(good) >= .85 * len(q["fades"]) else None
    if eid == "SR-04.C4":
        return band(eid, q["right"], d, "nothing on the right", "over a third of the bread width") if q["right"] > q["left"] else None
    return say(True if q["colour_sat"] <= 8 and q["darkest"] >= 140 else False if q["darkest"] <= 40 else None, "light grey", "nearly black", d)


def angles(look):
    """[upper slice closed - lower slice, upper slice spread - upper slice closed] in degrees, or None."""
    a, b, c = look["closed"].get("upper"), look["spread"].get("upper"), look["spread"].get("lower")
    if not a or not b or not c or max(x["rest_px"] for x in (a, b, c)) > 1.5:
        return None
    return a["angle"] - c["angle"], b["angle"] - a["angle"]


def bread_rows(eid, look):
    c, s = look["closed"], look["spread"]
    if eid == "SR-06.C1":
        d = {"pieces": c.get("pieces"), "sandwich": c["sandwich"]}
        if not c["sandwich"]:
            return ("FAIL", "nothing coloured on the page", d) if c["other_px"] <= 10 else None
        return ("PASS", "one closed stack with bread, cheese, tomato and lettuce", d) if clear(c) and c["pieces"] == 1 and spread_ok(look) and look["changed"] >= SPREAD_PX else None
    if not spread_ok(look):
        return None
    u, l = s["upper"], s["lower"]
    if eid == "SR-06.C4":
        return "PASS", "two slices of bread with cheese, tomato and lettuce between them, no other colour", {"layers": s["layers"], "unnamed_share": s["unnamed_share"]}
    if eid in ("SR-06.C7", "SR-06.C8"):
        q = angles(look)
        if not q:
            return None
        d = {"upper_against_lower_degrees": round(q[0], 2)}
        if eid == "SR-06.C7":
            return say(True if 1.5 <= q[0] <= 25 else False if q[0] <= .4 else None, "the upper slice leans down to the right", "parallel, or leaning the other way", d)
        return say(True if q[0] <= 11 else False if q[0] >= 17 else None, "a small angle", "over about 15 degrees", d) if q[0] > -2 else None
    d = {"upper": u, "lower": l}
    if eid == "SR-07.C1":
        k = u["width"] / l["width"]; d["width_ratio"] = round(k, 3)
        return ("FAIL", "the slices differ clearly in size", d) if not .82 <= k <= 1.22 else None
    sides = [x[k] for x in (u, l) for k in ("left_side", "right_side")]
    if not all(sides):
        return None
    if eid == "SR-07.C4":
        k = [x.get("split_share") for x in (u, l)]
        if not all(k) or not all(0 < x < 1 for x in k):
            return None
        both = [band(eid, x / (1 - x), dict(d, both=[round(x / (1 - x), 2) for x in k]), "the right side is as long or longer", "over four times as long") for x in k]
        return both_slices(both)
    if eid == "SR-07.C5":
        both = [band(eid, (x["left_side"]["height"]) / x["width"], d, "thin as paper", "over a fifth of the width") for x in (u, l)]
        return both_slices(both)
    face = u["left_side"]["above"]
    if eid == "SR-07.C8":
        if not face or not u["right_side"]["above"] or off(face, u["right_side"]["above"]) > 12:
            return None
        return say(True if 27 <= hue(face) <= 48 and 25 <= sat(face) <= 90 and tone(face) >= 200 else False if tone(face) <= 140 or tone(face) >= 252 else None, "light cream", "not light cream", dict(d, face=face))
    if eid == "SR-07.C9":
        q = c.get("back_edge")
        return say(True if q[0] - q[1] >= 4 else False if q[1] - q[0] >= 4 else None, "a little lighter along the rear edge", "darker along the rear edge than in the middle", {"rear_and_middle_blue": q}) if q else None
    left, right = u["left_side"]["colour"], u["right_side"]["colour"]
    if eid == "SR-07.C11":
        return say(True if 18 <= hue(left) <= 36 and 40 <= sat(left) <= 115 and tone(left) >= 180 else False if tone(left) <= 100 or sat(left) <= 8 else None, "light peach", "not light peach", dict(d, side=left))
    if eid == "SR-07.C12":
        k = [tone(x["left_side"]["colour"]) - tone(x["right_side"]["colour"]) for x in (u, l)]; d["left_minus_right"] = [round(x, 1) for x in k]
        faced = [off(x["right_side"]["above"] or x["right_side"]["colour"], x["right_side"]["colour"]) >= 8 for x in (u, l)]   # a face behind the side
        return say(True if all(3 <= x <= 40 for x in k) else False if any(f and x <= 0 for f, x in zip(faced, k)) else None, "the right side is a little darker", "the right side is as light or lighter", d)
    if eid == "SR-07.C14":
        faces = (u["right_side"]["above"] or face, l["right_side"]["above"] or l["left_side"]["above"])
        if not all(faces):
            return None
        pairs = [faces] + [(u[k]["colour"], l[k]["colour"]) for k in ("left_side", "right_side")]
        k = [tone(p) - tone(q) for p, q in pairs]; d["darker_by"] = [round(x, 1) for x in k]
        same = all(abs(hue(p) - hue(q)) <= 12 for p, q in pairs)
        return say(True if same and all(3 <= x <= 50 for x in k) else False if same and any(x <= .5 for x in k) or all(x <= .5 for x in k) else None, "every face of the lower slice is a little darker", "the lower slice is not darker", d)
    return None


def filling_rows(eid, look):
    c, s = look["closed"], look["spread"]
    if eid == "SR-10.C2":
        if not clear(c) or c["pieces"] > 1 or not spread_ok(look):
            return None
        left = min(c["upper"]["box"][0], s["lower"]["box"][0]) if c.get("upper") else None
        return band(eid, (left - c["layers"]["yellow"]["box"][0]) / s["lower"]["width"], {"bread_left": left, "cheese": c["layers"]["yellow"]["box"]}, "the cheese does not reach beyond the bread", "over a quarter of the bread width") if left else None
    if eid == "SR-10.C8":
        q = c.get("cheese_shadow")
        if not q or len(q) < 7:
            return None
        rise = q[-1][1] - q[0][1]; steps = [b[1] - a[1] for a, b in zip(q, q[1:])]
        d = {"tone_by_distance": q}
        return say(True if rise >= 8 and min(steps) >= -1.5 and max(steps) <= .55 * rise else False if abs(rise) <= 1 and max(map(abs, steps)) <= 1 else None, "darker next to the bread, fading out", "no shadow on the cheese", d)
    if eid == "SR-10.C12":
        q = c.get("holes") or []
        k = q[0]["colour"] if len(q) == 1 else None
        return ("PASS", "the red of the tomato shows through", {"hole": q[0]}) if k and (hue(k) <= 12 or hue(k) >= 348) and sat(k) >= 110 else None
    if not spread_ok(look):
        return None
    W = (s["upper"]["width"] + s["lower"]["width"]) / 2; layer = s["layers"]; t = s.get("tomato"); cheese = s.get("cheese_tones")
    if eid in ("DR-05.C2", "SR-09.C2", "DR-07.C1"):
        name = {"DR-05.C2": "yellow", "SR-09.C2": "red", "DR-07.C1": "green"}[eid]
        return band(eid, size(layer[name]["box"])[0] / W, {"layer": layer[name]["box"], "bread_width": round(W, 1)}, "much narrower", "much wider")
    if eid == "SR-08.C2":
        k = s["lettuce"] and s["lettuce"]["colour"]
        return ("PASS", "light green", {"colour": k}) if k and 95 <= hue(k) <= 140 and tone(k) >= 135 and max(k) >= 175 and sat(k) >= 40 else None
    if eid == "SR-10.C7":
        k = cheese and cheese["colour"]
        return ("PASS", "even bright yellow", cheese) if k and 45 <= hue(k) <= 58 and sat(k) >= 120 and max(k) >= 235 and cheese["spread"] <= 6 else None
    if eid in ("SR-09.C3", "DR-06.C6"):
        if not t or not all(t["ring"]):
            return None
        ring = t["ring"][0]
        if eid == "SR-09.C3":
            good = all((hue(k) <= 9 or hue(k) >= 351) and sat(k) >= 140 and max(k) >= 225 for k in t["ring"])
            return ("PASS", "bright red ring", t) if good and all(r and r["above"] and off(r["above"], ring) <= 20 for r in s["rim"] or [None]) and all(r["above"] and off(r["above"], ring) <= 20 for r in c.get("rim") or []) else None
        if not t["middle"] or not all(t["between"]):
            return None
        return ("PASS", "the heart has the colour of the ring and is brighter than the red around it", t) if off(t["middle"], ring) <= 12 and all(tone(t["middle"]) - tone(k) >= 8 for k in t["between"]) else None
    if eid == "SR-09.C4":
        rims = [r for x in (c, s) for r in (x.get("rim") or [None])]
        if not all(rims) or not all(r["above"] for r in rims):
            return None
        good = all(r["height"] >= 3 and sat(r["colour"]) >= 85 and tone(r["above"]) - tone(r["colour"]) >= 12 for r in rims)
        return ("PASS", "a dark red band below the front edge in both states", {"closed": c["rim"], "spread": s["rim"]}) if good else None
    if eid in ("DR-06.C2", "DR-06.C3"):
        if not t or max(t["covered"][:2]) > .3 or t["covered"][2] > .7:
            return None                          # too much of it lies under the cheese to measure its lean
        k = t["tilt"]
        if eid == "DR-06.C2":
            return say(True if 2.5 <= k <= 45 else False if k <= .3 else None, "leans down to the right", "level, or leaning the other way", {"degrees": k})
        return say(True if abs(k) <= 15 else False if abs(k) >= 23 else None, "a small lean", "over about 20 degrees", {"degrees": k})
    if eid == "DR-07.C2":
        k = s["lettuce"]
        if k and max(k["covered"][:2]) > .3:
            return None
        return say(True if k["rise"] >= .04 else False if k["rise"] <= -.03 and k["tilt"] >= 2 else None, "the right end lies higher", "the right end lies lower", k) if k else None
    q = s.get("holes") or []
    if not q or not cheese:
        return None
    if eid == "DR-05.C6":
        return ("PASS", "white shows through the holes", {"holes": q}) if all(min(h["colour"]) >= 245 for h in q if h["px"] >= 25) and q[0]["px"] >= 25 else None
    if eid == "DR-05.C8":
        if len(q) < 2 or q[0]["width_share"] < 1.2 * max(h["width_share"] for h in q[1:]):
            return None
        return say(True if .5 <= q[0]["centre_share"] <= .75 else False if q[0]["centre_share"] <= .4 else None, "the largest hole lies a little right of the middle", "the largest hole lies on the left", {"holes": q})
    y = layer["yellow"]["box"]; hidden = s["upper"]["box"][3] - y[1] > .35 * size(y)[1]      # the bread may cover the largest hole
    if hidden and q[0]["width_share"] < BANDS[eid][0]:
        return None
    return band(eid, q[0]["width_share"], {"largest_hole": q[0]}, "under a tenth of the cheese width", "over a third of the cheese width")


# ---- pointer ----------------------------------------------------------------------------------------------------
def immediate(parts, d):
    """Nothing in between: every early picture already equals the final one. Late first frames alone prove nothing."""
    result = []
    for name, f in parts:
        d[name] = {"changed": f["changed"], "running_animations": f["running"], "frames_ms_start_final": f["frames"]}
        if f["changed"] < STILL_PX:
            result.append(True); continue        # no change at all is charged where the change is judged
        limit = max(STILL_PX, .02 * f["changed"])
        between = [t for t, start, final in f["frames"][:-1] if start > limit and final > limit]
        eased = [r for r in f["running"] if r["duration"] > 50 and not r["infinite"]]
        late = [t for t, start, final in f["frames"] if t >= 60 and final > limit]
        result.append(False if len(between) >= 2 or (between and eased) else True if not between and not eased and not late else None)
    return False if False in result else None if None in result else True


def pointer_rows(eid, dyn):
    look, idle = dyn["look"], dyn["idle"]
    if eid == "DR-02.C2":
        return say(True if max(idle.values()) <= STILL_PX else False if idle["closed"] >= MOVED_PX else None, "nothing moves while the pointer rests", "the page moves by itself", {"changed_px": idle})
    if eid == "DR-01.C1":
        d = {"changed_px": look["changed"], "closed": look["closed"]["sandwich"], "spread": look["spread"]["sandwich"]}
        d["changed_at_any_time_px"] = max([dyn["hold"]["spread_px"], *dyn["hold"]["middle"], *dyn["rounds"]["on"]] + [start for _, start, _ in dyn["timing"]["on"]["frames"]])
        if max(look["changed"], d["changed_at_any_time_px"]) <= STILL_PX:
            return "FAIL", "pointing at the sandwich changes nothing", d
        return ("PASS", "the layers move apart", d) if spread_ok(look) and look["closed"]["pieces"] == 1 and size(d["spread"])[1] >= 1.4 * size(d["closed"])[1] and .85 <= size(d["spread"])[0] / size(d["closed"])[0] <= 1.2 else None
    if eid in ("DR-01.C2", "DR-01.C3", "DR-01.C4", "DR-01.C5"):
        r = dyn["rounds"]
        if eid == "DR-01.C3" and idle["closed"] <= STILL_PX:
            open_ = [v >= SPREAD_PX for v in dyn["hold"]["middle"]]
            if sum(p != q for p, q in zip(open_, open_[1:])) >= 2:
                return "FAIL", "jumps between two pictures while the pointer stays in the middle", dyn["hold"]
            if dyn["hold"]["spread_px"] >= SPREAD_PX and all(open_[-3:]) and dyn["hold"]["last_against_closed"] <= STILL_PX:
                return "FAIL", "closes by itself while the pointer stays on it", dyn["hold"]
        if idle["closed"] > STILL_PX or min(r["on"][0], look["changed"]) < SPREAD_PX:
            return None                          # moving by itself, or never spreading: other conditions' facts
        if eid == "DR-01.C4":
            return say(True if max(r["left"]) <= STILL_PX else False if min(r["left"]) >= MOVED_PX else None, "the closed picture is back after leaving", "not the closed picture after leaving", r)
        lost = lambda values: sum(v >= SPREAD_PX for v in values)
        h = dyn["hold"]
        if eid == "DR-01.C5":
            if max(r["left"]) > STILL_PX or lost(h["middle"]) >= 2:
                return None                      # not restored, or jumping while the pointer rests: C4's and C3's facts
            return say(True if max(r["same_as_first"]) <= MOVED_PX else False if min(r["on"][1:]) <= STILL_PX else None, "spreads each of the three times", "does not spread again", r)
        if eid == "DR-01.C2":
            d = {}
            return say(immediate(sorted(dyn["timing"].items()), d), "every early picture already equals the final one", "pictures in between: it slides gradually", d)
        if idle["spread"] > STILL_PX:
            return None
        if max(h["middle"] + h["top"]) <= STILL_PX:
            return "PASS", "stays spread in the middle and on the raised top", h
        return ("FAIL", "falls back or jumps while the pointer stays on the sandwich", h) if lost(h["middle"]) >= 2 or lost(h["top"]) >= 2 else None
    if look["changed"] < SPREAD_PX or not spread_ok(look):
        return None
    c, s = look["closed"], look["spread"]
    if eid == "DR-02.C1":
        d = {k: look.get(k) for k in ("bubble_changed", "foot_changed", "shadow_changed")}
        if None in d.values():
            return None
        on_bread = all(abs(x["layers"]["tan"]["box"][3] - x["sandwich"][3]) <= 1 for x in (c, s))
        d["lowest_point_moved"] = round((s["sandwich"][3] - c["sandwich"][3]) / size(c["sandwich"])[1], 3) if on_bread else None
        moved = on_bread and abs(d["lowest_point_moved"]) >= .05
        return say(True if d["bubble_changed"] <= .005 and d["foot_changed"] <= .01 and d["shadow_changed"] <= .02 else False if d["bubble_changed"] >= .1 or moved else None,
                   "bubble, shadow and lower slice stay as they are", "the bubble or the lower slice changes", d)
    H = size(c["sandwich"])[1]
    if eid == "DR-03.C1":
        if not clear(c) or not c.get("upper"):
            return None
        # The visible part of a covered layer ends no lower than the layer itself, so a rise measured here is a real one.
        rise = {k: round((c["layers"][k]["box"][3] - s["layers"][k]["box"][3]) / H, 3) for k in ("yellow", "red", "green")}
        rise["upper"] = round((c["upper"]["box"][1] - s["upper"]["box"][1]) / H, 3)
        return ("PASS", "all four layers lie higher", {"rise_share_of_height": rise}) if min(rise.values()) >= .04 else ("FAIL", "a layer stays or sinks", {"rise_share_of_height": rise}) if rise["upper"] <= .01 else None
    if eid == "DR-03.C2":
        k = size(s["sandwich"])[1] / H
        return band(eid, k, {"closed": c["sandwich"], "spread": s["sandwich"]}, "under 1.4 times", "over three times") if c["sandwich"][1] - s["sandwich"][1] >= .1 * H else None
    if eid in ("DR-04.C1", "DR-04.C2"):
        q = angles(look)
        if not q:
            return None
        d = {"turned_degrees": round(q[1], 2)}
        if eid == "DR-04.C1":
            return say(True if -45 <= q[1] <= -2.5 else False if q[1] >= -.4 else None, "turned with the right end up", "not turned, or turned the other way", d)
        return say(True if abs(q[1]) <= 15 else False if abs(q[1]) >= 23 else None, "a small turn", "over about 20 degrees", d)
    if eid == "DR-04.C3":
        k = s.get("cheese_tones")
        return ("PASS", "the cheese is even, without a shadow", k) if k and k["spread"] <= 3 else None
    return None


def decide_row(eid, facts):
    try:
        views, dyn = facts["viewports"], facts["dynamic"]
        if eid.startswith("SR-01."):
            return page_rows(eid, views)
        if eid.startswith(("SR-02.", "SR-03.")):
            return bubble_rows(eid, dyn["look"]["closed"])
        if eid.startswith("SR-04."):
            return shadow_rows(eid, dyn["look"]["closed"])
        if eid.startswith("SR-05."):
            return place_rows(eid, views)
        if eid.startswith(("SR-06.", "SR-07.")):
            return bread_rows(eid, dyn["look"])
        if eid.startswith(("SR-", "DR-05.", "DR-06.", "DR-07.")):
            return filling_rows(eid, dyn["look"])
        return pointer_rows(eid, dyn)
    except Exception:
        return None   # probe shape surprise or a group that could not run -> keep Judge route


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case267 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case267 proof source mismatch")
    result = copy.deepcopy(rows)
    facts = _facts(packet)
    if facts is None:
        return result
    for row in result:
        eid = row["evidence_id"]
        outcome = decide_row(eid, facts) if eid in PROGRAM_IDS else None
        if outcome is None:
            continue
        verdict_, reason, details = outcome
        details = dict(details, probe_version=facts.get("version"), work_dir=facts.get("work_dir"))
        _replace(row, verdict_, reason, details, ["page_facts:" + eid])
    return result
