"""Local directed checks for case-230 program proofs and the content zoom (0 API).

Runs the probe on GT and on synthetic mutations of GT written to a temporary
directory; never reads model outputs. Mutations use GT ids only to build the
synthetic pages; the probe itself never uses them.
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

IDS = sorted(proofs.PROGRAM_IDS, key=lambda e: (e.split(".")[0], int(e.split(".")[1][1:])))
VIEWPORTS = {"wide": {"width": 1280, "height": 900}}


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c230t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": VIEWPORTS}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")],
                   check=True, timeout=300)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    return {eid: proofs.decide_row(eid, facts) for eid in IDS}, facts


def summary(results):
    return {eid: (r[0] if r else "JUDGE") for eid, r in results.items()}


gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")
STYLE_END = "</style>"
css_mutations = {
    "grey_background": ("html, body { background: #ccc !important; }", {"SR-01.C1": "FAIL"}),
    "serif_thin_small": ("#logo { font-family: 'Times New Roman', serif !important; } #logo span { font-weight: 400 !important; font-size: 20px !important; }",
                         {"SR-02.C7": "FAIL", "SR-02.C5": "FAIL"}),
    "left_top": ("#logo { text-align: left !important; margin-top: 0 !important; } #logo span { line-height: .8em !important; }",
                 {"SR-02.C2": "FAIL", "SR-02.C4": "FAIL"}),
    "wrapped": ("#logo { width: 260px !important; margin-left: auto; margin-right: auto; }", {"SR-02.C1": "FAIL"}),
    "grey_paper_flat": ("#logo span:after { background: #c4c4c4 !important; -webkit-background-clip: text !important; }",
                        {"SR-04.C1": "FAIL", "SR-04.C2": "FAIL", "SR-04.C3": "FAIL"}),
    "reversed_gradient": ("#logo span:after { background: linear-gradient(to left, #FFF, #EEE) !important; -webkit-background-clip: text !important; }",
                          {"SR-04.C1": "PASS", "SR-04.C2": "PASS", "SR-04.C3": "FAIL"}),
    "overflow": ("#logo { white-space: nowrap; margin-left: 1000px !important; text-align: left !important; }", {"SR-07.C1": "FAIL", "SR-02.C2": "FAIL"}),
}
html_mutations = {
    "extra_text": (lambda t: t.replace("</h1>", "</h1><h2>Paper cut-out</h2>"), {}),
}
report = {}
base_results, gt_facts = probe(gt)
base = summary(base_results)
report["GT"] = base
assert all(x == "PASS" for x in base.values()), base
cases = {n: (gt.replace(STYLE_END, css + STYLE_END, 1), exp) for n, (css, exp) in css_mutations.items()}
cases.update({n: (fn(gt), exp) for n, (fn, exp) in html_mutations.items()})
for name, (text, expected) in cases.items():
    assert text != gt, name
    s = summary(probe(text)[0])
    report[name] = {"changed": {k: x for k, x in s.items() if x != base[k]}, "expected": expected}
    for k, want in expected.items():
        assert s[k] == want, (name, k, s[k])
    if name == "extra_text":   # other visible text: never a program PASS for the text rows
        assert all(s[k] == "JUDGE" for k in ("SR-01.C2", "SR-01.C3", "SR-02.C2", "SR-02.C4", "SR-02.C5", "SR-07.C1")), s

# Content zoom: GT screenshot -> one crop around the title, scaled 2x.
from playwright.sync_api import sync_playwright
import light_content_zoom as zoom
work = Path(tempfile.mkdtemp(prefix="c230z_"))
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    page = browser.new_page(viewport=VIEWPORTS["wide"])
    page.goto((CASE / "ground_truth.html").resolve().as_uri())
    page.wait_for_timeout(500)
    page.screenshot(path=str(work / "doc.png"), full_page=True)
    browser.close()
from scripts.eval_rules_generation.runtime.common import sha
settings = {"scale": 2, "margin_px": 24, "tolerance": 8, "max_area_share": 0.6, "max_side_px": 4096}
source = {"asset_id": "s0000-doc", "kind": "document_context", "sample_id": "s0000", "path": "doc.png",
          "absolute_path": str(work / "doc.png"), "sha256": sha(work / "doc.png")}
asset, status = zoom.zoom_asset(source, work, work / "zoom", settings)
assert status == "ADDED" and asset["zoom_scale"] == 2, status
box = asset["crop_box"]
assert box[0] > 300 and box[2] < 980 and box[1] > 100 and box[3] < 400, box
request = {"samples": [{"sample_id": "s0000", "asset_ids": ["s0000-doc"], "state_templates": ["wide"]}],
           "assets": [dict(source, width=1280, height=900)]}
chosen = zoom.image_sources(request, work, {"light_document_context_only": True, "case_content_zoom": settings,
                                            "light_asset_directory": str(work / "zoom")})
assert [a["kind"] for a in chosen] == ["document_context", "content_zoom"], chosen
assert request["samples"][0]["asset_ids"] == ["s0000-doc", asset["asset_id"]]
plain = {"samples": [{"sample_id": "s0000", "asset_ids": ["s0000-doc"], "state_templates": ["wide"]}],
         "assets": [dict(source, width=1280, height=900)]}
assert [a["kind"] for a in zoom.image_sources(plain, work, {"light_document_context_only": True})] == ["document_context"]
report["content_zoom"] = {"gt_crop_box": box, "zoom_size": [asset["width"], asset["height"]],
                          "default_without_opt_in": "document only"}

out = HERE / "technical_tests_program_proofs.json"
out.write_text(json.dumps({"status": "PASS", "api_calls": 0, "model_outputs_read": False,
                           "program_ids": len(IDS), "report": report,
                           "gt_facts_excerpt": {"pixels": gt_facts["viewports"]["wide"]["pixels"],
                                                "fonts": gt_facts["viewports"]["wide"]["platform_fonts"][:1]}},
                          ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=1))
