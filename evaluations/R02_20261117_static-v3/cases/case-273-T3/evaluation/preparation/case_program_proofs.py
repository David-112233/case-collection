"""Conservative case-273 program proofs before Light Judge.

Transform interface and J1 slot replacement as in the earlier R02 cases; probe, thresholds and decisions are this
case's own. decide_row() returns PASS/FAIL only when the measurement is certain; None keeps the row on its Judge route,
and missing evidence never becomes FAIL.

Decided here (probe case_page_facts.py, pixels and real clicks only):
- the 11 conditions the rules give to the program: no scrolling, the scene's place and size, opening and closing at
  once, staying open, closing to the first picture, stillness, no hover change, no answer to blank clicks;
- certain cases of some "program, then Judge" conditions: pure black page, perspective, the ground's turn and near
  corner, scaling on small pages, ground line colour and widths, black cells and faces, body and lid line colour, all
  nine chests opening one by one, every clicking place, an unchanged body.
Shapes, proportions, frames, the raised lid and the inside stay with the Judge. Everything measured on the ground needs
a ground grid that was found with certainty (`ok`). Thresholds come from the rule texts, with a band left to the Judge
where a text gives no limit. Written 2026-12-28 before any case-273 model output existed; GT was used only to check
that the probe measures what it should.
"""
from __future__ import annotations

import copy

VERSION = "case273-program-proofs/1.1"
CASE_ID = "case-273"
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080},
             "narrow": {"width": 375, "height": 667}, "short": {"width": 1280, "height": 640}}
PARTS = (["views", "blank"], ["nine", "left", "idle"], ["spots", "near", "times", "pointing"])
STILL_PX, MOVED_PX = 20, 100          # changed pixels at 1280x900: one line moving a little already changes over 100
OPENED_PX = 800                       # an opened chest changes several thousand, the farthest about 4500 in the GT
RULE_PROGRAM = {"SR-01.C3", "SR-03.C1", "SR-03.C2", "SR-03.C3", "SR-03.C4", "DR-01.C3", "DR-01.C4", "DR-01.C5", "DR-05.C1", "DR-05.C2", "DR-05.C3"}
CERTAIN_ONLY = {"SR-01.C1", "SR-02.C2", "SR-02.C3", "SR-02.C4", "SR-03.C5", "SR-04.C4", "SR-04.C5", "SR-04.C6", "SR-06.C8", "SR-07.C2",
                "SR-08.C5", "DR-01.C1", "DR-01.C2", "DR-01.C6", "DR-02.C4"}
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


def probe(html):
    """Facts of one page: three probe processes at once, merged. Raises when a process fails."""
    import json, subprocess, sys, tempfile
    from pathlib import Path
    work = Path(tempfile.mkdtemp(prefix="case273_px_"))
    script = Path(__file__).resolve().parent / "case_page_facts.py"
    running = []
    for n, groups in enumerate(PARTS):
        request = {"html": str(html), "viewports": VIEWPORTS, "groups": groups, "environment": {"locale": "zh-CN", "timezone_id": "America/New_York"}}
        (work / f"request{n}.json").write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
        running.append(subprocess.Popen([sys.executable, "-I", str(script), str(work / f"request{n}.json"), str(work / f"facts{n}.json")],
                                        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE))
    facts = None
    try:
        for n, process in enumerate(running):
            _, error = process.communicate(timeout=300)
            if process.returncode:
                raise RuntimeError(error.decode("utf-8", "replace")[-400:])
            part = json.loads((work / f"facts{n}.json").read_text(encoding="utf-8"))
            if facts is None:
                facts = part
            else:
                for key in ("viewports", "detail", "dynamic", "gaps"):
                    facts[key].update(part[key])
    finally:
        for process in running:
            if process.poll() is None:
                process.kill()
    facts["work_dir"] = str(work)
    return facts


def _facts(packet):
    try:
        return probe(packet["subject"]["output_path"])
    except Exception:
        return None


def verdict(ok, good, bad, d):
    return None if ok is None else ("PASS", good, d) if ok else ("FAIL", bad, d)


def hue(c):
    import colorsys
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
    return h * 360, s, v


# ---- the still page -------------------------------------------------------------------------------------------
def background(s):
    d = {"border_colour": s["background"], "brightest_empty_pixel": s["background_max"]}
    if s["background_max"] is None:
        return None
    top = max(s["background"])
    return verdict(True if top <= 3 and s["background_max"] <= 3 else False if top >= 16 else None, "pure black everywhere outside the scene", "the page is not pure black", d)


def scrolling(views):
    d = {n: {"scroll": v["scroll"], "moved_px": v["moved"], "scrollbar_px": v["gutter"]} for n, v in views.items()}
    small = [n for n, v in views.items() if any(abs(x) > 2 for p in v["scroll"].values() for x in p) or max(v["gutter"]) > 0]
    if any(n in small for n in ("wide", "xwide")):
        return "FAIL", "the page scrolls or shows a scrollbar", d
    if small:
        return None                  # only on small pages: a scene that does not shrink belongs to SR-03.C5
    if all(m <= STILL_PX for v in views.values() for m in v["moved"].values()):
        return "PASS", "no scrollbar; wheel, End and arrow keys move nothing at the four sizes", d
    return None


def size(s):
    b = s["content_box"]
    return b[2] - b[0], b[3] - b[1]


def clean(s):
    """The scene was found and nothing of weight is drawn outside it, so the drawn box is the scene's box."""
    return s["ok"] and s["stray_px"] <= 0.005 * s["content_px"]


def placement(eid, s):
    wide, tall = s["wide"], s["xwide"]
    if not clean(wide):
        return None
    W, H = size(wide)
    b = wide["content_box"]
    if eid == "SR-03.C1":
        q = ((b[0] + b[2]) / 2 - wide["size"][0] / 2) / wide["size"][0]
        return verdict(True if abs(q) <= 0.09 else False if abs(q) >= 0.15 else None, "about in the middle from left to right", "far to one side", {"offset_share": round(q, 4), "box": b})
    if eid == "SR-03.C3":
        q = W / wide["size"][0]
        return verdict(True if 0.5 <= q <= 0.85 else False if q < 0.5 or q >= 0.95 else None, "about two thirds of the page width", "less than half of the page width, or nearly all of it", {"width_share": round(q, 3)})
    if eid in ("SR-03.C2", "SR-03.C4"):
        if not clean(tall):
            return None
        if eid == "SR-03.C2":
            q = {}
            for name, v in (("1280x900", wide), ("1920x1080", tall)):
                c = v["content_box"]; q[name] = round(((c[1] + c[3]) / 2 - v["size"][1] / 2) / v["size"][1], 4)
            worst = max(abs(x) for x in q.values())
            return verdict(True if worst <= 0.08 else False if worst >= 0.13 else None, "about in the middle from top to bottom at both sizes", "close to the top or the bottom of the page", {"offset_share": q})
        w2, h2 = size(tall); q = max(abs(w2 / W - 1), abs(h2 / H - 1)); d = {"1280x900": [W, H], "1920x1080": [w2, h2]}
        return verdict(True if q <= 0.02 else False if q >= 0.08 else None, "same size at 1920x1080", "the scene changes size at 1920x1080", d)
    d, results = {"1280x900": [W, H]}, []                      # SR-03.C5
    for name in ("narrow", "short"):
        v = s[name]
        if not v.get("content_box"):
            return None
        c, (pw, ph) = v["content_box"], v["size"]
        w2, h2 = size(v); a, e = w2 / W, h2 / H
        cut = c[0] <= 1 or c[1] <= 1 or c[2] >= pw - 1 or c[3] >= ph - 1
        d[name] = {"size": [w2, h2], "scale": [round(a, 3), round(e, 3)], "cut_by_the_page": cut}
        results.append(False if cut or abs(a / e - 1) >= 0.15 else True if v["ok"] and clean(v) and abs(a / e - 1) <= 0.04 and a <= 0.95 else None)
    return verdict(False if False in results else None if None in results else True, "smaller in proportion and complete on both small pages", "cut off, or squeezed in one direction", d)


def view(eid, s):
    if not s["ok"]:
        return None
    near, right, far, left = s["ground"]["corners"]
    d = {"near_right_far_left": s["ground"]["corners"]}
    if eid == "SR-02.C2":
        q = s["near_to_far"]; d["nearest_to_farthest_scale"] = q
        return verdict(True if 1.5 <= q <= 2.8 else False if q <= 1.25 or q >= 4 else None, "the nearest place is seen about twice as large as the farthest", "near and far look the same, or differ over four times", d)
    if eid == "SR-02.C3":
        import math
        tilt = [math.degrees(math.atan2(near[1] - p[1], abs(near[0] - p[0]))) for p in (left, right)]; d["edge_angles"] = [round(t, 1) for t in tilt]
        return verdict(True if min(tilt) >= 10 and left[0] < near[0] < right[0] else False if min(tilt) <= 2 else None, "one corner points at the viewer, two are left and right", "one edge of the ground faces the viewer", d)
    q = (near[0] - left[0]) / (right[0] - left[0]); d["near_corner_share"] = round(q, 3)
    return verdict(True if 0.57 <= q <= 0.92 else False if q <= 0.5 else None, "the near corner is right of the middle", "the near corner is in the middle or to the left", d)


def ground_lines(eid, s, detail):
    if not s["ok"]:
        return None
    if eid == "SR-04.C6":
        t = s.get("cell_tone")
        return verdict(True if t["p99"] <= 4 and max(s["background"]) <= 4 else False if t["median"] - max(s["background"]) >= 20 else None, "the visible cell areas are as black as the page", "the cells are filled", t) if t else None
    if eid == "SR-04.C4":
        colours = detail.get("ground_line_colours")
        if not colours or colours[0][1] < 0.55:
            return None
        h, sat, v = hue(colours[0][0]); d = {"colours": colours, "hue": round(h, 1)}
        return verdict(True if 85 <= h <= 125 and v >= 0.85 and sat >= 0.45 else False if h <= 62 or h >= 160 or v <= 0.5 else None, "bright green, a little yellow", "not bright green", d)
    a, b = detail["outer_line_width"], detail["inner_line_width"]
    if min(a["samples"], b["samples"]) < 12:
        return None
    q = b["median"] / a["median"]; d = {"outer": a, "inner": b, "ratio": round(q, 2)}
    return verdict(True if 1.5 <= q <= 2.8 else False if q <= 1.12 else None, "the lines between the cells are about twice as wide as the outer ones", "the outer lines are as wide as the inner ones, or wider", d)


def chest_colours(eid, s, detail):
    if not s["ok"] or not detail:
        return None
    if eid == "SR-06.C8":
        d = {k: detail.get(k) for k in ("face_tone", "chest_palette", "chest_black_share", "chest_grey_share")}
        tones = [max(t) for t in d["face_tone"]]
        flat = d["chest_black_share"] + sum(n for c, n in d["chest_palette"] if max(c) > 4)
        if len(tones) == 2 and max(tones) <= 4 and d["chest_black_share"] >= 0.5 and flat >= 0.95 and d["chest_grey_share"] <= 0.02:
            return "PASS", "faces are plain black; only the lines have a colour", d
        return ("FAIL", "both outer faces of the body are filled with a colour", d) if len(tones) == 2 and min(tones) >= 24 else None
    part = detail["body" if eid == "SR-07.C2" else "lid"]
    colours = part["line_colours"]
    if not colours or colours[0][1] < 0.6 or not 0.02 <= part["line_share"] <= 0.6:
        return None
    h, sat, v = hue(colours[0][0]); d = {"colours": colours, "hue": round(h, 1)}
    if sat < 0.5 or v < 0.5:
        return None
    if eid == "SR-07.C2":
        return verdict(True if 246 <= h <= 268 else False if h <= 234 or 285 <= h <= 360 else None, "blue-violet lines", "the body's lines are not blue-violet", d)
    return verdict(True if 194 <= h <= 213 else False if h <= 178 or h >= 228 else None, "sky-blue lines", "the lid's lines are not sky blue", d)


# ---- clicking -------------------------------------------------------------------------------------------------
def immediate(parts, d):
    """Nothing in between: every early picture already equals the final one. Late first frames alone prove nothing."""
    result = []
    for name, f in parts:
        d[name] = {"changed": f["changed"], "running_animations": f["running"], "frames_ms_start_final": f["frames"]}
        if f["changed"] < 40:
            result.append(True)          # no change at all: charged where the change is judged, not here
            continue
        limit = max(30, 0.02 * f["changed"])
        between = [t for t, start, final in f["frames"][:-1] if start > limit and final > limit]
        eased = [r for r in f["running"] if r["duration"] > 50 and not r["infinite"]]
        late = [t for t, start, final in f["frames"] if t >= 60 and final > limit]
        result.append(False if len(between) >= 2 or (between and eased) else True if not between and not eased and not late else None)
    return False if False in result else None if None in result else True


def clicking(eid, ok, dyn):
    if eid in ("DR-01.C1", "DR-01.C6"):
        steps, d = dyn["nine"]["steps"], {"steps": dyn["nine"]["steps"], "clicks": dyn["nine"]["clicks"]}
        if not ok:
            return None
        opened = all(s["changed"] >= OPENED_PX for s in steps)
        own = all(s["elsewhere"] <= 0.03 * s["changed"] for s in steps)
        if eid == "DR-01.C1":
            if opened and own:
                return "PASS", "each of the nine clicks changes its own chest", d
            return ("FAIL", "no chest answers a click on its body or lid", d) if max(s["changed"] for s in steps) <= STILL_PX else None
        return ("PASS", "each click changes only its own chest; the others keep their state to the end", d) if opened and own else None
    if eid == "DR-01.C2":
        a, b = dyn["spots"]["to_closed"], dyn["spots"]["to_open"]
        d = {k: dyn["spots"][k] for k in ("to_closed", "to_open", "clicks")}
        right = b[0] >= OPENED_PX and max(a[2], a[4], b[3]) <= STILL_PX and min(a[1], a[3]) >= OPENED_PX
        return ("PASS", "body and lid open it, raised lid and body close it", d) if right else None
    if eid == "DR-01.C3":
        if max(dyn["idle"]["closed"], dyn["idle"]["open"]) > STILL_PX:
            return None                 # a page that moves by itself: DR-05.C1's fact
        d = {}
        return verdict(immediate([(k, dyn["times"][k]) for k in ("open", "close")], d), "every early picture already equals the final one", "pictures in between: the lid is seen moving", d)
    n = dyn["near"]
    if eid == "DR-01.C4":
        d = {k: n[k] for k in ("changed", "changed_later", "drift")}
        d["changed_right_after_the_click"] = at_once = n["clicks"][0][3]       # a chest may be closed again before `changed` is taken
        return verdict(True if n["changed_later"] >= OPENED_PX and n["drift"] <= STILL_PX else False if max(at_once, n["changed"]) >= OPENED_PX and n["changed_later"] <= STILL_PX else None,
                       "still open 2 s after the pointer left", "it closes by itself", d)
    if eid == "DR-01.C5":
        d = {k: n[k] for k in ("changed_later", "closed_changed", "restored_diff")}
        if n["changed_later"] < OPENED_PX or max(dyn["idle"]["closed"], dyn["idle"]["open"]) > STILL_PX:
            return None                 # did not stay open, or moves by itself (DR-05.C1's fact)
        return verdict(True if n["restored_diff"] <= STILL_PX else False if n["restored_diff"] >= MOVED_PX else None, "the second click brings back the first picture", "the second click does not bring back the first picture", d)
    d = {}                                                     # DR-02.C4
    for name in ("near", "left"):
        f = dyn[name]
        if not ok or f["changed"] < OPENED_PX or f.get("body_px", 0) < 2000 or f["body_drawn"] < 200:
            return None
        d[name] = {k: f[k] for k in ("body_px", "body_drawn", "body_changed")}
    return ("PASS", "front and end face are the same pixels before and after opening", d) if max(v["body_changed"] for v in d.values()) <= 5 else None


def stillness(eid, ok, dyn):
    if eid == "DR-05.C1":
        d = {k: dyn["idle"][k] for k in ("closed", "open")}
        good, bad = "identical after 2 s, closed and open", "the picture changes by itself"
    elif eid == "DR-05.C2":
        d = {k: dyn["pointing"][k] for k in ("body", "lid")}
        good, bad = "pointing at the chest changes nothing", "pointing at the chest changes the picture"
    else:
        d = {k: dyn["blank"][k] for k in ("ground", "background")}
        good, bad = "clicks on blank ground and on the background change nothing", "a click on blank ground or on the background changes the picture"
        if not ok or not dyn["blank"]["ground_point"]:
            return None
    if eid != "DR-05.C1" and max(dyn["idle"]["closed"], dyn["idle"]["open"]) > STILL_PX:
        return None                     # a page that moves by itself: DR-05.C1's fact
    worst = max(d.values())
    return verdict(True if worst <= STILL_PX else False if worst >= MOVED_PX else None, good, bad, {"changed_px": d})


def decide_row(eid, facts):
    try:
        views, dyn, detail = facts["viewports"], facts["dynamic"], facts["detail"]
        s = views["wide"]["scene"]
        if eid == "SR-01.C1":
            return background(s)
        if eid == "SR-01.C3":
            return scrolling(views)
        if eid.startswith("SR-02."):
            return view(eid, s)
        if eid.startswith("SR-03."):
            return placement(eid, {k: v["scene"] for k, v in views.items()})
        if eid.startswith("SR-04."):
            return ground_lines(eid, s, detail)
        if eid.startswith("SR-"):
            return chest_colours(eid, s, detail)
        if eid.startswith("DR-05."):
            return stillness(eid, s["ok"], dyn)
        return clicking(eid, s["ok"], dyn)
    except Exception:
        return None   # probe shape surprise or a group that could not run -> keep Judge route


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case273 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case273 proof source mismatch")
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
