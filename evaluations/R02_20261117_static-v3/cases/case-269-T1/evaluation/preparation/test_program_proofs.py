"""Local directed checks for the case-269 program checks and Judge images (0 API); never reads model outputs.

Variants are GT with one thing changed on purpose, plus the scene drawn in a completely different way (one inline SVG with
other shades of the same colours).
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
SKY = ("SR-02.C1", "SR-02.C2", "SR-02.C3", "SR-02.C4")
NO_SKY = {k: "JUDGE" for k in SKY}
gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")


def css(extra, body=""):
    assert gt.count("</style>") == 1 and gt.count("<body>") == 1
    return gt.replace("</style>", extra + "\n</style>").replace("<body>", "<body>" + body)


def sky(gradient):
    return css(".canvasbox{background-image:none;background:%s}" % gradient)


def svg_scene():
    """The same scene as one inline SVG, slightly other shades and size."""
    def layer(width, start, crest, sag, colour):
        path, x = f"M{start} 320V{crest}", start
        while x < 300:
            path += f"A{width / 2} {sag} 0 0 0 {x + width} {crest}"
            x += width
        return f'<path fill="{colour}" d="{path}V320Z"/>'
    ship = ('<path d="M120 152l7-35h24l-7 35zM150 152l7-35h24l-7 35z"/><path fill="#f00" d="M124 132l3-15h24l-3 15zM154 132l3-15h24l-3 15z"/>'
            '<path fill="#fff" d="M95 152h90l20 25H75z"/><path d="M39 168h60l9 8h141v31H82z"/><path fill="#f00" d="M58 185h52l7 6h132v6H71z"/>'
            '<circle cx="130" cy="165" r="4"/><circle cx="147" cy="165" r="4"/><circle cx="163" cy="165" r="4"/><path d="M88 158h18l-3 6H85z"/>')
    return ('<!DOCTYPE html><html><head><style>body{margin:0}svg{display:block;margin:10px auto;width:310px;height:310px}</style></head><body>'
            '<svg viewBox="0 0 300 300"><defs><clipPath id="c"><rect width="300" height="300" rx="28"/></clipPath><linearGradient id="g" x2="0" y2="1">'
            '<stop offset=".3" stop-color="#3a7fc8"/><stop offset=".62" stop-color="#8cbbec"/></linearGradient></defs><g clip-path="url(#c)">'
            '<rect width="300" height="300" fill="url(#g)"/>' + layer(30, 0, 172, 11, "#5a55e0") + ship + layer(60, -45, 185, 22, "#2a2aa8")
            + layer(120, -15, 216, 27, "#12124e") + "</g></svg></body></html>")


cases = {
    "gt": (gt, ALL),
    "svg_scene": (svg_scene(), ALL),
    "at_left": (css(".canvasbox{margin:0}"), {**ALL, "SR-01.C7": "FAIL"}),
    "mid_page": (css(".canvasbox{margin-top:290px}"), {**ALL, "SR-01.C8": "FAIL"}),
    "gap_60": (css(".canvasbox{margin-top:60px}"), {**ALL, "SR-01.C8": "JUDGE"}),
    "touching_top": (css("body{margin-top:0}"), {"SR-01.C8": "JUDGE", "SR-01.C1": "JUDGE", "SR-01.C11": "PASS"}),
    "large": (css(".canvasbox{zoom:2}"), {"SR-01.C10": "FAIL", "SR-01.C3": "PASS", "SR-01.C8": "PASS"}),
    "a_bit_larger": (css(".canvasbox{zoom:1.4}"), {"SR-01.C10": "JUDGE", "SR-01.C3": "PASS"}),
    "tiny": (css(".canvasbox{zoom:.4}"), {"SR-01.C10": "FAIL", "SR-01.C3": "PASS"}),
    "grows_with_page": (css("@media(min-width:1500px){.canvasbox{zoom:1.5}}"), {**ALL, "SR-01.C9": "FAIL"}),
    "shrinks_on_phone": (css("@media(max-width:500px){.canvasbox{zoom:.7}}"), {**ALL, "SR-01.C9": "FAIL"}),
    "wide_picture": (css(".canvasbox{width:440px}"), {"SR-01.C3": "FAIL"}),
    "slightly_wide": (css(".canvasbox{width:330px}"), {"SR-01.C3": "JUDGE"}),
    "grey_page": (css("body{background:#d0d4da}"), {**ALL, "SR-01.C1": "FAIL"}),
    "off_white_page": (css("body{background:#f6f6f4}"), {**ALL, "SR-01.C1": "JUDGE"}),
    "drop_shadow": (css(".canvasbox{box-shadow:0 8px 24px rgba(0,0,0,.25)}"), {"SR-01.C6": "JUDGE"}),
    "dark_border": (css(".canvasbox{border:5px solid #333}"), {"SR-01.C6": "JUDGE"}),
    "title_below": (css("", '<h1 style="position:absolute;top:400px;left:40px;color:#333;font:700 40px sans-serif">Ship</h1>'),
                    {"SR-01.C1": "JUDGE", "SR-01.C7": "JUDGE", "SR-01.C11": "PASS"}),
    "scrolls": (css("body{height:1500px}"), {**ALL, "SR-01.C11": "FAIL"}),
    "inner_scroller": (css("", '<div style="position:absolute;inset:0;overflow:auto;z-index:9"><div style="height:3000px;padding:360px 60px;color:#333">notes</div></div>'),
                       {"SR-01.C11": "JUDGE"}),
    # overflow that the page hides must not count as scrolling, nor move or resize the page image
    "hidden_overflow": (css("html{overflow:hidden}", '<div style="position:absolute;left:0;top:0;width:2400px;height:1700px"></div>'), ALL),
    "one_colour_sky": (sky("rgb(53,123,199)"), {**ALL, "SR-02.C1": "FAIL", "SR-02.C3": "JUDGE", "SR-02.C4": "JUDGE"}),
    "upside_down_sky": (sky("linear-gradient(#89b8eb,#357bc7 60%)"), {**ALL, "SR-02.C1": "FAIL", "SR-02.C2": "JUDGE", "SR-02.C3": "JUDGE", "SR-02.C4": "JUDGE"}),
    "even_gradient": (sky("linear-gradient(rgb(53,123,199),rgb(137,184,235) 62%)"), {**ALL, "SR-02.C3": "JUDGE"}),
    "sunset_sky": (sky("linear-gradient(#e0702a 33%,#f7d08a 66%)"), {**ALL, "SR-02.C1": "JUDGE", "SR-02.C2": "FAIL", "SR-02.C3": "JUDGE", "SR-02.C4": "JUDGE"}),
    "white_horizon": (sky("linear-gradient(rgb(53,123,199) 33%,#fff 60%)"), {**ALL, "SR-02.C1": "JUDGE", "SR-02.C3": "JUDGE", "SR-02.C4": "JUDGE"}),
    "cloud": (gt.replace('<div class="canvasbox">', '<div class="canvasbox"><div style="left:215px;top:40px;width:50px;height:20px;border-radius:10px;background:#fff"></div>'),
              {**ALL, **NO_SKY}),
    "full_page_scene": (css(".canvasbox{width:100vw;height:100vh;border-radius:0;margin:0}body{margin:0;overflow:hidden}"),
                        {k: "JUDGE" for k in ("SR-01.C1", "SR-01.C3", "SR-01.C10")}),
    "nothing_drawn": (css(".canvasbox{display:none}"), {**{k: "JUDGE" for k in IDS}, "SR-01.C11": "PASS"}),
}
SHOWN = {"gt": 4, "svg_scene": 4, "mid_page": 4, "hidden_overflow": 4, "large": 2.5, "nothing_drawn": None}


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c269t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")],
                   check=True, timeout=150)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    return {eid: proofs.decide_row(eid, facts) for eid in IDS}, facts


report, ok = {}, True
with ThreadPoolExecutor(3 * (os.cpu_count() or 4)) as pool:
    results = dict(zip(cases, pool.map(lambda c: probe(c[0]), cases.values())))
for name, (html, expected) in cases.items():
    decided, facts = results[name]
    got = {eid: (r[0] if r else "JUDGE") for eid, r in decided.items()}
    match = all(got[k] == v for k, v in expected.items())
    ok &= match
    report[name] = {"got": got, "expected": expected, "match": match, "facts": facts["viewports"]}

# Judge images: what one request really gets, for GT and some variants
import build_light_plan
import judge_images
from playwright.sync_api import sync_playwright
from PIL import Image
import swiftshader_launch
swiftshader_launch.install()
from scripts.eval_rules_generation.runtime import light_judge as legacy
from scripts.eval_rules_generation.runtime.common import sha
keys, work = build_light_plan.RUNTIME_KEYS, Path(tempfile.mkdtemp(prefix="c269v_"))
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
    for eid in ("SR-01.C10", "SR-01.C4", "SR-11.C5"):
        request = {"evidence_id": eid, "samples": [{"sample_id": "s", "state_templates": ["wide"], "asset_ids": ["doc"], "page_image": "doc"}],
                   "assets": [{"asset_id": "doc", "kind": "document_context", "path": name + ".png", "sha256": sha(work / (name + ".png"))}]}
        judge_images.image_sources(request, work, {**keys, "light_asset_directory": str(work / "crops")})
        by_id = {a["asset_id"]: a for a in request["assets"]}
        sent[eid] = [by_id[a] for a in request["samples"][0]["asset_ids"]]
    page_size = Image.open(legacy._source_path(sent["SR-11.C5"][0], work)).size
    want = 1 if scale is None else 2
    good = page_size == (1280, 900) and [len(sent[e]) for e in sent] == [1, want, want]
    entry = {"page_image": page_size}
    if scale is not None and good:
        view, box = sent["SR-11.C5"][1], results[name][1]["viewports"]["wide"]["picture_box"]
        b = view["crop_box_css_px"]
        good &= view["device_scale_factor"] == scale and b[0] <= box[0] and b[1] <= box[1] and b[2] >= box[2] and b[3] >= box[3]
        entry.update(view=[view["width"], view["height"]], scale=view["device_scale_factor"], crop=b, picture=box)
    ok &= good
    report["judge_images"][name] = {**entry, "match": bool(good)}
report["all_match"] = bool(ok)
(HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for name in cases:
    if not report[name]["match"]:
        print("MISMATCH", name, {k: (report[name]["got"][k], v) for k, v in cases[name][1].items() if report[name]["got"][k] != v},
              report[name]["facts"]["wide"])
print(report["judge_images"])
print("all_match", report["all_match"], len(cases), "variants")
sys.exit(0 if ok else 1)
