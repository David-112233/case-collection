"""Local directed checks for case-257 program proofs and the content-area zoom (0 API). Structure from case-254.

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
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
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
with ThreadPoolExecutor(max_workers=3) as pool:
    probed = dict(zip(cases, pool.map(lambda c: probe(c[0]), cases.values())))
for name, (html, expected) in cases.items():
    results, facts = probed[name]
    got = {eid: (r[0] if r else J) for eid, r in results.items()}
    match = all(got[k] == v for k, v in expected.items())
    ok &= match
    report[name] = {"got": got, "expected": expected, "match": match, "facts": facts}

# content-area zoom on the GT screenshots
import light_content_zoom as zoom
from PIL import Image
import swiftshader_launch
swiftshader_launch.install()
from playwright.sync_api import sync_playwright
from build_light_plan import RUNTIME_KEYS
settings = RUNTIME_KEYS["case_content_zoom"]
work = Path(tempfile.mkdtemp(prefix="c257z_"))
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chromium", headless=True)
    for key, vp in proofs.VIEWPORTS.items():
        page = b.new_page(viewport=vp, device_scale_factor=1)
        page.goto((CASE / "ground_truth.html").resolve().as_uri()); page.wait_for_timeout(800)
        page.screenshot(path=str(work / (key + ".png")), full_page=True); page.close()
        with Image.open(work / (key + ".png")) as im:
            box = zoom.content_box(im, settings["tolerance"], settings["margin_px"])
            share = (box[2] - box[0]) * (box[3] - box[1]) / (im.width * im.height)
        report["zoom_box_gt_" + key] = {"box": box, "area_share": round(share, 4)}
        ok &= share <= settings["max_area_share"] and max(box[2] - box[0], box[3] - box[1]) * settings["scale"] <= settings["max_side_px"]
    b.close()
report["all_match"] = bool(ok)
(HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for k, v in report.items():
    print(k, {"got": v["got"], "match": v["match"]} if isinstance(v, dict) and "got" in v else v)
sys.exit(0 if ok else 1)
