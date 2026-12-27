"""Conservative case-261 program proofs before Light Judge.

Transform interface, J1 slot replacement and subprocess probe as in the earlier R02 cases. decide_row() returns
PASS/FAIL only when the measurement is certain; None keeps the row on its Judge route, and missing evidence never
becomes FAIL.

Decided here (probe case_page_facts.py, pixels only):
- the 14 conditions the rules give to the program (scrolling, proportions, sizes, timing, stillness, restoring);
- certain cases of some "program, then Judge" conditions: pure black page, one round evenly red ball, flat greys of the
  walls, placement, arrow presence, place, stroke and colour, mirrored arrow, colours kept after the click.
Everything that needs reading the solid form (which step, which corner, the climb, the hollow, the belt) stays with
the Judge. All geometry needs one clear body on the background (`ok`); otherwise the row keeps its Judge route.
Thresholds come from the rule texts, with a band left to the Judge where a text gives no limit. Written 2026-12-27
before any case-261 model output existed; GT was used only to check that the probe measures what it should.
"""
from __future__ import annotations

import copy

VERSION = "case261-program-proofs/1.0"
CASE_ID = "case-261"
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080}, "narrow": {"width": 375, "height": 667}}
STILL_PX, MOVED_PX = 20, 100          # changed pixels at 1280x900: a belt line moving a little already changes over 100
SWITCHED_PX = 3000                    # a turned staircase changes far more than this
RULE_PROGRAM = {"SR-01.C3", "SR-04.C6", "SR-05.C6", "SR-08.C3", "SR-08.C4", "DR-01.C4", "DR-01.C7", "DR-01.C8", "DR-01.C15",
                "DR-02.C3", "DR-02.C4", "DR-02.C5", "DR-03.C1", "DR-04.C4"}
CERTAIN_ONLY = {"SR-01.C1", "SR-03.C1", "SR-03.C5", "SR-03.C6", "SR-03.C7", "SR-06.C5", "SR-06.C6", "SR-06.C7", "SR-08.C1", "SR-08.C2",
                "SR-08.C5", "DR-01.C1", "DR-01.C2", "DR-01.C3", "DR-01.C5", "DR-01.C6", "DR-01.C9", "DR-01.C13", "DR-01.C14",
                "DR-02.C1", "DR-04.C3", "DR-05.C10"}
PROGRAM_IDS = RULE_PROGRAM | CERTAIN_ONLY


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
    work = Path(tempfile.mkdtemp(prefix="case261_px_"))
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


def size(s):
    b = s["stairs_box"]
    return b[2] - b[0], b[3] - b[1]


def is_grey(c, spread=12):
    return max(c) - min(c) <= spread


def far(c, d):
    return max(abs(x - y) for x, y in zip(c, d))


def verdict(ok, good, bad, d):
    return None if ok is None else ("PASS", good, d) if ok else ("FAIL", bad, d)


# ---- default view ---------------------------------------------------------------------------------------------
def background(s):
    d = {"border_colour": s["background"], "brightest_empty_pixel": s["background_max"]}
    if s["background_max"] is None:
        return None
    top = max(s["background"])
    return verdict(True if top <= 3 and s["background_max"] <= 3 else False if top >= 16 else None, "pure black everywhere outside the staircase", "the page is not pure black", d)


def scrolling(views):
    d = {n: {"scroll": v["scroll"], "moved_px": v["moved"], "scrollbar_px": v["gutter"]} for n, v in views.items()}
    moved = any(abs(x) > 2 for v in views.values() for p in v["scroll"].values() for x in p) or any(max(v["gutter"]) > 0 for v in views.values())
    if moved:
        return "FAIL", "the page scrolls or shows a scrollbar", d
    if all(m <= STILL_PX for v in views.values() for m in v["moved"].values()):
        return "PASS", "no scrollbar; wheel, End and arrow keys move nothing at the three sizes", d
    return None


def ball_rows(eid, s):
    if eid == "SR-03.C1" and s["red_px"] < 30:
        return ("FAIL", "nothing red on the page", {"red_px": s["red_px"]})
    b = s.get("ball")
    if not b or b["area"] < 150:
        return None
    round_ = 0.95 <= b["fill"] <= 1.05 and 0.95 <= b["aspect"] <= 1.05
    d = {k: b.get(k) for k in ("box", "fill", "aspect", "others", "colour", "spread")}
    if eid == "SR-03.C1":
        box = s.get("stairs_box")
        on = box and box[0] <= b["centre"][0] <= box[2] and b["centre"][1] <= box[3]
        return ("PASS", "one red ball at the staircase", d) if round_ and not b["others"] and on and s["ok"] else None
    if eid == "SR-03.C5":
        if b["others"]:
            return None
        return ("PASS", "circular outline", d) if round_ else ("FAIL", "clearly not a circle", d) if not 0.8 <= b["aspect"] <= 1.25 else None
    c = b.get("colour")
    if not c:
        return None
    if eid == "SR-03.C6":
        return ("PASS", "red", d) if c[0] >= 160 and max(c[1], c[2]) <= 80 and abs(c[1] - c[2]) <= 30 else None
    return ("PASS", "one even red", d) if b["spread"] <= 3 else ("FAIL", "the red varies across the ball", d) if b["spread"] >= 25 else None


def wall_rows(eid, s):
    if not s["ok"]:
        return None
    left, right = (s["walls"].get(k) for k in ("left", "right"))
    if not left or not right or not left["on_stairs"] or not right["on_stairs"]:
        return None
    colours = [c for c, _ in s["palette"]]
    flat = len(colours) == 3 and sum(n for _, n in s["palette"]) >= 0.93
    known = flat and all(any(far(w["colour"], c) <= 8 for c in colours) for w in (left, right)) and far(left["colour"], right["colour"]) > 12
    d = {"left_wall": left, "right_wall": right, "palette": s["palette"]}
    if eid == "SR-06.C7":
        return ("PASS", "the staircase shows three flat colours only", d) if known else None
    wall, low, high, too_dark, too_light = (left, 105, 165, 70, 215) if eid == "SR-06.C5" else (right, 50, 105, 18, 150)
    c, tone = wall["colour"], sum(wall["colour"]) / 3
    if wall["spread"] > 25:
        return None
    if not is_grey(c, 40) or tone <= too_dark or tone >= too_light:
        return "FAIL", "the outer wall facing this way has the wrong colour", d
    return ("PASS", "every face of this direction has this grey (three flat colours in all)", d) if known and is_grey(c) and low <= tone <= high else None


def placement(eid, views):
    s = {k: v["scene"] for k, v in views.items()}
    wide = s["wide"]
    if not wide["ok"]:
        return None
    W, H = size(wide)
    if eid == "SR-04.C6":
        q = H / W
        return verdict(0.6 <= q <= 1.4, "height close to width", "much flatter or taller than wide", {"height_to_width": round(q, 3), "box": wide["stairs_box"]})
    if eid == "SR-05.C6":
        a, b = wide["left_edge"], wide["right_edge"]
        if not a or not b:
            return None
        q = a / b; d = {"left_edge": a, "right_edge": b, "ratio": round(q, 3)}
        return verdict(True if 0.5 <= q <= 0.85 else False if q >= 0.95 or q < 0.48 else None, "left edge about 0.7 of the right edge", "the two edges are as long as each other, or the left one is under half", d)
    if eid == "SR-08.C2":
        q = (wide["stairs_box"][1] + wide["stairs_box"][3]) / 2 / wide["size"][1]
        return verdict(True if 0.33 <= q <= 0.57 else False if q <= 0.22 or q >= 0.75 else None, "around the middle of the page height", "near the top or the bottom of the page", {"centre_share": round(q, 3)})
    if eid == "SR-08.C3":
        q = W / wide["size"][0]
        return verdict(1 / 7 <= q <= 0.4, "about a quarter of the page width", "much wider or narrower than a quarter of the page", {"width_share": round(q, 3)})
    if eid == "SR-08.C4":
        if not s["xwide"]["ok"]:
            return None
        w2, h2 = size(s["xwide"]); q = max(abs(w2 / W - 1), abs(h2 / H - 1)); d = {"1280": [W, H], "1920": [w2, h2]}
        return verdict(True if q <= 0.02 else False if q >= 0.08 else None, "same size at 1920x1080", "the staircase changes size at 1920x1080", d)
    if eid == "SR-08.C5":
        n = s["narrow"]
        if "stairs_box" not in n:
            return None
        w2, h2 = size(n); d = {"wide": [W, H], "narrow": [w2, h2], "touches_edge": n["touches_edge"]}
        if n["touches_edge"][0] or n["touches_edge"][2]:
            return "FAIL", "cut off by the page edge at 375x667", d
        if not n["ok"]:
            return None
        a, b = w2 / W, h2 / H; d["scale"] = [round(a, 3), round(b, 3)]
        return verdict(True if abs(a / b - 1) <= 0.05 and a <= 0.95 else False if abs(a / b - 1) >= 0.15 else None, "scaled down evenly and complete", "squeezed in one direction", d)
    if eid == "SR-08.C1":
        if not all(v["ok"] for v in s.values()):
            return None
        off = {k: round((v["front"][0] - v["size"][0] / 2) / v["size"][0], 4) for k, v in s.items()}; worst = max(abs(v) for v in off.values())
        return verdict(True if worst <= 0.03 else False if worst >= 0.1 else None, "the front edge stands in the middle of the page", "the front edge is far from the middle of the page", {"offset_share": off})
    return None


# ---- pointing -------------------------------------------------------------------------------------------------
def appeared(a):
    return bool(a) and a["px"] >= 30


def arrow_rows(eid, p):
    s, on, ball = p["scene"], p["stairs"], p["ball"]
    seen = appeared(on)
    if eid == "DR-01.C1":
        return ("PASS", "nothing but the staircase and the ball while the pointer is away", {"other_px": s["other_px"]}) if s["ok"] and s["other_px"] <= 20 else None
    if eid == "DR-01.C2":
        d = {"staircase_changed_px": p["stairs_changed"], "ball_changed_px": p["ball_changed"]}
        return ("FAIL", "pointing at the staircase or at the ball changes nothing", d) if min(p["stairs_changed"], p["ball_changed"]) <= STILL_PX else None
    if eid == "DR-01.C3":
        d = {"after_leaving_px": p["left_changed"], "arrow_px": [on["px"], ball["px"]]}
        if max(p["left_changed"]) <= STILL_PX:
            return "PASS", "the page is as before once the pointer is away", d
        return ("FAIL", "the arrow stays after the pointer left", d) if seen and min(p["left_changed"]) >= 0.8 * on["px"] else None
    if not seen or not s["ok"] or on["touches_stairs"]:
        return None
    b, W = on["box"], size(s)[0]
    w, h = b[2] - b[0], b[3] - b[1]
    d = {"arrow_box": b, "staircase_box": s["stairs_box"], "front_edge": s["front"]}
    if eid == "DR-01.C5":
        cx = (b[0] + b[2]) / 2; off = max(abs(cx - s["front"][0]), abs(cx - s["size"][0] / 2)) / W; below = b[1] >= s["stairs_box"][3] - 2
        d["offset_to_staircase_width"] = round(off, 3)
        return verdict(True if below and off <= 0.08 else False if off >= 0.35 or b[3] < s["stairs_box"][1] else None, "right below the front edge, in the middle of the page", "beside or above the staircase", d)
    if eid == "DR-01.C6":
        gap = b[1] - s["stairs_box"][3]; d["gap"] = gap
        return verdict(True if 2 <= gap <= h else False if gap >= 1.3 * h else None, "close below with a narrow gap", "farther away than its own height", d)
    if eid == "DR-01.C7":
        q = w / W; d["width_ratio"] = round(q, 3)
        return verdict(0.2 <= q <= 0.6, "a bit over a third of the staircase width", "far too narrow or too wide", d)
    if eid == "DR-01.C8":
        q = h / w; d["height_to_width"] = round(q, 3)
        return verdict(True if 0.2 <= q <= 0.6 else False if q >= 0.8 or q <= 0.1 else None, "flat and long", "as high as wide, or flat as a line", d)
    if eid == "DR-01.C9":
        if "stroke" not in on:
            return None
        q = on["stroke"] / w; d["stroke_ratio"] = round(q, 3)
        return verdict(True if 0.045 <= q <= 0.15 else False if q >= 0.2 or on["stroke"] <= 1.5 else None, "thick line, about a twelfth of the width", "hairline, or a fifth of the width or more", d)
    if eid == "DR-01.C13":
        if "colour" not in on:
            return None
        c, tone = on["colour"], sum(on["colour"]) / 3; d.update(colour=c, spread=on["spread"])
        if is_grey(c) and 80 <= tone <= 190 and on["spread"] <= 6:
            return "PASS", "even grey", d
        return ("FAIL", "not grey", d) if not is_grey(c, 45) or tone >= 240 or tone <= 30 else None
    return None


def immediate(parts, d):
    """Nothing in between: every early picture already equals the final one. Late first frames alone prove nothing."""
    result = []
    for name, f in parts:
        d[name] = {"changed": f["changed"], "running_animations": f["running"], "frames_ms_start_final": f["frames"]}
        if f["changed"] < 30:
            result.append(True)          # no change at all: charged where the change is judged, not here
            continue
        limit = max(30, 0.02 * f["changed"])
        between = [t for t, start, final in f["frames"][:-1] if start > limit and final > limit]
        eased = [r for r in f["running"] if r["duration"] > 50 and not r["infinite"]]
        late = [t for t, start, final in f["frames"] if t >= 60 and final > limit]
        result.append(False if len(between) >= 2 or (between and eased) else True if not between and not eased and not late else None)
    return False if False in result else None if None in result else True


# ---- switching ------------------------------------------------------------------------------------------------
def click_rows(eid, c):
    a, b, switched = c["before"], c["after"], c["changed_later"] >= SWITCHED_PX
    if eid == "DR-02.C4":
        d = {k: c[k] for k in ("changed", "changed_later", "changed_with_pointer", "drift")}
        if switched and c["drift"] <= STILL_PX:
            return "PASS", "the other view stays 2 s after the pointer left", d
        return ("FAIL", "the view turns back by itself", d) if c["changed_with_pointer"] >= SWITCHED_PX and c["changed_later"] <= STILL_PX else None
    if eid == "DR-02.C5":
        d = {k: c[k] for k in ("changed_later", "second_changed", "restored_diff")}
        if not switched:
            return None
        return verdict(True if c["restored_diff"] <= STILL_PX else False if c["restored_diff"] >= SWITCHED_PX else None, "the second click restores the first picture", "the second click does not restore the first picture", d)
    if eid in ("DR-01.C14", "DR-01.C15"):
        p, q = c["arrow_before"], c["arrow_after"]
        if not appeared(p) or not appeared(q) or not switched or p.get("touches_stairs") or q.get("touches_stairs") or "arrow_same" not in c:
            return None
        d = {"before": p, "after": q, "same_overlap": c["arrow_same"], "mirrored_overlap": c["arrow_mirrored"], "thirds_px": c["arrow_after_thirds"]}
        if eid == "DR-01.C14":
            if c["arrow_mirrored"] >= 0.85 and c["arrow_same"] <= 0.8 and c["arrow_after_thirds"][1] > 1.2 * c["arrow_after_thirds"][0]:
                return "PASS", "mirrored; the head is now on the right", d
            return ("FAIL", "the arrow keeps its direction", d) if c["arrow_same"] >= 0.95 and c["arrow_mirrored"] <= 0.85 else None
        if "colour" not in p or "colour" not in q:
            return None
        (x1, y1, x2, y2), (u1, v1, u2, v2) = p["box"], q["box"]
        w = x2 - x1
        move = max(abs(x1 + x2 - u1 - u2), abs(y1 + y2 - v1 - v2)) / 2
        scale = max(abs((u2 - u1) / w - 1), abs((v2 - v1) / (y2 - y1) - 1)); tint = far(p["colour"], q["colour"])
        d.update(moved_px=move, scale_difference=round(scale, 3), colour_difference=tint)
        return verdict(True if move <= 4 and scale <= 0.05 and tint <= 8 else False if move >= 0.15 * w or scale >= 0.15 or tint >= 40 else None, "same place, size and colour", "the turned arrow differs in place, size or colour", d)
    if not switched or not a["ok"] or not b["ok"]:
        return None
    if eid == "DR-04.C4":
        move = [round(b["front"][i] - a["front"][i], 1) for i in (0, 1)]; W = size(a)[0]; worst = max(map(abs, move))
        return verdict(True if worst <= 6 else False if worst >= 0.1 * W else None, "the front edge and its foot stay in place", "the staircase jumps", {"moved": move, "before": a["front"], "after": b["front"]})
    if eid == "DR-04.C3":
        if not a.get("ball", {}).get("colour") or not b.get("ball", {}).get("colour"):
            return None
        top = lambda s: max(s["palette"], key=lambda e: sum(e[0]), default=None)
        p, q = top(a), top(b)
        d = {"background": [a["background"], b["background"]], "ball": [a["ball"]["colour"], b["ball"]["colour"]], "lightest_flat_colour": [p, q]}
        if far(*d["background"]) >= 25 or far(*d["ball"]) >= 40:
            return "FAIL", "the background or the ball changes colour", d
        same = far(*d["background"]) <= 3 and far(*d["ball"]) <= 6 and p and q and far(p[0], q[0]) <= 4 and min(p[1], q[1]) >= 0.08 and min(p[0]) >= 240
        return ("PASS", "background, treads and ball keep their colours", d) if same else None
    if eid == "DR-05.C10":
        w = [s["walls"].get(k) for s in (a, b) for k in ("left", "right")]
        if not all(x and x["on_stairs"] and x["spread"] <= 25 and is_grey(x["colour"], 25) for x in w):
            return None
        l1, r1, l2, r2 = (sum(x["colour"]) / 3 for x in w); d = {"left_right_before": [l1, r1], "left_right_after": [l2, r2]}
        return verdict(True if l2 - r2 >= 15 else False if r2 - l2 >= 15 else None, "the wall facing left stays the lighter grey", "the two greys are swapped", d)
    return None


def decide_row(eid, facts):
    try:
        views, dyn = facts["viewports"], facts["dynamic"]
        s = views["wide"]["scene"]
        if eid == "SR-01.C1":
            return background(s)
        if eid == "SR-01.C3":
            return scrolling(views)
        if eid.startswith("SR-03."):
            return ball_rows(eid, s)
        if eid.startswith("SR-06."):
            return wall_rows(eid, s)
        if eid.startswith("SR-"):
            return placement(eid, views)
        if eid == "DR-03.C1":
            d = dyn["idle"]
            worst = max(d.values())
            return verdict(True if worst <= STILL_PX else False if worst >= MOVED_PX else None, "identical after 2 s in both views", "the picture changes by itself", {"changed_px": d})
        if eid in ("DR-01.C4", "DR-02.C3"):
            if max(dyn["idle"].values()) > STILL_PX:
                return None                     # a page that moves by itself: DR-03.C1's fact
            d = {}
            ok = immediate(sorted(dyn["pointing_time" if eid == "DR-01.C4" else "click_time"].items()), d)
            return verdict(ok, "every early picture already equals the final one", "pictures in between: it changes gradually", d)
        if eid == "DR-02.C1":
            d = {"click_staircase_px": dyn["click"]["changed_later"], "click_ball_px": dyn["click_ball"]["changed"]}
            return ("FAIL", "a click changes nothing", d) if min(d.values()) <= STILL_PX else None
        if eid.startswith("DR-01.") and eid not in ("DR-01.C14", "DR-01.C15"):
            return arrow_rows(eid, dyn["pointing"])
        return click_rows(eid, dyn["click"])
    except Exception:
        return None   # probe shape surprise or a group that could not run -> keep Judge route


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case261 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case261 proof source mismatch")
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
