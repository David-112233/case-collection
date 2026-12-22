"""Local directed checks for case-251 program proofs and the content zoom (0 API).

Adapted from case-236. Runs the probe on GT and on synthetic mutations of GT
written to a temporary directory; never reads model outputs. Mutations use GT
element names only to build the synthetic pages; the probe itself never uses them.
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

IDS = ["SR-01.C1", "SR-01.C5", "SR-02.C9", "DR-01.C1", "DR-01.C2", "DR-01.C3"]
assert set(IDS) == proofs.PROGRAM_IDS


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c251t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS,
                                               "dynamic": True}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")],
                   check=True, timeout=600)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    return {eid: proofs.decide_row(eid, facts) for eid in IDS}, facts


def summary(results):
    return {eid: (r[0] if r else "JUDGE") for eid, r in results.items()}


gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")
STYLE_END = "</style>"
PHOTO_URL = "url(https://s3-us-west-2.amazonaws.com/s.cdpn.io/2017/kreator_rockharz_july_2018.jpg) 50%/cover"
css_mutations = {
    "font_stack_without_koho": ("html { font-family: trebuchet ms, verdana, sans-serif !important; } "
                                "h3, h4, p, article { font-family: inherit !important; }", {"SR-01.C5": "FAIL"}),
    "horizontal_overflow": ("html { overflow-x: auto !important; } body { min-width: 2000px; }", {"SR-02.C9": "FAIL"}),
    "idle_pulse": ("@keyframes c251p { 50% { opacity: .4; } } article { animation: c251p 1.4s linear infinite; }",
                   {"DR-01.C1": "FAIL", "DR-01.C2": "JUDGE", "DR-01.C3": "JUDGE"}),
    "hover_grow": ("article:hover { transform: scale(1.06); }", {"DR-01.C2": "FAIL", "DR-01.C1": "PASS"}),
    "resize_transition": ("article { transition: all 1s linear; }", {"DR-01.C3": "FAIL", "DR-01.C1": "PASS"}),
}
cases = {n: (gt.replace(STYLE_END, css + STYLE_END, 1), exp) for n, (css, exp) in css_mutations.items()}
assert PHOTO_URL in gt
cases["no_photo"] = (gt.replace(PHOTO_URL, "none"), {"SR-01.C1": "FAIL"})
report = {}
base_results, gt_facts = probe(gt)
base = summary(base_results)
report["GT"] = {"verdicts": base, "details": {k: (v[2] if v else None) for k, v in base_results.items()}}
assert base == {k: "PASS" for k in IDS}, (base, base_results)
for name, (text, expected) in cases.items():
    assert text != gt, name
    results, _ = probe(text)
    s = summary(results)
    report[name] = {"changed": {k: x for k, x in s.items() if x != base[k]}, "expected": expected,
                    "details": {k: results[k][2] for k in expected if results[k]}}
    for k, want in expected.items():
        assert s[k] == want, (name, k, s[k], results[k])

# Content zoom: GT 1280 full-page image -> one centred band, scaled 2x; 500 wide -> no zoom.
from playwright.sync_api import sync_playwright
import light_content_zoom as zoom
from scripts.eval_rules_generation.runtime.common import sha
work = Path(tempfile.mkdtemp(prefix="c251z_"))
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    for name, vp in (("doc", proofs.VIEWPORTS["wide"]), ("narrow", proofs.VIEWPORTS["narrow"])):
        page = browser.new_page(viewport=vp)
        page.goto((CASE / "ground_truth.html").resolve().as_uri(), wait_until="load")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(work / (name + ".png")), full_page=True)
        page.close()
    browser.close()
settings = {"scale": 2, "band_px": 720, "min_width": 1000, "max_height_px": 1100, "max_area_share": 0.9, "max_side_px": 4096}
source = {"asset_id": "s0000-doc", "kind": "document_context", "sample_id": "s0000", "path": "doc.png",
          "absolute_path": str(work / "doc.png"), "sha256": sha(work / "doc.png")}
asset, status = zoom.zoom_asset(source, work, work / "zoom", settings)
assert status == "ADDED" and asset["zoom_scale"] == 2, status
box = asset["crop_box"]
assert box == [280, 0, 1000, 900], box
narrow = {"asset_id": "s0001-doc", "kind": "document_context", "sample_id": "s0001", "path": "narrow.png",
          "absolute_path": str(work / "narrow.png"), "sha256": sha(work / "narrow.png")}
assert zoom.zoom_asset(narrow, work, work / "zoom", settings) == (None, "NARROW_PAGE")
request = {"samples": [{"sample_id": "s0000", "asset_ids": ["s0000-doc"], "state_templates": ["wide"]}],
           "assets": [dict(source, width=1280, height=900)]}
chosen = zoom.image_sources(request, work, {"light_document_context_only": True, "case_content_zoom": settings,
                                            "light_asset_directory": str(work / "zoom")})
assert [a["kind"] for a in chosen] == ["document_context", "content_zoom"], chosen
plain = {"samples": [{"sample_id": "s0000", "asset_ids": ["s0000-doc"], "state_templates": ["wide"]}],
         "assets": [dict(source, width=1280, height=900)]}
assert [a["kind"] for a in zoom.image_sources(plain, work, {"light_document_context_only": True})] == ["document_context"]
report["content_zoom"] = {"gt_crop_box": box, "zoom_size": [asset["width"], asset["height"]],
                          "narrow": "NARROW_PAGE (no zoom)", "default_without_opt_in": "document only"}

out = HERE / "technical_tests_program_proofs.json"
out.write_text(json.dumps({"status": "PASS", "api_calls": 0, "model_outputs_read": False,
                           "program_ids": len(IDS), "probe_version": gt_facts["version"],
                           "proofs_version": proofs.VERSION, "report": report,
                           "gt_facts_excerpt": {"photo_in_source": gt_facts["photo_in_source"],
                                                "viewports": {k: {f: v[f] for f in ("background", "fonts_loaded", "scroll")}
                                                              for k, v in gt_facts["viewports"].items()},
                                                "dynamic": gt_facts["dynamic"]}},
                          ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: (v.get("changed", v.get("verdicts")) if isinstance(v, dict) else v) for k, v in report.items()},
                 ensure_ascii=False, indent=1))
