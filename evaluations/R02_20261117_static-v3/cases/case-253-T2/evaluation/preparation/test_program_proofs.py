"""Local directed checks for case-253 program proofs and the keypad content zoom (0 API).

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

IDS = ["SR-01.C6", "SR-01.C8", "DR-01.C3", "DR-01.C5", "DR-01.C7", "DR-01.C8", "DR-02.C1", "DR-02.C2"]
assert set(IDS) == proofs.PROGRAM_IDS


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c253t_"))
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
KD = "document.addEventListener('keydown', e => { const k = keyOf(e.key); if (k) k.classList.add('active'); });"
KU = "document.addEventListener('keyup', e => { const k = keyOf(e.key); if (k) k.classList.remove('active'); });"
assert KD in gt and KU in gt
ALL_PASS = {eid: "PASS" for eid in IDS}
cases = {
    "gt": (gt, ALL_PASS),
    "scrolls": (gt.replace("</style>", "body{min-height:1600px !important;}</style>", 1), {"SR-01.C8": "FAIL", "DR-01.C8": "FAIL"}),   # Space scrolls the taller page: a real change
    "grows_wide": (gt.replace("</style>", "@media (min-width:1500px){html{font-size:24px !important;}}</style>", 1), {"SR-01.C6": "FAIL"}),
    "transition": (gt.replace("</style>", ".key{transition:transform .3s ease-out;}</style>", 1), {"DR-01.C3": "FAIL"}),
    "auto_release": (gt.replace(KD, "document.addEventListener('keydown', e => { const k = keyOf(e.key); if (k && !e.repeat) { k.classList.add('active'); setTimeout(() => k.classList.remove('active'), 900); } });"),
                     {"DR-01.C5": "FAIL"}),
    "sticky": (gt.replace(KU, ""), {"DR-01.C7": "FAIL", "DR-01.C5": "PASS"}),
    "letters": (gt.replace(KU, KU + " document.addEventListener('keydown', e => { if (e.key === 'a' || e.key === ' ') document.body.style.background = '#000'; });"),
                {"DR-01.C8": "FAIL"}),
    "spins": (gt.replace("</style>", ".keyboard{animation:s 4s linear infinite}@keyframes s{to{filter:hue-rotate(360deg)}}</style>", 1),
              {"DR-02.C1": "FAIL", "DR-01.C3": "FAIL"}),   # an always-running animation also counts as running after keydown
    "hover": (gt.replace("</style>", ".keyboard:hover .key .top::before{background-color:#334155;}</style>", 1), {"DR-02.C2": "FAIL"}),
}
report = {}
ok = True
for name, (html, expected) in cases.items():
    results, facts = probe(html)
    got = summary(results)
    match = all(got[k] == v for k, v in expected.items())
    ok &= match
    report[name] = {"got": got, "expected": expected, "match": match,
                    "keys": facts.get("keys"), "still": facts.get("still"),
                    "content": {k: v["content"] for k, v in facts["viewports"].items()}}

# keypad content zoom on the GT screenshots (content box, as case-236)
import light_content_zoom as zoom
from PIL import Image
import swiftshader_launch
swiftshader_launch.install()
from playwright.sync_api import sync_playwright
work = Path(tempfile.mkdtemp(prefix="c253z_"))
boxes = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chromium", headless=True)
    for name, vp in proofs.VIEWPORTS.items():
        page = b.new_page(viewport=vp, device_scale_factor=1)
        page.goto((CASE / "ground_truth.html").resolve().as_uri()); page.wait_for_timeout(1500)
        page.screenshot(path=str(work / (name + ".png"))); page.close()
    b.close()
for name in proofs.VIEWPORTS:
    with Image.open(work / (name + ".png")) as im:
        boxes[name] = zoom.content_box(im, 12, 16)
report["zoom_content_box_gt"] = boxes
ok &= all(box is not None for box in boxes.values())
report["all_match"] = bool(ok)
(HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: (v.get("got") if isinstance(v, dict) else v) for k, v in report.items()}, ensure_ascii=False))
sys.exit(0 if ok else 1)
