"""Local directed checks for the case-273 program proofs (0 API).

Runs the probe on GT and on synthetic mutations of GT in a temporary directory; never reads model outputs. Every rule
the program decides must PASS on GT; each mutation must turn the rows it targets into FAIL or hand them to the Judge
(J), and no other row may become FAIL. "ANY" marks rows a mutation may also touch. Mutations edit GT text only to build
the pages; the probe uses pixels and real clicks only. With names as arguments only those pages run, no record is kept.
"""
import json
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
OPEN = ",".join("#T%d:checked ~ #wrap > treasure:nth-child(%d) .%%s" % (i, i) for i in range(1, 10))


def css(rule):
    return GT.replace("</style>", rule + "</style>", 1)


def script(code):
    return GT.replace("</body>", "<script>" + code + "</script></body>", 1)


def swap(old, new, count=-1):
    assert old in GT, old
    return GT.replace(old, new, count)


PLACE = {"SR-03.C%d" % i: "ANY" for i in range(1, 6)}
CLICKS = {"DR-01.C%d" % i: "ANY" for i in range(1, 7)}
CASES = {
    "gt": (GT, {}),
    "grey_page_scrolls": (css("html,body{background:#1c1c1c !important}body{height:130vh;overflow:auto !important}"), {"SR-01.C1": F, "SR-01.C3": F, "SR-04.C6": "ANY", **PLACE}),
    "title_added": (GT.replace("<body>", "<body><h1 style='position:absolute;left:30px;top:10px;margin:0;font:700 90px Arial;color:#fff'>TREASURES</h1>", 1), {"SR-03.C1": J, "SR-03.C2": J, "SR-03.C3": J, "SR-03.C4": J, "SR-03.C5": "ANY"}),
    "no_ground": (css("treasure{box-shadow:none !important}"), {**{e: J for e in proofs.PROGRAM_IDS if e[:5] in ("SR-02", "SR-03", "SR-04", "SR-06", "SR-07", "SR-08")}, "SR-03.C5": "ANY", "DR-01.C1": J, "DR-01.C6": J, "DR-05.C3": J}),
    "ground_yellow_even": (css("treasure{box-shadow:inset 0 0 0 2px #fd0 !important}#wrap{box-shadow:0 0 0 2px #fd0}"), {"SR-04.C4": F, "SR-04.C5": F}),
    "cells_filled": (css("treasure{background:#234}"), {"SR-04.C6": F}),
    "faces_filled": (css(".crate > face{background:#203050 !important}"), {"SR-06.C8": F}),
    "faces_shaded": (css(".crate > face:nth-child(3){background:linear-gradient(#333,#000) !important}"), {"SR-06.C8": J}),
    "line_colours": (css(".crate > face{box-shadow:inset 0 0 0 4px #08f !important}.lid > face{box-shadow:inset 0 0 0 4px #30f !important}"), {"SR-07.C2": F, "SR-08.C5": F}),
    "no_perspective": (css("#container{perspective:9000px !important}"), {"SR-02.C2": F, "SR-02.C4": "ANY"}),
    "turned_left": (css("#wrap{transform:rotateX(60deg) rotateZ(-33deg) !important}"), {"SR-02.C4": F, **PLACE}),
    "edge_to_viewer": (css("#wrap{transform:rotateX(60deg) rotateZ(-90deg) !important}"), {"SR-02.C3": "ANY", "SR-02.C4": "ANY", **PLACE}),
    "off_centre": (css("#container{margin:-520px 0 0 -40px !important}"), {"SR-03.C1": F, "SR-03.C2": F, "SR-03.C5": "ANY"}),
    "small_then_big": (css("#container{zoom:.65}@media(min-width:1600px){#container{zoom:1 !important}}"), {"SR-03.C3": F, "SR-03.C4": F, "SR-03.C2": "ANY", "SR-03.C5": "ANY"}),
    "not_shrinking": (swap("zoom: min(", "--none: min("), {"SR-03.C5": F}),
    "squeezed": (swap("zoom: min(calc(100vw / 980px), calc(100vh / 720px), 1);", "transform: scaleX(.38);"), {"SR-03.C5": F}),
    "one_dead": (swap('<label for="T5"', '<label for="none"'), {"DR-01.C1": J, "DR-01.C6": J}),
    "all_dead": (swap('<label for="T', '<label for="none'), {"DR-01.C1": F, "DR-01.C2": J, "DR-01.C4": J, "DR-01.C5": J, "DR-01.C6": J, "DR-02.C4": J}),
    "body_dead": (css(".crate{pointer-events:none}"), {"DR-01.C2": J, "DR-01.C5": "PASS", "DR-05.C3": "PASS"}),
    "raised_lid_dead": (css(OPEN.replace("%s", "lid") + "{pointer-events:none}"), {"DR-01.C2": J, "DR-01.C5": "PASS"}),
    "slow_lid": (css(".lid{transition:transform .8s}"), {"DR-01.C3": F}),
    "closes_itself": (script("document.querySelectorAll('.chest').forEach((c,i)=>c.addEventListener('mouseleave',()=>{setTimeout(()=>{document.getElementById('T'+(i+1)).checked=false},900)}))"), {**CLICKS, "DR-01.C4": F, "DR-01.C5": J, "DR-02.C4": "ANY", "DR-05.C1": "ANY"}),
    "not_restored": (script("document.querySelectorAll('input').forEach((c,i)=>c.addEventListener('change',()=>{if(!c.checked)document.querySelectorAll('.lid')[i].style.transform='translateZ(80px) rotateX(9deg)'; else document.querySelectorAll('.lid')[i].style.transform=''}))"), {"DR-01.C5": F, "DR-01.C2": J}),
    "one_at_a_time": (script("const a=[...document.querySelectorAll('input')];a.forEach(c=>c.addEventListener('change',()=>a.forEach(o=>{if(o!==c)o.checked=false})))"), {"DR-01.C1": J, "DR-01.C6": J}),
    "breathing": (css("@keyframes m{50%{transform:translateZ(92px)}}.lid{animation:m 1.7s infinite}"), {"DR-05.C1": F, "DR-05.C2": J, "DR-05.C3": J, "DR-01.C3": J, "DR-01.C4": J, "DR-01.C5": J, "DR-01.C2": J}),
    "hover_lifts": (css(".chest:hover .lid{transform:translateZ(95px)}"), {"DR-05.C2": F, "DR-01.C3": "ANY"}),
    "ground_opens": (script("document.querySelectorAll('treasure').forEach((t,i)=>t.addEventListener('click',e=>{if(e.target===t)document.getElementById('T'+(i+1)).click()}))"), {"DR-05.C3": F}),
    "body_moves": (css(OPEN.replace("%s", "crate") + "{transform:translateX(14px)}"), {"DR-02.C4": J}),
}


def probe(html):
    work = Path(tempfile.mkdtemp(prefix="c273t_"))
    (work / "s.html").write_text(html, encoding="utf-8")
    facts = proofs.probe(work / "s.html")
    return {e: (o[0] if o else None) for e in sorted(proofs.PROGRAM_IDS) for o in [proofs.decide_row(e, facts)]}, facts["gaps"]


only = sys.argv[1:]
names = [n for n in CASES if not only or n in only]
with ThreadPoolExecutor(2) as pool:
    results = dict(zip(names, pool.map(lambda n: probe(CASES[n][0]), names)))
report, ok = {}, True
for name in names:
    got, gaps = results[name]
    expected = CASES[name][1]
    wrong = {e: [got[e], v] for e, v in expected.items() if v != "ANY" and got[e] != v}
    side = {e: v for e, v in got.items() if v == "FAIL" and e not in expected}
    if name == "gt":
        wrong = {e: v for e, v in got.items() if v != "PASS"}
    ok &= not wrong and not side and not gaps
    report[name] = {"expected": expected, "wrong": wrong, "unexpected_fail": side, "failed": [e for e, v in got.items() if v == "FAIL"],
                    "judge_route": [e for e, v in got.items() if v is None], "gaps": gaps}
    print(name, "OK" if not wrong and not side and not gaps else "MISMATCH", wrong, side, "any:", {e: got[e] for e, v in expected.items() if v == "ANY"}, gaps, flush=True)
report["all_match"] = ok
if not only:
    (HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
sys.exit(0 if ok else 1)
