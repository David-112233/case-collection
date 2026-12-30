"""Conservative case-270 program proofs before Light Judge.

Transform interface, J1 slot replacement and subprocess probe as in the earlier R02 cases. decide_row() returns
PASS/FAIL only when the measurement is certain; None keeps the row on its Judge route, and missing evidence never
becomes FAIL.

Decided here (probe case_page_facts.py: screenshot pixels, the button's rendered text and computed style):
- the 17 conditions the rules give to the program (scrolling, place and size of ornament and button, the button's words,
  pointing, clicking, timing, stillness);
- certain cases of some "program, then Judge" conditions: the page background, extra content, scaling, flat faces, the
  button's look in its three states, no wire frame at all, strength and tint of its lines, nothing else moving.
Everything that needs reading the solid form (which block, which colour in which cell, base, lettering, shadow, cells of
the wire frame) stays with the Judge. Geometry needs one clear ornament (`ok`). Thresholds come from the rule texts, with
a band left to the Judge where a text gives no limit. Written 2026-12-28 before any case-270 model output existed; GT
was used only to check that the probe measures what it should.
"""
from __future__ import annotations

import copy
import re

VERSION = "case270-program-proofs/1.0"
CASE_ID = "case-270"
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080},
             "narrow": {"width": 375, "height": 667}, "short": {"width": 1280, "height": 640}}
STILL_PX, MOVED_PX = 20, 200          # changed pixels: the same picture / a change that is there for certain
RULE_PROGRAM = {"SR-01.C4", "SR-02.C4", "SR-02.C5", "SR-02.C6", "SR-02.C7", "SR-09.C2", "SR-09.C3", "SR-09.C8", "SR-09.C14",
                "DR-01.C2", "DR-01.C3", "DR-01.C4", "DR-02.C4", "DR-02.C5", "DR-02.C6", "DR-04.C1", "DR-04.C2"}
CERTAIN_ONLY = {"SR-01.C1", "SR-01.C2", "SR-01.C3", "SR-02.C8", "SR-06.C11", "SR-09.C1", "SR-09.C4", "SR-09.C5", "SR-09.C9",
                "SR-09.C10", "SR-09.C11", "SR-09.C12", "SR-09.C13", "DR-01.C1", "DR-02.C1", "DR-02.C2", "DR-02.C3",
                "DR-03.C10", "DR-03.C11", "DR-04.C3"}
PROGRAM_IDS = RULE_PROGRAM | CERTAIN_ONLY
FAIL_ONLY = {"SR-02.C8", "DR-02.C1"}  # the program only proves failures there; a pass is the Judge's
SANS = {"sans-serif", "system-ui", "ui-sans-serif", "lato", "arial", "helvetica", "helvetica neue", "roboto", "inter", "segoe ui", "open sans",
        "noto sans", "verdana", "tahoma", "-apple-system", "blinkmacsystemfont", "pingfang sc", "microsoft yahei", "montserrat", "poppins"}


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
    work = Path(tempfile.mkdtemp(prefix="case270_px_"))
    request = {"html": packet["subject"]["output_path"], "viewports": VIEWPORTS,
               "environment": {"locale": "zh-CN", "timezone_id": "America/New_York"}}
    (work / "request.json").write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
    script = Path(__file__).resolve().parent / "case_page_facts.py"
    try:
        subprocess.run([sys.executable, "-I", str(script), str(work / "request.json"), str(work / "facts.json")],
                       check=True, timeout=400, capture_output=True)
        facts = json.loads((work / "facts.json").read_text(encoding="utf-8"))
        facts["work_dir"] = str(work)
        return facts
    except Exception:
        return None


def verdict(ok, good, bad, d):
    return None if ok is None else ("PASS", good, d) if ok else ("FAIL", bad, d)


def band(ok, no):
    """True when certainly right, False when certainly wrong, None in between."""
    return True if ok else False if no else None


def tone(c):
    return sum(c) / 3


def tint(c):
    return max(c) - min(c)


def rgb(text, under):
    """A computed colour laid over `under`; None for a notation other than rgb()/rgba()."""
    m = re.fullmatch(r"rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)", text or "")
    if not m:
        return None
    alpha = float(m.group(4)) if m.group(4) else 1.0
    return [round(float(m.group(i + 1)) * alpha + under[i] * (1 - alpha), 1) for i in range(3)]


def text_colour(b):
    return rgb(b["fill"], b["paint"]["colour"]) if b and b["source"] == "text" and b.get("paint") else None


# ---- page and ornament ----------------------------------------------------------------------------------------
def page_rows(eid, views):
    wide = views["wide"]
    s = wide["scene"]
    seen = {k: v for k, v in s["background"].items() if v}
    if eid == "SR-01.C4":
        d = {n: {"scroll": v["scroll"], "moved_px": v["moved"], "scrollbar_px": v["gutter"]} for n, v in views.items()}
        if any(abs(x) > 2 for v in views.values() for p in v["scroll"].values() for x in p) or any(max(v["gutter"]) > 0 for v in views.values()):
            return "FAIL", "the page scrolls or shows a scrollbar", d
        if all(m <= STILL_PX for v in views.values() for m in v["moved"].values()):
            return "PASS", "no scrollbar; wheel, End and arrow keys move nothing at the four sizes", d
        return None
    if eid == "SR-01.C1":
        if len(seen) < 6:
            return None
        light, strong = max(max(v) for v in seen.values()), max(tint(v) for v in seen.values())
        return verdict(band(light <= 85 and strong <= 45, max(tone(v) for v in seen.values()) >= 110), "very dark everywhere", "a light or medium background", {"samples": seen})
    if eid == "SR-01.C2":
        if len(seen) < 9:
            return None
        t = {k: tone(v) for k, v in seen.items()}
        rest = [v for k, v in t.items() if k != "bottom"]
        if max(t.values()) - min(t.values()) <= 1.5:
            return "FAIL", "one flat colour", {"tones": t}
        if "bottom" not in t:
            return None
        ordered = t["bottom"] >= max(rest) + 4 and all(k in t for k in ("bottom_left", "bottom_right", "top")) and t["bottom"] >= max(t["bottom_left"], t["bottom_right"], t["top"]) + 8
        return ("PASS", "brightest at the bottom middle, darker to the sides and the top, no band edges", {"tones": t}) if ordered and s["ok"] and s["edge_share"] >= 0.995 else None
    if eid == "SR-01.C3":
        words = [re.sub(r"\s", "", t).lower() for t in wide["texts"]]
        extra = "".join(words).replace("wireframe", "").replace("heart", "")
        d = {"texts": wide["texts"], "edge_share_of_ornament": s.get("edge_share")}
        return ("PASS", "nothing but the button and the ornament", d) if s["ok"] and s["edge_share"] >= 0.998 and not extra and wide["button"] else None
    if eid == "SR-06.C11":
        d = {"flat_share": wide["flat_share"]}
        return ("PASS", "the coloured faces are exact flat colours", d) if (wide["flat_share"] or 0) >= 0.9 else None
    return None


def size(s):
    b = s["box"]
    return b[2] - b[0], b[3] - b[1]


def placement(eid, views):
    s = {k: v["scene"] for k, v in views.items()}
    wide = s["wide"]
    if not wide["ok"] or any(wide["touches_edge"]):
        return None
    (x0, y0, x1, y1), (vw, vh) = wide["box"], wide["size"]
    W, H = size(wide)
    if eid == "SR-02.C4":
        off = {k: round(((s[k]["box"][0] + s[k]["box"][2]) / 2 - s[k]["size"][0] / 2) / s[k]["size"][0], 4) for k in ("wide", "xwide", "narrow") if s[k]["ok"]}
        worst = max(abs(v) for v in off.values())        # one size off the middle fails; passing needs all three measured
        return verdict(band(worst <= 0.06 and len(off) == 3, worst >= 0.14), "in the middle of the page width", "clearly to one side", {"offset_share": off})
    if eid == "SR-02.C5":
        top, low = y0, vh - y1
        return verdict(band(top - low >= 0.1 * vh, top <= low), "clearly more empty space above than below", "in the middle of the height or higher", {"above": top, "below": low})
    if eid == "SR-02.C6":
        q = H / vh                                   # the shadow's strip below the base is included: a few percent
        return verdict(band(0.36 <= q <= 0.7, q < 0.32 or q > 0.76), "about half of the page height", "under a third or over seven tenths of the page height", {"height_share_with_shadow": round(q, 3)})
    if eid == "SR-02.C7":
        if not s["xwide"]["ok"]:
            return None
        w2, h2 = size(s["xwide"]); q = max(abs(w2 / W - 1), abs(h2 / H - 1))
        return verdict(band(q <= 0.02, q >= 0.08), "same size at 1920x1080", "the ornament changes size at 1920x1080", {"1280": [W, H], "1920": [w2, h2]})
    if eid == "SR-02.C8":
        if "heart_box" not in wide or wide["heart_share"] < 0.9:
            return None
        hw, hh = (wide["heart_box"][i + 2] - wide["heart_box"][i] for i in (0, 1)); d = {"wide": [hw, hh]}
        for k in ("narrow", "short"):
            v = s[k]
            if "heart_box" not in v or v["heart_share"] < 0.9:
                return None
            d[k] = [round((v["heart_box"][2] - v["heart_box"][0]) / hw, 3), round((v["heart_box"][3] - v["heart_box"][1]) / hh, 3)] + [v["touches_edge"]]
        squeezed = any(abs(d[k][0] / d[k][1] - 1) >= 0.15 for k in ("narrow", "short"))
        cut = d["narrow"][2][0] and d["narrow"][2][2]          # wider than the narrow page
        return ("FAIL", "squeezed in one direction, or cut off by the page edges", d) if squeezed or cut else None
    return None


# ---- button ---------------------------------------------------------------------------------------------------
def button_rows(eid, views):
    b = views["wide"]["button"]
    if not b:
        return None
    x0, y0, x1, y1 = b["box"]
    w, h = x1 - x0, y1 - y0
    p, named = b.get("paint"), b["source"] == "text"
    d = {k: b[k] for k in ("box", "text", "text_box", "radius", "weight", "size", "family", "fill", "paint")}
    if eid == "SR-09.C1":
        return ("PASS", "one button", d) if named and b["painted"] and b["words"] == 1 else None
    if eid == "SR-09.C8":
        if not b["text"]:
            return None
        words = re.sub(r"^[^A-Za-z]+|[^A-Za-z]+$", "", b["text"])
        return verdict(words == "Wire frame", "the words are Wire frame", "other words, case or spacing", d) if named or not b["text"].isspace() else None
    if not b["painted"]:
        return None
    if eid == "SR-09.C2":
        return verdict(band(8 <= x0 <= 60 and 8 <= y0 <= 60 and abs(x0 - y0) <= 16, x0 + w / 2 > 640 or y0 + h / 2 > 300 or min(x0, y0) <= 1),
                       "upper left corner, a short and similar distance from both edges", "elsewhere, or right at the page edge", d)
    if eid == "SR-09.C3":
        q = w / h; d["ratio"] = round(q, 2)
        return verdict(band(3.5 <= q <= 7, q < 2.2 or q >= 9), "a wide rectangle, about 5 to 1", "nearly square, or 9 to 1 and more", d)
    if eid == "SR-09.C14":
        n = views["narrow"]["button"]
        if not n or not n["painted"]:
            return None
        q = max(abs((n["box"][2] - n["box"][0]) / w - 1), abs((n["box"][3] - n["box"][1]) / h - 1)); d["narrow_box"] = n["box"]
        return verdict(band(q <= 0.02, q >= 0.06), "same size at 375x667", "the button changes size at 375x667", d)
    if eid == "SR-09.C4":
        r = min(b["radius"], h / 2)
        return verdict(band(2 <= r <= 0.25 * h, r == 0 or r >= 0.47 * h), "small rounded corners", "square corners or half circles", d)
    if eid == "SR-09.C5":
        if not p:
            return None
        around = [v for k, v in views["wide"]["scene"]["background"].items() if k in ("top_left", "left", "top") and v]
        lift = tone(p["colour"]) - max((tone(v) for v in around), default=255); d["lighter_than_page"] = round(lift, 1)
        return verdict(band(p["spread"] <= 6 and tint(p["colour"]) <= 22 and tone(p["colour"]) <= 105 and lift >= 14, tone(p["colour"]) >= 175 or tint(p["colour"]) >= 80),
                       "an even dark grey, a little lighter than the page", "a light or coloured button", d)
    if not named:
        return None
    tx0, ty0, tx1, ty1 = b["text_box"]
    if eid == "SR-09.C9":
        dx, dy = (tx0 + tx1 - x0 - x1) / 2, (ty0 + ty1 - y0 - y1) / 2; d["offset"] = [round(dx, 1), round(dy, 1)]
        return verdict(band(abs(dx) <= 0.03 * w and abs(dy) <= 0.08 * h, abs(dx) >= 0.12 * w or abs(dy) >= 0.25 * h), "centred both ways", "clearly to one side", d)
    if eid == "SR-09.C10":
        q = b["size"] / h; d["font_to_height"] = round(q, 3)
        return verdict(band(q <= 0.5 and tx1 - tx0 <= 0.8 * w, q >= 0.8), "small text with room around it", "the text nearly fills the button", d)
    if eid == "SR-09.C11":
        return verdict(band(300 <= b["weight"] <= 500, b["weight"] >= 700), "regular weight", "bold", d)
    if eid == "SR-09.C12":
        names = [n.strip().strip("\"'").lower() for n in b["family"].split(",")]
        return ("PASS", "sans serif", d) if names[0] in SANS and names[-1] in SANS else None
    if eid == "SR-09.C13":
        c = text_colour(b)
        if not c:
            return None
        d["text_colour"] = c
        return verdict(band(tone(c) >= 150 and tint(c) <= 25, tone(c) <= 85 or tint(c) >= 90), "light grey white", "dark or coloured text", d)
    return None


# ---- pointing and clicking ------------------------------------------------------------------------------------
def pointing_rows(eid, p):
    a, b, c = p["default"], p["hover"], p["left"]
    if not a or not b or not c or not a["painted"]:
        return None
    if eid == "DR-01.C2":
        t, u = text_colour(a), text_colour(b)
        if not t or not u:
            return None
        d = {"default": a["fill"], "hover": b["fill"]}
        same = a["fill"] == b["fill"] or max(abs(x - y) for x, y in zip(t, u)) <= 8
        return verdict(band(same, max(abs(x - y) for x, y in zip(t, u)) >= 45), "the text keeps its colour", "the text changes colour", d)
    if eid == "DR-01.C3":
        d = {"changed_on_pointing_px": p["hover_px"], "left_after_leaving_px": p["left_px"]}
        return verdict(band(p["left_px"] <= STILL_PX, p["hover_px"] >= MOVED_PX and p["left_px"] >= 0.8 * p["hover_px"]), "as before once the pointer is away", "stays as pointed at", d)
    if not a.get("paint") or not b.get("paint"):
        return None
    x, y = a["paint"]["colour"], b["paint"]["colour"]; lift = tone(y) - tone(x); d = {"default": a["paint"], "hover": b["paint"]}
    if p["hover_px"] <= STILL_PX:
        return "FAIL", "pointing changes nothing", d
    return verdict(band(lift >= 8 and tint(y) <= 25, lift <= -4 or tint(y) >= 80), "a lighter grey", "darker, or a colour", d)


def immediate(parts, d):
    """Nothing in between: the first picture already equals the final one. A running finite animation of 0.1 s or more proves a gradual change."""
    result = []
    for name, f in parts:
        d[name] = {"changed": f["changed"], "running_animations": f["running"], "frames_ms_start_final": f["frames"]}
        if f["changed"] < 30:
            result.append(True)          # no change at all: charged where the change is judged, not here
            continue
        limit = max(30, 0.02 * f["changed"])
        between = [t for t, start, final in f["frames"][:-1] if start > limit and final > limit]
        eased = [r for r in f["running"] if r["duration"] >= 100 and not r["infinite"]]
        late = [t for t, start, final in f["frames"] if t >= 60 and final > limit]
        result.append(False if eased or len(between) >= 2 else True if not between and not late and not f["running"] else None)
    return False if False in result else None if None in result else True


def click_rows(eid, c):
    a, hover, on, later, w = c["default"], c["hover"], c["checked"], c["later"], c["wire"]
    shown = c["wire_with_pointer"]["px"]
    if eid == "DR-02.C1":
        return ("FAIL", "a click changes nothing outside the button", {"changed_px": [shown, w["px"]]}) if a and max(shown, w["px"]) <= STILL_PX else None
    if eid == "DR-02.C6":
        d = {k: c[k] for k in ("changed", "second_px", "restored_px")}
        if c["changed"] < MOVED_PX:
            return None
        return verdict(band(c["restored_px"] <= STILL_PX, c["restored_px"] >= 0.5 * c["changed"]), "the second click restores the first picture", "the second click does not restore the first picture", d)
    if eid == "DR-02.C5":
        d = {"wire_with_pointer_px": shown, "wire_after_leaving_px": w["px"], "outside_button_changed_px": c["left_outside_px"], "drift_px": c["drift_px"],
             "button": [x and x.get("paint") for x in (a, c.get("pressed"), on, later)]}
        if shown < MOVED_PX:
            return None
        if w["px"] <= STILL_PX:
            return "FAIL", "the wire frame disappears by itself", d
        paint = [x and x.get("paint") and x["paint"]["colour"] for x in (a, later)]
        if c["left_outside_px"] <= STILL_PX and c["drift_px"] <= STILL_PX and all(paint):
            moved = max(abs(x - y) for x, y in zip(*paint))
            pressed = [x and x.get("paint") and x["paint"]["colour"] for x in (c.get("pressed"), hover)]
            took = all(pressed) and max(abs(x - y) for x, y in zip(*pressed)) >= 20      # a click that never changed the button is DR-02.C2's fact
            return verdict(band(moved >= 20, moved <= 3 and took), "wire frame and pressed button stay after the pointer left", "the button goes back to its first look", d)
        return None
    if eid in ("DR-02.C2", "DR-02.C3"):
        if not a or not later or not a.get("paint") or not later.get("paint") or not hover or not hover.get("paint"):
            return None
        d = {"default": a["paint"], "hover": hover["paint"], "clicked": later["paint"], "text": [a["fill"], later["fill"]]}
        if eid == "DR-02.C2":
            x, y, z = a["paint"]["colour"], hover["paint"]["colour"], later["paint"]["colour"]
            return verdict(band(tone(z) >= max(tone(x), tone(y)) + 15 and 115 <= tone(z) <= 235 and tint(z) <= 25, abs(tone(z) - tone(x)) <= 2 and tint(z) <= tint(x) + 3 or tint(z) >= 80),
                           "a light grey, lighter than before", "no change, or a colour", d)
        t = text_colour(later)
        if not t:
            return None
        return verdict(band(tone(t) <= 40, tone(t) >= 150 or tint(t) >= 90), "black text", "still light, or a colour", d)
    if w["px"] < MOVED_PX or c["drift_px"] > STILL_PX:
        return None
    if eid == "DR-03.C10":
        if "added" not in w or w["darker_off_heart_px"] > 50:
            return None
        lift = tone(w["added"])
        return verdict(band(6 <= lift <= 70 and w["added_tint_p95"] <= 14 and w["tone"][1] <= 150, lift >= 170), "faint, colourless, see-through lines", "opaque bright lines", w)
    if eid == "DR-03.C11":
        return ("PASS", "the page between the lines keeps its exact colours", w) if w.get("untouched_share", 0) >= 0.25 and w["darker_off_heart_px"] <= 50 else None
    if eid == "DR-04.C3":
        p, q = c["scene_before"], c["scene_after"]
        if "heart_box" not in p or "heart_box" not in q or not p["ok"]:
            return None
        move = max(abs(x - y) for x, y in zip(p["heart_box"], q["heart_box"])); d = {"before": p["heart_box"], "after": q["heart_box"], "moved_px": move, "wire": w}
        x, y = p["heart_box"], q["heart_box"]
        around = y[0] <= x[0] + 3 and y[1] <= x[1] + 3 and y[2] >= x[2] - 3 and y[3] >= x[3] - 3      # coloured lines around the heart, not a moved heart
        if p["heart_share"] >= 0.98 and q["heart_share"] >= 0.98 and move >= 20 and not around:
            return "FAIL", "the heart moves or changes size", d
        lower = p["box"][3] == q["box"][3] and p["box"][0] == q["box"][0] and p["box"][2] == q["box"][2]      # base and shadow
        same = all((x is None) == (y is None) and (x is None or max(abs(i - j) for i, j in zip(x, y)) <= 1) for x, y in zip(p["background"].values(), q["background"].values()))
        return ("PASS", "heart, base and background keep place, size and colour; only lines are added", d) if move <= 3 and lower and same and w["darker_off_heart_px"] <= 50 and w["darker_px"] <= 0.05 * w["px"] else None
    return None


def decide_row(eid, facts):
    try:
        views, dyn = facts["viewports"], facts["dynamic"]
        outcome = None
        if eid.startswith("SR-01.") or eid == "SR-06.C11":
            outcome = page_rows(eid, views)
        elif eid.startswith("SR-02."):
            outcome = placement(eid, views)
        elif eid.startswith("SR-09."):
            outcome = button_rows(eid, views)
        elif eid == "DR-04.C1":
            d = dyn["idle"]; worst = max(d.values())
            outcome = verdict(band(worst <= STILL_PX, worst >= MOVED_PX), "identical after 2 s, without and with the wire frame", "the picture changes by itself", {"changed_px": d})
        elif max(dyn["idle"].values()) > STILL_PX and eid != "DR-02.C3":
            return None                         # a page that moves by itself: DR-04.C1's fact
        elif eid == "DR-04.C2":
            d = dyn["elsewhere"]; worst = max(d.values())
            outcome = verdict(band(worst <= STILL_PX, worst >= MOVED_PX), "pointing at and clicking heart, base and background change nothing", "the picture reacts to the pointer outside the button", {"changed_px": d})
        elif eid in ("DR-01.C4", "DR-02.C4"):
            d = {}
            ok = immediate(sorted(dyn["pointing_time" if eid == "DR-01.C4" else "click_time"].items()), d)
            outcome = verdict(ok, "every picture after the action already equals the final one", "it changes gradually", d)
        elif eid.startswith("DR-01."):
            outcome = pointing_rows(eid, dyn["pointing"])
        else:
            outcome = click_rows(eid, dyn["click"])
        return None if outcome and outcome[0] == "PASS" and eid in FAIL_ONLY else outcome
    except Exception:
        return None   # probe shape surprise or a group that could not run -> keep Judge route


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case270 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case270 proof source mismatch")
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
