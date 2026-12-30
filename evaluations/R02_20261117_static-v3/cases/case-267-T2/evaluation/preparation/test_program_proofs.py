"""Local directed checks for the case-267 program proofs (0 API).

Runs the probe on GT, on GT with one thing changed at a time, and on two sandwiches drawn from scratch; never reads
model outputs. Every row the program decides must PASS on GT; each change must flip the rows it targets, and no other
row may become FAIL. "ANY" marks rows a change may also touch. The changes edit GT text only to build the pages; the
probe sees pixels only.  python test_program_proofs.py [name ...]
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
    i = GT.rindex("</style>")
    return GT[:i] + rule + GT[i:]


def swap(*pairs):
    text = GT
    for old, new in pairs:
        assert old in text, old
        text = text.replace(old, new)
    return text


def body(html):
    return GT.replace("</body>", html + "</body>", 1)


def any_of(*ids):
    return dict.fromkeys(ids, ANY)


TOP, LOW, OPEN = ".content .bread:nth-child(2)", ".content .bread:nth-child(1)", ".content:hover"
NOT_SPREAD = [e for e in proofs.PROGRAM_IDS if e.startswith(("SR-07.", "SR-08.", "SR-09.", "SR-10.", "DR-03.", "DR-04.", "DR-05.", "DR-06.", "DR-07."))]
GEOMETRY = any_of("SR-10.C2", "DR-03.C1", "DR-03.C2", "SR-06.C1", "SR-04.C3", "SR-04.C4", "SR-05.C3")

# A sandwich drawn from scratch in SVG: other outline, other proportions, other shades, no 3D transforms.
SVG = """<!DOCTYPE html><html><head><style>html,body{margin:0;height:100%;overflow:hidden;background:#fff}
.w{position:absolute;left:calc(50% - 160px);top:calc(50% - 90px);width:320px;height:190px}svg{position:absolute;left:0;top:-260px;overflow:visible}
.w *{pointer-events:none}.w{pointer-events:auto}.w:hover{padding-top:200px;margin-top:-200px}.w:hover svg{top:-60px}
.b{position:absolute;left:calc(50% - 330px);top:calc(50% - 130px);width:112px;height:84px}
.t{transform:translate(4px,-6px) rotate(6deg);transform-origin:160px 330px}.w:hover .t{transform:translate(0,-190px) rotate(-3deg)}
.w:hover .c{transform:translate(8px,-128px) rotate(1deg)}.w:hover .m{transform:translate(0,-62px) rotate(9deg)}.w:hover .l{transform:translate(0,-22px) rotate(-7deg)}
.c,.m,.l{transform-origin:160px 390px}.w:not(:hover) .c{filter:none}.sh{filter:blur(9px)}</style></head><body>
<svg class="b" viewBox="0 0 112 84" style="left:calc(50% - 330px);top:calc(50% - 130px)"><ellipse cx="56" cy="40" rx="55" ry="40" fill="#e6e6e8"/><path d="M84 66 L110 80 L100 56z" fill="#e6e6e8"/><text x="56" y="47" text-anchor="middle" font-family="cursive" font-style="italic" font-size="19" fill="#94786f">hover!</text></svg>
<div class="w"><svg width="320" height="460" viewBox="0 0 320 460">
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbe8cb"/><stop offset=".45" stop-color="#f3dcb8"/></linearGradient>
<linearGradient id="k" gradientUnits="userSpaceOnUse" x1="150" y1="392" x2="144" y2="416"><stop offset="0" stop-color="#000" stop-opacity=".22"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient></defs>
<path class="sh" d="M30 425 L205 462 L345 420 L310 400z" fill="#000" fill-opacity=".22"/>
<path d="M18 398 Q16 410 20 424 L196 456 Q210 458 222 450 L304 402 Q308 390 304 374z" fill="#e4b68e"/><path d="M206 420 L206 457 Q214 457 222 450 L304 402 Q308 390 304 374z" fill="#d6a981"/>
<path d="M22 392 L98 352 Q112 346 126 348 L292 366 Q310 370 300 380 L222 424 Q210 430 196 427 L26 402 Q16 398 22 392z" fill="#e2caa6"/>
<g class="l"><path d="M28 398 Q40 372 80 368 Q120 350 160 362 Q210 352 240 368 Q290 372 288 392 Q280 408 250 408 Q220 424 180 416 Q140 428 110 416 Q60 420 28 398z" fill="#8fd08a"/></g>
<g class="m"><ellipse cx="160" cy="396" rx="104" ry="36" fill="#c9423f"/><ellipse cx="160" cy="388" rx="104" ry="36" fill="#fb4b45"/><ellipse cx="160" cy="388" rx="80" ry="26" fill="#e03f3c"/><path d="M160 402 C120 390 130 372 160 382 C190 372 200 390 160 402z" fill="#fb4b45"/></g>
<g class="c"><path fill-rule="evenodd" d="M-8 404 Q4 372 40 350 L280 348 L312 392 Q250 410 200 408 Q120 424 60 408 Q10 420 -8 404z M190 386 a32 7 0 1 0 64 0 a32 7 0 1 0 -64 0z M52 372 a18 4 0 1 0 36 0 a18 4 0 1 0 -36 0z M60 390 a12 4 0 1 0 24 0 a12 4 0 1 0 -24 0z" fill="#ffdf4d"/></g>
<g class="t"><path d="M18 338 Q16 350 20 366 L196 398 Q210 400 222 392 L304 344 Q308 332 304 316z" fill="#f0c49c"/><path d="M206 362 L206 399 Q214 399 222 392 L304 344 Q308 332 304 316z" fill="#e4ba94"/>
<path d="M22 334 L98 294 Q112 288 126 290 L292 308 Q310 312 300 322 L222 366 Q210 372 196 369 L26 344 Q16 340 22 334z" fill="url(#g)"/></g></svg></div></body></html>"""

# Plain bars seen from the side: a sandwich, but not the one asked for. Nothing may crash, and only true failures count.
BARS = """<!DOCTYPE html><html><head><style>body{margin:0;height:100vh;display:flex;align-items:center;justify-content:center;background:#fff;overflow:hidden}
.s div{width:300px;height:26px;border-radius:8px;transition:transform .4s}.s:hover div:nth-child(1){transform:translateY(-60px)}.s:hover div:nth-child(2){transform:translateY(-40px)}.s:hover div:nth-child(3){transform:translateY(-20px)}
</style></head><body><div class="s"><div style="background:#e0b070"></div><div style="background:#ffd83d"></div><div style="background:#e5383b"></div><div style="background:#6bbf59"></div><div style="background:#e0b070"></div></div></body></html>"""

CASES = {
    "gt": (GT, {}),
    "svg_redraw": (SVG, {"SR-10.C8": F, "SR-05.C5": F}),            # no shadow on the cheese, does not shrink; everything else is as asked
    "side_view_bars": (BARS, {"SR-02.C1": F, "DR-01.C2": F, "SR-05.C3": ANY, "SR-04.C1": F, "SR-06.C7": F, "DR-04.C1": F, "DR-06.C2": F, "SR-09.C2": F, "SR-10.C8": F, "SR-10.C2": F}),
    "empty_page": ("<!DOCTYPE html><html><body></body></html>", {"SR-06.C1": F, "SR-02.C1": J, "DR-01.C1": F}),
    "grey_page_scrolls": (css("html{background:#d8d8d8}body{height:130vh}"), {"SR-01.C1": F, "SR-01.C3": F, "SR-05.C1": ANY, "SR-05.C5": ANY, "SR-02.C9": ANY}),
    "title_and_button": (body("<h1 style='position:absolute;top:20px;left:40%'>Sandwich</h1>"), {"SR-01.C2": J}),
    "no_bubble": (css(".tooltip{display:none!important}"), {"SR-02.C1": F, "SR-02.C2": J, "SR-03.C2": J}),
    "bubble_right": (css(".tooltip{transform:translate(240px,-80px)}"), {"SR-02.C2": F, "SR-02.C3": J, "SR-05.C5": ANY}),
    "bubble_high_wide": (css(".tooltip{transform:translate(-270px,-250px);width:190px;height:86px}"), {"SR-02.C3": F, "SR-02.C4": F, "SR-02.C6": F, "SR-05.C5": ANY, "SR-03.C5": F}),
    "bubble_low_round": (css(".tooltip{transform:translate(-290px,60px);width:56px;height:56px}.tooltip:before{width:12px;height:12px}.tooltip span{font-size:17px}"), {"SR-02.C2": J, "SR-02.C3": F, "SR-02.C4": F, "SR-02.C6": F, "SR-03.C5": ANY, "SR-02.C7": ANY, "SR-05.C5": ANY}),
    "bubble_no_tail_dark": (css(".tooltip:before{display:none}.tooltip{background:#555}.tooltip span{color:#fff}"), {"SR-02.C7": F, "SR-02.C9": F, "SR-03.C4": J}),
    "bubble_box": (css(".tooltip{border-radius:14px;border:2px solid #999;box-shadow:0 4px 10px #0005}"), {"SR-02.C5": J, "SR-02.C10": J, "SR-02.C7": J, **any_of("SR-02.C6", "SR-02.C9", "SR-02.C4")}),
    "writing_big_black": (css(".tooltip span{font-size:40px;color:#000}"), {"SR-03.C4": F, "SR-03.C5": F}),
    "writing_tiny_aside": (css(".tooltip span{font-size:10px;transform:translate(-24px,-14px)}"), {"SR-03.C5": F, "SR-03.C2": F}),
    "no_shadow": (css(LOW + " .bottom{box-shadow:none!important}"), {"SR-04.C1": F, "SR-04.C2": J, "SR-04.C3": J, "SR-04.C5": J}),
    "shadow_left": (css(LOW + " .bottom{box-shadow:-70px 0 26px 0 #0003!important}"), {"SR-04.C2": F, "SR-04.C4": J, **any_of("SR-04.C1", "SR-04.C3")}),
    "shadow_hard_black": (css(LOW + " .bottom{box-shadow:40px 40px 0 0 #000!important}"), {"SR-04.C3": J, "SR-04.C5": F, "SR-04.C4": ANY}),
    "off_centre_big": (css("body{justify-content:flex-end}.content{scale:1.9;transform-origin:100% 50%}"), {"SR-01.C3": F, "SR-05.C1": F, "SR-05.C2": F, "SR-05.C3": F, "SR-02.C4": ANY, "SR-02.C2": ANY, "SR-02.C3": ANY, "SR-05.C5": ANY, "SR-05.C4": ANY}),
    "small": (css(".content{scale:.5}"), {"SR-05.C2": F, "SR-05.C3": F, "SR-02.C4": F, "SR-02.C3": ANY, "SR-02.C2": ANY}),
    "grows_with_page": (css("@media(min-width:1500px){body{zoom:1.5;height:66.6vh}}@media(max-width:719px){body{zoom:1;height:100vh}}"), {"SR-05.C4": F, "SR-05.C5": F, "SR-01.C3": ANY, "SR-02.C1": ANY}),
    "slices_aligned": (css(TOP + "{transform:none}"), {"SR-06.C7": F, "SR-06.C8": P, "DR-04.C1": P, **any_of("SR-10.C2")}),
    "slice_turned_far": (css(TOP + "{transform:rotate(24deg)}"), {"SR-06.C8": F, "DR-04.C2": F, **any_of("SR-10.C2", "SR-10.C12", "SR-06.C1", "SR-05.C3", "SR-02.C3", "SR-10.C8", "SR-05.C1")}),
    "slice_leans_left": (css(TOP + "{transform:rotate(-8deg)}"), {"SR-06.C7": F, "DR-04.C1": F, **any_of("SR-10.C2", "SR-10.C12", "SR-10.C8")}),
    "lower_smaller": (css(LOW + "{scale:.72}"), {"SR-07.C1": F, **GEOMETRY, **any_of("SR-04.C2", "SR-09.C2", "DR-05.C2", "DR-07.C1", "DR-05.C9", "SR-06.C1", "SR-05.C1")}),
    "bread_colours": (css(TOP + " .top{background:#7a4a20}" + TOP + " .bottom,.x{background-image:linear-gradient(60deg,#8a5a30 63%,#a06a3a 65%)!important}" + TOP + " .bottom:before{background:#8a5a30!important}" + TOP + " .bottom:after{background:#a06a3a!important}"),
                      {"SR-07.C8": F, "SR-07.C11": ANY, "SR-07.C12": F, "SR-07.C14": F, "SR-07.C9": ANY}),
    "bread_same_colours": (css(LOW + " .top{background:#f5debd;box-shadow:inset 0 0 0 5px #e8bf9c}" + LOW + " .bottom{background-image:linear-gradient(60deg,#f3c8a3 63%,#e8bf9c 65%)}" + LOW + " .bottom:before{background:#f3c8a3}" + LOW + " .bottom:after{background:#e8bf9c}"), {"SR-07.C14": F}),
    "rear_edge_dark": (css(TOP + " .top{box-shadow:inset 16px 16px 30px -5px #0002,inset 0 0 0 5px #e8bf9c}"), {"SR-07.C9": F}),
    "rear_edge_plain": (css(TOP + " .top{box-shadow:inset 0 0 0 5px #e8bf9c}"), {"SR-07.C9": J}),
    "bread_thick": (css(".content .bread .bottom{bottom:-78px;filter:drop-shadow(0 -8px #f3c8a3) drop-shadow(0 -8px #f3c8a3) drop-shadow(0 -8px #f3c8a3) drop-shadow(0 -8px #f3c8a3)}"), {**any_of(*[e for e in proofs.PROGRAM_IDS if e.startswith("SR-07.")]), **GEOMETRY, **any_of("SR-04.C1", "SR-04.C2", "SR-04.C5", "SR-05.C1", "SR-06.C7", "SR-06.C8", "DR-04.C1", "DR-04.C2", "SR-02.C3", "SR-10.C8")}),
    "tomato_wide_flat": (css(".content .tomato{scale:1.42}" + OPEN + " .tomato{transform:none!important;bottom:-14%}"), {"SR-09.C2": F, "DR-06.C2": F, "DR-06.C3": P, **GEOMETRY, **any_of("SR-10.C12")}),
    "tomato_orange_no_rim": (css(".tomatoBody:after{background:#ff4949!important}.tomatoBody span:nth-child(2),.tomatoBody span:nth-child(3){display:none}"), {"SR-09.C4": J, "DR-06.C6": J}),
    "tomato_steep": (css(OPEN + " .tomato{transform:rotate(38deg);bottom:-14%}"), {"DR-06.C3": F, **any_of("DR-06.C6", "SR-09.C2", "SR-09.C4", "SR-09.C3", "DR-07.C1", "DR-07.C2", "DR-03.C1", "DR-05.C6")}),
    "cheese_in_line": (css(".content .cheese{scale:.82}"), {"SR-10.C2": F, **any_of("DR-05.C2", "SR-10.C12", "DR-05.C9")}),
    "cheese_narrow": (css(".content .cheese{scale:.58}"), {"SR-10.C2": F, "DR-05.C2": F, **any_of("SR-10.C12", "SR-10.C8")}),
    "cheese_far_out": (css(".content .cheese{left:-22%}"), {"SR-10.C2": F, "SR-10.C12": ANY}),
    "cheese_orange": (swap(("#ffe359", "#ffa52e")), {**any_of(*NOT_SPREAD, "SR-06.C1", "SR-06.C4", "SR-06.C7", "SR-06.C8", "DR-01.C1", "DR-02.C1")}),
    "cheese_holes_filled": (css(".content .cheese{background:#e8c22e!important}"), {"DR-05.C6": J, "SR-10.C12": J, "DR-05.C8": J, "DR-05.C9": J}),
    "cheese_huge_hole": (css(".content .cheese span:nth-child(3){left:22%;width:70%;box-shadow:inset 0 0 0 5px #ffe359}"), {"DR-05.C9": F, "DR-05.C8": P, "SR-10.C12": ANY, "SR-10.C8": ANY}),
    "cheese_no_shadow": (css(TOP + " .bottom{box-shadow:none}"), {"SR-10.C8": F}),
    "shadow_stays_on_cheese": (css(OPEN + " .bread:nth-child(2) .bottom{box-shadow:9px 60px 24px -10px #0004}"), {"DR-04.C3": J, "SR-10.C7": J, "SR-07.C5": ANY}),
    "lettuce_dark_level": (css(".leaves span{background:#1f6b1f!important}" + OPEN + " .lettuce{transform:rotate(9deg)}"), {"SR-08.C2": J, "DR-07.C2": F, "DR-07.C1": ANY}),
    "lettuce_small": (css(".content .lettuce{scale:.56}"), {"DR-07.C1": F, "DR-03.C1": ANY}),
    "no_lettuce": (css(".content .lettuce{display:none}"), {"SR-06.C4": J, "SR-08.C2": J, "DR-01.C1": J}),
    "no_hover": (GT.replace(".content:hover", ".content.never"), {"DR-01.C1": F, "DR-01.C2": J, "DR-01.C3": J, "DR-01.C4": J, "DR-01.C5": J, "DR-02.C1": J, "DR-03.C2": J, "DR-02.C2": P}),
    "slides_open": (css(".content *{transition:all .7s}"), {"DR-01.C2": F}),
    "slides_open_fast": (css(".content *{transition:all .25s}"), {"DR-01.C2": F}),
    "stays_open": (GT.replace(".content:hover", ".content.o").replace("</body>", "<script>document.querySelector('.content').onmouseenter=e=>e.target.classList.add('o')</script></body>"), {"DR-01.C4": F, "DR-01.C5": J}),
    "opens_once": (GT.replace(".content:hover", ".content.o").replace("</body>", "<script>let n=0,c=document.querySelector('.content');c.onmouseenter=()=>{n++||c.classList.add('o')};c.onmouseleave=()=>c.classList.remove('o')</script></body>"), {"DR-01.C5": F}),
    "closes_by_itself": (GT.replace(".content:hover", ".content.o").replace("</body>", "<script>let c=document.querySelector('.content');c.onmouseenter=()=>{c.classList.add('o');setTimeout(()=>c.classList.remove('o'),2600)};c.onmouseleave=()=>c.classList.remove('o')</script></body>"), {"DR-01.C3": F, "DR-01.C2": ANY, "DR-02.C2": ANY}),
    "flickers": (GT.replace(".content:hover", ".content:has(.bread:nth-child(2):hover)"), {"DR-01.C3": F, **any_of("DR-01.C1", "DR-01.C2", "DR-01.C4", "DR-01.C5", "DR-02.C2", "DR-02.C1", *NOT_SPREAD, *[e for e in proofs.PROGRAM_IDS if e.startswith("SR-06.")])}),
    "floats": (css("@keyframes f{50%{transform:rotate(5deg) translateY(-14px)}}" + TOP + "{animation:f 1.4s infinite}"), {"DR-02.C2": F, "DR-01.C2": J, "DR-01.C4": J, **any_of("DR-04.C1", "DR-04.C2", "SR-06.C7", "SR-06.C8", "SR-06.C1", "SR-06.C4", "DR-02.C1", "SR-05.C5")}),
    "all_moves": (css(OPEN + " .bread:nth-child(1){bottom:-14%}" + OPEN + "+.tooltip{margin-top:-60px}"), {"DR-02.C1": F}),
    "only_grows": (GT.replace(".content:hover .", ".content.never .").replace("/* 窄屏", ".content:hover{scale:1.3}/* 窄屏"), {"DR-01.C1": J, "DR-03.C1": J, "DR-02.C1": J}),
    "top_stays": (css(OPEN + " .bread:nth-child(2){bottom:15%;transform:rotate(5deg)}"), {"DR-03.C2": J, "DR-01.C1": J, **any_of("DR-03.C1", "DR-04.C1", "DR-04.C2")}),
    "opens_too_far": (css(OPEN + " .bread:nth-child(2){bottom:180%}" + OPEN + " .cheese{bottom:130%}" + "body{align-items:flex-end;}"), {"DR-03.C2": F, "SR-01.C3": F, **any_of("SR-05.C1", "SR-05.C5", "SR-05.C4", "SR-02.C2", "SR-02.C3", "SR-04.C1", "SR-04.C3", "SR-04.C2", "SR-04.C5")}),
    "opens_little": (css(OPEN + " .bread:nth-child(2){bottom:38%}" + OPEN + " .cheese{bottom:20%}" + OPEN + " .tomato{bottom:-14%}"), {"DR-03.C2": ANY, "DR-03.C1": ANY}),
    "turns_not": (css(OPEN + " .bread:nth-child(2){transform:rotate(5deg)}"), {"DR-04.C1": F, "DR-04.C2": P}),
    "turns_far": (css(OPEN + " .bread:nth-child(2){transform:rotate(-23deg)}"), {"DR-04.C2": F, **any_of("SR-07.C4", "SR-07.C5", "SR-07.C1")}),
}


def probe(html):
    work = Path(tempfile.mkdtemp(prefix="c267t_"))
    (work / "s.html").write_text(html, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")], check=True, timeout=400)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    out = {e: proofs.decide_row(e, facts) for e in sorted(proofs.PROGRAM_IDS)}
    return {e: (o[0] if o else None) for e, o in out.items()}, dict(facts["gaps"], facts=str(work / "f.json"))


def main(only):
    names = [n for n in CASES if not only or n in only]
    with ThreadPoolExecutor(4) as pool:
        results = dict(zip(names, pool.map(lambda n: probe(CASES[n][0]), names)))
    report, ok = {}, True
    for name in names:
        got, gaps = results[name]
        expected = CASES[name][1]
        wrong = {e: [got[e], v] for e, v in expected.items() if v != ANY and got[e] != v}
        side = {e: v for e, v in got.items() if v == F and e not in expected}
        if name == "gt":       # SR-07.C1: the program only proves failures there
            wrong = {e: v for e, v in got.items() if v != P and e != "SR-07.C1"}
        good = not wrong and not side; ok &= good
        if not good:            # what was measured on this page, for finding the cause
            debug = HERE / "test_debug"; debug.mkdir(exist_ok=True)
            (debug / (name + ".json")).write_text(Path(gaps["facts"]).read_text(encoding="utf-8"), encoding="utf-8")
        gaps_ = {k: v for k, v in gaps.items() if k != "facts"}
        report[name] = {"expected": expected, "wrong": wrong, "unexpected_fail": side, "failed": [e for e, v in got.items() if v == F],
                        "judge_route": [e for e, v in got.items() if v is None], "gaps": gaps_}
        print(name, "OK" if good else "MISMATCH", wrong, side, "any-fail:", [e for e, v in expected.items() if v == ANY and got[e] == F],
              "judge:", len(report[name]["judge_route"]), gaps_, gaps["facts"] if not good else "", flush=True)
    return report, ok


if __name__ == "__main__":
    args = sys.argv[1:]
    part = args[0] if args and args[0].startswith("--part=") else None      # --part=1/3 runs a third and writes its own piece
    if part:
        i, n = map(int, part[7:].split("/")); chosen = list(CASES)[i - 1::n]
    report, ok = main(chosen if part else args)
    if part:
        Path(tempfile.gettempdir(), "c267_part_%d.json" % i).write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
        parts = [Path(tempfile.gettempdir(), "c267_part_%d.json" % k) for k in range(1, n + 1)]
        if all(p.exists() for p in parts):
            merged = {k: v for p in parts for k, v in json.loads(p.read_text(encoding="utf-8")).items()}
            merged = {k: merged[k] for k in CASES}
            merged["all_match"] = all(not v["wrong"] and not v["unexpected_fail"] for v in merged.values())
            (HERE / "technical_tests_program_proofs.json").write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print("ALL", merged["all_match"], len(CASES))
    sys.exit(0 if ok else 1)
