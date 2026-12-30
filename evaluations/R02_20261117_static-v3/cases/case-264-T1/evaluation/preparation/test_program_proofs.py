"""Local directed checks for the case-264 program checks and Judge images (0 API); never reads model outputs. Needs a browser.

Variants are GT with one thing changed on purpose, plus the same scene built in a different way (papers on a canvas, plain HTML text). Expected
values name the conditions the change is about: PASS / FAIL, JUDGE when the program must not decide, NOT_PASS when either of the last two is right.
"No FAIL that is not expected" is checked for every variant.
Usage: test_program_proofs.py            all variants, then the Judge images; writes technical_tests_program_proofs.json
       test_program_proofs.py a b c      only these variants, nothing is written
Run with real Chromium by the workflow case-shots (scripts/case_tools/actions_shots/README.md); results in technical_tests_program_proofs.json.
For a variant that does not match, its pictures and measurements are kept in mismatch/ (not committed to main).
"""
import json
import os
import re
import shutil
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
ALL = dict.fromkeys(IDS, "PASS")
gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")


def swap(*pairs, base=gt):
    for old, new in pairs:
        assert base.count(old) >= 1, old
        base = base.replace(old, new)
    return base


def css(extra, body=""):
    return swap(("</head>", "<style>" + extra + "</style></head>"), ("<body>", "<body>" + body))


def without(*layers):
    page = gt
    for k in layers:
        page, n = re.subn(r'<div class="ef-pcp__layer"><svg class="ef-pcp__paper"[^>]*><path class="ef-pcp__p ef-pcp__p--%d".*?</svg></div>' % k, "", page, flags=re.S)
        assert n == 1, k
    return page


def holes(change):
    """GT with change(k, x, y) applied to every point of the holes (drawing units 1920x1080, page centre 960/540)."""
    def one(match):
        k, frame, path = int(match[1]), match[2], match[3]
        numbers = iter(re.findall(r"-?\d+(?:\.\d+)?", path))
        points = [change(k, float(x), float(y)) for x, y in zip(numbers, numbers)]
        text = lambda p: "%.2f %.2f" % p
        curves = [points[i:i + 3] for i in range(1, len(points), 3)]
        return 'ef-pcp__p--%d" fill-rule="evenodd" d="%sM %s %s Z"' % (k, frame, text(points[0]), " ".join("C " + ", ".join(map(text, c)) for c in curves))
    page, n = re.subn(r'ef-pcp__p--(\d)" fill-rule="evenodd" d="(M -50[^Z]*Z )M ([^"]+) Z"', one, gt)
    assert n == 8, n
    return page


def scaled(factor, only=range(1, 9)):
    return holes(lambda k, x, y: (960 + (x - 960) * factor, 540 + (y - 540) * factor) if k in only else (x, y))


def colours(*values):
    return css(":root .ef-pcp{" + "".join("--ef-pcp-l%d:%s;" % (k, v) for k, v in enumerate(values, 1)) + "}")


def rebuilt():
    """The same picture made differently: papers painted on one canvas, floor as page background, text as ordinary HTML; slightly other values."""
    script = """<script>
const c=document.querySelector('canvas'),g=c.getContext('2d');
const X=[.141,.187,.236,.296,.35,.405,.469,.532],Y=[.172,.231,.29,.36,.432,.503,.578,.65],D=[-.002,.004,.012,.019,.024,.03,.036,.039];
const P=['#06140f','#061e16','#052b1e','#043825','#03432d','#024d34','#015539','#00593b'];
function draw(){const W=innerWidth,H=innerHeight,r=devicePixelRatio;c.width=W*r;c.height=H*r;g.setTransform(r,0,0,r,0,0);g.clearRect(0,0,W,H);
 X.forEach((a,i)=>{g.save();g.beginPath();g.rect(-300,-300,W+600,H+600);
  for(let t=0;t<=360;t++){const q=t*Math.PI/180,k=1+.035*Math.cos(2*q+.6+.25*i)+.02*Math.sin(3*q+.4*i);
   const x=W*(.5+D[i])+a*W*k*Math.cos(q),y=H*(.5+.002*i)+Y[i]*H*k*Math.sin(q);t?g.lineTo(x,y):g.moveTo(x,y)}
  g.closePath();g.shadowColor='rgba(0,0,0,.8)';g.shadowBlur=46*r;g.shadowOffsetY=17*r;g.fillStyle=P[i];g.fill('evenodd');g.restore()})}
draw();addEventListener('resize',draw);</script>"""
    icon = re.search(r'<svg class="ef-pcp__mark".*?</svg>', gt, re.S)[0]
    fonts = re.search(r'<link rel="stylesheet"[^>]*>', gt)[0]
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Enrichr</title>' + fonts + '''<style>
html,body{margin:0;height:100%;overflow:hidden;background:radial-gradient(circle,#1d7d50,#0a2a1c 75%)}
canvas{position:absolute;inset:0;width:100%;height:100%}
main{position:absolute;inset:0;display:grid;place-content:center;justify-items:center;filter:drop-shadow(0 14px 28px rgba(0,0,0,.85))}
h1{margin:0;display:flex;align-items:center;gap:.13em;font:700 clamp(40px,10.8vw,210px)/.9 Parkinsans,sans-serif;letter-spacing:-.02em}
h1 svg{width:.8em;height:.8em;color:#e4fb58}
h1 span{background:linear-gradient(#fbf8f0 20%,#96b5a5);-webkit-background-clip:text;background-clip:text;color:transparent}
p{margin:.1em 0 0;font:400 clamp(22px,5.4vw,106px)/.9 'Bebas Neue',sans-serif;letter-spacing:.09em;margin-right:-.09em;color:#e4fb58}
</style></head><body><canvas></canvas><main><h1>''' + icon + "<span>Enrichr</span></h1><p>BUILT IN LAYERS</p></main>" + script + "</body></html>")


PAPER = ".ef-pcp .ef-pcp__paper{filter:%s}"
cases = {
    "gt": (gt, ALL),
    "rebuilt": (rebuilt(), {**ALL, **dict.fromkeys(("SR-03.C13", "SR-03.C14", "SR-03.C15"), None)}),
    # page and floor
    "scrolls": (css(".ef-pcp{min-height:1500px!important}"), {"SR-01.C2": "FAIL"}),
    "hidden_overflow": (css(".x{position:absolute;left:0;top:0;width:3000px;height:2000px}html,body{overflow:hidden}", '<div class="x"></div>'), {"SR-01.C2": "PASS", "SR-01.C1": "PASS"}),
    "white_margin": (css("body{background:#fff!important}#enrichr-root{margin:60px}.ef-pcp{min-height:calc(100vh - 120px)!important}"), {"SR-01.C1": "NOT_PASS"}),
    "dark_floor": (css(":root .ef-pcp{--ef-pcp-glow:#03100b}"), {"SR-02.C1": "NOT_PASS", "SR-02.C3": "NOT_PASS"}),
    "yellow_floor": (css(":root .ef-pcp{--ef-pcp-glow:#96892a}"), {"SR-02.C2": "NOT_PASS"}),
    "neon_floor": (css(":root .ef-pcp{--ef-pcp-glow:#3cff8c;--ef-pcp-bg:#14c864}"), {"SR-02.C4": "NOT_PASS", "SR-02.C2": "PASS"}),
    # movement
    "drifts": (css(".ef-pcp__layer:nth-child(4){animation:d 5s ease-in-out infinite alternate}@keyframes d{to{transform:translate(40px,24px)}}"), {"DR-01.C1": "FAIL", "DR-01.C2": "JUDGE"}),
    "loop_2s": (css(".ef-pcp__layer:nth-child(4){animation:d 1s linear infinite}@keyframes d{50%{transform:translateX(30px)}}"), {"DR-01.C1": "FAIL"}),
    "follows_pointer": (swap(("</body>", "<script>addEventListener('mousemove',e=>document.querySelectorAll('.ef-pcp__layer').forEach((l,i)=>l.style.transform=`translate(${(e.clientX-640)*i/200}px,0)`))</script></body>")),
                        {"DR-01.C1": "PASS", "DR-01.C2": "FAIL"}),
    "hover_name": (css(".ef-pcp__layer{pointer-events:auto!important}.ef-pcp__name:hover{opacity:.5}.ef-pcp__text{z-index:9!important}"), {"DR-01.C1": "PASS", "DR-01.C2": "FAIL"}),
    "click_reacts": (swap(("</body>", "<script>onclick=()=>document.querySelector('.ef-pcp__tag').style.transform='scale(1.3)'</script></body>")), {"DR-01.C1": "PASS", "DR-01.C2": "FAIL"}),
    # papers: number, size, place
    "seven_papers": (without(8), {"SR-03.C2": "NOT_PASS"}),
    "six_papers": (without(7, 8), {"SR-03.C2": "FAIL"}),
    "three_papers": (without(4, 5, 6, 7, 8), {"SR-03.C1": "NOT_PASS", "SR-03.C2": "FAIL"}),
    "no_papers": (without(*range(1, 9)), {"SR-03.C1": "NOT_PASS", "SR-03.C2": "NOT_PASS", "SR-05.C1": "NOT_PASS"}),
    "small_holes": (scaled(.7), {"SR-03.C10": "NOT_PASS", "SR-03.C11": "NOT_PASS", "SR-03.C13": "NOT_PASS", "SR-03.C14": "NOT_PASS", "SR-03.C15": "NOT_PASS", "SR-03.C16": "NOT_PASS"}),
    "big_holes": (scaled(1.35), {"SR-03.C10": "NOT_PASS", "SR-03.C11": "NOT_PASS", "SR-03.C12": "NOT_PASS", "SR-03.C13": "NOT_PASS"}),
    "big_innermost": (scaled(1.22, (1,)), {"SR-03.C2": "PASS", "SR-03.C8": "NOT_PASS"}),
    "holes_aside": (holes(lambda k, x, y: (x + 170, y)), {"SR-03.C7": "NOT_PASS"}),
    "fixed_shape": (swap(('preserveAspectRatio="none"', 'preserveAspectRatio="xMidYMid slice"')), {"SR-03.C17": "NOT_PASS"}),
    # paper colours and shadows
    "one_colour": (colours(*["rgb(0,60,40)"] * 8), {"SR-04.C2": "NOT_PASS", "SR-04.C4": "NOT_PASS"}),
    "reversed": (colours("rgb(0,82,54)", "rgb(0,79,52)", "rgb(1,72,48)", "rgb(1,63,42)", "rgb(2,52,35)", "rgb(3,40,27)", "rgb(4,28,20)", "rgb(5,19,14)"),
                 {"SR-02.C3": "NOT_PASS", "SR-04.C2": "FAIL", "SR-04.C3": "FAIL", "SR-04.C4": "FAIL"}),
    "blue": (colours(*["rgb(5,%d,%d)" % (10 + 4 * k, 20 + 10 * k) for k in range(1, 9)]), {"SR-04.C1": "NOT_PASS", "SR-04.C3": "NOT_PASS"}),
    "texture": (css(".n{position:fixed;inset:0;pointer-events:none;background:repeating-linear-gradient(90deg,rgba(255,255,255,.07) 0 1px,transparent 1px 3px)}", '<i class="n" style="z-index:9"></i>'), {"SR-04.C5": "NOT_PASS"}),
    "no_shadow": (css(PAPER % "none"), {"SR-05.C1": "NOT_PASS", "SR-05.C5": "NOT_PASS"}),
    "even_shadow": (css(PAPER % "drop-shadow(0 0 25px rgba(0,0,0,.85))"), {"SR-05.C1": "PASS", "SR-05.C5": "FAIL"}),
    "shadow_from_below": (css(PAPER % "drop-shadow(0 -18px 25px rgba(0,0,0,.85))"), {"SR-05.C5": "FAIL"}),
    "red_shadow": (css(PAPER % "drop-shadow(0 18px 25px rgba(200,0,0,.85))"), {"SR-05.C3": "NOT_PASS"}),
    # brand text
    "no_text": (css(".ef-pcp__text{display:none!important}"), {"SR-06.C1": "NOT_PASS", "SR-08.C1": "NOT_PASS", "SR-09.C1": "NOT_PASS"}),
    "no_icon": (css(".ef-pcp .ef-pcp__mark{display:none}"), {"SR-06.C1": "NOT_PASS"}),
    "other_name": (swap((">Enrichr<", ">Enricher<")), {"SR-08.C1": "NOT_PASS"}),
    "name_capitals": (swap((">Enrichr<", ">ENRICHR<")), {"SR-08.C1": "NOT_PASS"}),
    "tag_not_capitals": (css(".ef-pcp .ef-pcp__tag{text-transform:none;font-family:Arial}"), {"SR-09.C1": "NOT_PASS"}),
    "tag_first": (css(".ef-pcp .ef-pcp__text{flex-direction:column-reverse}"), {"SR-06.C2": "FAIL"}),
    "icon_right": (css(".ef-pcp .ef-pcp__word{flex-direction:row-reverse}"), {"SR-06.C3": "FAIL"}),
    "text_left": (css(".ef-pcp .ef-pcp__text{left:-14%}"), {"SR-06.C4": "FAIL"}),
    "text_high": (css(".ef-pcp .ef-pcp__text{top:-17%}"), {"SR-06.C5": "FAIL"}),
    "small_text": (css(".ef-pcp .ef-pcp__word{font-size:6vw}.ef-pcp .ef-pcp__tag{font-size:3vw}"), {"SR-06.C7": "FAIL"}),
    "orange": (css(":root .ef-pcp{--ef-pcp-hl:#ffaa1e}"), {"SR-06.C8": "NOT_PASS"}),
    "fixed_text_size": (css(".ef-pcp .ef-pcp__word{font-size:140.8px}.ef-pcp .ef-pcp__tag{font-size:70.4px}"), {"SR-06.C11": "NOT_PASS"}),
    "wraps_when_narrow": (css("@media(max-width:700px){.ef-pcp .ef-pcp__word{flex-direction:column}.ef-pcp .ef-pcp__tag{width:4em}}"), {"SR-06.C12": "NOT_PASS"}),
    "striped_icon": (css(".ef-pcp__mark path{fill:url(#s)}", '<svg width="0" height="0" style="position:absolute"><linearGradient id="s"><stop stop-color="#e6ff55"/><stop offset="1" stop-color="#b9d61c"/></linearGradient></svg>'), {"SR-07.C4": "NOT_PASS"}),
    "small_icon": (css(".ef-pcp .ef-pcp__mark{width:.42em;height:.42em}"), {"SR-07.C6": "FAIL"}),
    "icon_low": (css(".ef-pcp .ef-pcp__mark{transform:translateY(.16em)}"), {"SR-07.C7": "NOT_PASS"}),
    "icon_far": (css(".ef-pcp .ef-pcp__word{gap:1.2em}"), {"SR-07.C8": "FAIL"}),
    "thin_name": (css(".ef-pcp .ef-pcp__word{font-weight:400}"), {"SR-08.C2": "NOT_PASS"}),
    "spaced_name": (css(".ef-pcp .ef-pcp__word{letter-spacing:.22em}"), {"SR-08.C3": "NOT_PASS"}),
    "white_name": (css(".ef-pcp .ef-pcp__name{background:#fbf8f1;-webkit-background-clip:text;background-clip:text}"), {"SR-08.C4": "PASS", "SR-08.C5": "FAIL"}),
    "sideways_name": (css(".ef-pcp .ef-pcp__name{background:linear-gradient(90deg,#fbf8f1,#92b2a2);-webkit-background-clip:text;background-clip:text}"), {"SR-08.C5": "NOT_PASS"}),
    "tag_not_spaced": (css(".ef-pcp .ef-pcp__tag{letter-spacing:0}"), {"SR-09.C3": "NOT_PASS"}),
    "big_tag": (css(".ef-pcp .ef-pcp__tag{font-size:10vw}"), {"SR-09.C4": "NOT_PASS"}),
    "small_tag": (css(".ef-pcp .ef-pcp__tag{font-size:3vw}"), {"SR-09.C4": "FAIL"}),
    "far_tag": (css(".ef-pcp .ef-pcp__tag{margin-top:1.4em}"), {"SR-09.C5": "FAIL"}),
}
STATIC_ONLY = {name for name, (_, expected) in cases.items() if not any(k.startswith("DR-") for k in expected)}
KEEP_SCROLL = {"gt", "rebuilt", "scrolls", "hidden_overflow"}


def probe(name):
    work = Path(tempfile.mkdtemp(prefix="c264t_"))
    (work / "s.html").write_text(cases[name][0], encoding="utf-8")
    skip = (["dynamic"] if name in STATIC_ONLY else []) + ([] if name in KEEP_SCROLL else ["scroll"])
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS, "skip": skip, "keep_pictures": str(work),
                                               "environment": {"locale": "zh-CN", "timezone_id": "America/New_York"}}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")], check=True, timeout=300, capture_output=True)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    return {eid: proofs.decide_row(eid, facts) for eid in IDS}, facts, work


def right(value, wanted):
    return wanted is None or value == wanted or (wanted == "NOT_PASS" and value != "PASS")


def run(names):
    report, ok = {}, True
    with ThreadPoolExecutor(int(os.environ.get("WORKERS", 0)) or min(4, os.cpu_count() or 2)) as pool:
        for name, (decided, facts, work) in zip(names, pool.map(probe, names)):
            expected = cases[name][1]
            got = {eid: (r[0] if r else "JUDGE") for eid, r in decided.items()}
            wrong = {k: [got[k], v] for k, v in expected.items() if not right(got[k], v)}
            extra = {k: decided[k][1:] for k in got if got[k] == "FAIL" and expected.get(k) not in ("FAIL", "NOT_PASS")}
            # a wrong first verdict is worth more than its neighbours: keep both apart in the report
            match = not wrong and not extra
            ok &= match
            papers = facts["viewports"]["wide"]["picture"]["papers"]
            report[name] = {"match": match, "wrong": {**wrong, **{k: ["FAIL", "unexpected"] for k in extra}}, "expected": expected,
                            "verdicts": {v: [k for k in got if got[k] == v] for v in ("PASS", "FAIL", "JUDGE")},
                            "count": papers.get("count"), "count_by_diagonal": papers.get("count_by_diagonal"), "reader_error": papers.get("error"), "unexpected_fail": extra}
            if not match:                 # what is needed to find the reason; never committed
                keep = HERE / "mismatch" / name
                keep.mkdir(parents=True, exist_ok=True)
                for file in (*work.glob("*.png"), work / "f.json"):
                    shutil.copy(file, keep / file.name)
            print("ok      " if match else "MISMATCH", name, wrong or "", "| unexpected FAIL: " + str(extra) if extra else "",
                  "| to the Judge:", sum(v == "JUDGE" for v in got.values()), flush=True)
    return report, ok


def judge_images_check():
    """What a request really carries: the page image without hidden overflow, and the enlarged view its condition needs."""
    from PIL import Image
    import build_light_plan
    import judge_images
    from playwright.sync_api import sync_playwright
    import swiftshader_launch
    swiftshader_launch.install()
    from scripts.eval_rules_generation.runtime import light_judge as legacy
    from scripts.eval_rules_generation.runtime.common import sha
    keys, work, out, ok = build_light_plan.RUNTIME_KEYS, Path(tempfile.mkdtemp(prefix="c264v_")), {}, True
    names = ("gt", "hidden_overflow", "no_text")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        for name in names:
            (work / (name + ".html")).write_text(cases[name][0], encoding="utf-8")
            page = browser.new_page(viewport=keys["visible_page"]["state_viewports"]["wide"])
            page.goto((work / (name + ".html")).as_uri())
            page.wait_for_timeout(500)
            page.screenshot(path=work / (name + ".png"), full_page=True)
        browser.close()
    judge_images._ORIGINAL = lambda request, directory, config: request["assets"]
    for name in names:
        judge_images.SUBJECT_HTML = str(work / (name + ".html"))
        sent = {}
        for eid in ("SR-01.C3", "SR-03.C3", "SR-04.C6", "SR-05.C4", "SR-06.C10", "SR-07.C2"):
            request = {"evidence_id": eid, "samples": [{"sample_id": "s", "state_templates": ["wide"], "asset_ids": ["doc"]}],
                       "assets": [{"asset_id": "doc", "kind": "document_context", "path": name + ".png", "sha256": sha(work / (name + ".png"))}]}
            judge_images.image_sources(request, work, {**keys, "light_asset_directory": str(work / "crops")})
            by_id = {a["asset_id"]: a for a in request["assets"]}
            sent[eid] = [by_id[a] for a in request["samples"][0]["asset_ids"]]
        kinds = {k: [a["kind"] for a in v] for k, v in sent.items()}
        size = Image.open(legacy._source_path(sent["SR-01.C3"][0], work)).size
        views = {a["kind"]: a for v in sent.values() for a in v if a["kind"].endswith("_view")}
        response, _ = judge_images.render()
        good = (size == (1280, 900) and all(kinds[k] == ["document_context", *(n + "_view" for n in judge_images.views_for(k))] for k in kinds)
                and response["found_by"].startswith("fixed") == (name == "no_text") and all(a["width"] * a["height"] <= 3_300_000 for a in views.values()))
        ok &= good
        out[name] = {"page_image": size, "views": {k: [a["width"], a["height"], a["crop_box_css_px"]] for k, a in views.items()}, "found_by": response["found_by"], "match": bool(good)}
    return out, ok


if __name__ == "__main__":
    picked = [n for n in cases if n in sys.argv[1:]]
    if picked:
        sys.exit(0 if run(picked)[1] else 1)
    images, fine = judge_images_check()
    print("Judge images", fine, images, flush=True)
    report, ok = run(list(cases))
    report = {"variants": report, "judge_images": images, "all_match": bool(ok and fine)}
    (HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("all_match", report["all_match"], len(cases), "variants")
    sys.exit(0 if report["all_match"] else 1)
