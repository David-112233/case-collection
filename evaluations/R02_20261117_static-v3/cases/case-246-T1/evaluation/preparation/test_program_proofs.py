"""Local directed checks for case-246 program proofs and the bookcase-region zoom (0 API, copied from case-243).

Runs the probe on GT and on synthetic mutations of GT written to a temporary directory; never reads
model outputs. Mutations edit GT text only to build the synthetic pages; the probe never uses class names.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE = HERE.parents[1]
ROOT = HERE.parents[5]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
import case_program_proofs as proofs

IDS = ["SR-01.C8", "DR-01.C1", "DR-01.C2"]
assert set(IDS) == proofs.PROGRAM_IDS


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c246t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS,
                                               "dynamic_viewport": proofs.VIEWPORTS["wide"]}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")],
                   check=True, timeout=300)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    return {eid: proofs.decide_row(eid, facts) for eid in IDS}, facts


def summary(results):
    return {eid: (r[0] if r else "JUDGE") for eid, r in results.items()}


gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")
cases = {
    "gt": (gt, {"SR-01.C8": "PASS", "DR-01.C1": "PASS", "DR-01.C2": "PASS"}),
    "scrolls": (gt.replace("overflow: hidden;", "overflow: auto; min-height: 1600px;", 1), {"SR-01.C8": "FAIL"}),
    "spins": (gt.replace("</style>", ".scene{animation:s 4s linear infinite}@keyframes s{to{rotate:0 1 0 360deg}}</style>", 1),
              {"DR-01.C1": "FAIL", "DR-01.C2": "JUDGE"}),
    "hover_dim": (gt.replace("</style>", ".bookshelf:hover{opacity:.3}</style>", 1), {"DR-01.C1": "PASS", "DR-01.C2": "FAIL"}),
    "click_toggle": (gt.replace("</body>", "<script>addEventListener('click',()=>document.querySelector('main').style.filter='hue-rotate(90deg)')</script></body>", 1),
                     {"DR-01.C1": "PASS", "DR-01.C2": "FAIL"}),
}
report = {}
ok = True
for name, (html, expected) in cases.items():
    results, facts = probe(html)
    got = summary(results)
    match = all(got[k] == v for k, v in expected.items())
    ok &= match
    report[name] = {"got": got, "expected": expected, "match": match,
                    "dynamic": facts.get("dynamic"), "scroll": {k: v["scroll"] for k, v in facts["viewports"].items()}}

# scene-region zoom on the GT screenshot
import light_content_zoom as zoom
from PIL import Image
sys.path.insert(0, str(HERE))
import swiftshader_launch
swiftshader_launch.install()
from playwright.sync_api import sync_playwright
work = Path(tempfile.mkdtemp(prefix="c246z_"))
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chromium", headless=True)
    page = b.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
    page.goto((CASE / "ground_truth.html").resolve().as_uri()); page.wait_for_timeout(800)
    page.screenshot(path=str(work / "gt.png")); b.close()
with Image.open(work / "gt.png") as im:
    box = zoom.region_box(im, {"region_fraction": [0.2, 0.1, 0.8, 0.9]})
report["zoom_region_box_gt_1280x900"] = box
ok &= box == (256, 90, 1024, 810)
Image.open(work / "gt.png").crop(box).save(work / "region.png")
report["zoom_region_png"] = str(work / "region.png")
report["all_match"] = bool(ok)
(HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: (v.get("got") if isinstance(v, dict) else v) for k, v in report.items()}, ensure_ascii=False))
sys.exit(0 if ok else 1)
