"""Local directed checks for case-248 program proofs and the content zoom (0 API).

Adapted from case-244. Runs the probe on GT and on synthetic mutations of GT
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

IDS = sorted(proofs.PROGRAM_IDS)


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c248t_"))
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
    "white_background": ("body { background-color: #ffffff !important; }", {"SR-01.C1": "FAIL"}),
    "blue_background": ("body { background-color: #9fb8ff !important; }", {"SR-01.C1": "FAIL"}),
    "gradient_background": ("body { background: linear-gradient(90deg, #ffa07a, #7a9fff) !important; }", {"SR-01.C1": "JUDGE"}),
    # Sizes follow the page width.
    "width_scaling": (".container { width: 50vw !important; } .container > img { width: 19vw !important; } .poster { width: 23vw !important; }",
                      {"SR-01.C10": "FAIL"}),
    "no_vertical_scroll": ("html, body { height: 100% !important; overflow: hidden !important; }",
                           {"SR-01.C11": "FAIL", "SR-01.C13": "FAIL"}),
    "no_horizontal_scroll": ("html, body { overflow-x: hidden !important; }", {"SR-01.C13": "FAIL", "SR-01.C11": "PASS"}),
    "unequal_originals": (".container > img:nth-of-type(2) { width: 180px !important; }", {"SR-02.C4": "FAIL"}),
    "stretched_originals": (".container > img { height: 300px !important; }", {"SR-02.C5": "FAIL", "SR-02.C4": "PASS"}),
    "cropped_posters": (".poster img { height: 280px !important; object-fit: cover !important; }", {"SR-03.C9": "FAIL", "SR-02.C5": "PASS"}),
    "idle_spin": ("@keyframes c248spin { to { transform: rotate(360deg); } } .poster { animation: c248spin 6s linear infinite; }",
                  {"DR-01.C1": "FAIL", "DR-01.C2": "JUDGE"}),
    "hover_zoom": (".container > *:hover { transform: scale(1.1); }", {"DR-01.C2": "FAIL", "DR-01.C1": "PASS"}),
}
script_mutations = {
    "click_toggle": ("<script>addEventListener('click',()=>{document.body.style.background='#ffe9e9';});</script>",
                     {"DR-01.C2": "FAIL", "DR-01.C1": "PASS"}),
}
text_mutations = {
    "reworded_alt": (('alt="the cast of Schitt’s Creek" />\n\n  <div', 'alt="Schitt’s Creek cast" />\n\n  <div'), {"SR-02.C3": "FAIL"}),
    "background_original": (('<img src="https://assets.codepen.io/1025350/paper-heart.png" alt="movie poster for Charlyne Yi’s Paper Heart" />\n\n  <div',
                             '<div style="width:250px;height:385px;background:url(https://assets.codepen.io/1025350/paper-heart.png) 0 0/100% 100%"></div>\n\n  <div'),
                            {"SR-02.C3": "FAIL"}),
}
report = {}
base_results, gt_facts = probe(gt)
base = summary(base_results)
report["GT"] = {"verdicts": base, "details": {k: (v[2] if v else None) for k, v in base_results.items()}}
assert base == {k: "PASS" for k in IDS}, base
cases = {n: (gt.replace(STYLE_END, css + STYLE_END, 1), exp) for n, (css, exp) in css_mutations.items()}
cases.update({n: (gt[::-1].replace(BODY_END[::-1], (js + BODY_END)[::-1], 1)[::-1], exp) for n, (js, exp) in script_mutations.items()})
for n, ((old, new), exp) in text_mutations.items():
    assert gt.count(old) == 1, n
    cases[n] = (gt.replace(old, new), exp)
for name, (text, expected) in cases.items():
    assert text != gt, name
    results, _ = probe(text)
    s = summary(results)
    report[name] = {"changed": {k: x for k, x in s.items() if x != base[k]}, "expected": expected,
                    "details": {k: results[k][2] for k in expected if results[k]}}
    for k, want in expected.items():
        assert s[k] == want, (name, k, s[k], results[k])

# Content zoom: GT 1280 full-page screenshot -> one crop around the six images, scaled 2x.
from playwright.sync_api import sync_playwright
import light_content_zoom as zoom
work = Path(tempfile.mkdtemp(prefix="c248z_"))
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
assert box[0] > 250 and box[2] < 1050 and box[1] > 20 and box[3] > 1300, box
request = {"samples": [{"sample_id": "s0000", "asset_ids": ["s0000-doc"], "state_templates": ["wide"]}],
           "assets": [dict(source, width=1280, height=1502)]}
chosen = zoom.image_sources(request, work, {"light_document_context_only": True, "case_content_zoom": settings,
                                            "light_asset_directory": str(work / "zoom")})
assert [a["kind"] for a in chosen] == ["document_context", "content_zoom"], chosen
assert request["samples"][0]["asset_ids"] == ["s0000-doc", asset["asset_id"]]
plain = {"samples": [{"sample_id": "s0000", "asset_ids": ["s0000-doc"], "state_templates": ["wide"]}],
         "assets": [dict(source, width=1280, height=1502)]}
assert [a["kind"] for a in zoom.image_sources(plain, work, {"light_document_context_only": True})] == ["document_context"]
report["content_zoom"] = {"gt_crop_box": box, "zoom_size": [asset["width"], asset["height"]],
                          "default_without_opt_in": "document only"}

out = HERE / "technical_tests_program_proofs.json"
out.write_text(json.dumps({"status": "PASS", "api_calls": 0, "model_outputs_read": False,
                           "program_ids": len(IDS), "probe_version": gt_facts["version"],
                           "proofs_version": proofs.VERSION, "report": report,
                           "gt_facts_excerpt": {k: {"background_pixel": v["background_pixel"], "doc": v["doc"]}
                                                for k, v in gt_facts["viewports"].items()}},
                          ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: (v.get("changed", v.get("verdicts")) if isinstance(v, dict) else v) for k, v in report.items()},
                 ensure_ascii=False, indent=1))
