"""Local directed checks for the case-270 program proofs (0 API).

Runs the probe on GT and on synthetic mutations of GT in a temporary directory; never reads model outputs. Every rule
the program decides must PASS on GT; each mutation must flip the rows it targets, and no other row may become FAIL.
"ANY" marks rows a mutation may also touch, "NOFAIL" pages that are right in another way and must not fail anywhere.
Mutations edit GT text only to build the pages.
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
F, J, P = "FAIL", None, "PASS"


def css(rule, html=GT):
    assert "</head>" in html
    return html.replace("</head>", "<style>" + rule + "</style></head>", 1)


def body(extra, html=GT):
    return html.replace("</body>", extra + "</body>", 1)


def swap(old, new, html=GT):
    assert old in html, old
    return html.replace(old, new)


LABEL = '<label class="label wireframe" for="wireframe">Wire frame</label>'
CHECK = "document.getElementById('wireframe')"
WIRE_OFF = ".input.wireframe:checked ~ .diorama .box_panel[style*='display:none']{display:none !important}.input.wireframe:checked ~ .diorama .box_panel{border:0 !important}"
BUTTON = [e for e in proofs.PROGRAM_IDS if e.startswith("SR-09")]
CASES = {
    "gt": (GT, {}),
    "light_flat_scrolls": (css("html,body{background:#e8eaee !important}body{height:130vh !important;overflow:auto !important}"),
                           {"SR-01.C1": F, "SR-01.C2": F, "SR-01.C4": F, "SR-01.C3": "ANY", "SR-02.C5": "ANY", "SR-02.C6": "ANY", "SR-02.C8": "ANY", "SR-02.C7": "ANY",
                            "SR-09.C5": F, "SR-09.C13": "ANY", "DR-01.C1": "ANY", "DR-02.C2": "ANY", "DR-03.C10": "ANY", "DR-03.C11": "ANY", "DR-04.C3": "ANY", "DR-02.C5": "ANY"}),
    "extra_title": (body("<h2 style='position:fixed;right:40px;top:120px;color:#ccc'>CSS Diorama</h2>"), {"SR-01.C3": J, "SR-02.C4": "ANY"}),
    "gradient_top": (css("body{background:radial-gradient(ellipse at top,#1b2735 0%,#090a0f 100%) !important}"), {"SR-01.C2": J}),
    "off_centre_high": (css(".diorama{left:260px;top:-260px}"), {"SR-02.C4": F, "SR-02.C5": F, "SR-02.C8": "ANY"}),
    "small_and_grows": (css(".diorama{zoom:.5}@media(min-width:1500px){.diorama{zoom:.8}}"), {"SR-02.C6": F, "SR-02.C7": F, "SR-02.C4": "ANY", "SR-02.C5": "ANY"}),
    "narrow_squeezed": (css("@media(max-width:559px){.diorama{transform:scale3d(.42,.67,.67) rotateX(60deg) translateZ(140px) !important}}"), {"SR-02.C8": F}),
    "narrow_cut": (css("@media(max-width:559px){body{perspective:1000px !important}.diorama{transform:rotateX(60deg) translateZ(140px) !important}.label{width:150px !important}}"),
                   {"SR-02.C8": F, "SR-09.C14": F, "SR-02.C4": "ANY"}),
    "faces_gradient": (css(".box_panel{background-image:linear-gradient(135deg,#fff8,#0008) !important}"), {"SR-06.C11": J, "DR-03.C10": "ANY", "DR-03.C11": "ANY", "DR-04.C3": "ANY", "SR-01.C3": "ANY"}),
    "button_right_square": (css(".label{left:auto !important;right:20px;width:60px !important;height:50px !important;border-radius:0 !important}"), {"SR-09.C2": F, "SR-09.C3": F, "SR-09.C4": F, "SR-09.C9": "ANY", "SR-09.C10": "ANY"}),
    "button_words": (swap(LABEL, LABEL.replace("Wire frame", "Wireframe")), {"SR-09.C8": F}),
    "button_upper": (css(".label{text-transform:uppercase}"), {"SR-09.C8": F}),
    "button_text_style": (css(".label{font-size:34px !important;font-weight:700;font-family:Georgia,serif;color:#111 !important;justify-content:flex-start !important}"),
                          {"SR-09.C10": F, "SR-09.C11": F, "SR-09.C12": J, "SR-09.C13": J, "SR-09.C9": J, "SR-09.C5": "ANY"}),
    "button_blue_pill": (css(".label{background:#2a6df4 !important;border-radius:20px !important}"), {"SR-09.C4": F, "SR-09.C5": F, "DR-01.C1": F, "DR-02.C2": F, "DR-02.C5": J, "SR-01.C3": "ANY"}),
    "no_button": (swap(LABEL, ""), {**{e: J for e in BUTTON}, "SR-01.C3": J, "DR-01.C1": J, "DR-01.C2": J, "DR-01.C3": J, "DR-02.C2": J, "DR-02.C3": J, "DR-02.C6": J, "DR-02.C1": J}),
    "hover_dead": (css(".label:hover{background:rgba(255,255,255,.15)}.input.wireframe:checked + .wireframe{background:rgba(255,255,255,.6)}"), {"DR-01.C1": F, "DR-01.C3": P}),
    "hover_text_red_darkens": (css(".label:hover{background:rgba(0,0,0,.4) !important;color:#ff4444 !important}"), {"DR-01.C1": F, "DR-01.C2": F}),
    "hover_stays": (body("<script>const l=document.querySelector('.label');l.addEventListener('mouseenter',()=>l.style.boxShadow='inset 0 0 0 40px rgba(255,255,255,.2)')</script>"),
                    {"DR-01.C3": F, "DR-02.C6": "ANY", "DR-02.C5": "ANY", "DR-01.C1": "ANY", "DR-02.C2": "ANY"}),
    "hover_eases": (css(".label{transition:background .3s}"), {"DR-01.C4": F, "DR-02.C4": F}),
    "wire_fades": (css("@keyframes f{from{opacity:0}}.input.wireframe:checked ~ .diorama .box_panel{animation:f .6s}"), {"DR-02.C4": F}),
    "click_dead": (swap('for="wireframe"', 'for="none"'), {"DR-02.C1": F, "DR-02.C2": F, "DR-02.C3": F, "DR-02.C5": J, "DR-02.C6": J, "DR-03.C10": J, "DR-04.C3": J}),
    "click_only_button": (css(WIRE_OFF), {"DR-02.C1": F, "DR-02.C5": J, "DR-03.C10": J, "DR-03.C11": J, "DR-04.C3": J}),
    "no_off": (body("<script>document.querySelector('.label').addEventListener('click',e=>{if(%s.checked)e.preventDefault()})</script>" % CHECK), {"DR-02.C6": F}),
    "closes_itself": (body("<script>document.querySelector('.label').addEventListener('mouseleave',()=>{%s.checked=false})</script>" % CHECK),
                      {"DR-02.C5": F, "DR-02.C2": F, "DR-02.C3": F, "DR-02.C1": J, "DR-02.C6": "ANY"}),
    "wire_white_filled": (swap("border: 1px solid rgba(255, 255, 255, 0.1);", "border: 1px solid #fff; background-color:rgba(255,255,255,.02) !important;"), {"DR-03.C10": J, "DR-03.C11": J, "DR-04.C3": "ANY"}),
    "wire_blue": (swap("border: 1px solid rgba(255, 255, 255, 0.1);", "border: 1px solid rgba(40, 120, 255, 0.35);"), {"DR-03.C10": J, "DR-04.C3": "ANY"}),
    "click_turns": (css(".input.wireframe:checked ~ .diorama .diorama_z{transform:rotateZ(60deg) translateX(40px)}"), {"DR-04.C3": F, "DR-03.C10": "ANY", "DR-03.C11": "ANY"}),
    "sways": (css("@keyframes s{50%{transform:rotateZ(38deg)}}.diorama_z{animation:s 3s linear infinite}"), {"DR-04.C1": F, "DR-04.C2": J, "DR-02.C6": J, "DR-01.C3": J, "DR-01.C4": J, "DR-02.C4": J, "DR-02.C5": J,
                                                                                                              "SR-02.C4": "ANY", "SR-02.C7": "ANY", "SR-01.C4": J}),
    "follows_pointer": (body("<script>addEventListener('mousemove',e=>{document.querySelector('.diorama_z').style.transform='rotateZ('+(30+(e.clientX-innerWidth)/60)+'deg)'})</script>"),
                        {"DR-04.C2": F, "DR-02.C5": "ANY", "DR-02.C6": "ANY", "DR-01.C3": "ANY", "DR-04.C3": "ANY", "DR-02.C1": "ANY", "DR-03.C10": "ANY", "DR-03.C11": "ANY", "SR-01.C4": "ANY"}),
    "real_button_ok": (body("<button style='position:absolute;left:24px;top:22px;width:190px;height:38px;border:0;border-radius:6px;background:#34363b;color:#d5d6d8;font:400 15px Arial,sans-serif'>Wire frame</button>"
                            "<style>button:hover{background:#4b4d52 !important}button.on{background:#a5a7ab !important;color:#000 !important}</style>"
                            "<script>const b=document.querySelector('button');b.onclick=()=>{%s.checked=!%s.checked;b.classList.toggle('on')}</script>" % (CHECK, CHECK), swap(LABEL, "<i hidden></i>")), {}),
}


def probe(html):
    work = Path(tempfile.mkdtemp(prefix="c270t_"))
    (work / "s.html").write_text(html, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")], check=True, timeout=400)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    out = {e: proofs.decide_row(e, facts) for e in sorted(proofs.PROGRAM_IDS)}
    return {e: (o[0] if o else None) for e, o in out.items()}, dict(facts["gaps"], points=facts["points_used"])


def main():
    only = sys.argv[1:]
    names = [n for n in CASES if not only or n in only]
    with ThreadPoolExecutor(2) as pool:
        results = dict(zip(names, pool.map(lambda n: probe(CASES[n][0]), names)))
    report, ok = {}, True
    for name in names:
        got, gaps = results[name]
        expected = CASES[name][1]
        wrong = {e: [got[e], v] for e, v in expected.items() if v != "ANY" and got[e] != v}
        side = {e: v for e, v in got.items() if v == F and e not in expected}
        if name in ("gt", "real_button_ok"):       # the FAIL_ONLY rows: the program only proves failures there
            wrong = {e: v for e, v in got.items() if v != P and e not in proofs.FAIL_ONLY}
        ok &= not wrong and not side
        report[name] = {"expected": expected, "wrong": wrong, "unexpected_fail": side, "failed": [e for e, v in got.items() if v == F],
                        "judge_route": [e for e, v in got.items() if v is None], "gaps": gaps}
        print(name, "OK" if not wrong and not side else "MISMATCH", wrong, side, "any:", {e: got[e] for e, v in expected.items() if v == "ANY"}, gaps, flush=True)
    report["all_match"] = ok
    if not only:
        (HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
