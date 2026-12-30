"""Local directed checks for the case-265 program checks and Judge images (0 API); never reads model outputs.

Variants are GT with one thing changed on purpose, plus the same papercut drawn in a completely different way (one inline SVG with arcs, blurred
strokes as shadows, slightly other colours). Expected values name the conditions a change is about; ALL means that nothing may move.
Names on the command line run only those variants and write nothing.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE, ROOT = HERE.parents[1], HERE.parents[5]
sys.path[:0] = [str(HERE), str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common")]
import case_program_proofs as proofs
from PIL import Image

IDS = sorted(proofs.PROGRAM_IDS)
ALL = {k: "PASS" for k in IDS}
gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")
of = lambda *names: [k for k in IDS if k.split(".")[0] in names]
judge = lambda *names: dict.fromkeys(of(*names), "JUDGE")


def css(extra, body="", base=gt):
    assert base.count("</head>") == 1
    return re.sub(r"<body>", lambda m: "<body>" + body, base.replace("</head>", "<style>" + extra + "</style></head>"), count=1)


def cut(pattern, new=""):
    out, n = re.subn(pattern, lambda m: new, gt, flags=re.S)
    assert n >= 1, pattern
    return out


def dots(change):
    """Every snow dot rewritten by change(cx, cy, r, opacity)."""
    return re.sub(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)" opacity="([\d.]+)"/>', lambda m: change(*map(float, m.groups())), gt)


circle = '<circle cx="%.1f" cy="%.1f" r="%.2f" opacity="%.2f"/>'


def redrawn(filters=False):
    tree_w = re.search(r'id="front-tree-1".*?\sd="([^"]+)"', gt, re.S).group(1)
    tree_d = re.search(r'id="tree-1".*?\sd="([^"]+)"', gt, re.S).group(1)
    stag = re.search(r'id="path10"\s*d="([^"]+)"', gt).group(1)
    snow = re.search(r'<svg id="snow"[^>]*>(.*?)</svg>', gt, re.S).group(1)

    def rounded(x, y, w, h, across, down):
        """A box with the four corner radii (percent) as one path, scaled down like a browser does."""
        a, d = [v * w / 100 for v in across], [v * h / 100 for v in down]
        k = min(1, w / max(a[0] + a[1], a[2] + a[3]), h / max(d[1] + d[2], d[0] + d[3]))
        (a1, a2, a3, a4), (d1, d2, d3, d4) = [v * k for v in a], [v * k for v in d]
        return ("M%f %f H%f A%f %f 0 0 1 %f %f V%f A%f %f 0 0 1 %f %f H%f A%f %f 0 0 1 %f %f V%f A%f %f 0 0 1 %f %fZ" %
                (x + a1, y, x + w - a2, a2, d2, x + w, y + d2, y + h - d3, a3, d3, x + w - a3, y + h, x + a4, a4, d4, x, y + h - d4, y + d1, a1, d1, x + a1, y))
    shape = [rounded(0, 0, 700, 500, (51, 49, 34, 66), (39, 66, 34, 61)), rounded(50, 25, 600, 450, (41, 44, 45, 64), (54, 65, 37, 57)),
             rounded(80, 50, 540, 400, (61, 41, 45, 64), (51, 68, 40, 54)), rounded(110, 75, 480, 350, (50,) * 4, (50,) * 4)]
    out = "".join('<clipPath id="c%d"><path d="%s"/></clipPath>' % (i, s) for i, s in enumerate(shape))
    if filters:
        out += '<filter id="n"><feGaussianBlur stdDeviation="3"/></filter><filter id="b" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="12"/></filter>'
        out += '<filter id="d"><feDropShadow dx="0" dy="3" stdDeviation="1" flood-opacity=".3"/></filter>'
    parts = ['<defs>' + out + '</defs>']
    for i, (s, colour) in enumerate(zip(shape, ("#3d6bdc", "#2a4a9a", "#1d3a80", "#172753"))):
        edge = ('<path d="%s" fill="none" stroke="#000" stroke-opacity=".45" stroke-width="%d" filter="url(#%s)"/>' % (s, 40 if i == 3 else 10, "b" if i == 3 else "n") if filters else
                "".join('<path d="%s" fill="none" stroke="#000" stroke-opacity=".05" stroke-width="%s"/>' % (s, 2 * (k + 1) * (3 if i == 3 else 1.5)) for k in range(10 if i == 3 else 7)))
        parts.append('<path d="%s" fill="%s"/><g clip-path="url(#c%d)">%s</g>' % (s, colour, i, edge))
    parts.append('<g fill="#fff" transform="translate(110 75)">' + snow + '</g><circle cx="247" cy="174" r="49" fill="#fff"/>')
    dark = '<g clip-path="url(#c2)"><svg x="%d" y="%d" width="270" height="382" viewBox="0 0 744.09448819 1052.3622047">' + ('<path filter="url(#d)" ' if filters else '<path transform="translate(0 8)" opacity=".3" d="' + tree_d + '"/><path ') + 'fill="#2d3c80" d="' + tree_d + '"/></svg></g>'
    parts += [dark % (80, 94), dark % (350, 110)]
    white = '<g clip-path="url(#c0)"><svg x="%d" y="%d" width="%d" height="%d" viewBox="0 0 131.33362 251.64629"><path transform="translate(-1250.9 -447.79)" fill="#fff" d="' + tree_w + '"/></svg></g>'
    parts += [white % (500, 117, 200, 383), white % (16, 149, 183, 351)]
    parts.append('<g clip-path="url(#c1)"><svg x="300" y="215.3" width="200" height="260.1" viewBox="0 0 114.62 149.05"><path transform="scale(.28222222)" fill="#fff" d="' + stag + '"/></svg></g>')
    return ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;height:100%;background:#d0ddfd}body{display:grid;place-items:center;overflow:hidden}'
            '.p{display:block;width:min(700px,95.6vw,140vh);height:auto;overflow:visible}</style></head><body><svg class="p" viewBox="0 0 700 500">' + "".join(parts) + "</svg></body></html>")


SMALL = "@media (max-width:731px),(max-height:499px){#container{transform:%s!important}}"
EVEN = "box-shadow:none!important;-webkit-box-shadow:none!important"
cases = {
    "gt": (gt, ALL), "redrawn": (redrawn(), ALL),
    "redrawn_with_filters": (redrawn(True), dict.fromkeys(IDS, "PASS|JUDGE")),      # the renderer may leave parts of it black: never a FAIL
    "hidden_overflow": (css("html{overflow:hidden}", '<div style="position:absolute;left:0;top:0;width:1900px;height:1700px"></div>'), ALL),
    # page
    "white_page": (css(":root{--main-background:#fff}"), {"SR-01.C1": "FAIL"}),
    "pink_page": (css(":root{--main-background:#ffd9e0}"), {**ALL, "SR-01.C1": "FAIL"}),
    "striped_page": (css("#container{background:repeating-linear-gradient(0deg,#cedcff 0 20px,#c0d0f8 20px 40px)}"), {"SR-01.C2": "JUDGE"}),
    "scrolls": (css("body::after{content:'';position:absolute;top:0;width:1px;height:1600px}"), {"SR-01.C4": "FAIL"}),
    "snow_falls": (css("#snow{animation:f 3s linear infinite}@keyframes f{to{transform:translateY(60px)}}"), {"DR-01.C1": "FAIL"}),
    "deer_reacts": (css("#stag:hover{transform:translateY(-8px)}"), {"DR-01.C1": "PASS", "DR-01.C2": "FAIL"}),
    "moon_clicks": (cut(r'<div id="container">', '<div id="container" onclick="document.getElementById(\'moon\').style.width=\'80px\'">'), {"DR-01.C1": "PASS", "DR-01.C2": "FAIL"}),
    # papercut as a whole
    "at_left": (css("#container{left:-220px}"), {"SR-02.C2": "FAIL"}),
    "stretched": (css("@media (min-width:1000px){#container{transform:scaleX(1.35)}}"), {"SR-02.C3": "FAIL"}),
    "small": (css("@media (min-width:1000px){#container{transform:scale(.6)}}"), {"SR-02.C4": "FAIL", "SR-02.C5": "PASS", "SR-04.C4": "PASS", "SR-08.C4": "PASS"}),
    "grows": (css("@media (min-width:1000px){#container{transform:scale(calc(100vw / 1280px))}}"), {"SR-02.C5": "FAIL", "SR-02.C4": "PASS"}),
    "does_not_shrink": (css(SMALL % "none"), {"SR-02.C6": "FAIL", "SR-02.C8": "FAIL"}),
    "squeezed_when_small": (css(SMALL % "scale(.62,.75)"), {"SR-02.C7": "FAIL"}),
    "touches_edge": (css(SMALL % "scale(min(100vw / 700px, 100vh / 500px))"), {"SR-02.C8": "FAIL", "SR-02.C6": "PASS"}),
    # layers
    "three_layers": (css("#layer-3{background:none;" + EVEN + "}"), {"SR-03.C1": "JUDGE", "SR-03.C12": "JUDGE", "SR-03.C10": "JUDGE"}),
    "plain_ellipses": (css(".layer{border-radius:50%!important}"), {"SR-03.C1": "PASS", "SR-03.C3": "JUDGE", "SR-03.C7": "PASS", "SR-03.C13": "JUDGE"}),
    "leans_other_way": (css("#layer-1{border-radius:49% 51% 66% 34% / 66% 39% 61% 34%}"), {"SR-03.C3": "FAIL"}),
    "inner_blob": (css("#layer-4{border-radius:68% 32% 40% 60% / 62% 40% 60% 38%}"), {"SR-03.C7": "JUDGE"}),
    "inner_small": (css("#layer-4{width:200px;height:150px}"), {"SR-03.C8": "FAIL"}),
    "green_layer": (css(":root{--layer-1-background:#3a9d5b}"), {"SR-03.C9": "FAIL"}),
    "order_reversed": (css(":root{--layer-1-background:rgb(28,55,122);--layer-3-background:rgb(64,110,226)}"), {"SR-03.C10": "JUDGE", "SR-03.C9": "JUDGE"}),
    "two_alike": (css(":root{--layer-3-background:rgb(40,71,149)}"), {"SR-03.C10": "JUDGE"}),
    "light_sky": (css(":root{--layer-4-background:rgb(150,180,240)}"), {"SR-03.C11": "JUDGE"}),
    "grey_sky": (css(":root{--layer-4-background:rgb(56,56,56)}"), {"SR-03.C11": "FAIL"}),
    "no_layer_shadows": (css(".layer{" + EVEN + "}"), {"SR-03.C1": "PASS", "SR-03.C12": "PASS", "SR-03.C14": "JUDGE", "SR-03.C16": "JUDGE"}),
    "inner_shadow_narrow": (css("#layer-4{box-shadow:1px 1px 13px 2px rgb(0 0 0/45%) inset!important}"), {"SR-03.C14": "PASS", "SR-03.C16": "JUDGE"}),
    "second_layer_lower": (css("#layer-2{margin-top:36px}"), {"SR-03.C12": "JUDGE"}),
    # moon and snow
    "moon_right": (css("#moon{left:330px;top:40px}"), {"SR-04.C2": "FAIL"}),
    "moon_small": (css("#moon{width:34px;height:34px;left:183px;top:73px}"), {"SR-04.C4": "FAIL"}),
    "crescent": (css("#moon{clip-path:path('M50 0A50 50 0 1 1 50 100A70 70 0 0 0 50 0Z')}"), {"SR-04.C1": "JUDGE", "SR-04.C3": "JUDGE"}),
    "oval_moon": (css("#moon{height:76px}"), {"SR-04.C3": "JUDGE"}),
    "cream_moon": (css("#moon{background:#fff0e2}"), {**ALL, "SR-04.C5": "FAIL"}),
    "yellow_moon": (css("#moon{background:#ffe680}"), judge("SR-04")),
    "no_moon": (css("#moon{display:none}"), {**judge("SR-04"), "SR-06.C2": "JUDGE"}),
    "two_moons": (cut(r'<div id="moon"></div>', '<div id="moon"></div><div style="position:absolute;left:250px;top:60px;width:60px;height:60px;border-radius:50%;background:#fff"></div>'), judge("SR-04")),
    "no_snow": (css("#snow{display:none}"), judge("SR-05")),
    "blizzard": (cut(r'(?=</svg></div>\s*<div id="moon">)', "".join(circle % (30 + i * 37 % 430, 20 + i * 53 % 310, 1 + i % 3 * .7, .9) for i in range(240))), {"SR-05.C1": "JUDGE"}),
    "equal_dots": (dots(lambda x, y, r, o: circle % (x, y, 2, o)), {"SR-05.C4": "JUDGE"}),
    "all_bright": (dots(lambda x, y, r, o: circle % (x, y, r, 1)), {"SR-05.C6": "JUDGE"}),
    "yellow_snow": (cut(r'viewBox="0 0 480 350" fill="#fff"', 'viewBox="0 0 480 350" fill="#ffe27a"'), {"SR-05.C5": "JUDGE"}),
    # trees
    "green_back_trees": (css(":root{--tree-1-fill:#2f6b45;--tree-2-fill:#2f6b45}"), {"SR-06.C7": "FAIL"}),
    "white_back_trees": (css(":root{--tree-1-fill:#fff;--tree-2-fill:#fff}"), judge("SR-06")),
    "one_back_tree": (cut(r'<svg id="tree-1".*?</svg>'), judge("SR-06")),
    "short_back_trees": (css("#tree-1,#tree-2{clip-path:inset(56% 0 0 0)}"), {"SR-06.C5": "JUDGE", "SR-06.C1": "JUDGE"}),
    "left_back_tree_lower": (css("#tree-1{top:86px}"), {"SR-06.C6": "FAIL"}),
    "one_front_tree": (cut(r'<svg id="front-tree-2".*?</svg>'), judge("SR-07")),
    "pink_front_trees": (css(":root{--tree-3-fill:#ffe4e4;--tree-5-fill:#ffe4e4}"), {"SR-07.C10": "FAIL", "SR-07.C9": "PASS"}),
    "right_front_tree_lower": (css("#front-tree-1{bottom:-50px}"), {"SR-07.C9": "FAIL"}),
    "right_front_tree_small": (css("#front-tree-1{width:112px;right:24px;bottom:60px}"), {"SR-07.C7": "FAIL"}),
    "slim_front_tree": (css("#front-tree-1{transform:scaleX(.55);transform-origin:right}"), {"SR-07.C6": "JUDGE"}),
    # deer
    "deer_left": (css("#stag{transform:translateX(-116px) scale(.8)}"), {"SR-08.C2": "FAIL"}),
    "deer_touches_left_tree": (css("#stag{right:330px}"), {"SR-08.C2": "JUDGE"}),
    "deer_small": (css("#stag{transform:scale(.5);transform-origin:60% 73%}"), {"SR-08.C4": "JUDGE", "SR-08.C2": "JUDGE"}),
    "deer_short": (css("#stag{transform:scale(.62);transform-origin:80% 73%}"), {"SR-08.C4": "JUDGE"}),
    "deer_floats": (css("#stag{bottom:-90px}"), {"SR-08.C3": "JUDGE"}),
    "pink_deer": (css("#stag{fill:#ffe4e4}"), {"SR-08.C5": "FAIL", "SR-08.C4": "PASS"}),
    "no_deer": (css("#stag{display:none}"), judge("SR-08")),
    "nothing_drawn": (css("#container>*{display:none}"), {k: "JUDGE" for k in IDS if k not in ("SR-01.C1", "SR-01.C2", "SR-01.C4", "DR-01.C1", "DR-01.C2")}),
}


def keep(name, work):
    """The 3x picture of an unexpected result, next to this script; not part of the record on main."""
    (HERE / "test_mismatch").mkdir(exist_ok=True)
    for size in ("wide", "narrow", "short"):
        shutil.copyfile(work / (size + ".png"), HERE / "test_mismatch" / (name + "_" + size + ".png"))


def probe(name):
    html_text, expected = cases[name]
    work = Path(tempfile.mkdtemp(prefix="c265t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    skip = [part for part, ids in (("scroll", ["SR-01.C4"]), ("dynamic", ["DR-01.C1", "DR-01.C2"])) if not set(ids) & set(expected)]
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS, "skip": skip, "keep": str(work)}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")], check=True, timeout=240)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    decided = {eid: proofs.decide_row(eid, facts) for eid in IDS}
    ok = all((decided[k][0] if decided[k] else "JUDGE") in v.split("|") for k, v in expected.items())
    if not ok or "shot_again" in facts:
        keep(name, work)
    shutil.rmtree(work)
    return decided, facts


picked = [n for n in cases if n in sys.argv[1:]] or list(cases)
report, ok = {}, True
with ThreadPoolExecutor(os.cpu_count() or 4) as pool:
    for name, (decided, facts) in zip(picked, pool.map(probe, picked)):
        expected = cases[name][1]
        got = {eid: (r[0] if r else "JUDGE") for eid, r in decided.items()}
        match = all(got[k] in v.split("|") for k, v in expected.items())
        ok &= match
        skipped = [k for k in IDS if (k == "SR-01.C4" or k.startswith("DR")) and k not in expected]
        report[name] = {"match": match, "expected": expected, "got": got, "not_measured": skipped,
                        "failed_with": {k: decided[k][1:] for k in IDS if got[k] == "FAIL"}, "picture": facts["viewports"]["wide"]["picture"], "shot_again": facts.get("shot_again"), "not_used": facts.get("not_used")}
        if facts.get("shot_again"):
            print("shot again", name, facts["shot_again"], "not used", facts.get("not_used"))
        print("ok      " if match else "MISMATCH", name, {k: (got[k], v) for k, v in expected.items() if got[k] not in v.split("|")},
              "| also FAIL:", [k for k in IDS if got[k] == "FAIL" and expected.get(k) != "FAIL"], "| also JUDGE:", [k for k in IDS if got[k] == "JUDGE" and k not in expected and k not in skipped], flush=True)
if len(picked) < len(cases):
    sys.exit(0 if ok else 1)

# Judge images: what one request really gets, for GT and some variants
import build_light_plan
import judge_images
from playwright.sync_api import sync_playwright
import swiftshader_launch
swiftshader_launch.install()
from scripts.eval_rules_generation.runtime import light_judge as legacy
from scripts.eval_rules_generation.runtime.common import sha
keys, work = build_light_plan.RUNTIME_KEYS, Path(tempfile.mkdtemp(prefix="c265v_"))
SHOWN = {"gt": True, "redrawn": True, "hidden_overflow": True, "small": True, "nothing_drawn": False}
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chromium", headless=True)
    for name in SHOWN:
        (work / (name + ".html")).write_text(cases[name][0], encoding="utf-8")
        page = browser.new_page(viewport=keys["visible_page"]["state_viewports"]["wide"])
        page.goto((work / (name + ".html")).as_uri())
        page.wait_for_timeout(500)
        page.screenshot(path=work / (name + ".png"), full_page=True)
    browser.close()
judge_images._ORIGINAL = lambda request, directory, config: request["assets"]
report["judge_images"] = {}
WANT = {"SR-01.C3": [], "SR-03.C2": ["papercut"], "SR-05.C7": ["sky"], "SR-08.C12": ["deer", "papercut"]}
for name, found in SHOWN.items():
    judge_images.SUBJECT_HTML = str(work / (name + ".html"))
    good, entry = True, {}
    for eid, views in WANT.items():
        request = {"evidence_id": eid, "samples": [{"sample_id": "s", "page_image": True, "state_templates": ["wide"], "asset_ids": ["doc"]}],
                   "assets": [{"asset_id": "doc", "kind": "document_context", "path": name + ".png", "sha256": sha(work / (name + ".png"))}]}
        judge_images.image_sources(request, work, {**keys, "light_asset_directory": str(work / "crops")})
        by_id = {a["asset_id"]: a for a in request["assets"]}
        sent = [by_id[a] for a in request["samples"][0]["asset_ids"]]
        good &= [a["kind"] for a in sent[1:]] == [v + "_view" for v in views] and Image.open(legacy._source_path(sent[0], work)).size == (1280, 900)
        entry[eid] = [[a["kind"], a.get("width"), a.get("height"), a.get("crop_box_css_px")] for a in sent[1:]]
    how = judge_images.render()[0]["found_by"]
    good &= (how["papercut"] == how["deer"] == "found in the picture") == found
    ok &= good
    report["judge_images"][name] = {"views": entry, "found_by": how, "match": bool(good)}
report["all_match"] = bool(ok)
(HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print({k: v["match"] for k, v in report["judge_images"].items()})
print("all_match", report["all_match"], len(cases), "variants")
sys.exit(0 if ok else 1)
