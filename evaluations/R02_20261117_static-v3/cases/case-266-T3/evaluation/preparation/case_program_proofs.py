"""Conservative case-266 program proofs before Light Judge.

Transform interface, J1 slot replacement and subprocess probe as in the other R02 cases. decide_row() returns PASS/FAIL
only when the measurement is certain; None keeps the row on its Judge route, and missing evidence never becomes FAIL.

Decided here (probe case_page_facts.py: pixels, the eight names' text boxes and text style, real input):
- the 23 conditions the rules give to the program (scrolling, spacing, proportions, sizes, timing, restoring, still page);
- certain cases of some "program, then Judge" conditions: background, the list's place and order, name style, switch
  colours and sides, card fill, border and place, clicks that change nothing.
Which layer is which, its shape and its order stay with the Judge. A switch or card that is not found gives None.
Thresholds come from the rule texts, with a band left to the Judge where a text gives no limit. Written 2026-12-28
before any case-266 model output existed; GT was used only to check that the probe measures what it should.
"""
from __future__ import annotations

import copy
import re

VERSION = "case266-program-proofs/1.1"
CASE_ID = "case-266"
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080}, "narrow": {"width": 375, "height": 667}}
NAMES = ["Patty", "Onion", "Ketchup", "Lettuce", "Cheese", "Mustard", "Tomato", "Pickles"]
DEFAULT_ON = {"Patty", "Lettuce", "Cheese", "Tomato", "Pickles"}
STILL_PX, MOVED_PX = 20, 100          # changed pixels at 1280x900
RULE_PROGRAM = {"SR-01.C3", "SR-02.C3", "SR-02.C4", "SR-02.C7", "SR-04.C3", "SR-04.C5", "SR-04.C6", "SR-05.C10", "SR-06.C2", "SR-06.C3",
                "SR-06.C4", "SR-06.C5", "SR-07.C4", "DR-01.C4", "DR-01.C5", "DR-01.C6", "DR-01.C7", "DR-02.C1", "DR-02.C2", "DR-02.C3",
                "DR-08.C4", "DR-08.C5", "DR-08.C6"}
CERTAIN_ONLY = {"SR-01.C1", "SR-02.C1", "SR-02.C2", "SR-02.C5", "SR-02.C6", "SR-02.C8", "SR-02.C9", "SR-02.C10", "SR-03.C1", "SR-03.C2",
                "SR-03.C3", "SR-03.C4", "SR-03.C6", "SR-04.C1", "SR-04.C7", "SR-04.C8", "SR-04.C9", "SR-04.C10", "SR-04.C11", "SR-04.C12",
                "SR-04.C13", "SR-05.C3", "SR-05.C5", "SR-05.C6", "SR-05.C9", "SR-06.C1", "SR-06.C6", "SR-06.C7", "DR-01.C1", "DR-01.C2",
                "DR-01.C3", "DR-03.C1", "DR-03.C2"}
FAIL_ONLY = {"DR-03.C1", "DR-03.C2"}   # a click that changes nothing beside the list; which layer changed is the Judge's
PROGRAM_IDS = RULE_PROGRAM | CERTAIN_ONLY
TWO_LAYERS = ("Patty", "Lettuce", "Ketchup")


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
    work = Path(tempfile.mkdtemp(prefix="case266_px_"))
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


def far(c, d):
    return max(abs(x - y) for x, y in zip(c, d))


def band(value, good, bad_below=None, bad_above=None):
    """True inside `good`, False beyond a stated limit, None between."""
    if good[0] <= value <= good[1]:
        return True
    if bad_below is not None and value <= bad_below or bad_above is not None and value >= bad_above:
        return False
    return None


def verdict(ok, good, bad, d):
    return None if ok is None else ("PASS", good, d) if ok else ("FAIL", bad, d)


def w_h(box):
    return box[2] - box[0], box[3] - box[1]


def tracks(scene):
    """The eight switches in the order of the names, or None when one is missing or two names share one."""
    found = [(scene["rows"].get(n) or {}).get("track") for n in NAMES]
    if not all(found) or len({tuple(t["box"]) for t in found}) < 8:
        return None
    return found


def texts(scene):
    found = [(scene["rows"].get(n) or {}).get("text") for n in NAMES]
    return found if all(found) else None


def rgb(text):
    v = [float(x) for x in re.findall(r"[\d.]+", text)]
    return v[:3] if text.startswith("rgb") and len(v) >= 3 and (len(v) == 3 or v[3] >= 0.98) else None


# ---- page ----------------------------------------------------------------------------------------------------------
def background(s):
    c, spread = s["background"], s.get("clear_range")
    tone = sum(c) / 3; d = {"colour": c, "range_away_from_list_and_card": spread}
    if max(c) - min(c) > 45 or tone <= 8 or tone >= 130:
        return "FAIL", "the page is not dark grey", d
    return ("PASS", "even dark grey", d) if spread is not None and spread <= 4 and max(c) - min(c) <= 10 and 28 <= tone <= 85 else None


def scrolling(views):
    d = {n: {"scroll": v["scroll"], "moved_px": v["moved"], "scrollbar_px": v["gutter"]} for n, v in views.items()}
    if any(abs(x) > 2 for v in views.values() for p in v["scroll"].values() for x in p) or any(max(v["gutter"]) > 0 for v in views.values()):
        return "FAIL", "the page scrolls or shows a scrollbar", d
    if all(m <= STILL_PX for v in views.values() for m in v["moved"].values()):
        return "PASS", "no scrollbar; wheel, End and arrow keys move nothing at the three sizes", d
    return None


# ---- the list ------------------------------------------------------------------------------------------------------
def list_rows(eid, s):
    t = tracks(s)
    if not t:
        return None
    W, H = s["size"]; boxes = [x["box"] for x in t]; order = sorted(boxes, key=lambda b: b[1])
    gaps = [b[1] - a[3] for a, b in zip(order, order[1:])]
    height = sorted(b[3] - b[1] for b in boxes)[4]; width = sorted(b[2] - b[0] for b in boxes)[4]
    column = min(gaps) >= 0 and max(b[0] for b in boxes) - min(b[0] for b in boxes) <= 3
    d = {"tracks": boxes}
    if eid == "SR-02.C1":
        return ("PASS", "eight names, each with its own switch, and nothing else outside the card", d) if column and all(n == 1 for n in s["name_counts"].values()) and s.get("clear_content_px") == 0 and s.get("card") else None
    if eid == "SR-02.C2":
        return ("PASS", "one column with a common left edge", d) if column else None
    if min(gaps) < 0:
        return None                        # not one column: SR-02.C2's fact
    mean = sum(gaps) / 7; d.update(gaps=gaps, switch_height=height)
    if eid == "SR-02.C3":
        spread = max(gaps) - min(gaps)
        return verdict(True if spread <= 3 else False if spread >= max(8, 0.35 * mean) else None, "even spacing", "uneven spacing", d)
    q = mean / height; d["gap_to_height"] = round(q, 3)
    if eid == "SR-02.C4":
        return verdict(band(q, (0.5, 3), 0.25, 3.001), "a clear gap of about one and a half switch heights", "almost touching, or more than three switch heights apart", d)
    top, bottom, left = order[0][1], order[-1][3], min(b[0] for b in boxes)
    if eid == "SR-02.C5":
        q = left / W; d["left_share"] = round(q, 3)
        return verdict(band(q, (0, 0.1), None, 0.35), "close to the left edge", "in the middle or on the right of the page", d)
    if eid == "SR-02.C6":
        q = top / H; d["top_share"] = round(q, 3)
        return verdict(band(q, (0, 0.12), None, 0.3), "starts near the top", "the list starts far down the page", d)
    if eid == "SR-02.C7":
        share = (bottom - top) / H; d["height_share"] = round(share, 3)
        if 1 / 3 <= share <= 0.75:
            return "PASS", "about half of the page height", d
        return ("FAIL", "far from half of the page height", d) if 0.5 <= q <= 3 else None      # wrong gaps are SR-02.C4's fact
    if eid == "SR-02.C8":
        sides = {x["side"] for x in t}; d["sides"] = sorted(sides)
        return ("PASS", "every switch is left of its name", d) if sides == {"left"} else ("FAIL", "the switches are right of the names", d) if sides == {"right"} else None
    names = texts(s)
    if eid == "SR-02.C9":
        off = max(abs((x["box"][1] + x["box"][3] - n["box"][1] - n["box"][3]) / 2) for x, n in zip(t, names)); d["largest_offset"] = off
        return ("PASS", "switch and name share their middle line", d) if off <= 0.13 * height else None
    if eid == "SR-02.C10":
        g = [x["gap"] for x in t]; d["name_gaps"] = g
        return verdict(True if 3 <= min(g) and max(g) <= width else False if min(g) > 1.6 * width else None, "a small gap", "the name is far away from the switch", d)
    return None


def name_rows(eid, s):
    n = texts(s)
    if not n:
        return None
    single = all(v == 1 for v in s["name_counts"].values())
    d = {"names": [x["text"] for x in n]}
    if eid == "SR-03.C1":
        return ("PASS", "the eight names as written in the input", d) if single and all(x["text"] == k and x["transform"] == "none" for x, k in zip(n, NAMES)) else None
    if not single:
        return None
    if eid == "SR-03.C2":
        got = [x["name"] for x in sorted(n, key=lambda x: x["box"][1])]
        rows = sorted(x["box"][1] for x in n)
        if min(b - a for a, b in zip(rows, rows[1:])) < 6:
            return None
        return verdict(got == NAMES, "from top to bottom as listed", "another order", {"order": got})
    if eid == "SR-03.C3":
        c = [rgb(x["colour"]) for x in n]
        if not all(c):
            return None
        d["colours"] = [x["colour"] for x in n]; dark = [min(v) for v in c]
        return ("PASS", "white", d) if min(dark) >= 245 and all(x["opacity"] >= 0.97 for x in n) else ("FAIL", "not white", d) if max(dark) <= 170 else None
    if eid == "SR-03.C4":
        w = [x["weight"] for x in n]; d["weights"] = w
        return ("PASS", "regular weight", d) if all(v == 400 for v in w) else ("FAIL", "bold or very thin", d) if min(w) >= 600 or max(w) <= 200 else None
    if eid == "SR-03.C6":
        t = tracks(s)
        if not t:
            return None
        q = [x["size"] / (k["box"][3] - k["box"][1]) for x, k in zip(n, t)]; d["size_to_switch_height"] = [round(v, 3) for v in q]
        return ("PASS", "a little smaller than the switch", d) if 0.55 <= min(q) and max(q) <= 0.98 else ("FAIL", "far smaller or larger than the switch", d) if max(q) < 0.5 or min(q) >= 1.35 else None
    return None


# ---- the switches --------------------------------------------------------------------------------------------------
def orange_red(c):
    return c[0] >= 200 and 50 <= c[1] <= 150 and c[2] <= 125 and c[0] - c[1] >= 80 and c[1] >= c[2] - 5


def switch_rows(eid, s):
    t = tracks(s)
    if not t:
        return None
    size = [w_h(x["box"]) for x in t]; d = {"tracks": [x["box"] for x in t]}
    if eid == "SR-04.C1":
        d["colours"] = [x["colour"] for x in t]; d["shares"] = [x["share"] for x in t]
        if all(min(x["colour"]) >= 243 for x in t):
            return "PASS", "white in both positions", d
        return ("FAIL", "a track that is clearly not white", d) if any(min(x["colour"]) <= 190 and x["share"] >= 0.5 and x.get("knob") for x in t) else None
    if eid == "SR-04.C3":
        q = [w / h for w, h in size]; d["ratio"] = [round(v, 3) for v in q]
        return ("PASS", "about twice as wide as high", d) if 1.5 <= min(q) and max(q) <= 2.7 else ("FAIL", "nearly square, or more than three times as wide", d) if max(q) <= 1.15 or min(q) > 3.05 else None
    if not all(x.get("knob") for x in t):
        return None
    k = [x["knob"] for x in t]; d["knobs"] = [x["box"] for x in k]
    if eid == "SR-04.C5":
        q = [w_h(x["box"])[0] / w for x, (w, _) in zip(k, size)]; d["width_ratio"] = [round(v, 3) for v in q]
        return ("PASS", "about half the track's width", d) if 0.36 <= min(q) and max(q) <= 0.64 else ("FAIL", "under a third or over two thirds of the track", d) if max(q) < 0.32 or min(q) > 0.68 else None
    if eid == "SR-04.C6":
        q = [w_h(x["box"])[1] / h for x, (_, h) in zip(k, size)]; d["height_ratio"] = [round(v, 3) for v in q]
        return ("PASS", "about two thirds of the track's height", d) if 0.53 <= min(q) and max(q) <= 0.82 else ("FAIL", "under half, or as high as the track", d) if max(q) < 0.46 or min(q) >= 0.95 else None
    if eid == "SR-04.C7":
        off = max(abs((x["box"][1] + x["box"][3] - y["box"][1] - y["box"][3]) / 2) / h for x, y, (_, h) in zip(k, t, size)); d["offset"] = round(off, 3)
        room = max((1 - w_h(x["box"])[1] / h) / 2 for x, (_, h) in zip(k, size)); d["free_space_above_and_below"] = round(room, 3)
        return ("PASS", "vertically centred", d) if off <= 0.07 else ("FAIL", "clearly too high or too low", d) if off >= 0.13 and off >= 0.7 * room else None
    if eid == "SR-04.C8":
        rim = [min(x["box"][0] - y["box"][0], y["box"][2] - x["box"][2]) for x, y in zip(k, t)]; d["rim"] = rim
        return ("PASS", "a rim stays beside the knob", d) if min(rim) >= 2 else None
    on = [x for n, x in zip(NAMES, t) if n in DEFAULT_ON]; off = [x for n, x in zip(NAMES, t) if n not in DEFAULT_ON]
    right, left = all(x["on"] is True for x in on), all(x["on"] is False for x in off)
    d["knob_right"] = {n: x["on"] for n, x in zip(NAMES, t)}
    if eid == "SR-04.C13":
        return ("PASS", "five on, three off, as listed", d) if right and left else None
    if eid == "SR-04.C9":
        return ("PASS", "the knobs of the switched-on ones are on the right", d) if right else None
    if eid == "SR-04.C11":
        return ("PASS", "the knobs of the switched-off ones are on the left", d) if left else None
    if not right or not left:
        return None                        # which ones are on is not clear: leave the colours to the Judge
    if eid == "SR-04.C10":
        c = [x["knob"]["colour"] for x in on]; d["colours"] = c
        return ("PASS", "orange-red", d) if all(orange_red(v) for v in c) else ("FAIL", "not orange-red", d) if all(max(v) - min(v) <= 30 or v[0] < max(v) - 15 for v in c) else None
    if eid == "SR-04.C12":
        c = [x["knob"]["colour"] for x in off]; d["colours"] = c
        return ("PASS", "black", d) if all(max(v) <= 32 for v in c) else ("FAIL", "not black", d) if all(max(v) >= 100 for v in c) else None
    return None


# ---- card and burger -----------------------------------------------------------------------------------------------
def gaps_of(st):
    c, b = st["card"], st["burger"]
    return [b[0] - c[0], c[2] - b[2], b[1] - c[1], c[3] - b[3]]


def card_rows(eid, views):
    s = {k: v["scene"] for k, v in views.items()}; w = s["wide"]
    W, H = w["size"]; card, burger = w.get("card"), w.get("burger")
    if eid == "SR-06.C6" or eid == "SR-06.C7":
        n = s["narrow"]; lst = n["list_box"]
        if eid == "SR-06.C7" and not n.get("card") and n.get("cut_card") and lst and card and n["cut_card"][0] >= lst[2] - 2:
            return "FAIL", "the card runs out of the page at 375x667", {"list": lst, "cut_card": n["cut_card"]}
        if not lst or not n.get("card") or not texts(n):
            return None
        c = n["card"]; d = {"list": lst, "card": c}
        if eid == "SR-06.C6":
            if c[0] >= lst[2] - 2 and min(c[3], lst[3]) > max(c[1], lst[1]):
                return "PASS", "side by side at 375x667", d
            return ("FAIL", "stacked at 375x667", d) if c[1] >= lst[3] - 2 or c[3] <= lst[1] + 2 else None
        if not card or not tracks(w) or not tracks(n) or not texts(w):
            return None
        q = [w_h(c)[0] / w_h(card)[0], w_h(c)[1] / w_h(card)[1]]
        q += [w_h(tracks(n)[0]["box"])[i] / w_h(tracks(w)[0]["box"])[i] for i in (0, 1)] + [w_h(texts(n)[2]["box"])[0] / w_h(texts(w)[2]["box"])[0]]
        d["scales"] = [round(v, 3) for v in q]
        if c[2] > n["size"][0] or lst[0] < 0:
            return "FAIL", "cut off by the page edge at 375x667", d
        return ("PASS", "list and card scaled down evenly", d) if max(q) <= 0.95 and max(q) / min(q) <= 1.09 and c[0] >= lst[2] - 2 else None
    if not card:
        return None
    cw, ch = w_h(card); d = {"card": card, "border_px": w["border"], "fill": w["fill"]}
    if eid == "SR-05.C3":
        c, tone, page = w["fill"], sum(w["fill"]) / 3, sum(w["background"]) / 3
        if tone <= 34 and max(c) - min(c) <= 8:
            return ("PASS", "near black", d) if page - tone >= 6 or page <= 26 else None
        return ("FAIL", "not near black", d) if tone >= 60 or max(c) - min(c) >= 45 else None
    if eid == "SR-05.C5":
        return ("PASS", "white border on all four sides", d) if min(w["border"]) >= 1 else None
    if eid == "SR-05.C6":
        return ("PASS", "a thin closed line", d) if 1 <= min(w["border"]) and max(w["border"]) <= 4 else ("FAIL", "a thick border", d) if min(w["border"]) >= 9 else None
    if eid == "SR-06.C1":
        lst = w["list_box"]
        return ("PASS", "right of the list, no overlap", d) if lst and card[0] >= lst[2] else ("FAIL", "not right of the list", d) if lst and card[2] <= lst[0] else None
    if eid == "SR-06.C2":
        x = s["xwide"].get("card")
        if not x:
            return None
        q = [card[0] / W, x[0] / s["xwide"]["size"][0]]; d["left_share"] = [round(v, 3) for v in q]
        return verdict(all(1 / 7 <= v <= 0.4 for v in q), "about a quarter of the page width at both sizes", "far from a quarter of the page width", d)
    if eid == "SR-06.C3":
        t = tracks(w)
        if not t:
            return None
        middle = (min(x["box"][1] for x in t) + max(x["box"][3] for x in t)) / 2; off = abs((card[1] + card[3]) / 2 - middle) / H; d["offset_share"] = round(off, 4)
        return verdict(True if off <= 0.025 else False if off >= 0.06 else None, "level with the middle of the list", "clearly above or below the middle of the list", d)
    if eid == "SR-06.C4":
        q = cw / W; d["width_share"] = round(q, 3)
        return verdict(1 / 7 <= q <= 1 / 3, "a bit over a fifth of the page width", "far from a fifth of the page width", d)
    if not burger:
        return None
    g = gaps_of(w); d.update(burger=burger, gaps_left_right_top_bottom=g)
    if eid == "SR-05.C9":
        spread = max(g) - min(g)
        return verdict(True if spread <= max(4, 0.12 * max(g)) else False if spread >= max(16, 0.5 * max(g)) else None, "the same gap on all sides", "clearly uneven gaps", d)
    if eid == "SR-05.C10":
        q = sum(g) / 4 / w_h(burger)[0]; d["gap_to_burger_width"] = round(q, 3)
        return verdict(band(q, (0.1, 0.4), 0.04, 0.4001), "about a fifth of the burger's width", "almost touching, or over two fifths", d)
    if eid == "SR-07.C4":
        q = w_h(burger)[0] / w_h(burger)[1]; d["width_to_height"] = round(q, 3)
        return ("PASS", "a little wider than high", d) if 0.97 <= q <= 1.6 else None      # missing layers also change it: Judge
    if eid == "SR-06.C5":
        x, a, b = s["xwide"], tracks(w), tracks(s["xwide"])
        if not x.get("card") or not x.get("burger") or not a or not b:
            return None
        pairs = [(card, x["card"]), (burger, x["burger"]), (a[0]["box"], b[0]["box"]), (texts(w)[2]["box"], texts(x)[2]["box"])]
        q = max(abs(w_h(v)[i] / w_h(u)[i] - 1) for u, v in pairs for i in (0, 1)); d["largest_change"] = round(q, 3)
        return verdict(True if q <= 0.05 else False if q >= 0.1 else None, "same sizes at 1920x1080", "sizes change at 1920x1080", d)
    return None


# ---- clicks --------------------------------------------------------------------------------------------------------
def click_rows(eid, c):
    d = {n: {k: v[k] for k in ("point", "name_point", "changed", "changed_beside", "second_changed", "restored_diff", "name_changed", "name_vs_switch")} for n, v in c.items()}
    sure = {n: v for n, v in c.items() if v["point"] == "track"}
    side = lambda v, when, n: ((v[when]["rows"].get(n) or {}) or {}).get("on")
    if eid == "DR-01.C1":
        if any(v["changed"] <= STILL_PX for v in sure.values()):
            return "FAIL", "clicking a switch changes nothing", d
        flips = [side(v, "before", n) is not None and side(v, "after", n) is (not side(v, "before", n)) for n, v in c.items()]
        return ("PASS", "each knob goes to the other side", d) if all(flips) and len(sure) == 8 else None
    if eid == "DR-01.C2":
        if any(v["name_point"] == "name" and v["name_changed"] <= STILL_PX and v["changed"] >= MOVED_PX for v in sure.values()):
            return "FAIL", "clicking a name changes nothing", d
        return ("PASS", "a click on the name gives the same picture as a click on the switch", d) if len(sure) == 8 and all(v["name_point"] == "name" and v["changed"] >= MOVED_PX and v["name_vs_switch"] <= STILL_PX for v in c.values()) else None
    if eid == "DR-01.C3":
        gap = []
        for n, v in c.items():
            a, b = (v[k]["rows"].get(n) or {} for k in ("before", "after"))
            if side(v, "after", n) is None or side(v, "before", n) is side(v, "after", n) or not a.get("knob") or not b.get("knob"):
                return None
            gap.append(far(a["knob"]["colour"], b["knob"]["colour"]))
        return ("PASS", "the knob's colour changes with every click", {"colour_change": gap}) if min(gap) >= 60 else None
    if eid == "DR-01.C6":
        if any(v["reload_diff"] > STILL_PX for v in c.values()) or any(v["changed"] <= STILL_PX for v in c.values()):
            return None
        worst = max(v["restored_diff"] for v in c.values())
        return verdict(True if worst <= STILL_PX else False if any(v["restored_diff"] >= MOVED_PX and v["point"] == "track" for v in c.values()) else None,
                       "a second click restores the picture for every switch", "a second click leaves a difference", d)
    if eid == "DR-01.C7":
        others = []
        for n, v in c.items():
            for m in NAMES:
                if m != n:
                    others.append((n, m, side(v, "before", m), side(v, "after", m)))
        if any(x is None or y is None for *_, x, y in others):
            return None
        moved = [(n, m) for n, m, x, y in others if x is not y]
        return verdict(not moved, "the other seven switches stay as they are", "a click also moves another switch", {"moved": moved})
    if eid in FAIL_ONLY:
        members = TWO_LAYERS if eid == "DR-03.C1" else [n for n in NAMES if n not in TWO_LAYERS]
        dead = [n for n in members if n in sure and c[n]["changed_beside"] <= STILL_PX]
        return ("FAIL", "clicking changes nothing in the burger", {"without_effect": dead}) if dead else None
    return None


def immediate(parts, d):
    """Nothing in between: every early picture already equals the final one. Late first frames alone prove nothing."""
    result = []
    for name, f in parts:
        if f is None:
            return None
        d[name] = {"changed": f["changed"], "running_animations": f["running"], "halfway_start_final": f.get("halfway"), "frames_ms_start_final": f["frames"]}      # one switch, one part of the page
        if f["changed"] < 30:
            result.append(True)          # no change at all: charged where the change is judged, not here
            continue
        limit = max(30, 0.02 * f["changed"])
        between = [t for t, start, final in f["frames"][:-1] if start > limit and final > limit]
        half = f.get("halfway")
        if half and min(half) > limit:
            result.append(False)         # stopped halfway, the picture is neither the old nor the new one
            continue
        eased = [] if half else [r for r in f["running"] if r["duration"] > 50 and not r["infinite"]]
        late = [t for t, start, final in f["frames"] if t >= 60 and final > limit]
        result.append(False if len(between) >= 2 or (between and eased) else True if not between and not eased and not late else None)
    return False if False in result else None if None in result else True


def state_rows(eid, st, aligned=False):
    base, on, off = st["default"], st["all_on"], st["all_off"]
    if eid == "DR-02.C1":
        where = [[(x["rows"].get(n) or {}).get("box") for n in NAMES] for x in (base, on, off)]
        if not all(b for w in where for b in w):
            return None
        move = max(abs(p - q) for w in where[1:] for a, b in zip(where[0], w) for p, q in zip(a, b))
        return verdict(True if move <= 1 else False if move >= 4 else None, "the list stays in place", "the list moves with the burger", {"largest_move": move})
    if not all(x["card"] for x in (base, on, off)):
        return None
    c0, d = base["card"], {k: {"card": v["card"], "burger": v["burger"]} for k, v in st.items()}
    if eid == "DR-08.C5":
        q = max(abs(w_h(x["card"])[0] - w_h(c0)[0]) for x in (on, off)); d["width_change"] = q
        return verdict(True if q <= 3 else False if q >= 12 else None, "the card keeps its width", "the card's width changes", d)
    grown = [w_h(x["card"])[1] - w_h(c0)[1] for x in (on, off)]
    if eid == "DR-08.C6":
        shift = [abs((x["card"][1] + x["card"][3] - c0[1] - c0[3]) / 2) for x in (on, off)]; d["middle_shift"] = shift
        if max(shift) <= 2:
            return "PASS", "the card's middle stays in place", d
        return None if max(abs(v) for v in grown) < 6 or not aligned else ("FAIL", "the card grows to one side only", d) if any(s >= 0.35 * abs(g) and abs(g) >= 12 for s, g in zip(shift, grown)) else None
    if eid == "DR-08.C4":
        if not all(x["burger"] for x in (base, on, off)):
            return None
        change = [w_h(x["burger"])[1] - w_h(base["burger"])[1] for x in (on, off)]
        diff = max(abs(p - q) for x in (on, off) for p, q in zip(gaps_of(base), gaps_of(x))); d.update(burger_height_change=change, largest_gap_change=diff)
        if change[0] < 6 or change[1] > -6:
            return None                    # the burger itself does not grow or shrink: DR-08.C2 and C3
        return verdict(True if diff <= 4 else False if diff >= 14 else None, "the card follows the burger, same gaps", "the gaps around the burger change", d)
    return None


def decide_row(eid, facts):
    try:
        views, dyn = facts["viewports"], facts["dynamic"]
        s = views["wide"]["scene"]
        if eid == "SR-01.C1":
            return background(s)
        if eid == "SR-01.C3":
            return scrolling(views)
        if eid.startswith("SR-02."):
            return list_rows(eid, s)
        if eid.startswith("SR-03."):
            return name_rows(eid, s)
        if eid.startswith("SR-04."):
            return switch_rows(eid, s)
        if eid.startswith("SR-"):
            return card_rows(eid, views)
        if eid == "DR-02.C2":
            d = dyn["idle"]; worst = max(d.values())
            return verdict(True if worst <= STILL_PX else False if worst >= MOVED_PX else None, "identical after 2 s in both states", "the picture changes by itself", {"changed_px": d})
        moving = max(dyn["idle"].values()) > STILL_PX      # a page that moves by itself: DR-02.C2's fact
        if eid == "DR-02.C3":
            d = dyn["hover"]; worst = max(v[1] for v in d.values())
            if moving or any(v[0] == "no_name" for v in d.values()):
                return None
            return verdict(True if worst <= STILL_PX else False if worst >= MOVED_PX else None, "pointing changes nothing", "pointing changes the picture", d)
        if eid == "DR-01.C4":
            d = {}
            if moving or not all(dyn["timing"].values()):
                return None
            parts = [(n + " " + p, dict(v, running=t["running"])) for n, t in sorted(dyn["timing"].items()) for p, v in t["parts"].items()]
            return verdict(immediate(parts, d), "every early picture already equals the final one", "pictures in between: it changes gradually", d)
        if eid == "DR-01.C5":
            k = dyn["keep"]
            if moving or any(v["at_once"] < MOVED_PX for v in k.values()):
                return None
            stays = all(v["changed"] >= MOVED_PX and v["drift"] <= STILL_PX for v in k.values())
            return verdict(True if stays else False if any(v["changed_later"] <= STILL_PX for v in k.values()) else None, "the clicked state stays", "it goes back by itself", k)
        if eid == "DR-02.C1" or eid.startswith("DR-08."):
            aligned = card_rows("SR-06.C3", views)
            return state_rows(eid, dyn["states"], bool(aligned and aligned[0] == "PASS"))
        # a page that goes back by itself (DR-01.C5) may be back before the picture is taken: no verdict on its clicks
        kept = decide_row("DR-01.C5", facts)
        return None if moving or (kept and kept[0] == "FAIL") else click_rows(eid, dyn["clicks"])
    except Exception:
        return None   # probe shape surprise or a group that could not run -> keep Judge route


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case266 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case266 proof source mismatch")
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
