"""Local directed checks for case-256 program proofs and the fixed-region zooms (0 API). Adapted from case-254.

Runs the probe on GT and on synthetic mutations of GT written to a temporary directory; never reads model
outputs. Mutations edit GT text only to build the synthetic pages; the probe never uses class names.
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
ALL = {k: "PASS" for k in IDS}


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c256t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")],
                   check=True, timeout=120)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    return {eid: proofs.decide_row(eid, facts) for eid in IDS}, facts


gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")


def css(extra):
    assert gt.count("</style>\n\n  </head>") == 1
    return gt.replace("</style>\n\n  </head>", extra + "</style>\n\n  </head>")


cases = {
    "gt": (gt, ALL),
    # letters cover most of the bottom edge / white shows below on the narrow page: not certain, stays with the Judge
    "square": (css("figure{aspect-ratio:1/1}"), {"SR-01.C2": "JUDGE"}),
    "too_tall": (css("figure{aspect-ratio:1/2.2}"), {"SR-01.C2": "FAIL"}),
    "locked": (css("html,body{height:100vh;overflow:hidden}"), {"SR-01.C4": "FAIL", "SR-01.C5": "PASS"}),
    "overflows_x": (css("figure{overflow:visible}"), {"SR-01.C5": "FAIL"}),
    "narrow_centred": (css("figure{width:60%}"), {"SR-01.C1": "JUDGE", "SR-02.C2": "JUDGE"}),
    "uneven_border": (css(".border{border-left-width:.2em}"), {"SR-02.C3": "FAIL"}),
    "thin_border": (css(".border{border-width:.012em}"), {"SR-02.C4": "FAIL", "SR-02.C3": "PASS"}),
    "no_border": (css(".border{display:none}"), {"SR-02.C2": "JUDGE", "SR-02.C4": "JUDGE"}),
    # another way to build the same poster: border as an inset shadow of the page box
    "inset_shadow_border": (css(".border{border:0;box-shadow:inset 0 0 0 .1em var(--blue)}"), ALL),
}
report, ok = {}, True
with ThreadPoolExecutor(4) as pool:
    results = dict(zip(cases, pool.map(lambda c: probe(c[0]), cases.values())))
for name, (html, expected) in cases.items():
    decided, facts = results[name]
    got = {eid: (r[0] if r else "JUDGE") for eid, r in decided.items()}
    match = all(got[k] == v for k, v in expected.items())
    ok &= match
    report[name] = {"got": got, "expected": expected, "match": match, "facts": proofs._details(facts["viewports"])}

import light_content_zoom as zoom
import build_light_plan
from PIL import Image
regions = build_light_plan.RUNTIME_KEYS["case_content_zoom"]["region_fractions"]
boxes = [zoom.region_box(Image.new("RGB", (1280, 1810)), r) for r in regions]
report["zoom_region_boxes_1280"] = boxes
ok &= boxes == [(486, 688, 1280, 1158), (589, 36, 1280, 434)]
report["all_match"] = bool(ok)
(HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: (v.get("got") if isinstance(v, dict) else v) for k, v in report.items()}, ensure_ascii=False, indent=0))
sys.exit(0 if ok else 1)
