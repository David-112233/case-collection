"""Local directed checks for the case-268 program proofs (0 API).

Runs the probe on GT and on synthetic mutations of GT in a temporary directory; never reads model outputs. Every rule
the program decides must PASS on GT; each mutation must flip the rows it targets, and no other row may become FAIL.
"ANY" marks rows a mutation may also touch. Mutations edit GT text only to build the pages.
Usage: test_program_proofs.py [shard/shards | names...]; each shard writes its own part, and `merge` joins the parts.
"""
import json
import re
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


OPEN = "#open:checked ~ .envelope"
SCRIPT = "<script>%s</script>"
SIZES = ["SR-02.C%d" % i for i in (1, 3, 5)] + ["SR-03.C4"]
ON_OPEN = ["DR-02.C7", "DR-02.C9", "DR-05.C7", "DR-05.C12", "DR-05.C13", "DR-05.C14"]
CASES = {
    "gt": (GT, {}),
    # page and closed envelope
    "white_scrolls_wide_envelope": (css("html,body{background:#fff !important}body{min-height:130vh !important;overflow:auto !important}html{overflow:auto !important}.envelope{transform:scaleX(1.75)}"),
                                    {"SR-01.C1": F, "SR-01.C3": F, "SR-02.C4": F, "SR-04.C2": F, "SR-02.C1": "ANY", "SR-02.C2": "ANY", "SR-02.C6": "ANY", "SR-03.C4": "ANY", "SR-02.C5": "ANY", "DR-01.C2": "ANY"}),
    "off_centre_grows_shadow": (css(".envelope,#open ~ p{translate:16vw 0}.envelope{zoom:calc(1 + (100vw - 1280px)/2000px);box-shadow:0 12px 30px rgba(0,0,0,.35)}@media(min-width:1500px){.envelope{scale:1.4}}"),
                                {"SR-02.C1": F, "SR-02.C5": F, "SR-04.C7": J, "SR-02.C6": "ANY", "SR-02.C3": "ANY", "SR-01.C3": "ANY"}),
    # hint
    "no_hint": (css("#open ~ p{display:none !important}"), {"SR-03.C1": F, "SR-03.C2": J, "SR-02.C3": J, "DR-02.C9": J, "DR-05.C14": J}),
    "hint_reworded_light": (GT.replace("Click the envelope to open", "Tap here to open it").replace("</style>", "#open ~ p{color:#eee !important}</style>"), {"SR-03.C1": F, "SR-03.C7": J, "SR-03.C2": J}),
    "hint_wraps_grey_large": (css("#open ~ p{width:200px !important;text-align:center;white-space:normal !important;color:#c8c8c8 !important}"), {"SR-03.C3": F, "SR-03.C7": F, "SR-03.C4": "ANY", "SR-02.C3": "ANY", "DR-05.C13": F}),
    "hint_above": (css("#open ~ p{position:fixed !important;top:0 !important;left:0;right:0;margin:20px auto !important;width:300px;text-align:center}"), {"SR-03.C2": F, "SR-02.C3": "ANY", "SR-02.C1": "ANY"}),
    "hint_stays_letter_restyled": (css("#open ~ p{visibility:visible !important;opacity:1 !important;display:block !important}#open:checked ~ p{z-index:99 !important}.card,.card *{font-size:36px !important;color:#c33 !important}"),
                                   {"DR-02.C9": F, "DR-05.C14": F, "DR-05.C13": F, "DR-05.C7": "ANY", "SR-01.C3": "ANY", "SR-04.C5": "ANY"}),
    # clicking
    "click_dead": (GT.replace('for="open"', 'for="nothing"'), {"DR-01.C1": F, "DR-01.C2": J, "DR-01.C4": J, "DR-01.C5": J, **{e: J for e in ON_OPEN}}),
    "whole_page_toggles_not_restored": (body(SCRIPT % "document.addEventListener('click',e=>{if(!e.target.closest('label')&&e.target.id!='open'){document.getElementById('open').click()}});document.getElementById('open').addEventListener('change',()=>{document.querySelector('.envelope').style.filter='brightness(.8)'})"),
                                        {"DR-01.C2": F, "DR-01.C5": F, "SR-01.C1": "ANY"}),
    "opens_slowly_hover_grows": (css(".envelope{transition:transform .8s,translate .8s,rotate .8s !important}.envelope:hover{filter:brightness(.85)}"), {"DR-01.C3": F, "DR-01.C7": F}),
    "closes_by_itself": (body(SCRIPT % "document.querySelector('.envelope').addEventListener('mouseleave',()=>{document.getElementById('open').checked=false})"), {"DR-01.C4": F, "DR-01.C2": J, "DR-01.C5": J, **{e: J for e in ON_OPEN}}),
    "pulses": (css("@keyframes q{50%{opacity:.6}}.envelope{animation:q 1.3s linear infinite}"), {"DR-01.C6": F, "DR-01.C7": J, "DR-01.C3": J, "DR-01.C5": J, "DR-01.C2": J, "SR-01.C3": "ANY", "DR-01.C4": "ANY", "DR-02.C9": "ANY"}),
    "page_darkens_letter_corrected": (GT.replace("But its the", "But it's the").replace("</style>", "html:has(#open:checked),html:has(#open:checked) body{background:#8fb5b6 !important}</style>"), {"DR-02.C7": F, "DR-05.C7": F, "SR-03.C1": "ANY"}),
}


def probe(html):
    work = Path(tempfile.mkdtemp(prefix="c268t_"))
    (work / "s.html").write_text(html, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")], check=True, timeout=300)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    out = {e: proofs.decide_row(e, facts) for e in sorted(proofs.PROGRAM_IDS)}
    return {e: (o[0] if o else None) for e, o in out.items()}, dict(facts["gaps"], points=facts["points_used"])


PARTS = Path(tempfile.gettempdir()) / "case268_test_parts"
only = sys.argv[1:]
if only == ["merge"]:
    parts = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(PARTS.glob("*.json"))]
    joined = {n: v for part in parts for n, v in part.items() if n != "all_match"}
    if set(joined) != set(CASES):
        sys.exit("missing: " + ", ".join(set(CASES) - set(joined)))
    joined = {n: joined[n] for n in CASES}
    joined["all_match"] = all(part["all_match"] for part in parts)
    (HERE / "technical_tests_program_proofs.json").write_text(json.dumps(joined, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("cases", len(CASES), "all_match", joined["all_match"])
    sys.exit(0 if joined["all_match"] else 1)
shard = re.fullmatch(r"(\d+)/(\d+)", only[0]) if only else None
names = [n for i, n in enumerate(CASES) if (i % int(shard[2]) == int(shard[1]) if shard else not only or n in only)]
with ThreadPoolExecutor(2) as pool:
    results = dict(zip(names, pool.map(lambda n: probe(CASES[n][0]), names)))
report, ok = {}, True
for name in names:
    got, gaps = results[name]
    expected = CASES[name][1]
    wrong = {e: [got[e], v] for e, v in expected.items() if v != "ANY" and got[e] != v}
    side = {e: v for e, v in got.items() if v == "FAIL" and e not in expected}
    if name == "gt":       # DR-01.C1: the program only proves failures there
        wrong = {e: v for e, v in got.items() if v != "PASS" and e != "DR-01.C1"}
    ok &= not wrong and not side
    report[name] = {"expected": expected, "wrong": wrong, "unexpected_fail": side, "failed": [e for e, v in got.items() if v == "FAIL"],
                    "judge_route": [e for e, v in got.items() if v is None], "gaps": gaps}
    print(name, "OK" if not wrong and not side else "MISMATCH", wrong, side, "any:", {e: got[e] for e, v in expected.items() if v == "ANY"}, gaps)
report["all_match"] = ok
if not only or shard:
    PARTS.mkdir(exist_ok=True)
    (PARTS / ("part%s.json" % (shard[1] if shard else "0"))).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
sys.exit(0 if ok else 1)
