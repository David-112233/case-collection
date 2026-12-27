"""Local directed checks for case-258 program proofs and the detail image (0 API). Adapted from case-254.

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
assert set(IDS) == proofs.PROGRAM_IDS


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c258t_"))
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
SCENE = "transform: translateX(-3.5em) rotateX(60deg) rotateZ(60deg);"
assert SCENE in gt and gt.count("@media (max-width: 1279px)") == 1 and gt.count("overflow: hidden;") == 1
P = dict.fromkeys(IDS, "PASS")
cases = {
    "gt": (gt, P),
    "scrolls": (gt.replace("overflow: hidden;", "overflow: auto; min-height: 1600px;"), {"SR-01.C9": "FAIL"}),
    "scales_with_page": (gt.replace("font-size: 50px;", "font-size: calc(50px * (100vw / 1280px));").replace(
        "perspective: 1000px;", "perspective: calc(1000px * (100vw / 1280px));"), {**P, "SR-01.C7": "FAIL"}),
    "fixed_when_narrow": (gt.replace("@media (max-width: 1279px)", "@media (max-width: 10px)"), {"SR-01.C8": "JUDGE", "SR-01.C7": "PASS"}),
    "too_tall": (gt.replace("rotateX(60deg)", "rotateX(35deg)"), {"SR-01.C5": "FAIL"}),
    "horizontal": (gt.replace("rotateZ(60deg)", "rotateZ(90deg)"), {"SR-03.C6": "FAIL"}),
    "yellow_right": (gt.replace("translateX(-3.5em)", "translateX(5em)"), {"SR-08.C2": "FAIL", "SR-01.C3": "JUDGE", "SR-01.C7": "JUDGE"}),
    "white_page": (gt.replace("background-color: #000;", "background-color: #fff;"),
                   {"SR-01.C3": "JUDGE", "SR-01.C4": "JUDGE", "SR-03.C6": "JUDGE", "SR-01.C9": "PASS"}),
    "moves": (gt.replace("</style>", ".box{animation:s 4s linear infinite}@keyframes s{to{translate:0 -4em}}</style>"),
              {"DR-01.C1": "FAIL", "DR-01.C2": "JUDGE"}),
    "hover_reacts": (gt.replace("</style>", ".matryoshBox:hover .box{opacity:.4}</style>"), {"DR-01.C1": "PASS", "DR-01.C2": "FAIL"}),
}
report = {}
ok = True
with ThreadPoolExecutor(4) as pool:   # independent pages, separate browsers
    probed = dict(zip(cases, pool.map(lambda c: probe(c[0]), cases.values())))
for name, (html, expected) in cases.items():
    results, facts = probed[name]
    got = summary(results)
    match = all(got[k] == v for k, v in expected.items())
    ok &= match
    report[name] = {"got": got, "expected": expected, "match": match,
                    "dynamic": facts.get("dynamic"), "lit": {k: v["lit"] for k, v in facts["viewports"].items()},
                    "edges": facts["viewports"]["wide"].get("edges"), "coloured": facts["viewports"]["wide"]["coloured"],
                    "scroll": {k: v["scroll"] for k, v in facts["viewports"].items()}}

# detail image: coloured crop on GT, fixed region when nothing is coloured
settings = {"max_scale": 6, "max_side_px": 3400, "viewport": {"width": 1280, "height": 900}, "saturation_min": 12,
            "margin_px": 40, "max_area_share": 0.5, "fallback_region_fraction": [0.3, 0.22, 0.86, 0.58], "state_viewports": proofs.VIEWPORTS}
for name, html, expected, scrollable in (
        ("gt", gt, "coloured_pixels", False),
        ("grey", gt.replace("</style>", "body{filter:grayscale(1)}</style>"), "fixed_region", False),
        ("scrolls", cases["scrolls"][0], "coloured_pixels", True)):
    work = Path(tempfile.mkdtemp(prefix="c258z_"))
    (work / "s.html").write_text(html, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({**settings, "html": str(work / "s.html"), "out": str(work / "d.png")}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "detail_render.py"), str(work / "req.json"), str(work / "r.json")], check=True, timeout=180)
    response = json.loads((work / "r.json").read_text(encoding="utf-8"))
    match = response["status"] == "RENDERED" and response["crop_source"] == expected and set(response["scrollable"].values()) == {scrollable}
    ok &= match
    report["detail_" + name] = {"got": response, "expected": expected, "match": match, "file": str(work / "d.png")}
report["all_match"] = bool(ok)
(HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: (v.get("got") if isinstance(v, dict) else v) for k, v in report.items()}, ensure_ascii=False))
sys.exit(0 if ok else 1)
