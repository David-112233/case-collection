"""Local directed checks for case-244 program proofs and the content zoom (0 API).

Adapted from case-236. Runs the probe on GT and on synthetic mutations of GT
written to a temporary directory; never reads model outputs. Mutations use GT
class names only to build the synthetic pages; the probe itself never uses them.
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

IDS = ["SR-01.C1", "SR-01.C3", "SR-01.C5", "SR-01.C6", "SR-01.C7", "DR-01.C1"]
assert set(IDS) == proofs.PROGRAM_IDS


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c244t_"))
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
STYLE_END, BODY_END = "</style>", "</body>"
css_mutations = {
    "grey_background": ("body { background-color: #cccccc !important; }", {"SR-01.C1": "FAIL"}),
    "blue_background": ("body { background-color: #dde8ff !important; }", {"SR-01.C1": "FAIL"}),
    "gradient_background": ("body { background: linear-gradient(#ffffff, #8899aa) !important; }", {"SR-01.C1": "JUDGE"}),
    "off_centre": (".wrapper { margin-left: 0 !important; }", {"SR-01.C3": "FAIL"}),
    # Size follows the page width: same picture at 1280, 1.25x at 1600.
    "width_scaling": (":root { --u: calc(100vw / 1280) !important; }", {"SR-01.C6": "FAIL"}),
    # Fixed pixel size at every width: overflows at 500 wide.
    "fixed_overflow": (":root { --u: 1px !important; }", {"SR-01.C7": "FAIL", "SR-01.C6": "PASS"}),
    "tiny_rings": (":root { --u: 0.4px !important; }", {"SR-01.C5": "FAIL"}),
    "idle_spin": ("@keyframes c244spin { to { transform: rotate(360deg); } } .wrapper { animation: c244spin 6s linear infinite; }",
                  {"DR-01.C1": "FAIL"}),
    "hover_fade": (".wrapper:hover { opacity: .3; }", {"DR-01.C1": "FAIL"}),
    # One ring fading is under the 1 % clear-change share: stays with the Judge.
    "hover_one_ring": (".ring:hover { opacity: .3; }", {"DR-01.C1": "JUDGE"}),
}
script_mutations = {
    "click_toggle": ("<script>addEventListener('click',()=>{document.body.style.background='#ffe9e9';});</script>",
                     {"DR-01.C1": "FAIL"}),
}
report = {}
base_results, gt_facts = probe(gt)
base = summary(base_results)
report["GT"] = {"verdicts": base, "details": {k: (v[2] if v else None) for k, v in base_results.items()}}
assert base == {k: "PASS" for k in IDS}, base
cases = {n: (gt.replace(STYLE_END, css + STYLE_END, 1), exp) for n, (css, exp) in css_mutations.items()}
cases.update({n: (gt[::-1].replace(BODY_END[::-1], (js + BODY_END)[::-1], 1)[::-1], exp) for n, (js, exp) in script_mutations.items()})
for name, (text, expected) in cases.items():
    assert text != gt, name
    results, _ = probe(text)
    s = summary(results)
    report[name] = {"changed": {k: x for k, x in s.items() if x != base[k]}, "expected": expected,
                    "details": {k: results[k][2] for k in expected if results[k]}}
    for k, want in expected.items():
        assert s[k] == want, (name, k, s[k], results[k])

# Content zoom: GT 1280 screenshot -> one crop around the rings, scaled 2x.
from playwright.sync_api import sync_playwright
import light_content_zoom as zoom
work = Path(tempfile.mkdtemp(prefix="c244z_"))
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    page = browser.new_page(viewport=proofs.VIEWPORTS["wide"])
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
assert box[0] > 200 and box[2] < 1100 and box[1] > 50 and box[3] < 500, box
request = {"samples": [{"sample_id": "s0000", "asset_ids": ["s0000-doc"], "state_templates": ["wide"]}],
           "assets": [dict(source, width=1280, height=800)]}
chosen = zoom.image_sources(request, work, {"light_document_context_only": True, "case_content_zoom": settings,
                                            "light_asset_directory": str(work / "zoom")})
assert [a["kind"] for a in chosen] == ["document_context", "content_zoom"], chosen
assert request["samples"][0]["asset_ids"] == ["s0000-doc", asset["asset_id"]]
plain = {"samples": [{"sample_id": "s0000", "asset_ids": ["s0000-doc"], "state_templates": ["wide"]}],
         "assets": [dict(source, width=1280, height=800)]}
assert [a["kind"] for a in zoom.image_sources(plain, work, {"light_document_context_only": True})] == ["document_context"]
report["content_zoom"] = {"gt_crop_box": box, "zoom_size": [asset["width"], asset["height"]],
                          "default_without_opt_in": "document only"}

out = HERE / "technical_tests_program_proofs.json"
out.write_text(json.dumps({"status": "PASS", "api_calls": 0, "model_outputs_read": False,
                           "program_ids": len(IDS), "probe_version": gt_facts["version"],
                           "proofs_version": proofs.VERSION, "report": report,
                           "gt_facts_excerpt": {k: {f: v[f] for f in ("background_pixel", "loose_box", "core_box",
                                                                       "loose_touches", "core_touches")}
                                                for k, v in gt_facts["viewports"].items()}},
                          ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: (v.get("changed", v.get("verdicts")) if isinstance(v, dict) else v) for k, v in report.items()},
                 ensure_ascii=False, indent=1))
