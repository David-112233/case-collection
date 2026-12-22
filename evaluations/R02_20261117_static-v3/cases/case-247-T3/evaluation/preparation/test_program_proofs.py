"""Local directed checks for case-247 program proofs, locators and the room-region zoom (0 API).

Copied in structure from case-243. Runs the probe on GT and on synthetic variants of GT written to a temporary
directory; never reads model outputs. Variants edit GT text only to build the synthetic pages; the probe and the
locators never use class names or ids.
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

IDS = ["SR-01.C3", "DR-01.C1", "DR-01.C2", "DR-01.C3", "DR-03.C1", "DR-03.C6"]
assert set(IDS) == proofs.PROGRAM_IDS


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c247t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS,
                                               "dynamic_viewport": proofs.VIEWPORTS["desktop"]}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")],
                   check=True, timeout=300)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    return {eid: proofs.decide_row(eid, facts) for eid in IDS}, facts


def summary(results):
    return {eid: (r[0] if r else "JUDGE") for eid, r in results.items()}


gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")
ALL_PASS = {eid: "PASS" for eid in IDS}
cases = {
    "gt": (gt, ALL_PASS),
    # Accessible names removed: the locators fall back to the input's placement (light below, zoom above).
    "no_titles": (gt.replace(' title="Toggle zoom"', '').replace(' title="Toggle light"', ''), ALL_PASS),
    "scrolls": (gt.replace("  min-height: 100vh;\n  overflow: hidden;", "  min-height: 200vh;\n  overflow: auto;", 1),
                {"SR-01.C3": "FAIL"}),
    "spins": (gt.replace("</style>", ".plant__plant{animation:s 3s linear infinite}@keyframes s{to{transform:rotate(360deg)}}</style>", 1),
              {"DR-01.C1": "FAIL"}),
    "slow_switch": (gt.replace("--transition: 0s;", "--transition: 0.8s;", 1), {"DR-01.C3": "FAIL"}),
    "beep_on_click": (gt.replace("</body>", "<script>document.addEventListener('click',()=>{const c=new AudioContext();"
                                            "const o=c.createOscillator();o.connect(c.destination);o.start();o.stop(c.currentTime+.05);});</script></body>", 1),
                      {"DR-01.C2": "JUDGE"}),
    "dead_light": (gt.replace('<input id="dark" type="checkbox"/>', '<input id="dark-off" type="checkbox"/>', 1),
                   {"DR-03.C1": "FAIL"}),
    "no_buttons": (gt.replace("label {\n  position: fixed;", "label {\n  display: none;\n  position: fixed;", 1),
                   {"DR-01.C3": "JUDGE", "DR-03.C1": "JUDGE", "DR-03.C6": "JUDGE"}),
}
report = {}
ok = True
for name, (html, expected) in cases.items():
    results, facts = probe(html)
    got = summary(results)
    match = all(got[k] == v for k, v in expected.items())
    ok &= match
    report[name] = {"got": got, "expected": expected, "match": match,
                    "points": {k: (v["audit"]["route"] if v else None) for k, v in (facts["dynamic"] or {}).get("points", {}).items()},
                    "pairs": (facts["dynamic"] or {}).get("pairs"), "sound": facts.get("sound")}

# room-region zoom on the GT screenshot
import light_content_zoom as zoom
import swiftshader_launch
swiftshader_launch.install()
from PIL import Image
from playwright.sync_api import sync_playwright
work = Path(tempfile.mkdtemp(prefix="c247z_"))
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chromium", headless=True)
    page = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
    page.goto((CASE / "ground_truth.html").resolve().as_uri()); page.wait_for_timeout(1500)
    page.screenshot(path=str(work / "gt.png")); b.close()
with Image.open(work / "gt.png") as im:
    box = zoom.region_box(im, {"region_fraction": [0.2, 0.05, 0.8, 0.85]})
report["zoom_region_box_gt_1280"] = box
report["gt_room_box_1280_measured"] = [398, 141, 879, 562]
ok &= box == (256, 40, 1024, 680)
report["all_match"] = bool(ok)
(HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: (v.get("got") if isinstance(v, dict) else v) for k, v in report.items()}, ensure_ascii=False))
sys.exit(0 if ok else 1)
