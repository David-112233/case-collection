"""Local directed checks for case-249 program proofs, the play-key locator and the 2x detail render (0 API).

Structure copied from case-246. Runs the probe on GT and on synthetic mutations of GT written to a temporary
directory; never reads model outputs. Mutations edit GT text only to build the synthetic pages; the probe and the
locator never use class names.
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

IDS = ["SR-01.C3", "DR-01.C1", "DR-01.C2", "DR-01.C3", "DR-01.C4", "DR-02.C1"]
assert set(IDS) == proofs.PROGRAM_IDS


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c249t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS,
                                               "dynamic_viewport": proofs.VIEWPORTS["desktop"],
                                               "locator": str(HERE / "locators/locate_play.js")}), encoding="utf-8")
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
    "scrolls": (gt.replace("overflow: hidden;", "overflow: auto; min-height: 1600px;", 1), {"SR-01.C3": "FAIL"}),
    "pulses": (gt.replace("</style>", "body{animation:p 1.3s linear infinite}@keyframes p{50%{filter:hue-rotate(60deg)}}</style>", 1),
               {"DR-01.C1": "FAIL", "DR-01.C2": "JUDGE", "DR-01.C4": "JUDGE"}),
    "fades": (gt.replace("</style>", "*{transition:all .6s linear !important}</style>", 1),
              {"DR-01.C4": "FAIL", "DR-02.C1": "PASS"}),
    "beeps": (gt.replace("</body>", "<script>document.addEventListener('click',()=>{const c=new AudioContext();const o=c.createOscillator();o.connect(c.destination);o.start();o.stop(c.currentTime+.05);});</script></body>", 1),
              {"DR-01.C3": "FAIL", "DR-02.C1": "PASS"}),
    "no_restore": (gt.replace("classList.toggle(", "classList.add("), {"DR-02.C1": "FAIL"}),
    "drag_turns": (gt.replace("</body>", "<script>let a=0;addEventListener('mousemove',e=>{if(e.buttons){a+=e.movementX;document.body.style.transform='rotate('+a/10+'deg)';}});</script></body>", 1),
                   {"DR-01.C2": "FAIL"}),
    "no_pointer": (gt.replace("cursor: pointer;", "cursor: default;"),
                   {"DR-02.C1": "JUDGE", "DR-01.C3": "JUDGE", "DR-01.C2": "PASS"}),
}
report = {}
ok = True
for name, (html, expected) in cases.items():
    results, facts = probe(html)
    got = summary(results)
    match = all(got[k] == v for k, v in expected.items())
    ok &= match
    dyn = facts.get("dynamic") or {}
    report[name] = {"got": got, "expected": expected, "match": match,
                    "locator": dyn.get("locator"), "dynamic": {k: v for k, v in dyn.items() if k != "locator"}}

# 2x detail render of GT (default and playing)
import light_content_zoom as zoom
work = Path(tempfile.mkdtemp(prefix="c249d_"))
settings = {"scale": 2, "viewport": {"width": 1280, "height": 800}, "region_fraction": [0.32, 0.14, 0.66, 0.9]}
renders = {}
for state in ("default", "playing", "back"):
    asset, status = zoom.render(CASE / "ground_truth.html", state, settings, work)
    renders[state] = {"status": status, "size": [asset["width"], asset["height"]] if asset else None,
                      "path": asset["absolute_path"] if asset else None, "sha256": asset["sha256"] if asset else None}
ok &= all(r["status"] == "ADDED" and r["size"] == [871, 1216] for r in renders.values())
ok &= renders["default"]["sha256"] == renders["back"]["sha256"] and renders["default"]["sha256"] != renders["playing"]["sha256"]
report["detail_render_gt"] = renders
report["all_match"] = bool(ok)
(HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: (v.get("got") if isinstance(v, dict) and "got" in v else v) for k, v in report.items()}, ensure_ascii=False))
sys.exit(0 if ok else 1)
