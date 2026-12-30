"""Local directed checks for the case-266 program proofs (0 API).

Runs the probe on GT and on synthetic mutations of GT in a temporary directory; never reads model outputs. Every rule
the program decides must PASS on GT; each mutation must flip the rows it targets, and no other row may become FAIL.
"ANY" marks rows a mutation may also touch. Mutations edit GT text only to build the pages; the probe uses pixels, the
names' text and real input. The expectations were written before the first run; that run showed two faults
of the program (a list on the right was taken for a dead click, a sliding knob was lost beside the burger's change), four
limits that were too cautious, and one mutation that did more than it should (list_moves).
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
F, J, P, ANY = "FAIL", None, "PASS", "ANY"


def css(rule):
    return GT.replace("</style>", rule + "</style>", 1)


def js(code):
    return GT.replace("</body>", "<script>" + code + "</script></body>", 1)


def any_of(prefix, *numbers):
    return {prefix + ".C%d" % n: ANY for n in numbers}


ALL = "document.querySelectorAll('.order__checkbox')"
KNOB = ".order__label__switch__indicator"
CASES = {
    "gt": (GT, {}),
    "page_black_and_scrolls": (css("html,body{background:#000 !important}body{height:1300px}"), {"SR-01.C1": F, "SR-01.C3": F, "SR-05.C3": ANY}),
    "gaps_uneven": (css("label:nth-of-type(3){transform:translateY(14px)}"), {"SR-02.C3": F}),
    "gaps_tiny": (css(".order{gap:0 1rem !important;grid-template-rows:repeat(8,26px) !important}"),
                  {"SR-02.C4": F, **any_of("SR-02", 3, 7), **any_of("SR-05", 9, 10), **any_of("SR-06", 3), **any_of("DR-08", 4, 6), "DR-02.C1": ANY}),
    "list_right_of_card": (css("label{position:relative;left:620px}"), {"SR-02.C5": F, "SR-06.C1": F}),
    "list_low": (css(".order{margin-top:300px}"), {"SR-02.C6": F}),
    "switch_after_name": (css("label{flex-direction:row-reverse;justify-content:flex-end}"), {"SR-02.C8": F, "SR-02.C2": ANY, "SR-02.C1": ANY}),
    "names_grey_bold_small": (css(".order__label--text{color:#888;font-weight:700;font-size:9px}"), {"SR-03.C3": F, "SR-03.C4": F, "SR-03.C6": F, "SR-02.C10": ANY}),
    "names_swapped": (GT.replace(">Patty<", ">@<").replace(">Onion<", ">Patty<").replace(">@<", ">Onion<"),
                      {"SR-03.C2": F, "SR-04.C13": J, **any_of("SR-04", 9, 10, 11, 12)}),
    "names_changed": (GT.replace(">Pickles<", ">Pickle<"), {"SR-03.C1": J, "SR-03.C2": J, "SR-02.C1": J}),
    "track_grey_long": (css(".order__label__switch{background:#777 !important;width:5rem !important}"),
                        {"SR-04.C1": F, "SR-04.C3": F, "SR-04.C5": F, "SR-04.C9": ANY, "SR-04.C13": ANY, "DR-01.C1": ANY, "DR-01.C7": ANY, "SR-02.C10": ANY}),
    "knob_full_height": (css(KNOB + "{height:1.5rem !important}"), {"SR-04.C6": F, "SR-04.C8": ANY}),
    "knob_low": (css(".order__label__switch{align-items:flex-end !important}"), {"SR-04.C7": F}),
    "knob_colours": (css(KNOB + "{background:#999 !important}.order__checkbox:checked + label " + KNOB + "{background:#3a6 !important}"), {"SR-04.C10": F, "SR-04.C12": F}),
    "onion_on_by_default": (GT.replace('id="onion" class="order__checkbox" />', 'id="onion" class="order__checkbox" checked />'),
                            {"SR-04.C13": J, "SR-04.C11": J, "SR-04.C10": J, "SR-04.C12": J}),
    "card_grey_no_border": (css(".burger::before{background:#666 !important;outline:none !important}"),
                            {"SR-05.C3": ANY, "SR-05.C5": J, **any_of("SR-05", 6, 9, 10), **any_of("SR-06", 1, 2, 3, 4, 5, 6, 7), **any_of("DR-08", 4, 5, 6), "SR-02.C1": ANY, "SR-01.C1": ANY}),
    "card_light": (css(".burger::before{background:#777 !important}"), {"SR-05.C3": F}),
    "card_border_thick": (css(".burger::before{outline-width:12px !important}"), {"SR-05.C6": F}),
    "burger_off_centre": (css(".burger::before{inset:-10px -110px -90px -10px !important}"), {"SR-05.C9": F, "SR-06.C7": F, **any_of("SR-05", 10), **any_of("SR-06", 3)}),   # at 375x667 this card reaches x = 382
    "card_tight": (css(".burger::before{inset:-3px !important}"), {"SR-05.C10": F, "SR-05.C9": ANY}),
    "card_far_right": (css(".order{grid-template-columns:62vw 1fr !important}"), {"SR-06.C2": F, "SR-06.C7": ANY}),
    "card_on_top": (css(".burger{align-self:start;margin-top:40px}"), {"SR-06.C3": F, "DR-08.C6": J}),
    "grows_with_page": (css("@media(min-width:1500px){.order{zoom:1.4}}"), {"SR-06.C5": F, "SR-06.C2": ANY}),
    "narrow_stacked": (css("@media(max-width:559px){.order{zoom:1 !important;display:block !important}.burger{margin:60px 40px}}"), {"SR-06.C6": F, "SR-06.C7": ANY, "SR-01.C3": ANY}),
    "narrow_cut": (css("@media(max-width:559px){.order{zoom:1 !important}}"), {"SR-06.C7": F, "SR-01.C3": ANY}),
    "clicks_dead": (js(ALL + ".forEach(c=>c.disabled=true)"), {"DR-01.C1": F, "DR-01.C2": J, "DR-01.C3": J, "DR-01.C5": J, "DR-01.C6": J, "DR-03.C1": F, "DR-03.C2": F, "DR-08.C4": J}),
    "names_dead": (css(".order__label--text{pointer-events:none}label{pointer-events:none}.order__label__switch{pointer-events:auto}"), {"DR-01.C2": F}),
    "slides": (css(KNOB + "{transition:all .5s linear}"), {"DR-01.C4": F}),
    "goes_back": (js(ALL + ".forEach(c=>c.addEventListener('change',e=>{if(e.isTrusted)setTimeout(()=>{c.checked=!c.checked},900)}))"),
                  {"DR-01.C5": F, "DR-01.C4": ANY, **any_of("DR-01", 1, 2, 3, 6, 7), **any_of("DR-02", 1), "DR-03.C1": ANY, "DR-03.C2": ANY, **any_of("DR-08", 4, 5, 6)}),
    "second_click_leaves": (js(ALL + ".forEach(c=>c.addEventListener('change',()=>{document.querySelector('.burger__bun--top').style.background='#a63'}))"), {"DR-01.C6": F}),
    "one_at_a_time": (js(ALL + ".forEach(c=>c.addEventListener('change',()=>{if(c.checked)" + ALL + ".forEach(o=>{if(o!==c)o.checked=false})}))"),
                      {"DR-01.C7": F, "DR-01.C6": F, **any_of("DR-08", 4, 6)}),
    "list_moves": (css("#onion:checked ~ label{transform:translateY(20px)}"), {"DR-02.C1": F}),
    "list_right_and_dead": (js(ALL + ".forEach(c=>c.disabled=true)").replace("</style>", "label{position:relative;left:620px}</style>", 1),
                            {"SR-02.C5": F, "SR-06.C1": F, "DR-01.C1": F, "DR-01.C2": J, "DR-01.C3": J, "DR-01.C5": J, "DR-01.C6": J, "DR-03.C1": F, "DR-03.C2": F, "DR-08.C4": J}),
    "burger_fades": (css("#onion:checked ~ .burger .burger__onion{animation:f .6s linear}@keyframes f{from{opacity:0}}"), {"DR-01.C4": F}),
    "moves_alone": (css("@keyframes m{to{transform:translateX(12px)}}.burger__patty{animation:m .7s infinite alternate}"),
                    {"DR-02.C2": F, "DR-02.C3": J, "SR-07.C4": ANY, "SR-05.C9": ANY, "SR-05.C10": ANY, "SR-06.C5": ANY, "SR-01.C3": ANY, **any_of("DR-01", 1, 2, 3, 4, 5, 6, 7), **any_of("DR-08", 4, 5, 6)}),
    "hover_glow": (css("label:hover{filter:brightness(.6)}"), {"DR-02.C3": F}),
    "card_fixed_height": (css(".burger::before{inset:auto -40px !important;top:calc(50% - 130px) !important;height:260px}"), {"DR-08.C4": F, "SR-05.C9": ANY}),
    "card_changes_width": (css("#onion:checked ~ .burger::before{inset:-40px -80px !important}"), {"DR-08.C5": F, "DR-08.C4": F}),
    "grows_down": (css(".burger{align-self:start;margin-top:182px;transform:translateY(-10px)}"), {"DR-08.C6": F, "SR-06.C3": ANY}),
}


def probe(html):
    work = Path(tempfile.mkdtemp(prefix="c266t_"))
    (work / "s.html").write_text(html, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")], check=True, timeout=300)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    out = {e: proofs.decide_row(e, facts) for e in sorted(proofs.PROGRAM_IDS)}
    return {e: (o[0] if o else None) for e, o in out.items()}, dict(facts["gaps"], points=facts["points_used"])


def main(only):
    unchanged = [n for n, (html, _) in CASES.items() if n != "gt" and html == GT]
    if unchanged:
        raise ValueError("Mutation without effect on the GT text: " + ", ".join(unchanged))
    names = [n for n in CASES if not only or n in only]
    with ThreadPoolExecutor(3) as pool:       # each probe already uses four browsers
        results = dict(zip(names, pool.map(lambda n: probe(CASES[n][0]), names)))
    report, ok = {}, True
    for name in names:
        got, gaps = results[name]
        expected = CASES[name][1]
        wrong = {e: [got[e], v] for e, v in expected.items() if v != ANY and got[e] != v}
        side = {e: v for e, v in got.items() if v == F and e not in expected}
        if name == "gt":       # DR-03.C1 and C2: the program only proves failures there
            wrong = {e: v for e, v in got.items() if v != P and e not in proofs.FAIL_ONLY}
        ok &= not wrong and not side
        report[name] = {"expected": expected, "wrong": wrong, "unexpected_fail": side, "failed": [e for e, v in got.items() if v == F],
                        "judge_route": [e for e, v in got.items() if v is None], "gaps": gaps}
        print(name, "OK" if not wrong and not side else "MISMATCH", wrong, side, "any:", {e: got[e] for e, v in expected.items() if v == ANY}, gaps)
    report["all_match"] = ok
    if not only:
        (HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
