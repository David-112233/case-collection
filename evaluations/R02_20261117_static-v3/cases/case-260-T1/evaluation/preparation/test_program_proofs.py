"""Local directed checks for the case-260 program checks and Judge images (0 API); never reads model outputs.

Variants are GT with one thing changed on purpose, plus the frame built in a completely different way (one inline SVG).
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE, ROOT = HERE.parents[1], HERE.parents[5]
sys.path[:0] = [str(HERE), str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common")]
import case_program_proofs as proofs

IDS = sorted(proofs.PROGRAM_IDS)
ALL = {k: "PASS" for k in IDS}
FRAME = {k: "JUDGE" for k in IDS if k not in ("SR-01.C1", "SR-01.C8")}
gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")


def css(extra, body=""):
    assert gt.count("</style>") == 1 and gt.count("<body>") == 1
    return gt.replace("</style>", extra + "\n</style>").replace("<body>", "<body>" + body)


def svg_frame():
    """The same drawing without CSS 3D: every bar segment is flat polygons, painted back to front per gap rule."""
    s, c = 418 / 12.8, 3 ** 0.5 / 2
    at = lambda p, o: (o[0] + (p[0] - p[1]) * c * s, o[1] + ((p[0] + p[1]) / 2 - p[2]) * s)
    colours = {"right": "#ff6347", "left": "#993b2b", "top": "#cc4f39"}

    def box(lo, hi, o):
        (a, b, z), (A, B, Z) = lo, hi
        faces = {"top": [(a, b, Z), (A, b, Z), (A, B, Z), (a, B, Z)], "right": [(A, b, z), (A, B, z), (A, B, Z), (A, b, Z)],
                 "left": [(a, B, z), (A, B, z), (A, B, Z), (a, B, Z)]}
        return "".join('<polygon fill="%s" points="%s"/>' % (colours[k], " ".join("%.2f,%.2f" % at(p, o) for p in f))
                       for k, f in faces.items())
    arm = {"+x": ((1, 0, 0), (3, 1, 1)), "-x": ((-2, 0, 0), (0, 1, 1)), "+y": ((0, 1, 0), (1, 3, 1)),
           "-y": ((0, -2, 0), (1, 0, 1)), "+z": ((0, 0, 1), (1, 1, 3)), "-z": ((0, 0, -2), (1, 1, 0))}
    back, front = ["-x", "-y", "-z"], ["+x", "+y", "+z"]
    pieces = {(0, 0, 0): back + front, (0, 0, 5.4): ["+x", "+y", "-z"], (0, 0, -5.4): ["-x", "-y", "+z"],
              (5.4, 0, 0): ["-x", "+y", "+z"], (-5.4, 0, 0): ["+x", "-y", "-z"], (0, 5.4, 0): ["+x", "-y", "+z"],
              (0, -5.4, 0): ["-x", "+y", "-z"]}
    layers = [[], [], []]
    for shift, arms in pieces.items():
        x, y = at(shift, (400, 400))
        o = (x, y)
        for a in arms:
            layers[0 if a in back and a != "-z" else 1 if a == "-z" else 2].append(box(*arm[a], o))
        layers[1].append(box((0, 0, 0), (1, 1, 1), o))
    return ('<!DOCTYPE html><html><head><style>html,body{margin:0;height:100%;overflow:hidden;background:#BADA55}svg{position:absolute;'
            'left:50%;top:50%;margin:-400px}</style></head><body><svg width="800" height="800">' + "".join(map("".join, layers)) + "</svg></body></html>")


cases = {
    "gt": (gt, ALL),
    "svg_frame": (svg_frame(), ALL),
    "far_left": (css(".pane{left:30%}"), {**ALL, "SR-01.C4": "FAIL"}),
    "slightly_left": (css(".pane{left:44%}"), {**ALL, "SR-01.C4": "JUDGE"}),
    "near_top": (css(".pane{top:26%}"), {**ALL, "SR-01.C5": "FAIL"}),
    "half_size": (css(".pane{transform:scale(.5)}"), {"SR-01.C6": "FAIL", "SR-01.C7": "PASS", "SR-01.C4": "PASS"}),
    "large": (css(".pane{transform:scale(1.8);top:46%}"), {"SR-01.C6": "FAIL", "SR-02.C3": "PASS"}),
    "shrinks_when_narrow": (css("@media(max-width:800px){.pane{transform:scale(.6)}}"), {**ALL, "SR-01.C7": "FAIL"}),
    "scrolls": (css("html,body{overflow:auto}body{height:1500px}"), {"SR-01.C8": "FAIL", "SR-01.C1": "PASS"}),
    "inner_scroller": (css("", '<div style="position:absolute;inset:0;overflow:auto;z-index:9"><div style="height:3000px;padding:60px;color:#333">notes</div></div>'),
                       {"SR-01.C8": "JUDGE", "SR-01.C1": "PASS"}),
    # overflow that the page hides must not count as scrolling, nor move or resize the page image
    "hidden_overflow": (css("html{overflow:hidden}", '<div style="position:absolute;left:0;top:0;width:1900px;height:1500px"></div>'), ALL),
    "dark_green": (css("body{background:#1f5a1f}"), {**ALL, "SR-01.C1": "FAIL"}),
    "teal": (css("body{background:#55dac0}"), {**ALL, "SR-01.C1": "FAIL"}),
    "other_lime": (css("body{background:#c5e34b}"), ALL),
    "gradient": (css("body{background:linear-gradient(#cdf06a,#a2c03a);height:100vh}"), {"SR-01.C2": "JUDGE"}),
    "squashed": (css(".pane{transform:scaleY(.75)}"), {"SR-02.C3": "JUDGE", "SR-02.C4": "JUDGE", "SR-01.C6": "JUDGE"}),
    "flat_top": (css(".pane{transform:rotate(30deg)}"), {"SR-02.C3": "JUDGE", "SR-02.C4": "JUDGE"}),
    "tilted": (css(".pane{transform:rotate(12deg)}"), {"SR-02.C3": "JUDGE", "SR-02.C4": "JUDGE"}),
    "title_added": (css("", '<h1 style="position:absolute;top:8px;left:40px;color:#333;font:700 40px sans-serif">Impossible cube</h1>'),
                    {"SR-01.C2": "JUDGE", "SR-01.C8": "PASS"}),
    "nothing_drawn": (css(".pane{display:none}"), {**ALL, **FRAME}),
}


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c260t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")],
                   check=True, timeout=150)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    return {eid: proofs.decide_row(eid, facts) for eid in IDS}, facts


report, ok = {}, True
with ThreadPoolExecutor(2 * (os.cpu_count() or 4)) as pool:
    results = dict(zip(cases, pool.map(lambda c: probe(c[0]), cases.values())))
for name, (html, expected) in cases.items():
    decided, facts = results[name]
    got = {eid: (r[0] if r else "JUDGE") for eid, r in decided.items()}
    match = all(got[k] == v for k, v in expected.items())
    ok &= match
    report[name] = {"got": got, "expected": expected, "match": match, "facts": facts["viewports"]}

# Judge images: what one request really gets, for GT and three variants
import build_light_plan
import judge_images
from playwright.sync_api import sync_playwright
from PIL import Image
import swiftshader_launch
swiftshader_launch.install()
from scripts.eval_rules_generation.runtime import light_judge as legacy
from scripts.eval_rules_generation.runtime.common import sha
keys, work = build_light_plan.RUNTIME_KEYS, Path(tempfile.mkdtemp(prefix="c260v_"))
SHOWN = {"gt": 3, "far_left": 3, "hidden_overflow": 3, "large": 2, "nothing_drawn": None}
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
for name, scale in SHOWN.items():
    judge_images.SUBJECT_HTML = str(work / (name + ".html"))
    sent = {}
    for eid in ("SR-01.C3", "SR-05.C10"):
        request = {"evidence_id": eid, "samples": [{"sample_id": "s", "state_templates": ["wide"], "asset_ids": ["doc"]}],
                   "assets": [{"asset_id": "doc", "kind": "document_context", "path": name + ".png", "sha256": sha(work / (name + ".png"))}]}
        judge_images.image_sources(request, work, {**keys, "light_asset_directory": str(work / "crops")})
        by_id = {a["asset_id"]: a for a in request["assets"]}
        sent[eid] = [by_id[a] for a in request["samples"][0]["asset_ids"]]
    page_size = Image.open(legacy._source_path(sent["SR-05.C10"][0], work)).size
    good = page_size == (1280, 900) and len(sent["SR-01.C3"]) == 1 and len(sent["SR-05.C10"]) == (1 if scale is None else 2)
    entry = {"page_image": page_size}
    if scale is not None:
        view, box = sent["SR-05.C10"][1], results[name][1]["viewports"]["wide"]["frame_box"]
        b = view["crop_box_css_px"]
        good &= view["device_scale_factor"] == scale and b[0] <= box[0] and b[1] <= box[1] and b[2] >= box[2] and b[3] >= box[3]
        entry.update(view=[view["width"], view["height"]], scale=view["device_scale_factor"], crop=b, frame=box)
    ok &= good
    report["judge_images"][name] = {**entry, "match": bool(good)}
report["all_match"] = bool(ok)
(HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for name in cases:
    if not report[name]["match"]:
        print("MISMATCH", name, {k: (report[name]["got"][k], v) for k, v in cases[name][1].items() if report[name]["got"][k] != v},
              {k: v for k, v in report[name]["facts"]["wide"].items()})
print(report["judge_images"])
print("all_match", report["all_match"], len(cases), "variants")
sys.exit(0 if ok else 1)
