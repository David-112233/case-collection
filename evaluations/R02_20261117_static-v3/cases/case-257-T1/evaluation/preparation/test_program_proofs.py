"""Local directed checks for case-257 program proofs and the images sent to the Judge (0 API).

Runs the probe on GT and on synthetic mutations of GT written to a temporary directory; never reads
model outputs. Mutations edit GT text only to build the synthetic pages; the probe never uses class names.
"""
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE = HERE.parents[1]
ROOT = HERE.parents[5]
sys.path[:0] = [str(HERE), str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common")]
import case_program_proofs as proofs

IDS = sorted(proofs.PROGRAM_IDS)
ALL_PASS = {eid: "PASS" for eid in IDS}


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c257t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")],
                   check=True, timeout=300)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    return {eid: proofs.decide_row(eid, facts) for eid in IDS}, facts


gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")


def css(extra):
    return gt.replace("</style>", extra + "</style>", 1)


def body(extra):
    return gt.replace("<body>", "<body>" + extra, 1)


J = "JUDGE"
C = lambda *n: ["SR-01.C%d" % k for k in n]
HOUSE = C(5, 6, 7, 8, 9, 10)
# Two dark blocks past the right and the bottom edge of the window: unseen when the page hides its overflow.
OUTSIDE = ("<i style='position:absolute;left:calc(100vw + 60px);top:200px;width:300px;height:300px;background:#333'></i>"
           "<i style='position:absolute;left:100px;top:calc(100vh + 100px);width:300px;height:200px;background:#333'></i>")
cases = {
    "gt": (gt, ALL_PASS),
    "white_background": (css("body{background:#fff}"), {**ALL_PASS, "SR-01.C1": "FAIL"}),
    "gradient_background": (css("html{min-height:100%;background:linear-gradient(#efe8dd,#c9b79a)}body{background:none}"),
                            {"SR-01.C2": "FAIL", **{e: J for e in HOUSE}}),
    "extra_title": (body("<p style='position:absolute;left:900px;top:820px;font:20px serif'>Wooden house</p>"),
                    {e: J for e in HOUSE}),
    "soft_shadow_below": (body("<i style='position:absolute;left:100px;top:600px;width:900px;height:160px;"
                               "background:radial-gradient(closest-side,rgba(0,0,0,.3),transparent)'></i>"),
                          {e: J for e in C(5, 6, 7, 8, 9)}),
    "card_behind": (body("<i style='position:absolute;left:12px;top:30px;width:1090px;height:630px;background:#fff'></i>"),
                    {e: J for e in C(2, 7, 8)}),
    "hidden_overflow": (css("html,body{overflow:hidden}") .replace("<body>", "<body>" + OUTSIDE, 1), ALL_PASS),
    "reachable_overflow": (body(OUTSIDE), {e: J for e in C(5, 6, 7, 8, 9)}),
    "small_house": (css("body{zoom:.6}"), {"SR-01.C7": "FAIL", "SR-01.C8": "PASS"}),
    "lower_on_page": (css("article.scene{margin-top:230px}"), {"SR-01.C5": "FAIL", "SR-01.C8": "PASS", "SR-01.C9": "PASS"}),
    "stuck_right": (css("@media(min-width:1600px){article.scene{position:relative;left:380px}}"),
                    {"SR-01.C6": "FAIL", "SR-01.C9": "PASS"}),
    "grows_when_wide": (css("@media(min-width:1600px){body{zoom:1.4}}"), {"SR-01.C7": "PASS", "SR-01.C9": "FAIL"}),
    "no_shrink": (gt.replace("(max-width: 1279px)", "(max-width: 1px)", 1), {"SR-01.C7": "PASS", "SR-01.C10": "FAIL"}),
}
report = {}
ok = True
assert all(name == "gt" or html != gt for name, (html, _) in cases.items()), "a mutation did not apply"
with ThreadPoolExecutor(max_workers=4) as pool:
    probed = dict(zip(cases, pool.map(lambda c: probe(c[0]), cases.values())))
for name, (html, expected) in cases.items():
    results, facts = probed[name]
    got = {eid: (r[0] if r else J) for eid, r in results.items()}
    match = all(got[k] == v for k, v in expected.items())
    ok &= match
    report[name] = {"got": got, "expected": expected, "match": match, "facts": facts}

# Images and text sent to the Judge, on GT and on pages with overflow that is hidden or reachable
import light_content_zoom as zoom
import detail_views
from PIL import Image
import swiftshader_launch
swiftshader_launch.install()
from playwright.sync_api import sync_playwright
import judge_notes
from build_light_plan import MIRRORED_NOTE, RUNTIME_KEYS, mirrored_notes

work = Path(tempfile.mkdtemp(prefix="c257v_"))
zoom._ORIGINAL = lambda request, directory, config: request["assets"]
SENT = {**RUNTIME_KEYS, "light_asset_directory": str(work / "sent")}
PAGES = {"gt": {"wide": [1280, 916], "narrow": [500, 816]}, "hidden_overflow": {"wide": [1280, 900], "narrow": [500, 800]},
         "reachable_overflow": {"wide": [1640, 1200], "narrow": [860, 1100]}}
shots = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chromium", headless=True)
    for name, sizes in PAGES.items():
        (work / (name + ".html")).write_text(cases[name][0], encoding="utf-8")
        for state in sizes:
            page = b.new_page(viewport=proofs.VIEWPORTS[state], device_scale_factor=1)
            page.goto((work / (name + ".html")).as_uri()); page.wait_for_timeout(500)
            shot = work / f"{name}-{state}.png"
            page.screenshot(path=str(shot), full_page=True); page.close()
            shots[name, state] = {"asset_id": "doc-" + state, "kind": "document_context", "sample_id": state, "path": shot.name,
                                  "absolute_path": str(shot), "sha256": zoom.sha(shot)}
    b.close()


def sent(name, evidence_id, states):
    zoom.install(SENT, work / (name + ".html"))
    request = {"evidence_id": evidence_id,
               "samples": [{"sample_id": s, "state_templates": [s], "asset_ids": ["doc-" + s]} for s in states],
               "assets": [dict(shots[name, s]) for s in states]}
    assets = zoom.image_sources(request, work, SENT)
    pages = {a["sample_id"]: list(Image.open(a["absolute_path"]).size) for a in assets if a["kind"] == "document_context"}
    views = {a["asset_id"].rsplit("-", 1)[0]: a for a in assets if a["kind"] == zoom.KIND}
    return pages, views


view_boxes = {}
for name, sizes in PAGES.items():
    pages, views = sent(name, "SR-01.C10", ["wide", "narrow"])
    good = pages == sizes and not views
    good &= tuple(sent(name, "SR-06.C4", ["wide"])[1]) == detail_views.LOWER
    upper = sent(name, "SR-12.C7", ["wide"])[1]
    good &= tuple(upper) == detail_views.UPPER
    both = {**upper, **sent(name, "SR-02.C1", ["wide"])[1]}
    good &= tuple(both) == detail_views.UPPER + detail_views.LOWER
    good &= not sent(name, "SR-03.C4", ["wide"])[1]
    view_boxes[name] = {k: a["crop_box_css_px"] for k, a in both.items()}
    captured = {s: list(Image.open(shots[name, s]["absolute_path"]).size) for s in sizes}
    if name != "reachable_overflow":
        good &= view_boxes[name] == view_boxes["gt"] and all(a["device_scale_factor"] == 3 for a in both.values())
    if name == "hidden_overflow":
        good &= captured != sizes
    ok &= good
    report["judge_images_" + name] = {"full_page_screenshot": captured, "page_image_sent": pages, "views": view_boxes[name],
                                      "scale": sorted({a["device_scale_factor"] for a in both.values()}), "match": good}
# Every rule id has a view choice, and the four views together cover the whole house box
rules = json.loads((CASE / "rules_drafts/manual_v1/eval_rules.json").read_text(encoding="utf-8"))
ids = [r["id"] + "." + c["id"] for r in rules["static_requirements"] for c in r["mandatory_evidence"]]
ok &= all(isinstance(detail_views.views_for(e), tuple) for e in ids)
# The left/right note goes to the conditions that name a side of the house, never to the one that judges the mirroring
notes = judge_notes.condition_notes(rules, mirrored_notes())
ok &= {"SR-04.C4", "SR-05.C2", "SR-11.C14", "SR-13.C17"} <= set(notes) and not {"SR-03.C1", "SR-01.C6", "SR-12.C7"} & set(notes)
ok &= set(notes.values()) == {" 备注：" + MIRRORED_NOTE}
report["conditions_with_left_right_note"] = sorted(notes)
house = report["gt"]["facts"]["viewports"]["wide"]["box_loose"]
g = view_boxes["gt"]
ok &= (g["upper_left"][0] <= house[0] and g["upper_left"][1] <= house[1] and g["lower_right"][2] >= house[2]
       and g["lower_right"][3] >= house[3] and g["upper_right"][0] < g["upper_left"][2] and g["lower_left"][1] < g["upper_left"][3])
report["all_match"] = bool(ok)
(HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for k, v in report.items():
    print(k, {"got": v["got"], "match": v["match"]} if isinstance(v, dict) and "got" in v else v)
sys.exit(0 if ok else 1)
