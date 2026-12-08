"""Local directed checks for case-236 program proofs and the content zoom (0 API).

Adapted from case-230. Runs the probe on GT and on synthetic mutations of GT
written to a temporary directory; never reads model outputs. Mutations use GT
class names only to build the synthetic pages; the probe itself never uses them.
"""
import json
import re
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

IDS = ["SR-01.C1", "SR-01.C2", "SR-01.C3", "DR-01.C1"]
assert set(IDS) == proofs.PROGRAM_IDS


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c236t_"))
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
STYLE_END, BODY_END = "</style>", "</body>"
VMIN = re.compile(r"(\d*\.?\d+)vmin")
css_mutations = {
    "grey_background": ("body { background-color: #cccccc !important; }", {"SR-01.C1": "FAIL"}),
    "gradient_background": ("body { background: linear-gradient(#aed4c3, #5f9480) !important; }", {"SR-01.C1": "JUDGE"}),
    "off_centre": (".main { left: -20vmin !important; }", {"SR-01.C2": "FAIL"}),
    "top_left_shift": (".main { left: 2vmin !important; top: 4vmin !important; }", {"SR-01.C2": "FAIL"}),
    "moderate_shift": (".main { left: 3vmin !important; }", {"SR-01.C2": "JUDGE"}),
    "idle_spin": ("@keyframes c236spin { to { transform: perspective(2000vmin) rotateX(66deg) rotateZ(390deg) translateZ(-8vmin); } }"
                  " .main { animation: c236spin 8s linear infinite; }", {"DR-01.C1": "FAIL"}),
    # A tint within the 8-level change tolerance counts as the same picture.
    "hover_tint": ("body:hover { background-color: #b6dccb !important; }", {"DR-01.C1": "PASS"}),
    "hover_strong_tint": ("body:hover { background-color: #d4f0e3 !important; }", {"DR-01.C1": "JUDGE"}),
}
script_mutations = {
    "pointer_orbit": ("<script>addEventListener('mousemove',e=>{document.querySelector('.main').style.transform="
                      "'perspective(2000vmin) rotateX(66deg) rotateZ('+(30+e.clientX/12)+'deg) translateZ(-8vmin)';});</script>",
                      {"DR-01.C1": "FAIL"}),
    "wheel_zoom": ("<script>let c236s=1;addEventListener('wheel',e=>{c236s*=1.25;document.querySelector('.main').style.scale=c236s;});</script>",
                   {"DR-01.C1": "FAIL"}),
}
text_mutations = {
    # 1vmin == 0.625vw at 1280 wide: same picture at desktop, 1.25x at 1600x800 (scales with width).
    "width_scaling": (lambda t: t.replace(t[t.index("<style>"):t.index(STYLE_END)],
                                          VMIN.sub(r"calc(\1 * 0.625vw)", t[t.index("<style>"):t.index(STYLE_END)])),
                      {"SR-01.C3": "FAIL"}),
    # Fixed pixel size, small enough to stay inside 640x900: no shrink for the 640 short side.
    "fixed_size": (lambda t: t.replace(t[t.index("<style>"):t.index(STYLE_END)],
                                       VMIN.sub(r"calc(\1 * 4px)", t[t.index("<style>"):t.index(STYLE_END)])),
                   {"SR-01.C3": "FAIL"}),
}
report = {}
base_results, gt_facts = probe(gt)
base = summary(base_results)
report["GT"] = {"verdicts": base, "details": {k: (v[2] if v else None) for k, v in base_results.items()}}
# GT: background and static view decided PASS; at 640x900 the GT console reaches the viewport edge,
# so centring and scaling are not measurable there and keep the Judge route.
assert base == {"SR-01.C1": "PASS", "SR-01.C2": "JUDGE", "SR-01.C3": "JUDGE", "DR-01.C1": "PASS"}, base
cases = {n: (gt.replace(STYLE_END, css + STYLE_END, 1), exp) for n, (css, exp) in css_mutations.items()}
cases.update({n: (gt.replace(BODY_END, js + BODY_END, 1), exp) for n, (js, exp) in script_mutations.items()})
cases.update({n: (fn(gt), exp) for n, (fn, exp) in text_mutations.items()})
for name, (text, expected) in cases.items():
    assert text != gt, name
    results, _ = probe(text)
    s = summary(results)
    report[name] = {"changed": {k: x for k, x in s.items() if x != base[k]}, "expected": expected,
                    "details": {k: results[k][2] for k in expected if results[k]}}
    for k, want in expected.items():
        assert s[k] == want, (name, k, s[k], results[k])

# Content zoom: GT desktop screenshot -> one crop around the console, scaled 2x.
from playwright.sync_api import sync_playwright
import light_content_zoom as zoom
work = Path(tempfile.mkdtemp(prefix="c236z_"))
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    page = browser.new_page(viewport=proofs.VIEWPORTS["desktop"])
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
assert box[0] > 150 and box[2] < 1200 and box[1] > 200 and box[3] < 700, box
request = {"samples": [{"sample_id": "s0000", "asset_ids": ["s0000-doc"], "state_templates": ["desktop"]}],
           "assets": [dict(source, width=1280, height=800)]}
chosen = zoom.image_sources(request, work, {"light_document_context_only": True, "case_content_zoom": settings,
                                            "light_asset_directory": str(work / "zoom")})
assert [a["kind"] for a in chosen] == ["document_context", "content_zoom"], chosen
assert request["samples"][0]["asset_ids"] == ["s0000-doc", asset["asset_id"]]
plain = {"samples": [{"sample_id": "s0000", "asset_ids": ["s0000-doc"], "state_templates": ["desktop"]}],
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
