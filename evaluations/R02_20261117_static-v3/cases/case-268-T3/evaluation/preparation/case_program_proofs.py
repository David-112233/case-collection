"""Conservative case-268 program proofs before Light Judge.

Transform interface, J1 slot replacement and subprocess probe as in the earlier R02 cases. decide_row() returns
PASS/FAIL only when the measurement is certain; None keeps the row on its Judge route, and missing evidence never
becomes FAIL.

Decided here (probe case_page_facts.py: pixels, the page's own text runs, real pointer and wheel input):
- the 22 conditions the rules give to the program;
- certain cases of some "program, then Judge" conditions: even light cyan page, near-black hint, coral envelope, no
  shadow around it, a click that does nothing, letter and hint with the same declared font and colour.
The fold, the lining, the rope, the bow and everything about the opened envelope's form stay with the Judge.
Measuring the envelope needs one clear rectangular body (`ok`); a FAIL about its size or place also needs a clean
border, because a soft shadow blurs the box. Limits come from the rule texts, with a band left to the Judge where a
text gives none. Written 2026-12-28 before any case-268 model output existed; GT was used only to check the probe.
"""
from __future__ import annotations

import copy
import difflib
import re

VERSION = "case268-program-proofs/1.0"
CASE_ID = "case-268"
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080}, "narrow": {"width": 375, "height": 667}}
HINT = "Click the envelope to open"
LETTER = ("I want to thank you for working on our marriage for 5 years. It is hard work. But its the best kind of work. "
          "And there is no one i would rather work with.")
STILL_PX, MOVED_PX = 20, 100          # changed pixels at 1280x900
SWITCHED_PX = 5000                    # opening or closing the envelope changes far more than this
RULE_PROGRAM = {"SR-01.C3", "SR-02.C1", "SR-02.C2", "SR-02.C3", "SR-02.C4", "SR-02.C5", "SR-02.C6", "SR-03.C1", "SR-03.C2", "SR-03.C3",
                "SR-03.C4", "SR-04.C2", "DR-01.C2", "DR-01.C3", "DR-01.C4", "DR-01.C5", "DR-01.C6", "DR-01.C7", "DR-02.C7", "DR-02.C9",
                "DR-05.C7", "DR-05.C14"}
CERTAIN_ONLY = {"SR-01.C1", "SR-03.C7", "SR-04.C5", "SR-04.C7", "DR-01.C1", "DR-05.C12", "DR-05.C13"}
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
    work = Path(tempfile.mkdtemp(prefix="case268_px_"))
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
    b = s["body"]
    return b[2] - b[0], b[3] - b[1]


def clean(s):
    """Nothing faint around the body, so its box is the envelope's own outline."""
    return s["ok"] and s["near_body_spread"] is not None and s["near_body_spread"] <= 3


def far(c, d):
    return max(abs(x - y) for x, y in zip(c, d))


def verdict(ok, good, bad, d):
    return None if ok is None else ("PASS", good, d) if ok else ("FAIL", bad, d)


def rgb(text):
    """Channels of an opaque computed colour, else None."""
    m = re.fullmatch(r"rgba?\(([\d.]+), ([\d.]+), ([\d.]+)(?:, ([\d.]+))?\)", text or "")
    return [float(v) for v in m.groups()[:3]] if m and float(m.group(4) or 1) >= 0.99 else None


# ---- closed envelope and hint ---------------------------------------------------------------------------------
def background(s):
    c, spread = s["background"], s.get("background_spread")
    d = {"border_colour": c, "largest_difference_away_from_content": spread}
    if spread is None:
        return None
    if min(c) >= 250 or max(c) <= 120:
        return "FAIL", "the page is white or dark", d
    cyan = c[0] + 12 <= min(c[1], c[2]) and abs(c[1] - c[2]) <= 14 and min(c) >= 170 and max(c) <= 252
    return ("PASS", "one even light cyan", d) if cyan and spread <= 3 else None


def scrolling(views):
    d, moved, still = {}, False, True
    for name, v in views.items():
        for state in ("closed", "open"):
            r = v[state]; d[name + "_" + state] = {"scroll": r["scroll"], "moved_px": r["moved"], "scrollbar_px": r["gutter"]}
            moved |= any(abs(x) > 2 for p in r["scroll"].values() for x in p) or max(r["gutter"]) > 0
            still &= all(m <= STILL_PX for m in r["moved"].values())
    if moved:
        return "FAIL", "the page scrolls or shows a scrollbar", d
    return ("PASS", "no scrollbar; wheel, End and arrow keys move nothing, closed and open, at the three sizes", d) if still else None


def placement(eid, views):
    s = {k: v["scene"] for k, v in views.items()}
    wide = s["wide"]
    if eid == "SR-02.C6":
        n = s["narrow"]
        if "edge" not in n:
            return None
        d = {"left_and_right_margin": [n["edge"][0], n["edge"][2]], "body": n["body"]}
        if min(d["left_and_right_margin"]) <= 0:
            return "FAIL", "the envelope reaches or crosses the edge of the screen", d
        return ("PASS", "a margin on both sides", d) if n["ok"] and min(d["left_and_right_margin"]) >= 6 else None
    if not wide["ok"]:
        return None
    W, H = size(wide)
    if eid == "SR-02.C2":
        q = (wide["body"][1] + wide["body"][3]) / 2 / wide["size"][1]
        return verdict(True if 0.33 <= q <= 0.57 else False if clean(wide) and (q <= 0.25 or q >= 0.72) else None, "around the middle of the page height", "near the top or the bottom of the page", {"centre_share": round(q, 3)})
    if eid == "SR-02.C4":
        q = W / wide["size"][0]; bad = q > 0.4 or q < 1 / 7
        return verdict(False if bad and clean(wide) else None if bad else True, "about a quarter of the page width", "over two fifths or under a seventh of the page width", {"width_share": round(q, 3)})
    if eid == "SR-04.C2":
        q = W / H
        return verdict(True if 0.95 <= q <= 1.05 else False if clean(wide) and (q >= 1.15 or q <= 0.87) else None, "square", "clearly longer one way", {"width_to_height": round(q, 3), "box": wide["body"]})
    hints = {k: v["hint"] for k, v in views.items()}
    if not all(v["ok"] for v in s.values()) or not all(hints.values()):
        return None
    if eid == "SR-02.C5":
        d = {k: {"envelope": size(s[k]), "hint_font_px": hints[k]["size"]} for k in s}
        worst = max(max(abs(size(s[k])[0] / W - 1), abs(size(s[k])[1] / H - 1), abs(hints[k]["size"] / hints["wide"]["size"] - 1)) for k in s)
        return verdict(True if worst <= 0.02 else False if worst >= 0.08 else None, "same sizes at the three viewports", "the envelope or the hint changes size with the page", d)
    if eid == "SR-02.C1":
        ink = {k: v["hint_ink"] for k, v in views.items()}
        if not all(ink.values()):
            return None
        off = {k: [round(((b[0] + b[2]) - s[k]["size"][0]) / 2, 1) for b in (s[k]["body"], ink[k])] for k in s}
        share = max(abs(x) / s[k]["size"][0] for k, v in off.items() for x in v)
        return verdict(True if share <= 0.025 else False if share >= 0.08 else None, "envelope and hint stand in the middle", "far from the middle of the page", {"offset_px_envelope_and_hint": off})
    return None


def hint_rows(eid, v, lost):
    s, hint, ink = v["scene"], v["hint"], v["hint_ink"]
    if eid == "SR-03.C1":
        text = v["text"].replace(LETTER, " "); d = {"visible_text": v["text"], "ink": ink}
        if hint and hint["exact"] and hint["whole"] and ink:
            return "PASS", "the words are on the page exactly", d
        if hint:
            return None                                  # spacing, capitals by style, or extra characters: the Judge looks
        if re.search(r"click|envelope|open", text, re.I):
            return "FAIL", "the words differ from the hint", d
        return ("FAIL", "no hint on the page", d) if s["ok"] and v["outside_px"] <= 30 and not text.strip() else None
    if not hint:
        return None
    if eid == "SR-03.C3":
        return verdict(True if hint["lines"] == 1 else False, "one line", "broken into several lines", {"lines": hint["lines"], "box": hint["box"]})
    if eid == "SR-03.C7":
        c = [rgb(x) for x in hint["colours"]]; drawn = v.get("hint_colour")
        if not all(c) or hint["alpha"] < 0.95:
            return None
        d = {"declared": hint["colours"], "drawn_strokes": drawn}
        if all(max(x) <= 75 and max(x) - min(x) <= 15 for x in c) and drawn and max(drawn) <= 120:
            return "PASS", "near-black grey", d
        return ("FAIL", "a light or coloured hint", d) if all(min(x) >= 150 or max(x) - min(x) >= 90 for x in c) else None
    if not s["ok"]:
        return None
    b, middle = s["body"], (hint["box"][1] + hint["box"][3]) / 2
    W, H = size(s); d = {"envelope": b, "hint_box": hint["box"], "hint_ink": ink}
    if eid == "SR-03.C2":
        if middle < b[3]:
            return "FAIL", "the hint is above, beside or on the envelope", d
        return ("PASS", "the hint is below the envelope", d) if ink and ink[1] >= b[3] + 4 else None
    if not ink:
        return None
    if eid == "SR-02.C3":
        gap = ink[1] - b[3] if middle > b[3] else b[1] - ink[3]; q = gap / H; d["gap_share"] = round(q, 3)
        return verdict(True if 0.08 <= q <= 0.42 else False if q > 0.5 or gap <= 1 else None, "about a fifth of the envelope's height away", "touching the envelope, or over half its height away", d)
    if eid == "SR-03.C4":
        if lost:
            return None                                  # the font did not load: the width is not the page's own
        q = (ink[2] - ink[0]) / W; d["width_ratio"] = round(q, 3)
        return verdict(True if 0.6 <= q <= 1 else False if clean(s) else None, "a little narrower than the envelope", "wider than the envelope, or under six tenths of it", d)
    return None


def closed_rows(eid, s):
    if not s["ok"]:
        return None
    if eid == "SR-04.C5":
        c = s["colour"]; d = {"main_colour": c, "share": s["colour_share"]}
        coral = 212 <= c[0] <= 250 and 125 <= c[1] <= 178 and 112 <= c[2] <= 172 and -3 <= c[1] - c[2] <= 30
        return ("PASS", "light coral", d) if coral and s["colour_share"] >= 0.4 else None
    d = {"faintest_ring_p90": s["near_body_spread"], "largest": s["near_body_max"]}
    return ("PASS", "the page is untouched right around the envelope", d) if s["near_body_max"] is not None and s["near_body_max"] <= 3 else None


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


# ---- clicking -------------------------------------------------------------------------------------------------
def click_rows(eid, dyn):
    if eid == "DR-01.C1":
        d = {"click_low_on_the_envelope_px": dyn["opened"]["changed_later"], "click_on_the_flap_px": dyn["flap"]["changed"], "same_click_with_pointer_px": dyn["click_time"]["open"]["changed"]}
        return ("FAIL", "a click on this part changes nothing", d) if min(dyn["flap"]["changed"], max(dyn["click_time"]["open"]["changed"], dyn["opened"]["changed_later"])) <= STILL_PX else None
    if eid in ("DR-01.C2", "DR-01.C5") and max(dyn["idle"].values()) > STILL_PX:
        return None                                      # the picture changes without any click
    if eid == "DR-01.C2":
        d = dyn["outside"]; closed = [d["hint"], d["blank"]]; blanks = [d["blank_left"], d["blank_right"], d["blank_above"]]
        opened = d["opened"] >= SWITCHED_PX
        if max(closed) >= SWITCHED_PX or opened and max(blanks) >= SWITCHED_PX:
            return "FAIL", "a click outside the envelope opens or closes it", d
        return ("PASS", "clicks on the hint and on blank places change nothing", d) if opened and max(closed + blanks) <= STILL_PX else None
    if eid == "DR-01.C4":
        d = dict({k: dyn["opened"][k] for k in ("changed", "changed_later", "drift")}, with_pointer=dyn["click_time"]["open"]["changed"])
        if d["changed_later"] >= SWITCHED_PX and d["drift"] <= STILL_PX:
            return "PASS", "still open after the pointer left", d
        return ("FAIL", "closes by itself", d) if d["with_pointer"] >= SWITCHED_PX and d["changed_later"] <= STILL_PX else None
    if eid == "DR-01.C5":
        parts = {k: dyn[k] for k in ("closing", "closing_by_letter")}
        if min(p["opened"] for p in parts.values()) < SWITCHED_PX:
            return None
        diffs = [p["restored_diff"] for p in parts.values()]
        return verdict(True if max(diffs) <= STILL_PX else False if max(diffs) >= 400 else None, "a second click on the envelope or on the letter restores the first picture", "a second click does not restore the first picture", parts)
    if eid == "DR-01.C6":
        worst = max(dyn["idle"].values())
        return verdict(True if worst <= STILL_PX else False if worst >= MOVED_PX else None, "identical after 2 s, closed and open", "the picture changes by itself", {"changed_px": dyn["idle"]})
    if max(dyn["idle"].values()) > STILL_PX:
        return None                                      # a page that moves by itself: DR-01.C6's fact
    if eid == "DR-01.C7":
        q = dyn["hover"]["changed"]
        return verdict(True if q <= STILL_PX else False if q >= MOVED_PX else None, "pointing at the envelope changes nothing", "the picture changes under the pointer", {"changed_px": q})
    d = {}
    ok = immediate(sorted(dyn["click_time"].items()), d)
    return verdict(ok, "every early picture already equals the final one", "pictures in between: it changes gradually", d)


# ---- opened envelope ------------------------------------------------------------------------------------------
def open_rows(eid, wide, o, lost):
    if o["changed_later"] < SWITCHED_PX:
        return None                                      # not open: nothing to say about the opened envelope
    a, b, hint, letter = o["before"], o["after"], wide["hint"], o["letter"]
    if eid == "DR-02.C7":
        off = far(a["background"], b["background"]); d = {"before": a["background"], "after": b["background"], "spread": [a.get("background_spread"), b.get("background_spread")]}
        if None in d["spread"]:
            return None
        return verdict(True if off <= 2 and max(d["spread"]) <= 3 else False if off >= 12 else None, "the same background", "the background changes", d)
    if eid == "DR-02.C9":
        if not hint or not wide["hint_ink"]:
            return None
        rest = o["plain"].replace(LETTER, " "); d = {"hint_pixels_after_opening": o["hint_drawn_px"], "other_text": rest.strip()}
        if o["hint_drawn_px"] >= 100:
            return "FAIL", "the hint is still visible", d
        return ("PASS", "the hint is gone", d) if o["hint_drawn_px"] <= 5 and (o["hint"] or not re.search(r"click|envelope", rest, re.I)) else None
    if eid == "DR-05.C7":
        d = {"visible_text": o["plain"], "drawn_px": o["letter_drawn_px"], "weakest_line_share": o["letter_line_share"]}
        if letter:
            return ("PASS", "word for word", d) if letter["exact"] and letter["whole"] and o["letter_drawn_px"] >= 500 and o["letter_line_share"] >= 0.01 else None
        text = " ".join(o["plain"].replace(HINT, " ").split()); flat = lambda t: re.sub(r"\s", "", t)
        d["likeness"] = round(difflib.SequenceMatcher(None, flat(text), flat(LETTER), autojunk=False).ratio(), 3)
        return ("FAIL", "the text differs from the given one", d) if d["likeness"] >= 0.5 else None
    if not hint or not letter or not wide["hint_ink"] or o["letter_drawn_px"] < 500:
        return None
    same_font = hint["families"] == letter["families"] and len(hint["families"]) == 1
    if eid == "DR-05.C12":
        return ("PASS", "one font for both", {"families": hint["families"]}) if same_font and not lost else None
    if eid == "DR-05.C13":
        c, e = ([rgb(x) for x in t["colours"]] for t in (hint, letter)); d = {"hint": hint["colours"], "letter": letter["colours"]}
        if len(c) != 1 or len(e) != 1 or not c[0] or not e[0] or min(hint["alpha"], letter["alpha"]) < 0.98:
            return None
        return ("PASS", "one colour for both", d) if far(c[0], e[0]) <= 6 else ("FAIL", "two different colours", d) if far(c[0], e[0]) >= 90 else None
    q = letter["size"] / hint["size"]; d = {"letter_px": letter["size"], "hint_px": hint["size"], "ratio": round(q, 3)}
    if not same_font:
        return None                                      # px of two fonts do not compare by eye
    return verdict(True if 0.4 <= q <= 0.93 else False if q >= 0.99 or q < 0.38 else None, "smaller than the hint, about two thirds", "as large as the hint, or under four tenths of it", d)


def decide_row(eid, facts):
    try:
        views, dyn, lost = facts["viewports"], facts["dynamic"], facts["fonts_lost"]
        wide = views["wide"]
        if eid == "SR-01.C1":
            return background(wide["scene"])
        if eid == "SR-01.C3":
            return scrolling(views)
        if eid.startswith("SR-03.") or eid == "SR-02.C3":
            return hint_rows(eid, wide, lost)
        if eid in ("SR-04.C5", "SR-04.C7"):
            return closed_rows(eid, wide["scene"])
        if eid.startswith("SR-"):
            return placement(eid, views)
        if eid.startswith("DR-01."):
            return click_rows(eid, dyn)
        return open_rows(eid, wide, dyn["opened"], lost)
    except Exception:
        return None   # probe shape surprise or a group that could not run -> keep Judge route


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case268 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case268 proof source mismatch")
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
