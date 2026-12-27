"""Local directed checks for the case-255 program proofs (0 API).

Runs the probe on GT and on synthetic mutations of GT in a temporary directory; never reads model outputs.
Every GT program row must PASS; each mutation must flip the rows it targets and leave the others as in GT unless
they are listed. Mutations edit GT text only to build the pages; the probe itself uses no class names or ids.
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


def css(rule):
    return GT.replace("</style>", rule + "</style>", 1)


def sub(old, new, count=-1):
    assert old in GT, old
    return GT.replace(old, new, count)


def script(js):
    return GT.replace("</body>", "<script>" + js + "</script></body>", 1)


SEE = "<span>See <span>5</span> More Posts</span>"
CASES = {
    "gt": (GT, {}),
    "texts": (sub("<h1>Paperfold CSS</h1>", "<h1>Paper fold demo</h1>").replace("from Regensburg", "from Berlin").replace('id="showFoldHeight">200', 'id="showFoldHeight">250')
              .replace("post a comment...", "Write a reply").replace("never told anyone before", "never told anybody before"),
              {"SR-02.C3": "FAIL", "SR-08.C5": "FAIL", "SR-05.C7": "FAIL", "SR-09.C9": "FAIL", "SR-08.C12": "FAIL"}),
    "curly_quotes": (sub("I'm going to tell you something that I've", "I’m going to tell you something that I’ve"), {"SR-08.C12": None}),
    "title_styles": (css("h1,h2{font-weight:400 !important;color:#7a2ec4 !important}h2{font-size:33px}.buddycloud h1{font-size:34px !important}"),
                     {"SR-02.C5": "FAIL", "SR-02.C6": "FAIL", "SR-02.C7": "FAIL", "SR-02.C8": "FAIL", "SR-06.C3": "FAIL", "SR-06.C4": "FAIL", "SR-06.C5": "FAIL"}),
    "panel_styles": (css("#controls p{color:#555 !important;font-size:20px;white-space:normal;width:200px}#controls label{color:#111}.hasOutput span{font-size:15px !important;color:#111 !important}"),
                     {"SR-02.C10": "FAIL", "SR-02.C11": "FAIL", "SR-02.C12": "FAIL", "SR-05.C10": "FAIL", "SR-05.C11": "FAIL", "SR-05.C12": "FAIL"}),
    "post_styles": (css(".buddycloud .name{font-weight:400 !important;color:#1d6fd1 !important}.buddycloud .location{font-size:14px !important;color:#111 !important}.buddycloud .postmeta span.time{color:#d33 !important}.buddycloud p{color:#8a8a8a !important}"),
                    {"SR-07.C3": "FAIL", "SR-07.C4": "FAIL", "SR-07.C6": "FAIL", "SR-07.C7": "FAIL", "SR-07.C9": "FAIL", "SR-07.C11": "FAIL", "SR-10.C13": "PASS",
                     "SR-14.C3": "FAIL", "SR-14.C4": "FAIL", "SR-14.C5": "FAIL", "SR-14.C6": "FAIL", "SR-14.C7": "FAIL"}),
    "alignment": (css(".buddycloud .comment{padding-left:96px !important;padding-right:33px !important}.buddycloud .comment .avatar{left:14px !important}.buddycloud .answer{padding-left:14px !important;padding-right:60px !important}textarea{background:#f0f0f0 !important;text-align:center}textarea::placeholder{color:#c00}"),
                  {"SR-07.C12": "FAIL", "SR-07.C13": "FAIL", "SR-07.C18": "FAIL", "SR-09.C2": "FAIL", "SR-09.C3": "FAIL", "SR-09.C7": "FAIL", "SR-09.C10": "FAIL", "SR-09.C11": "FAIL"}),
    "controls_default": (sub('id="showHelpers" />', 'id="showHelpers" checked />').replace('value="60" />', 'value="20" />').replace('value="200" />', 'value="300" />').replace('value="1000" />', 'value="2800" />')
                         .replace("</style>", "button.highlighted{color:#000 !important;text-align:left !important;padding:0 0 0 4px !important;line-height:14px !important}</style>", 1),
                         {"SR-03.C3": "FAIL", "SR-05.C23": "FAIL", "SR-05.C24": "FAIL", "SR-05.C25": "FAIL", "SR-04.C7": "FAIL", "SR-04.C8": "FAIL", "DR-02.C10": "ANY"}),
    "page": (css("body{font-family:'Times New Roman',serif;overflow:auto !important;height:1500px}.buddycloud,.buddycloud *{font-family:Georgia,serif !important}#controls *{font-family:Georgia,serif !important}@media(min-width:1500px){#controls{zoom:1.2}}.box>h1{text-align:left !important}"),
             {"SR-01.C16": "FAIL", "SR-01.C14": "FAIL", "SR-01.C11": "FAIL", "SR-06.C2": "FAIL", "SR-05.C2": "ANY"}),
    "open_reacts": (script("const b=document.querySelector('button');b.onclick=()=>{document.querySelector('.hidden').style.display='none';b.textContent='Close';};")
                    .replace("  top: 1px;\n", "  top: 0;\n", 1), {"DR-02.C3": "FAIL", "DR-02.C7": "FAIL", "DR-02.C8": "FAIL"}),
    "sticky_button": (script("const b=document.querySelector('button');b.onmouseenter=()=>{b.style.background='#5a1a4a'};"), {"DR-02.C2": "FAIL", "DR-02.C6": "FAIL"}),
    "controls_react": (script("const r=[...document.querySelectorAll('input[type=range]')];r.forEach(x=>x.oninput=()=>{x.previousElementSibling.querySelector('span').textContent=x.value;document.querySelector('.stream').style.marginTop='90px'});r[0].disabled=true;document.getElementById('showHelpers').onclick=e=>e.preventDefault();document.querySelectorAll('textarea').forEach(t=>t.readOnly=true);"),
                       {"DR-02.C9": "FAIL", "DR-02.C10": "FAIL", "DR-02.C11": "FAIL", "DR-02.C12": "FAIL", "DR-03.C1": "FAIL"}),
    "moves": (script("let d=0;setInterval(()=>{d^=1;document.querySelector('.stream').style.left=(d?6:0)+'px'},700);"), {"DR-01.C1": "FAIL", "*": "ANY"}),
    "drag_and_more": (script("let on=0,a=0;document.onmousedown=()=>on=1;document.onmouseup=()=>on=0;document.onmousemove=e=>{if(on){a+=1;document.querySelector('.playground').style.transform='rotateY('+a+'deg)'}};document.querySelector('.seeMore').onclick=()=>{document.querySelector('.hidden').style.height='330px'};"),
                      {"DR-01.C2": "FAIL", "DR-03.C2": "FAIL", "DR-02.C12": "ANY"}),
}


def probe(html):
    work = Path(tempfile.mkdtemp(prefix="c255t_"))
    (work / "s.html").write_text(html, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")], check=True, timeout=300)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    out = {e: proofs.decide_row(e, facts) for e in sorted(proofs.PROGRAM_IDS)}
    return {e: (o[0] if o else None) for e, o in out.items()}, facts["gaps"]


only = sys.argv[1:]
names = [n for n in CASES if not only or n in only]
with ThreadPoolExecutor(4) as pool:
    results = dict(zip(names, pool.map(lambda n: probe(CASES[n][0]), names)))
report, ok = {}, True
for name in names:
    got, gaps = results[name]
    expected = CASES[name][1]
    wrong = {e: [got[e], v] for e, v in expected.items() if e != "*" and v != "ANY" and got[e] != v}
    # A row nobody meant to change must not become FAIL.
    side = {e: v for e, v in got.items() if v == "FAIL" and e not in expected and "*" not in expected}
    if name == "gt":
        wrong = {e: v for e, v in got.items() if v != "PASS"}
    ok &= not wrong and not side
    report[name] = {"expected": expected, "wrong": wrong, "unexpected_fail": side, "judge_route": [e for e, v in got.items() if v is None], "gaps": gaps}
    print(name, "OK" if not wrong and not side else "MISMATCH", wrong, side, gaps)
report["all_match"] = ok
if not only:
    (HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
sys.exit(0 if ok else 1)
