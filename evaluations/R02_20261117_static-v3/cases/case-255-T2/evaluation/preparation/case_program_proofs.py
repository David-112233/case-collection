"""Conservative case-255 program proofs before Light Judge.

Same transform interface, J1 slot replacement and subprocess probe as case-253. decide_row() returns PASS/FAIL only
when the measurement is certain; None keeps the row on its Judge route, and missing evidence never becomes FAIL.

What is decided here (probe case_page_facts.py, inventory page_inventory.js):
- Exact texts: PASS when the exact text is visible (for names, places, times and bodies: together in one post or
  comment). FAIL only when the text occurs nowhere on the page (text, pseudo-content, values, placeholders) and
  nothing on the page can draw text outside the DOM. Straight and curly quotes differing alone go to the Judge.
- Colour, weight and size of texts located that way; alignment of names, bodies, times, fields and avatars.
- Native sliders and checkbox: default position, default state, dragging, toggling, typing.
- Size at 1920x1080 against 1280x900, scroll with a real wheel and End key, stillness, reactions to clicks.
Shapes, borders, shadows, gradients, the fold and its shading stay with the Judge.
Thresholds written 2026-12-27 before any case-255 model output existed; GT was used only to check that the probe
measures what it should. Never adds conditions.
"""
from __future__ import annotations

import copy

VERSION = "case255-program-proofs/1.0"
CASE_ID = "case-255"
STILL_MAX, MOVING_MIN = 0.0005, 0.01
VIEWPORTS = {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080},
             "short": {"width": 1280, "height": 640}, "narrow": {"width": 500, "height": 800}}
HINT = "Hint: drag to see the effect in 3D space"
FLAT, FOLD = ("post1", "gero", "betty", "post2"), ("mona", "verena", "sebastian", "tom", "vera_fold")

# evidence id -> (kind, argument); texts and items as in case_actions.ITEMS
TEXTS = {"SR-02.C3": "Paperfold CSS", "SR-02.C4": "Settings", "SR-02.C9": HINT, "SR-03.C1": "Show Helpers", "SR-04.C1": "Open",
         "SR-05.C3": "Time", "SR-05.C4": "Height Limit", "SR-05.C5": "3D Perspective", "SR-06.C1": "Buddycloud",
         "SR-10.C11": "See 5 More Posts"}
NUMBERS = {"SR-05.C6": ("Time", "60"), "SR-05.C7": ("Height Limit", "200"), "SR-05.C8": ("3D Perspective", "1000")}
FIELDS = {"SR-08.C1": ("name", ("post1", "post2")), "SR-08.C2": ("name", ("gero",)), "SR-08.C3": ("name", ("betty",)),
          "SR-08.C4": ("place", ("post1",)), "SR-08.C5": ("place", ("gero",)), "SR-08.C6": ("place", ("betty",)),
          "SR-08.C7": ("place", ("post2",)), "SR-08.C8": ("time", ("post1", "gero", "betty")), "SR-08.C9": ("time", ("post2",)),
          "SR-08.C10": ("body", ("post1",)), "SR-08.C11": ("body", ("gero",)), "SR-08.C12": ("body", ("betty",)),
          "SR-08.C13": ("body", ("post2",)),
          "SR-14.C11": ("name", ("mona",)), "SR-14.C12": ("name", ("verena",)), "SR-14.C13": ("name", ("sebastian",)),
          "SR-14.C14": ("name", ("tom",)), "SR-14.C15": ("name", ("vera_fold",)),
          "SR-14.C16": ("place", ("mona",)), "SR-14.C17": ("place", ("verena",)), "SR-14.C18": ("place", ("sebastian",)),
          "SR-14.C19": ("place", ("tom",)), "SR-14.C20": ("place", ("vera_fold",)), "SR-14.C21": ("time", FOLD),
          "SR-14.C22": ("body", ("mona", "tom")), "SR-14.C23": ("body", ("verena", "vera_fold")), "SR-14.C24": ("body", ("sebastian",))}
STYLES = {"SR-07.C3": ("name", FLAT, "black"), "SR-07.C4": ("name", FLAT, "bold"), "SR-07.C6": ("place", FLAT, "light"),
          "SR-07.C7": ("place", FLAT, "smaller"), "SR-07.C9": ("time", FLAT, "light"), "SR-07.C11": ("body", FLAT, "black"),
          "SR-14.C3": ("name", FOLD, "black"), "SR-14.C4": ("name", FOLD, "bold"), "SR-14.C5": ("place+time", FOLD, "light"),
          "SR-14.C6": ("place", FOLD, "smaller"), "SR-14.C7": ("body", FOLD, "black")}
OTHER = {"SR-01.C11", "SR-01.C14", "SR-01.C16", "SR-02.C5", "SR-02.C6", "SR-02.C7", "SR-02.C8", "SR-02.C10", "SR-02.C11",
         "SR-02.C12", "SR-03.C3", "SR-04.C7", "SR-04.C8", "SR-05.C2", "SR-05.C10", "SR-05.C11", "SR-05.C12", "SR-05.C23",
         "SR-05.C24", "SR-05.C25", "SR-06.C2", "SR-06.C3", "SR-06.C4", "SR-06.C5", "SR-06.C15", "SR-07.C12", "SR-07.C13",
         "SR-07.C18", "SR-09.C2", "SR-09.C3", "SR-09.C7", "SR-09.C9", "SR-09.C10", "SR-09.C11", "SR-10.C12", "SR-10.C13",
         "DR-01.C1", "DR-01.C2", "DR-02.C2", "DR-02.C3", "DR-02.C6", "DR-02.C7", "DR-02.C8", "DR-02.C9", "DR-02.C10",
         "DR-02.C11", "DR-02.C12", "DR-03.C1", "DR-03.C2"}
PROGRAM_IDS = set(TEXTS) | set(NUMBERS) | set(FIELDS) | set(STYLES) | OTHER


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
    work = Path(tempfile.mkdtemp(prefix="case255_px_"))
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


# ---- measurement helpers -------------------------------------------------------------------------------------
def painted(text, backdrop=245):
    """Text colour as seen on a light backdrop (alpha and opacity blended)."""
    r, g, b, a = text["color"]
    a *= text.get("opacity", 1)
    return [round(c * a + backdrop * (1 - a), 1) for c in (r, g, b)]


def tone(text):
    """'black' / 'grey' / 'light' / 'white' / 'coloured', or None between classes."""
    if text.get("background_clip") == "text" or not text.get("color"):
        return None, None
    c = painted(text)
    spread, mean = max(c) - min(c), sum(c) / 3
    if spread > 45:
        return "coloured", mean
    if spread > 25:
        return None, mean
    return ("black" if mean <= 50 else "white" if mean >= 243 else "grey"), mean


def group(verdicts, good, bad, details):
    """All members certain PASS -> PASS; every member certain and one FAIL -> FAIL; otherwise Judge."""
    if not verdicts or any(v is None for v in verdicts):
        return None
    return ("PASS", good, details) if all(verdicts) else ("FAIL", bad, details)


def one(inv, text):
    found = inv["labels"].get(text) or []
    return found[0] if len(found) == 1 else None


def item(inv, key):
    return next(i for i in inv["items"] if i["key"] == key)


def copy_of(inv, key, part=None):
    """The copy of a post/comment whose part is most visible (a folded sheet may repeat its content per panel)."""
    copies = [c for c in item(inv, key)["copies"] if c["name_text"] == item(inv, key)["name"] and (part is None or c.get(part))]
    return max(copies, key=lambda c: (c[part] if part else c["name"])["visible_share"]) if copies else None


def plain(text):
    return text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("…", "...")


def absent(inv, text):
    """The text (ignoring case and quote style) is nowhere on the page and cannot be drawn outside the DOM."""
    return not inv["drawn_text_possible"] and plain(text).lower().replace(" ", "") not in plain(inv["page_text"]).lower().replace(" ", "")


# ---- texts ----------------------------------------------------------------------------------------------------
def exact_text(inv, text):
    found = inv["labels"].get(text) or []
    if text == "Open" and found and not inv["button"]:
        return None
    if found and all(f["text_transform"] in ("none", None) for f in found):
        return "PASS", "the exact text is shown: " + text, {"count": len(found), "box": found[0]["box"]}
    if not found and absent(inv, text):
        return "FAIL", "the text is nowhere on the page: " + text, {}
    return None


def number(inv, label, value):
    lab, nums = one(inv, label), inv["labels"].get(value) or []
    if not lab:
        return None
    near = [n for n in nums if n["box"][0] >= lab["box"][2] - 2 and min(n["box"][3], lab["box"][3]) - max(n["box"][1], lab["box"][1]) > 4]
    if len(near) == 1:
        return "PASS", "%s shows %s" % (label, value), {"label": lab["box"], "number": near[0]["box"]}
    if not nums and absent(inv, value):
        return "FAIL", "the value %s is not shown" % value, {}
    return None


def field_text(inv, part, keys):
    verdicts, d = [], {}
    for key in keys:
        it = item(inv, key)
        copies = it["copies"]
        want = it[part]
        if part == "name":
            ok = any(c["name_text"] == want for c in copies) or None
        elif part == "place":
            ok = bool(copies) or (False if want != "from Home" and absent(inv, want) else None)
        elif part == "time":
            ok = any(c["time_text"] == want for c in copies) or (False if copies and all(c["time_text"] for c in copies) else None)
        else:
            ok = (bool(copies) and it["body_seen"] > 0) or (False if absent(inv, want) else None)
        if part == "name" and ok is None and copies:
            ok = False           # the right place and body carry another listed name
        verdicts.append(ok)
        d[key] = {"expected": want, "found": ok}
    return group(verdicts, "exact text shown in the right post or comment", "missing or different text", d)


# ---- styles ---------------------------------------------------------------------------------------------------
def item_style(inv, part, keys, want):
    verdicts, d = [], {}
    for key in keys:
        for p in part.split("+"):
            c = copy_of(inv, key, p)
            t = c[p] if c else item(inv, key)["body_any"] if p == "body" else None
            if not t:
                return None
            if want == "bold":
                ok, seen = t["weight"] >= 600, t["weight"]
            elif want == "smaller":
                seen = [t["size"], c["name"]["size"]]
                ok = True if seen[0] < seen[1] - 0.4 else False if seen[0] >= seen[1] else None
            else:
                kind, mean = tone(t)
                seen = [kind, mean]
                if want == "black":
                    ok = True if kind == "black" else False if kind in ("coloured", "white") or (kind == "grey" and mean >= 95) else None
                else:
                    ok = True if kind == "grey" and 125 <= mean <= 215 else False if kind in ("coloured", "black", "white") else None
            verdicts.append(ok); d[key + "." + p] = seen
    return group(verdicts, part + ": " + want, part + ": not " + want + " for every member", d)


def label_styles(eid, inv):
    L = {k: one(inv, k) for k in inv["labels"]}
    h1, h2, hint, feed, more = L["Paperfold CSS"], L["Settings"], L[HINT], L["Buddycloud"], L["See 5 More Posts"]
    labels = [L[k] for k in ("Time", "Height Limit", "3D Perspective")]
    if eid in ("SR-02.C5", "SR-02.C6"):
        if not h1 or not h2:
            return None
        if eid == "SR-02.C6":
            return group([h1["weight"] >= 600, h2["weight"] >= 600], "both titles bold", "a title is not bold", {"weights": [h1["weight"], h2["weight"]]})
        t = [tone(h1), tone(h2)]
        return group([True if k == "black" else False if k == "coloured" or (m or 0) >= 95 else None for k, m in t], "both titles black", "a title is not black", {"tones": t})
    if eid == "SR-02.C7" and h1:
        rest = max((r["size"] for r in inv["runs"] if r["text"] != "Paperfold CSS"), default=0)
        d = {"title": h1["size"], "largest_other": rest}
        return ("PASS", "the title has the largest text on the page", d) if h1["size"] > rest + 0.5 else ("FAIL", "another text is as large or larger", d)
    if eid == "SR-02.C8" and h1 and h2:
        q = h2["size"] / h1["size"]; d = {"ratio": round(q, 3)}
        return ("PASS", "the small title is about half the big one", d) if 0.4 <= q <= 0.65 else ("FAIL", "the small title is nearly as large as the big one", d) if q >= 0.8 else None
    if eid == "SR-02.C10" and hint and all(labels):
        (k, m), others = tone(hint), [tone(x) for x in labels]
        d = {"hint": [k, m], "labels": others}
        if k == "grey" and 135 <= m <= 215 and all(o[1] is not None and m > o[1] + 8 for o in others):
            return "PASS", "light grey and lighter than the slider labels", d
        if k in ("black", "coloured") or (k == "grey" and m <= 100) or (k == "grey" and all(o[1] is not None and m <= o[1] for o in others)):
            return "FAIL", "the hint is not lighter than the slider labels", d
        return None
    if eid == "SR-02.C11" and hint and h1 and h2:
        d = {"hint": hint["size"], "titles": [h1["size"], h2["size"]]}
        return ("PASS", "small text", d) if hint["size"] <= 0.85 * min(d["titles"]) else ("FAIL", "as large as a title", d) if hint["size"] >= min(d["titles"]) else None
    if eid == "SR-02.C12" and hint and hint["lines"]:
        d = {"lines": hint["lines"], "box": hint["box"]}
        return ("PASS", "one line", d) if hint["lines"] == 1 else ("FAIL", "the hint wraps", d)
    if eid == "SR-05.C2" and all(labels):
        y = [x["box"][1] for x in labels]; d = {"tops": y}; gap = abs((y[1] - y[0]) - (y[2] - y[1]))
        if y[0] < y[1] < y[2]:
            return ("PASS", "stacked with equal spacing", d) if gap <= 2 else ("FAIL", "unequal spacing", d) if gap >= 10 else None
        return None
    if eid == "SR-05.C10":
        four = labels + [L["Show Helpers"]]
        if not all(four):
            return None
        t = [tone(x) for x in four]
        return group([True if k == "grey" and 85 <= m <= 185 else False if k in ("black", "coloured", "white") else None for k, m in t], "all four labels grey", "a label is not grey", {"tones": t})
    if eid in ("SR-05.C11", "SR-05.C12"):
        verdicts, d = [], {}
        for name, value in NUMBERS.values():
            lab, num = L[name], L[value]
            if not lab or not num:
                return None
            if eid == "SR-05.C11":
                seen = [num["size"], lab["size"]]; ok = True if seen[0] < seen[1] - 0.4 else False if seen[0] >= seen[1] else None
            else:
                a, b = tone(num), tone(lab); seen = [a, b]
                ok = True if a[0] == "grey" and b[1] is not None and a[1] > b[1] + 8 else False if a[0] in ("black", "coloured") or (a[1] is not None and b[1] is not None and a[1] <= b[1]) else None
            verdicts.append(ok); d[name] = seen
        return group(verdicts, "every number smaller" if eid == "SR-05.C11" else "every number a lighter grey", "not for every number", d)
    if eid == "SR-06.C3" and feed and h1:
        k, m = tone(feed); d = {"tone": [k, m], "title": tone(h1)}
        return ("PASS", "grey and lighter than the big title", d) if k == "grey" and 85 <= m <= 215 and m > (d["title"][1] or 0) + 40 else ("FAIL", "not grey", d) if k in ("black", "coloured") else None
    if eid == "SR-06.C4" and feed:
        return ("PASS" if feed["weight"] >= 600 else "FAIL"), "font weight %s" % feed["weight"], {"weight": feed["weight"]}
    if eid == "SR-06.C5" and feed and h1:
        q = feed["size"] / h1["size"]; d = {"ratio": round(q, 3)}
        return ("PASS", "about three fifths of the big title", d) if 0.5 <= q <= 0.7 else ("FAIL", "as large as the big title or as small as body text", d) if q >= 0.92 or q <= 0.42 else None
    if eid == "SR-10.C12" and more:
        k, m = tone(more)
        return ("PASS", "grey", {"tone": [k, m]}) if k == "grey" and 85 <= m <= 190 else ("FAIL", "not grey", {"tone": [k, m]}) if k in ("black", "coloured", "white") else None
    if eid == "SR-10.C13" and more:
        c = copy_of(inv, "gero", "body")
        if not c:
            return None
        d = {"tab": more["size"], "body": c["body"]["size"]}
        return ("PASS", "smaller than the body text", d) if d["tab"] < d["body"] - 0.4 else ("FAIL", "not smaller than the body text", d) if d["tab"] >= d["body"] else None
    return None


# ---- geometry -------------------------------------------------------------------------------------------------
def spread_rule(values, ok_px, bad_px, good, bad, d):
    s = max(values) - min(values)
    d = dict(d, spread=round(s, 2))
    return ("PASS", good, d) if s <= ok_px else ("FAIL", bad, d) if s >= bad_px else None


def geometry(eid, inv):
    flats = {k: copy_of(inv, k) for k in FLAT}
    if eid == "SR-04.C7":
        o = one(inv, "Open")
        k, m = tone(o) if o else (None, None)
        c = o and o["color"][:3]
        return ("PASS", "white", {"color": c}) if o and min(c) >= 240 and o["opacity"] >= 0.9 else ("FAIL", "not white", {"color": c}) if k in ("black", "coloured") else None
    if eid == "SR-04.C8":
        o, b = one(inv, "Open"), inv["button"]
        if not o or not b:
            return None
        w, h = b["box"][2] - b["box"][0], b["box"][3] - b["box"][1]
        dx = abs(sum(o["box"][::2]) - sum(b["box"][::2])) / 2 / w; dy = abs(sum(o["box"][1::2]) - sum(b["box"][1::2])) / 2 / h
        d = {"dx_share": round(dx, 3), "dy_share": round(dy, 3), "button": b["box"], "word": o["box"]}
        return ("PASS", "centred", d) if dx <= 0.04 and dy <= 0.08 else ("FAIL", "off centre", d) if dx >= 0.15 or dy >= 0.2 else None
    if eid == "SR-03.C3":
        c = inv["checks"]
        return None if len(c) != 1 else ("FAIL", "checked by default", c[0]) if c[0]["checked"] else ("PASS", "unchecked by default", c[0])
    if eid in ("SR-05.C23", "SR-05.C24", "SR-05.C25"):
        r = inv["ranges"]
        if len(r) != 3 or not all(x["painted"] for x in r):
            return None
        i = int(eid[-2:]) - 23
        f = r[i]["fraction"]
        lo, hi = sorted(f * (1 - t) + t / 2 for t in (0.04, 0.16))     # grip length 4 %-16 % of the track
        (a, b), (c, e) = (((0.53, 0.67), (0.45, 0.75)), ((0.40, 0.496), (0.30, 0.53)), ((0.13, 0.27), (0.06, 0.36)))[i]
        d = {"value_fraction": round(f, 4), "grip_centre_between": [round(lo, 3), round(hi, 3)]}
        return ("PASS", "grip where described", d) if a <= lo and hi <= b else ("FAIL", "grip clearly elsewhere", d) if hi < c or lo > e else None
    if eid == "SR-06.C2":
        t, card = one(inv, "Buddycloud"), inv["card"]
        if not t or not card:
            return None
        off = abs(sum(t["box"][::2]) - sum(card[::2])) / 2 / (card[2] - card[0]); d = {"offset_share": round(off, 4), "card": card, "title": t["box"]}
        return ("PASS", "centred over the card", d) if off <= 0.015 else ("FAIL", "off centre", d) if off >= 0.1 else None
    if eid == "SR-06.C15":
        g, b, m = flats["gero"], flats["betty"], one(inv, "See 5 More Posts")
        if not (g and b and m):
            return None
        y = [m["box"][1], g["name"]["box"][1], b["name"]["box"][1]]
        return ("PASS", "Gero then Betty below the fold bar", {"tops": y}) if y[0] < y[1] < y[2] else ("FAIL", "wrong order", {"tops": y}) if y[2] < y[1] else None
    if eid in ("SR-07.C12", "SR-07.C13", "SR-07.C18"):
        if not all(flats.values()):
            return None
        if eid == "SR-07.C12":
            if not all(c["body"] for c in flats.values()):
                return None
            v = [x for c in flats.values() for x in (c["name"]["box"][0], c["body"]["box"][0])]
            return spread_rule(v, 2.5, 8, "names and bodies share one left edge", "names and bodies do not share one left edge", {"lefts": v})
        if eid == "SR-07.C13":
            if not all(c["time"] for c in flats.values()):
                return None
            v = [c["time"]["box"][2] for c in flats.values()]
            return spread_rule(v, 2.5, 8, "times share one right edge", "times do not share one right edge", {"rights": v})
        if not all(c["avatar"] for c in flats.values()):
            return None
        left = {k: c["avatar"]["box"][0] for k, c in flats.items()}
        shift = min(left["gero"], left["betty"]) - max(left["post1"], left["post2"])
        d = {"lefts": left, "shift": round(shift, 2)}
        return ("PASS", "comment avatars start further right", d) if 3 <= shift <= 40 else ("FAIL", "comment avatars are not further right", d) if shift <= 1.5 else None
    if eid.startswith("SR-09."):
        W = inv["viewport"][0]
        f = [x for x in inv["fields"] if x["box"][0] > 0.28 * W]
        if len(f) != 2:
            return None
        d = {"fields": [x["box"] for x in f]}
        if eid in ("SR-09.C2", "SR-09.C3"):
            pair = [flats["betty"], flats["post2"]]
            part, side = ("body", 0) if eid == "SR-09.C2" else ("time", 2)
            if not all(p and p[part] for p in pair):
                return None
            diff = [round(abs(x["box"][side] - p[part]["box"][side]), 2) for x, p in zip(f, pair)]
            return group([True if v <= 3 else False if v >= 10 else None for v in diff], "aligned", "not aligned", dict(d, differences=diff))
        if eid == "SR-09.C7":
            bg = [x["background"] for x in f]
            if any(x["background_image"] != "none" for x in f):
                return None
            return group([True if b[3] == 1 and min(b[:3]) >= 252 else False if b[3] == 1 and min(b[:3]) < 243 else None for b in bg], "white", "not white", dict(d, backgrounds=bg))
        if eid == "SR-09.C9":
            p = [x["placeholder"] for x in f]
            if all(v == "post a comment..." for v in p):
                return "PASS", "exact placeholder in both fields", {"placeholders": p}
            return None if any(plain(v) == "post a comment..." or not v for v in p) else ("FAIL", "different placeholder", {"placeholders": p})
        if any(not x["placeholder"] for x in f):
            return None
        if eid == "SR-09.C10":
            a = [x["align"] for x in f]
            return group([True if v in ("left", "start") else False if v in ("center", "right", "end") else None for v in a], "left", "not on the left", {"align": a})
        if eid == "SR-09.C11":
            t = [tone({"color": x["placeholder_color"], "opacity": x["placeholder_opacity"]}) for x in f]
            return group([True if k == "grey" and 85 <= m <= 205 else False if k in ("black", "coloured") else None for k, m in t], "grey", "not grey", {"tones": t})
    return None


SANS = ("sans-serif", "system-ui", "ui-sans-serif", "arial", "helvetica", "helvetica neue", "inter", "roboto", "segoe ui", "open sans", "lato", "verdana", "tahoma")
SERIF = ("serif", "times", "times new roman", "georgia")


def page_rows(eid, vs):
    wide = vs["wide"]["inventory"]
    if eid == "SR-01.C16":
        families = {}
        for r in wide["runs"]:
            families[r["family"]] = families.get(r["family"], 0) + 1
        def last(f):
            return f.split(",")[-1].strip().strip("'\"").lower()
        d = {"families": families}
        if families and all(last(f) in SANS for f in families) and not any(w in f.lower().replace("sans-serif", "") for f in families for w in ("serif", "times", "georgia", "mono", "courier", "cursive")):
            return "PASS", "every visible text uses a sans-serif family", d
        serif = sum(n for f, n in families.items() if f.split(",")[0].strip().strip("'\"").lower() in SERIF)
        if serif * 2 > sum(families.values()):
            return "FAIL", "most of the text uses a serif family", d
        return None
    if eid == "SR-01.C14":
        d = {n: {k: v[k] for k in ("scroll_after_wheel", "scroll_after_end", "wheel_changed", "end_changed", "gutter")} for n, v in vs.items()}
        still = all(v["wheel_changed"] <= STILL_MAX and v["end_changed"] <= STILL_MAX and not any(v["scroll_after_wheel"] + v["scroll_after_end"]) and max(v["gutter"]) <= 0 for v in vs.values())
        if still:
            return "PASS", "no scrollbar; wheel and End move nothing at the four sizes", d
        if any(any(abs(x) > 2 for x in v["scroll_after_wheel"] + v["scroll_after_end"]) or max(v["gutter"]) > 0 for v in vs.values()):
            return "FAIL", "the page scrolls or shows a scrollbar", d
        return None
    if eid == "SR-01.C11":
        big = vs["xwide"]["inventory"]
        def sizes(inv):
            t, c, p = one(inv, "Paperfold CSS"), inv["card"], copy_of(inv, "post1")
            if not (t and c and p and p["time"]) or len(inv["ranges"]) != 3:
                return None
            r = inv["ranges"][0]["box"]
            return {"title_left": t["box"][0], "title_width": t["box"][2] - t["box"][0], "slider_left": r[0], "slider_width": r[2] - r[0],
                    "card_width": c[2] - c[0], "name_to_time": p["time"]["box"][2] - p["name"]["box"][0]}
        a, b = sizes(wide), sizes(big)
        if not a or not b:
            return None
        d = {"1280": a, "1920": b}
        if all(abs(a[k] - b[k]) <= 2 for k in a):
            return "PASS", "panel and feed keep their size at 1920x1080", d
        if any(a[k] and abs(b[k] / a[k] - 1) >= 0.08 for k in ("slider_width", "card_width", "name_to_time")):
            return "FAIL", "the panel or the feed changes size at 1920x1080", d
        return None
    return None


# ---- dynamic --------------------------------------------------------------------------------------------------
def change(share, good, bad, d):
    return ("PASS", good, d) if share <= STILL_MAX else ("FAIL", bad, d) if share >= MOVING_MIN else None


def dynamic(eid, dyn):
    g = {"DR-01.C1": "idle", "DR-01.C2": "drag", "DR-02.C9": "controls", "DR-02.C10": "checkbox", "DR-02.C11": "controls",
         "DR-02.C12": "controls", "DR-02.C7": "click", "DR-02.C8": "click", "DR-03.C1": "typing", "DR-03.C2": "more"}.get(eid, "open")
    f = dyn.get(g)
    if not f:
        return None
    if eid == "DR-01.C1":
        return change(f["changed"], "identical after 2 s", "the page changes by itself", f)
    if eid == "DR-01.C2":
        return change(max(f["hold_changed"], f["released_changed"]), "dragging changes nothing", "dragging changes the page", f)
    if eid == "DR-03.C2":
        return change(f["changed"], "clicking the fold bar label changes nothing", "clicking the fold bar label changes the page", f)
    if eid == "DR-02.C2":
        return change(f["left_changed"], "the button is back to its default look", "the button does not return", f)
    if eid == "DR-02.C6":
        if not f["released_word_seen"]:
            return None          # releasing is also a click; a changed label is DR-02.C8's fact
        return change(f["released_changed"], "the button is back to its default look", "the button does not return", f)
    if eid == "DR-02.C3":
        s = f["word_shift_on_press"]
        return None if s is None else ("PASS", "moves down slightly while pressed", f) if 0.4 <= s <= 5 else ("FAIL", "does not move down" if s < 0.2 else "moves far", f) if s < 0.2 or s > 10 else None
    if eid == "DR-02.C7":
        return change(f["click_feed_changed"], "the feed and the fold stay as they were", "the feed changes after clicking Open", f)
    if eid == "DR-02.C8":
        return ("PASS", "still reads Open", f) if f["click_word_seen"] == 1 and f["click_word_box_same"] else ("FAIL", "the word Open is gone after the click", f) if f["click_word_seen"] == 0 else None
    if eid == "DR-02.C9":
        moves = [b - a for a, b in zip(f["before"], f["after"])]
        d = {"moves": moves, "aimed": f["aimed_shift"], "slider_changed": f["slider_changed"]}
        if all(m * s > 0 and abs(m) >= 0.1 for m, s in zip(moves, f["aimed_shift"])) and all(c > 0.005 for c in f["slider_changed"]):
            return "PASS", "each slider follows the drag and stays", d
        return ("FAIL", "a slider does not move or springs back", d) if any(abs(m) < 0.01 for m in moves) else None
    if eid == "DR-02.C10":
        s = f["states"]
        if s == [[False], [True], [False]] and f["panel_changed_checked"] > 0:
            return "PASS", "checks and unchecks", f
        return ("FAIL", "a click does not toggle the checkbox", f) if all(len(x) == 1 for x in s) and s[0] == s[1] else None
    if eid == "DR-02.C11":
        n = f["numbers_after"]
        if not all(f["numbers_before"].values()):
            return None          # a wrong default number is SR-05.C6-C8's fact
        return ("PASS", "the numbers stay 60, 200 and 1000", n) if all(v >= 1 for v in n.values()) else ("FAIL", "a number changes with its slider", n)
    if eid == "DR-02.C12":
        c = dyn.get("checkbox")
        if not c:
            return None
        d = {"after_sliders": f["feed_changed_after_sliders"], "checked": c["feed_changed_checked"], "unchecked": c["feed_changed_unchecked"]}
        return change(max(d.values()), "the feed stays the same", "the feed changes with a slider or the checkbox", d)
    if eid == "DR-03.C1":
        if len(f["values"]) == 2 and all(v == "hello" for v in f["values"]) and all(f["placeholders"]) and all(c > 0.002 for c in f["field_changed"]):
            return "PASS", "both fields take text; a native placeholder disappears once there is text", f
        return ("FAIL", "a field does not take text", f) if len(f["values"]) == 2 and any(v == "" for v in f["values"]) else None
    return None


def decide_row(eid, facts):
    try:
        inv = facts["viewports"]["wide"]["inventory"]
        if eid in TEXTS:
            return exact_text(inv, TEXTS[eid])
        if eid in NUMBERS:
            return number(inv, *NUMBERS[eid])
        if eid in FIELDS:
            return field_text(inv, *FIELDS[eid])
        if eid in STYLES:
            return item_style(inv, *STYLES[eid])
        if eid.startswith("DR-"):
            return dynamic(eid, facts["dynamic"])
        return page_rows(eid, facts["viewports"]) if eid.startswith("SR-01.") else label_styles(eid, inv) or geometry(eid, inv)
    except Exception:
        return None   # probe shape surprise -> keep Judge route


def transform(compiled, plan, packet, rows):
    if compiled.get("case_id") != CASE_ID or plan.get("case_id") != CASE_ID or packet.get("case_id") != CASE_ID:
        raise ValueError("Case255 proof identity mismatch")
    if (compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256")
            or packet.get("plan_sources") != plan.get("sources")):
        raise ValueError("Case255 proof source mismatch")
    result = copy.deepcopy(rows)
    facts = _facts(packet)
    if facts is None:
        return result
    for row in result:
        eid = row["evidence_id"]
        outcome = decide_row(eid, facts) if eid in PROGRAM_IDS else None
        if outcome is None:
            continue
        verdict, reason, details = outcome
        details = dict(details, probe_version=facts.get("version"), work_dir=facts.get("work_dir"))
        _replace(row, verdict, reason, details, ["page_facts:" + eid])
    return result
