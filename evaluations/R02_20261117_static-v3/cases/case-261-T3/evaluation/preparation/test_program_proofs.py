"""Local directed checks for the case-261 program proofs (0 API).

Runs the probe on GT and on synthetic mutations of GT in a temporary directory; never reads model outputs. Every rule
the program decides must PASS on GT; each mutation must flip the rows it targets, and no other row may become FAIL.
"ANY" marks rows a mutation may also touch. Mutations edit GT text only to build the pages; the probe uses pixels only.
"""
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE = HERE.parents[1]
sys.path.insert(0, str(HERE))
import case_program_proofs as proofs

GT = (CASE / "ground_truth.html").read_text(encoding="utf-8")
F, J = "FAIL", None


def css(rule):
    return GT.replace("</style>", rule + "</style>", 1)


def body(html):
    return GT.replace("</body>", html + "</body>", 1)


BOX = "document.getElementById('isRotated')"
TURN = "input:checked ~ .container > .surface{transform:rotateX(60deg) rotateZ(%sdeg) !important}"
ARROW = ["DR-01.C%d" % i for i in (5, 6, 7, 8, 9, 13, 14, 15)]
CASES = {
    "gt": (GT, {}),
    "grey_page_scrolls": (css("html{background:#1c1c1c}body{background:#1c1c1c !important;height:130vh !important;overflow:auto !important}"),
                          {"SR-01.C1": F, "SR-01.C3": F, "SR-08.C2": "ANY"}),
    "no_ball": (css(".ball{display:none}"), {"SR-03.C1": F, "SR-03.C5": J, "SR-03.C6": J, "DR-01.C2": J, "DR-01.C3": "PASS", "DR-02.C5": "PASS"}),
    "empty_page": (css(".container{display:none}"), {"SR-03.C1": F, "SR-04.C6": J, "DR-01.C2": F, "DR-02.C1": F, "DR-02.C5": J}),
    "ball_shaded_flat": (css(".ball-layer{background:linear-gradient(#f66,#711) !important}.ball{transform:translate3d(3em,5em,3.9em) scale3d(1,1,.55) !important}"),
                         {"SR-03.C7": F, "SR-03.C5": F}),
    "two_balls": (body("<div style='position:fixed;left:900px;top:400px;width:50px;height:50px;border-radius:50%;background:#c22'></div>"), {"SR-03.C1": J, "DR-01.C1": J}),
    "faces_wrong": (css(".step-inner div.front{background:#eee !important}.step-inner div.left,.step-inner div.right{background:#b05a2a !important}"),
                    {"SR-06.C5": F, "SR-06.C6": F, "SR-03.C1": J, "DR-02.C5": "PASS", "DR-04.C4": "PASS"}),
    "faces_gradient": (css(".step-inner div.front,.step-inner div.left,.step-inner div.right{background-image:linear-gradient(#0000,#000a) !important}"), {"SR-06.C7": J, "SR-06.C5": "ANY", "SR-06.C6": "ANY"}),
    "big_and_grows": (css("@media(min-width:600px){body{font-size:7.4vw !important}}"), {"SR-08.C3": F, "SR-08.C4": F, "SR-05.C6": "ANY", "DR-01.C5": "ANY", "DR-01.C6": "ANY", "DR-01.C7": "ANY", "DR-01.C9": "ANY"}),
    "off_centre": (css(".container{position:absolute !important;left:62vw;top:0}"), {"SR-08.C1": F, "SR-08.C2": "ANY", "DR-01.C5": F, "SR-08.C5": "ANY"}),
    "narrow_cut": (GT.replace("font-size: calc(100vw * 50 / 480);", "font-size: 80px;"), {"SR-08.C5": F, "SR-08.C1": "ANY"}),
    "flat": (css(".container>.surface{transform:rotateX(78deg) rotateZ(45deg) scaleZ(.35) !important}"), {"SR-04.C6": F, "SR-05.C6": "ANY", "SR-08.C2": "ANY", "DR-01.C5": "ANY", "DR-01.C6": "ANY",
                                                                                                                       "DR-04.C4": "ANY", "DR-01.C14": "ANY", "DR-05.C10": "ANY", "SR-03.C5": "ANY"}),
    "no_arrow": (css("svg{display:none !important}"), {**{e: J for e in ARROW}, "DR-01.C2": F}),
    "arrow_stays": (GT.replace("</body>", "<script>document.querySelector('.surface').addEventListener('mouseover',()=>document.querySelector('.turnLeft').style.visibility='visible')</script></body>"),
                    {"DR-01.C3": F, "DR-01.C14": "ANY", "DR-01.C15": "ANY", "DR-02.C5": "ANY", "DR-02.C3": "ANY"}),
    "arrow_fades": (css("svg{transition:opacity .5s,visibility .5s;opacity:0 !important}.surface:hover ~ svg{opacity:.5 !important}"), {"DR-01.C4": F, "DR-01.C13": "ANY", "DR-02.C3": "ANY"}),
    "arrow_shape": (css("svg{width:260px !important;height:260px !important;left:calc(50% - 130px) !important;bottom:-290px !important;opacity:1 !important}svg *{stroke:#38f !important;stroke-width:1.1 !important}"),
                    {"DR-01.C7": F, "DR-01.C13": F, "DR-01.C9": "ANY", "DR-01.C6": "ANY", "DR-01.C8": "ANY", "DR-01.C15": "ANY"}),
    "arrow_square_far": (css("svg{height:110px !important;bottom:-240px !important}svg *{vector-effect:none}").replace('viewBox="0 0 118 44.333"', 'viewBox="0 0 118 44.333" preserveAspectRatio="none"'),
                         {"DR-01.C6": F, "DR-01.C8": F, "DR-01.C9": "ANY"}),
    "arrow_side": (css("svg{left:-240px !important;bottom:150px !important}"), {"DR-01.C5": F, "DR-01.C6": "ANY"}),
    "arrow_not_mirrored": (css(".turnRight{transform:none !important}"), {"DR-01.C14": F}),
    "arrow_moves_green": (css(".turnRight{left:calc(50% + 1.4em) !important}.turnRight *{stroke:#7f7 !important}"), {"DR-01.C15": F}),
    "no_switch": (GT.replace('for="isRotated"', 'for="nothing"'), {"DR-02.C1": F, "DR-02.C4": J, "DR-02.C5": J, "DR-04.C4": J, "DR-01.C14": J}),
    "ball_not_clickable": (body("<script>document.querySelector('.ball').addEventListener('click',e=>e.preventDefault())</script>"), {"DR-02.C1": F}),
    "turns_slowly": (css(".surface{transition:transform .8s}"), {"DR-02.C3": F}),
    "turns_back": (body("<script>document.querySelector('.container').addEventListener('mouseleave',()=>{%s.checked=false})</script>" % BOX), {"DR-02.C4": F, "DR-02.C1": F}),
    "keeps_turning": (body("<script>let a=45;%s.addEventListener('change',()=>{a-=90;document.querySelector('.surface').style.transform='rotateX(60deg) rotateZ('+a+'deg)'})</script>" % BOX),
                      {"DR-02.C5": F}),
    "jumps_recolours": (css("input:checked ~ .container{translate:120px 40px}input:checked ~ .container .ball-layer{background:#d80 !important}input:checked ~ .container > .surface .step-inner div.front{background:#888 !important}"
                            "input:checked ~ .container > .surface .step-inner div.left,input:checked ~ .container > .surface .step-inner div.right{background:#555 !important}"),
                        {"DR-04.C4": F, "DR-04.C3": F, "DR-05.C10": F, "DR-01.C15": "ANY"}),
    "belt_runs": (css("@keyframes m{to{background-position:1em 0}}.belt-inner{animation:m 1.3s linear infinite}"), {"DR-03.C1": F, "DR-02.C4": J, "DR-01.C4": J, "DR-02.C3": J}),
}


def probe(html):
    work = Path(tempfile.mkdtemp(prefix="c261t_"))
    (work / "s.html").write_text(html, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")], check=True, timeout=300)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    out = {e: proofs.decide_row(e, facts) for e in sorted(proofs.PROGRAM_IDS)}
    return {e: (o[0] if o else None) for e, o in out.items()}, dict(facts["gaps"], points=facts["points_used"])


only = sys.argv[1:]
names = [n for n in CASES if not only or n in only]
with ThreadPoolExecutor(4) as pool:
    results = dict(zip(names, pool.map(lambda n: probe(CASES[n][0]), names)))
report, ok = {}, True
for name in names:
    got, gaps = results[name]
    expected = CASES[name][1]
    wrong = {e: [got[e], v] for e, v in expected.items() if v != "ANY" and got[e] != v}
    side = {e: v for e, v in got.items() if v == "FAIL" and e not in expected}
    if name == "gt":       # DR-01.C2 and DR-02.C1: the program only proves failures there
        wrong = {e: v for e, v in got.items() if v != "PASS" and e not in ("DR-01.C2", "DR-02.C1")}
    ok &= not wrong and not side
    report[name] = {"expected": expected, "wrong": wrong, "unexpected_fail": side, "failed": [e for e, v in got.items() if v == "FAIL"],
                    "judge_route": [e for e, v in got.items() if v is None], "gaps": gaps}
    print(name, "OK" if not wrong and not side else "MISMATCH", wrong, side, "any:", {e: got[e] for e, v in expected.items() if v == "ANY"}, gaps)
report["all_match"] = ok
if not only:
    (HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
sys.exit(0 if ok else 1)
