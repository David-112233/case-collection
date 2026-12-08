"""Local directed checks for case-237 program proofs, click locators and the content zoom (0 API).

Adapted from case-236. Runs the probe and the locators on GT and on synthetic
mutations of GT written to a temporary directory; never reads model outputs.
Mutations use GT class names only to build the synthetic pages; the probe and the
locators never use them.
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

IDS = ["SR-01.C4", "DR-03.C1"]
assert set(IDS) == proofs.PROGRAM_IDS


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c237t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewport": proofs.VIEWPORT}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")],
                   check=True, timeout=300)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    return {eid: proofs.decide_row(eid, facts) for eid in IDS}, facts


def summary(results):
    return {eid: (r[0] if r else "JUDGE") for eid, r in results.items()}


gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")
STYLE_END, BODY_END = "</style>", "</body>"
css_mutations = {
    "wide_document": ("html, body { overflow: visible !important; } body::after { content: ''; display: block; position: absolute; left: 0; top: 0; width: 1600px; height: 10px; }",
                      {"SR-01.C4": "FAIL"}),
    "tall_document": ("html, body { overflow: visible !important; } body::after { content: ''; display: block; position: absolute; left: 0; top: 0; width: 10px; height: 1200px; }",
                      {"SR-01.C4": "FAIL"}),
    "scroll_forced": ("body { overflow: scroll !important; }", {"SR-01.C4": "FAIL"}),
    "hidden_overflow": ("html, body { overflow: hidden !important; } body::after { content: ''; display: block; position: absolute;"
                        " left: 0; top: 0; width: 10px; height: 1200px; }", {"SR-01.C4": "JUDGE"}),
    "label_spins_always": ("@keyframes c237spin { to { transform: rotate(360deg); } } .record .label { animation: c237spin 3s linear infinite; }",
                           {"DR-03.C1": "FAIL"}),
    "pulse_light": ("@keyframes c237pulse { 50% { opacity: .2; } } .rplayer .highlight { animation: c237pulse 1.3s linear infinite; }",
                    {"DR-03.C1": "FAIL"}),
}
script_mutations = {
    "spins_when_playing": ("<script>document.querySelector('.pbutton').addEventListener('click',()=>{"
                           "document.querySelector('.record .label').animate([{transform:'rotate(0deg)'},{transform:'rotate(360deg)'}],"
                           "{duration:1800,iterations:Infinity});});</script>", {"DR-03.C1": "FAIL"}),
    # A one-off arm swing that outlasts the 1 s wait is not a running animation: never a program FAIL.
    "slow_one_off": ("<script>document.querySelector('.tonebar').style.transition='transform 2.5s linear';</script>",
                     {"DR-03.C1": "JUDGE"}),
}
report = {}
base_results, gt_facts = probe(gt)
base = summary(base_results)
report["GT"] = {"verdicts": base, "details": {k: (v[2] if v else None) for k, v in base_results.items()}}
assert base == {"SR-01.C4": "PASS", "DR-03.C1": "PASS"}, base
assert gt_facts["idle"]["power_point"]["audit"]["route"] == "pointer_right_of_power_text"
cases = {n: (gt.replace(STYLE_END, css + STYLE_END, 1), exp) for n, (css, exp) in css_mutations.items()}
cases.update({n: (gt.replace(BODY_END, js + BODY_END, 1), exp) for n, (js, exp) in script_mutations.items()})
for name, (text, expected) in cases.items():
    assert text != gt, name
    results, _ = probe(text)
    s = summary(results)
    report[name] = {"changed": {k: x for k, x in s.items() if x != base[k]}, "expected": expected,
                    "details": {k: results[k][2] for k in expected if results[k]}}
    for k, want in expected.items():
        assert s[k] == want, (name, k, s[k], results[k])

# Click locators on GT: each click reaches the element a person would click, and the GT state changes as the rules say.
from playwright.sync_api import sync_playwright
LOC = {n: (HERE / "locators" / ("locate_" + n + ".js")).read_text(encoding="utf-8") for n in ("power", "tick5", "tick9")}
loc_report = {}
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    page = browser.new_page(viewport=proofs.VIEWPORT)
    page.goto((CASE / "ground_truth.html").resolve().as_uri(), wait_until="load")
    page.wait_for_timeout(800)
    state = lambda: page.evaluate("""()=>({arm:document.querySelector('.tonebar').style.transform,
        light:getComputedStyle(document.documentElement).getPropertyValue('--pwlight').trim(),
        hint:document.querySelector('.clickme').style.opacity,knob:document.querySelector('.spindiv').style.transform})""")
    for name in ("power", "power", "tick5", "tick9"):
        point = page.evaluate(LOC[name])
        page.mouse.click(point["x"], point["y"])
        page.mouse.move(-10, -10)
        page.wait_for_timeout(300)
        loc_report.setdefault(name, []).append({"audit": point["audit"], "state": state()})
    assert loc_report["power"][0]["state"]["arm"] == "rotate(17deg)" and loc_report["power"][0]["state"]["light"] == "red"
    assert loc_report["power"][1]["state"]["arm"] == "rotate(0deg)" and loc_report["power"][1]["state"]["hint"] == "1"
    assert loc_report["tick5"][0]["state"]["knob"] == "rotate(92deg)", loc_report      # GT notch with number 5
    assert loc_report["tick9"][0]["state"]["knob"] == "rotate(184deg)", loc_report     # GT notch with number 9
    # No POWER text and no tick numbers: the locator returns null (an evaluator gap, never a model FAIL).
    page.set_content("<p>nothing to press</p>")
    assert page.evaluate(LOC["power"]) is None and page.evaluate(LOC["tick5"]) is None
    # A pointer target to the right of POWER is preferred over the number centre route; a tick whose mark
    # sits away from its number is still found through the pointer cursor.
    page.set_content("""<style>body{margin:0;background:#222}span{position:absolute;color:#ddd}
      .k{position:absolute;left:100px;top:100px}.m{position:absolute;width:3px;height:14px;background:#ddd;cursor:pointer}
      b{position:absolute;left:400px;top:300px;width:40px;height:40px;border-radius:50%;background:#111;cursor:pointer}</style>
      <span style="left:300px;top:310px">POWER</span><b onclick="window.p=1"></b>
      <span style="left:110px;top:200px">VOL</span><span style="left:150px;top:150px">5</span>
      <i class="m" style="left:152px;top:128px" onclick="window.t=5"></i>""")
    for name in ("power", "tick5"):
        point = page.evaluate(LOC[name])
        page.mouse.click(point["x"], point["y"])
    assert page.evaluate("[window.p, window.t]") == [1, 5]
    browser.close()
report["locators"] = loc_report

# Content zoom: GT desktop screenshot -> one crop around the record player, scaled 2x.
import light_content_zoom as zoom
from scripts.eval_rules_generation.runtime.common import sha
work = Path(tempfile.mkdtemp(prefix="c237z_"))
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    page = browser.new_page(viewport=proofs.VIEWPORT)
    page.goto((CASE / "ground_truth.html").resolve().as_uri())
    page.wait_for_timeout(500)
    page.screenshot(path=str(work / "doc.png"), full_page=True)
    browser.close()
settings = {"scale": 2, "margin_px": 24, "tolerance": 8, "max_area_share": 0.6, "max_side_px": 4096}
source = {"asset_id": "s0000-doc", "kind": "document_context", "sample_id": "s0000", "path": "doc.png",
          "absolute_path": str(work / "doc.png"), "sha256": sha(work / "doc.png")}
asset, status = zoom.zoom_asset(source, work, work / "zoom", settings)
assert status == "ADDED" and asset["zoom_scale"] == 2, status
box = asset["crop_box"]
assert box[0] > 300 and box[2] < 1000 and box[1] > 100 and box[3] < 800, box
report["content_zoom"] = {"gt_crop_box": box, "zoom_size": [asset["width"], asset["height"]]}

# Dynamic zoom (case_dynamic_zoom): a state with only one viewport crop gets one 3x zoom of it;
# a state with a document image gets only the static zoom.
import copy as _copy
dynamic = dict(settings, scale=3)
region = dict(source, asset_id="s0001-crop", kind="target_region", sample_id="s0001")
request = {"assets": [source, region], "samples": [
    {"sample_id": "s0000", "asset_ids": ["s0000-doc"]}, {"sample_id": "s0001", "asset_ids": ["s0001-crop"]}]}
saved = zoom._ORIGINAL
zoom._ORIGINAL = lambda request, directory, config: request["assets"]
try:
    assets = zoom.image_sources(_copy.deepcopy(request), work, {
        "case_content_zoom": settings, "case_dynamic_zoom": dynamic, "light_asset_directory": str(work / "zoom")})
    only_static = zoom.image_sources(_copy.deepcopy(request), work, {
        "case_content_zoom": settings, "light_asset_directory": str(work / "zoom")})
finally:
    zoom._ORIGINAL = saved
scales = sorted(a["zoom_scale"] for a in assets if a["kind"] == "content_zoom")
assert scales == [2, 3], scales
assert [a["zoom_scale"] for a in only_static if a["kind"] == "content_zoom"] == [2]
report["dynamic_zoom"] = {"zoom_scales_with_key": scales, "zoom_scales_without_key": [2]}

out = HERE / "technical_tests_program_proofs.json"
out.write_text(json.dumps({"status": "PASS", "api_calls": 0, "model_outputs_read": False,
                           "program_ids": len(IDS), "probe_version": gt_facts["version"],
                           "proofs_version": proofs.VERSION, "report": report,
                           "gt_facts_excerpt": {"document": gt_facts["document"], "idle": gt_facts["idle"]["pairs"]}},
                          ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: (v.get("changed", v.get("verdicts")) if isinstance(v, dict) and k != "locators" else "ok")
                  for k, v in report.items()}, ensure_ascii=False, indent=1))
