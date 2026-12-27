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
    # hidden overflow: the raw full-page image is wider than the page a person sees; everything must stay as GT
    "overflow_x_hidden": (css("html{overflow-x:hidden}figure{overflow-x:visible;overflow-y:clip}"), ALL),
    "overflow_x_clip": (css("html,body{overflow-x:clip}figure{overflow-x:visible;overflow-y:clip}"), ALL),
    # hidden overflow sideways, and a page that really is longer: only the height and lower edge are open
    "overflow_x_hidden_longer": (css("html{overflow-x:hidden}figure{overflow:visible}"),
                                 {"SR-01.C1": "PASS", "SR-01.C2": "JUDGE", "SR-01.C4": "JUDGE", "SR-01.C5": "PASS"}),
    # the page scrolls, but its fixed height cuts the poster off before its bottom edge
    "cut_off_below": (css("html{overflow-x:hidden}body{height:1300px;overflow:hidden}html{height:1300px;overflow-y:auto}"),
                      {"SR-01.C4": "JUDGE", "SR-01.C2": "JUDGE", "SR-01.C5": "PASS"}),
    "narrow_centred": (css("figure{width:60%}"), {"SR-01.C1": "JUDGE", "SR-02.C2": "JUDGE"}),
    "uneven_border": (css(".border{border-left-width:.2em}"), {"SR-02.C3": "FAIL"}),
    "thin_border": (css(".border{border-width:.012em}"), {"SR-02.C4": "FAIL", "SR-02.C3": "PASS"}),
    "no_border": (css(".border{display:none}"), {"SR-02.C2": "JUDGE", "SR-02.C4": "JUDGE"}),
    # another way to build the same poster: border as an inset shadow of the page box
    "inset_shadow_border": (css(".border{border:0;box-shadow:inset 0 0 0 .1em var(--blue)}"), ALL),
}
report, ok = {}, True
with ThreadPoolExecutor(6) as pool:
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
# where the GT shows the details the rules ask about (measured on the 1280 page image), each inside one zoom
DETAILS = {"O hole": (253, 391, 557, 727), "K top": (625, 96, 926, 415), "K stem foot": (745, 740, 800, 832),
           "O-A gap": (340, 900, 560, 1043), "Y arm tips": (520, 920, 1280, 960), "A hole": (308, 1240, 438, 1420),
           "A right foot": (470, 1590, 772, 1758), "Y stem over A side": (725, 1340, 800, 1625)}
inside = {name: any(b[0] <= x0 and b[1] <= y0 and b[2] >= x1 and b[3] >= y1 for b in boxes)
          for name, (x0, y0, x1, y1) in DETAILS.items()}
report["zoom_covers_details"] = inside
ok &= all(inside.values())

# Judge images: hidden overflow is cut off, an ordinary page is sent unchanged (visible_page.py through the zoom module)
from playwright.sync_api import sync_playwright
import swiftshader_launch
swiftshader_launch.install()
from scripts.eval_rules_generation.runtime.common import sha
settings = build_light_plan.RUNTIME_KEYS["case_content_zoom"]
work = Path(tempfile.mkdtemp(prefix="c256v_"))
for name in ("gt", "overflow_x_hidden"):
    (work / (name + ".html")).write_text(cases[name][0], encoding="utf-8")
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chromium", headless=True)
    for name in ("gt", "overflow_x_hidden"):
        page = browser.new_page(viewport=settings["visible_page_viewports"]["wide"])
        page.goto((work / (name + ".html")).as_uri())
        page.wait_for_timeout(500)
        page.screenshot(path=work / (name + ".png"), full_page=True)
    browser.close()
report["visible_page"] = {}
for name, status in (("gt", "WHOLE_IMAGE_REACHABLE"), ("overflow_x_hidden", "HIDDEN_OVERFLOW_CUT")):
    raw = Image.open(work / (name + ".png")).size
    zoom.SUBJECT_HTML = str(work / (name + ".html"))
    source = {"asset_id": "doc", "kind": "document_context", "path": name + ".png", "sha256": sha(work / (name + ".png"))}
    request = {"assets": [source], "samples": [{"sample_id": "s", "state_templates": ["wide"], "asset_ids": ["doc"]}]}
    zoom._ORIGINAL = lambda request, directory, config: request["assets"]
    zoom.image_sources(request, work, {"case_content_zoom": settings, "light_asset_directory": str(work / "crops")})
    sample, by_id = request["samples"][0], {a["asset_id"]: a for a in request["assets"]}
    sizes = [Image.open(zoom.legacy._source_path(by_id[a], work)).size for a in sample["asset_ids"]]
    good = (sample["visible_page_status"] == status and sizes[0] == (1280, 1810) and len(sizes) == 5
            and len(by_id) == 5 and (raw == sizes[0]) == (name == "gt"))
    ok &= good
    report["visible_page"][name] = {"raw_image": raw, "sent_images": sizes, "status": sample["visible_page_status"], "match": bool(good)}
report["all_match"] = bool(ok)
(HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(inside)
print(json.dumps({k: (v.get("got") if isinstance(v, dict) else v) for k, v in report.items()}, ensure_ascii=False, indent=0))
sys.exit(0 if ok else 1)
