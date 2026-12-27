"""Local directed checks for the case-259 program checks and Judge images (0 API); never reads model outputs.

Two families of variants: GT with one thing changed on purpose, and the same picture drawn in a completely different way
(canvas_weave: every crossing painted by script on a canvas, straight-edged bands, no SVG pattern or mask), which takes
the parameters that a real page may get wrong. JUDGE in `expected` means "the program must not decide".
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE, ROOT = HERE.parents[1], HERE.parents[5]
sys.path[:0] = [str(HERE), str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common")]
import case_program_proofs as proofs

IDS = sorted(proofs.PROGRAM_IDS)
ALL = {k: "PASS" for k in IDS}
gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")
PLACE = ["SR-04.C%d" % i for i in (4, 5, 7, 8, 9, 10)]
SHADE = ["SR-07.C%d" % i for i in (1, 3, 4, 5, 6, 7, 8)]
ONLY = lambda ids, verdict: {k: verdict for k in ids}
NO_GRID = {**ONLY(IDS, "JUDGE"), "SR-01.C5": "PASS"}


def css(extra, body=""):
    assert gt.count("</style>") == 1 and gt.count("<body>") == 1
    return gt.replace("</style>", extra + "\n</style>").replace("<body>", "<body>" + body)


def swap(old, new):
    assert gt.count(old) == 1, (gt.count(old), old)
    return gt.replace(old, new)


# corner points of the figure in cells of a 30 x 30 square (read off input.json's description on the grid of GT)
FIGURE = ("2.5,33 2.5,28.5 3.5,27.5 3.5,26.5 4.5,25.5 5.5,25.5 7.5,23.5 8.5,23.5 9.5,22.5 9.5,21.5 10.5,21.5 11.5,19.5 "
          "11.5,17.5 9.5,17.5 9.5,13.5 7.5,11.5 7.5,10.5 8.5,9.5 8.5,7.5 9.5,6.5 9.5,5.5 12.5,2.5 17.5,2.5 18.5,3.5 19.5,3.5 "
          "20.5,4.5 21.5,4.5 23.5,6.5 23.5,8.5 24.5,9.5 23.5,10.5 23.5,11.5 22.5,12.5 22.5,13.5 23.5,14.5 22.5,15.5 22.5,17.5 "
          "21.5,18.5 21.5,20.5 20.5,21.5 18.5,21.5 17.5,22.5 19.5,24.5 21.5,24.5 22.5,25.5 22.5,27.5 23.5,28.5 23.5,33")
CANVAS = """<!DOCTYPE html><html><head><style>html,body{margin:0;height:100%%;overflow:hidden}canvas{display:block}</style></head>
<body><canvas></canvas><script>
const P=%s, figure=P.figure.split(' ').map(s=>s.split(',').map(Number)).map(([x,y])=>[(P.mirror?30-x:x)+P.dx,y+P.dy]);
const cv=document.querySelector('canvas'), g=cv.getContext('2d');
function draw(){
  const W=cv.width=innerWidth,H=cv.height=innerHeight,p=P.fixed||Math.min(W,H)/P.cells,px=p*P.stretch,b=p*P.band,ox=(W-30*px)/2,oy=(H-30*p)/2;
  const X=c=>ox+c*px,Y=r=>oy+r*p;
  g.fillStyle=P.ground;g.fillRect(0,0,W,H);
  const path=(k)=>{k.beginPath();figure.forEach(([x,y],i)=>k[i?'lineTo':'moveTo'](X(x),Y(y)));k.closePath()};
  g.save();if(P.blur)g.filter='blur('+p*P.blur+'px)';g.fillStyle=P.shade;path(g);g.fill();g.restore();
  const m=document.createElement('canvas').getContext('2d');m.canvas.width=W;m.canvas.height=H;path(m);
  const inside=(c,r)=>m.isPointInPath(X(c),Y(r));
  const c0=Math.floor(-ox/px)-2,c1=30-c0,r0=Math.floor(-oy/p)-2,r1=30-r0;
  const wobble=(i)=>P.uneven?p*P.uneven*Math.sin(i*2.3):0, wide=i=>b*(P.mixed&&i%%4==0?1.9:1);
  function piece(vertical,c,r,over,gap){
    const x=X(c+.5)+(vertical?wobble(c):0),y=Y(r+.5)+(vertical?0:wobble(r)),half=(vertical?p:px)/2,t=wide(vertical?c:r)*(vertical?1:P.flat);
    g.save();g.translate(x,y);if(vertical)g.rotate(Math.PI/2);
    const k=g.createLinearGradient(-half,0,half,0),deep=P.dim&&inside(c+.5,r+.5)?P.dim:1,q=(a)=>'rgb('+a.map(v=>v*deep).join()+')';
    k.addColorStop(0,q([228,206,214]));k.addColorStop(.5,q(over?[253,247,250]:[206,176,196]));k.addColorStop(1,q([228,206,214]));
    for(const [a,z] of gap?[[-half-.5,-p*.32],[p*.32,half+.5]]:[[-half-.5,half+.5]]){
      g.fillStyle='#000';g.fillRect(a,-t/2-P.line,z-a,t+2*P.line);g.fillStyle=k;g.fillRect(a,-t/2,z-a,t)}
    g.restore()}
  for(let r=r0;r<=r1;r++)for(let c=c0;c<=c1;c++){
    if(P.box&&(X(c)<P.box||X(c+1)>W-P.box||Y(r)<P.box||Y(r+1)>H-P.box))continue;
    const up=(c+r)%%2==0,here=inside(c+.5,r+.5),edge=[[1,0],[-1,0],[0,1],[0,-1]].some(([a,z])=>inside(c+.5+a,r+.5+z)!=here)&&!here;
    const cut=P.gaps&&edge;        // at a gap the strand that would lie on top is cut and the other one runs through
    if(cut){piece(up,c,r,false,true);piece(!up,c,r,false,false)}else{piece(!up,c,r,false,false);piece(up,c,r,true,false)}}
}
draw();addEventListener('resize',draw);
</script>%s</body></html>"""
DEFAULT = {"figure": FIGURE, "mirror": False, "dx": 0, "dy": 0, "cells": 30, "fixed": 0, "stretch": 1, "band": 0.3, "flat": 1, "line": 1,
           "ground": "#40459b", "shade": "#393d8a", "blur": 0.5, "uneven": 0, "mixed": False, "dim": 0, "box": 0, "gaps": True}


def weave(body="", **change):
    assert set(change) <= set(DEFAULT)
    return CANVAS % (json.dumps({**DEFAULT, **change}), body)


cases = {
    "gt": (gt, ALL),
    "canvas_weave": (weave(), ALL),
    "canvas_other_tones": (weave(ground="#4b4fae", shade="#4246a0", band=0.33), ALL),
    # page
    "scrolls": (css("html,body{overflow:auto}body{height:1500px}"), {"SR-01.C5": "FAIL"}),
    "scrolls_4px": (swap("overflow: hidden;", ""), {"SR-01.C5": "FAIL"}),
    "inner_scroller": (css("", '<div style="position:absolute;inset:0;overflow:auto"><div style="height:3000px"></div></div>'
                               '<div style="position:absolute;inset:0;overflow:auto;z-index:9"><div style="height:3000px;padding:60px;color:#fff">notes</div></div>'),
                       {"SR-01.C5": "JUDGE"}),
    "hidden_overflow": (css("html{overflow:hidden}", '<div style="position:absolute;left:0;top:0;width:1900px;height:1500px"></div>'), ALL),
    "keeps_its_size": (weave(fixed=30), {"SR-01.C6": "FAIL", "SR-01.C5": "PASS"}),
    "margins_around": (weave(box=60), {"SR-01.C4": "JUDGE", "SR-01.C5": "PASS"}),
    "square_only": (swap("width: 100vw;\n  height: 100vh;", "width: 100vmin;\n  height: 100vmin; display:block; margin:0 auto; overflow:hidden;"),
                    {"SR-01.C4": "JUDGE"}),
    "slides_left_on_wide_pages": (css("@media(min-width:1500px){svg{transform:translateX(-20vw);width:120vw}}"), {"SR-01.C7": "JUDGE"}),
    "cobalt": (css("svg{background:#1f6fd0}"), {"SR-01.C1": "JUDGE"}),
    "teal": (css("svg{background:#2a8f7a}"), {"SR-01.C1": "FAIL"}),
    "gradient": (css("svg{background:linear-gradient(#5a60c0,#2e327c)}"), {"SR-01.C2": "JUDGE"}),
    "title_added": (css("", '<h1 style="position:absolute;top:120px;left:60px;color:#fff;font:700 60px sans-serif">Glitches</h1>'), {"SR-01.C2": "JUDGE", "SR-01.C5": "PASS", "SR-02.C5": "PASS", "SR-02.C6": "PASS"}),
    "nothing_drawn": (css("#weave,#shadow{display:none}"), NO_GRID),
    "only_horizontal": (css("", '<style>#weave{fill:repeating-linear-gradient(red,red)}</style>').replace('id="weave"', 'id="weave" style="display:none"')
                        .replace("<body>", '<body><div style="position:absolute;inset:0;z-index:3;background:repeating-linear-gradient(#0000 0 20px,#f0e0e6 20px 30px)"></div>'), NO_GRID),
    # weave
    "uneven": (weave(uneven=0.18), {"SR-02.C2": "JUDGE"}),
    "wide_cells": (weave(stretch=1.6, cells=30), {"SR-02.C3": "FAIL"}),
    "slightly_wide_cells": (weave(stretch=1.15), {"SR-02.C3": "JUDGE"}),
    "sparse": (weave(cells=13, figure=FIGURE), {"SR-02.C4": "FAIL"}),
    "a_bit_dense": (weave(cells=40), {"SR-02.C4": "JUDGE"}),
    "dense": (weave(cells=72), {"SR-02.C4": "FAIL"}),
    "flat_horizontals": (weave(flat=0.45), {"SR-02.C5": "JUDGE"}),
    "some_wide_bands": (weave(mixed=True), {"SR-02.C5": "JUDGE"}),
    "hairlines": (weave(band=0.06, line=0.6), {"SR-02.C6": "JUDGE"}),          # too thin to read as bands: left to the Judge
    "wide_bands": (weave(band=0.6), {"SR-02.C6": "JUDGE"}),
    "hardly_any_holes": (weave(band=0.75), {"SR-02.C6": "JUDGE"}),            # no hole left to read a colour in: left to the Judge
    # figure
    "mirrored": (weave(mirror=True), {"SR-04.C4": "PASS", "SR-04.C5": "PASS", "SR-04.C7": "PASS", "SR-04.C10": "JUDGE", "SR-07.C1": "PASS"}),
    "far_left": (weave(dx=-8), {"SR-04.C4": "JUDGE"}),
    "left": (weave(dx=-4), {"SR-04.C4": "JUDGE", "SR-04.C5": "PASS", "SR-04.C7": "PASS"}),
    "lower": (weave(dy=5), {"SR-04.C5": "JUDGE", "SR-04.C4": "PASS"}),
    "ends_above_bottom": (weave(dy=-0.5, figure=FIGURE.replace("33", "27.5").replace("28.5", "27.5")), {"SR-04.C8": "JUDGE", "SR-04.C9": "JUDGE", "SR-04.C10": "JUDGE"}),
    "runs_on_when_tall": (weave(figure=FIGURE.replace("33", "60")), {"SR-04.C11": "JUDGE", "SR-04.C8": "PASS"}),
    "no_gaps": (weave(gaps=False), ONLY(PLACE + SHADE, "PASS")),            # gaps are the Judge's: the program says nothing about them
    # shade
    "no_shade": (css("#shadow{display:none}"), {**ONLY(PLACE + SHADE, "JUDGE"), "SR-07.C1": "FAIL"}),
    "barely_visible_shade": (css("#shadow{opacity:.02}"), {"SR-07.C1": "JUDGE", "SR-07.C4": "JUDGE"}),
    "lighter_inside": (css("#shadow{fill:#fff}"), {"SR-07.C1": "JUDGE"}),
    "very_dark": (css("#shadow{opacity:.95}"), ONLY(SHADE, "JUDGE")),          # black holes are not told from outlines: left to the Judge
    "very_dark_on_bright": (weave(ground="#7a80f0", shade="#2c3070"), {"SR-07.C4": "FAIL"}),
    "rather_dark": (css("#shadow{opacity:.45}"), {"SR-07.C1": "PASS", "SR-07.C4": "JUDGE"}),
    "green_inside": (weave(shade="#2d5a40"), {"SR-07.C3": "JUDGE"}),
    "hard_edge": (css("#shadow{filter:none}"), {"SR-07.C6": "JUDGE", "SR-07.C7": "JUDGE", "SR-07.C1": "PASS"}),
    "wide_blur": (swap('stdDeviation="15"', 'stdDeviation="55"'), {"SR-07.C7": "JUDGE"}),
    "uneven_shade": (css("#shadow{fill:url(#fade)}").replace("<defs>", '<defs><linearGradient id="fade" x1="0" x2="0" y1="0" y2="1"><stop style="stop-color:#000"/>'
                        '<stop offset="1" style="stop-color:#000;stop-opacity:.4"/></linearGradient>'), {"SR-07.C5": "JUDGE"}),
    "bands_darker_inside": (weave(dim=0.85), {"SR-07.C8": "FAIL"}),
    "bands_slightly_darker_inside": (weave(dim=0.965), {"SR-07.C8": "JUDGE"}),
}


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c259t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")],
                   check=True, timeout=250)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    return {eid: proofs.decide_row(eid, facts) for eid in IDS}, facts


only = sys.argv[1:]          # names of single variants while writing the checks; the full run takes no argument
if only:
    cases = {k: v for k, v in cases.items() if k in only}
report, ok = {}, True
with ThreadPoolExecutor(2 * (os.cpu_count() or 4)) as pool:
    results = dict(zip(cases, pool.map(lambda c: probe(c[0]), cases.values())))
for name, (html, expected) in cases.items():
    decided, facts = results[name]
    got = {eid: (r[0] if r else "JUDGE") for eid, r in decided.items()}
    # a row that is not named may keep PASS or go to the Judge, but must not turn into FAIL
    stray = {k: v for k, v in got.items() if v == "FAIL" and expected.get(k) != "FAIL"}
    match = all(got[k] == v for k, v in expected.items()) and not stray
    ok &= match
    report[name] = {"got": got, "expected": expected, "match": match, "facts": facts["viewports"]}
    if not match:
        print("MISMATCH", name, {k: (got[k], v) for k, v in expected.items() if got[k] != v}, "stray", stray)
        for v in ("wide", "large", "narrow"):
            f = facts["viewports"][v]
            print("   ", v, json.dumps({k: x for k, x in f.items() if k not in ("shade", "viewport")}))
            s = f.get("shade") or {}
            print("       shade", json.dumps({**s, "group": {k: x for k, x in (s.get("group") or {}).items() if k != "outline"}}), proofs.figure(f) if s else None)
if only:
    sys.exit(0 if ok else 1)

# Judge images: what one request of every condition really gets, for GT and three variants
import build_light_plan
import judge_images
from playwright.sync_api import sync_playwright
from PIL import Image
import swiftshader_launch
swiftshader_launch.install()
from scripts.eval_rules_generation.runtime import light_judge as legacy
from scripts.eval_rules_generation.runtime.common import sha
import detail_views
keys, work = build_light_plan.RUNTIME_KEYS, Path(tempfile.mkdtemp(prefix="c259v_"))
SIZES = {k: (v["width"], v["height"]) for k, v in proofs.VIEWPORTS.items()}
rules = json.loads((CASE / "rules_drafts/manual_v1/eval_rules.json").read_text(encoding="utf-8"))
wanted = {r["id"] + "." + c["id"]: c["sample_viewports"] for r in rules["static_requirements"] for c in r["mandatory_evidence"]}
SHOWN = ("gt", "canvas_weave", "hidden_overflow", "nothing_drawn", "no_shade")
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chromium", headless=True)
    for name in SHOWN:
        (work / (name + ".html")).write_text(cases[name][0], encoding="utf-8")
        for state, vp in keys["visible_page"]["state_viewports"].items():
            page = browser.new_page(viewport=vp)
            page.goto((work / (name + ".html")).as_uri())
            page.wait_for_timeout(500)
            page.screenshot(path=work / (name + "-" + state + ".png"), full_page=True)
            page.close()
    browser.close()
# a page image with misdrawn tiles, as software rendering now and then makes it, must not reach the Judge
bad = Image.open(work / "no_shade-wide.png").convert("RGB")
bad.paste(bad.crop((0, 256, 1280, 512)), (0, 271))
bad.save(work / "no_shade-wide.png")
judge_images._ORIGINAL = lambda request, directory, config: request["assets"]
report["judge_images"] = {}
for name in SHOWN:
    judge_images.SUBJECT_HTML = str(work / (name + ".html"))
    raw, good, sent = {}, True, {}
    for eid, states in wanted.items():
        request = {"evidence_id": eid, "samples": [{"sample_id": s, "state_templates": [s], "asset_ids": ["doc_" + s]} for s in states],
                   "assets": [{"asset_id": "doc_" + s, "kind": "document_context", "path": name + "-" + s + ".png",
                               "sha256": sha(work / (name + "-" + s + ".png"))} for s in states]}
        raw.update({s: Image.open(work / (name + "-" + s + ".png")).size for s in states})
        judge_images.image_sources(request, work, {**keys, "light_asset_directory": str(work / "crops")})
        by_id = {a["asset_id"]: a for a in request["assets"]}
        for sample in request["samples"]:
            page_asset, *views = [by_id[a] for a in sample["asset_ids"]]
            state = sample["state_templates"][0]
            good &= Image.open(legacy._source_path(page_asset, work)).size == SIZES[state]
            names = [v["kind"].removesuffix("_view") for v in views]
            clean = Image.open(work / (name + "-" + state + ".png")).convert("RGB").crop((0, 0, *SIZES[state]))
            replaced = sample.get("page_image") == "MISDRAWN_REPLACED"
            good &= replaced == (name == "no_shade" and state == "wide") and (replaced or Image.open(legacy._source_path(page_asset, work)).convert("RGB").tobytes() == clean.tobytes())
            good &= names == list(judge_images.views_for(eid)) and all(detail_views.VIEWS[n][0] == state for n in names)
            sent.setdefault(" + ".join(["page"] + names), []).append(eid + ("" if len(states) == 1 else ":" + state))
    ok &= good
    report["judge_images"][name] = {"page_image_before_cut": raw, "page_image_sent": SIZES, "images_per_condition": sent if name == "gt" else "same as gt",
                                    "match": bool(good)}
report["all_match"] = bool(ok)
(HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print({k: v["match"] for k, v in report["judge_images"].items()})
print("all_match", report["all_match"], len(cases), "variants")
sys.exit(0 if ok else 1)
