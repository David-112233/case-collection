"""Local directed checks for the case-262 program checks and Judge images (0 API); never reads model outputs.

Variants are GT with one thing changed on purpose, plus the poster built in a completely different way (one inline SVG that scales by
its viewBox, letters cut by a clip-path, text as SVG text). Expected values name the conditions the change is about; `ALL` means
that nothing else may move either.
"""
import json
import os
import re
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
LETTERS = [k for k in IDS if k[:5] in ("SR-02", "SR-03", "SR-04", "SR-05", "SR-06")]
TEXT = [k for k in IDS if k[:5] in ("SR-07", "SR-08")]
only = lambda ids, value: dict.fromkeys(ids, value)
gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")


def css(extra, body=""):
    assert gt.count("<body>") == 1 and gt.count("</head>") == 1
    return gt.replace("</head>", "<style>" + extra + "</style></head>").replace("<body>", "<body>" + body)


def swap(*pairs, base=gt):
    for old, new in pairs:
        assert base.count(old) >= 1, old
        base = base.replace(old, new)
    return base


jm = re.search(r'class="jm" fill="#fff" d="([^"]+)"', gt).group(1)
a_path = re.search(r'class="a"[^>]*? d="([^"]+)"', gt).group(1)
MASKED, JM_AT = '<g mask="url(#jm-mask)">', '<path  transform="translate(-14.18 394)" class="jm"'
A_AT = '<g transform="translate(-14.18 394)">\n                <path class="a"'
LAST = '<rect class="dot"'
GREY = '<rect class="bg" width="750" height="1008" fill="#DDE1D4" />'
SPANS = re.findall(r"<span>(.*?)</span>", gt)
# the j is the first subpath of the mask, the m the second; moved apart to change one letter only
j_d, m_d = jm.split(" M333.148")[0], "M333.148" + jm.split(" M333.148")[1]


def letters_moved(j="", m=""):
    """The mask with j and m as two paths, each with an extra transform."""
    old = re.search(r'<path  transform="translate\(-14\.18 394\)" class="jm" fill="#fff" d="[^"]+"/>', gt).group(0)
    new = "".join('<g transform="%s"><path transform="translate(-14.18 394)" fill="#fff" d="%s"/></g>' % (t or "translate(0 0)", d)
                  for t, d in ((j, j_d), (m, m_d)))
    return gt.replace(old, new)


def rebuilt():
    """The same poster without the container, mask or HTML text."""
    lines, y = [], [98, 126, 204, 232, 306, 333, 905, 932]
    for text, at in zip(SPANS, y):
        lines.append('<text x="676" y="%d">%s</text>' % (at, text))
    return ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;height:100%%;background:#000}'
            'body{display:grid;place-items:center;overflow:hidden}svg{display:block;width:min(716px,100vw,71.032vh);height:auto}'
            'text{font:600 21px "Helvetica Neue",Helvetica,Arial,sans-serif;letter-spacing:.5px;text-anchor:end;fill:#050505}</style></head><body>'
            '<svg viewBox="0 0 716 1008"><rect width="716" height="1008" fill="#f40a0a"/><clipPath id="c"><path transform="translate(-14.18 394)" d="%s"/>'
            '</clipPath><g clip-path="url(#c)"><rect width="716" height="1008" fill="#e4e6e0"/><path transform="translate(-14.18 394)" d="%s"/></g>'
            '<path fill="#e4e6e0" d="M57 233h102v105H57z"/>%s</svg></body></html>') % (jm, a_path, "".join(lines))


cases = {
    "gt": (gt, ALL),
    "rebuilt": (rebuilt(), ALL),
    # page and poster
    "grey_page": (css("body{background:#444}"), {**ALL, "SR-01.C1": "FAIL"}),
    "near_black_page": (css("body{background:#121212}"), {"SR-01.C1": "JUDGE"}),
    "left_aligned": (css("body{justify-content:flex-start}"), {"SR-01.C2": "FAIL"}),
    "top_aligned": (css("body{align-items:flex-start}.container{transform-origin:top}"), {"SR-01.C3": "FAIL", "SR-01.C2": "PASS"}),
    "squarer": (css(".container{height:760px;overflow:hidden}"), {"SR-01.C4": "FAIL"}),
    "always_small": (css(".container{transform:scale(.6)}"), {"SR-01.C5": "FAIL", "SR-01.C6": "FAIL", "SR-01.C7": "PASS"}),
    "grows": (css(".container{transform:scale(min(calc(100vh / 1008px), calc(100vw / 716px)))}"), {"SR-01.C6": "FAIL", "SR-01.C7": "FAIL", "SR-01.C5": "PASS"}),
    "fixed_size": (css("body{display:block}.container{transform:none;margin:0 auto}"),
                   {"SR-01.C5": "FAIL", "SR-01.C8": "FAIL", "SR-01.C10": "FAIL"}),
    "scrolls": (css("body::after{content:'';position:absolute;top:0;width:1px;height:1600px}"), {"SR-01.C10": "FAIL", "SR-01.C1": "PASS", "SR-01.C3": "JUDGE"}),
    # overflow that the page hides is neither scrolling nor part of the picture
    "hidden_overflow": (css("html{overflow:hidden}", '<div style="position:absolute;left:0;top:0;width:1900px;height:1700px"></div>'), ALL),
    "dark_red": (css(".container{background:#8a0000}"), {"SR-01.C11": "FAIL"}),
    "orange_red": (css(".container{background:#ff6a00}"), {"SR-01.C11": "FAIL"}),
    "other_red": (css(".container{background:#ee1111}"), ALL),
    "gradient_red": (css(".container{background:linear-gradient(#f00,#c00)}"), {"SR-01.C12": "JUDGE"}),
    "round_corners": (css(".container{border-radius:24px}"), {"SR-01.C13": "JUDGE"}),
    "white_border": (css(".container{box-shadow:inset 0 0 0 6px #fff}"), {"SR-01.C14": "JUDGE"}),
    "outer_border": (css(".container{outline:4px solid #888}"), {"SR-01.C14": "JUDGE"}),
    # letters
    "white_letters": (swap(("#DDE1D4", "#ffffff")), {**ALL, "SR-02.C5": "FAIL"}),
    "beige_letters": (swap(("#DDE1D4", "#E8D9B5")), {"SR-02.C5": "JUDGE"}),
    "gradient_letters": (swap((GREY, '<linearGradient id="g" y2="1" x2="0"><stop stop-color="#DDE1D4"/><stop offset="1" stop-color="#b0b5a5"/></linearGradient>'
                               '<rect class="bg" width="750" height="1008" fill="url(#g)"/>')), {"SR-02.C6": "JUDGE"}),
    "j_lower": (letters_moved(j="translate(0 70)"), {"SR-02.C11": "FAIL"}),
    "j_far_left": (letters_moved(j="translate(-50 0)"), {"SR-02.C10": "JUDGE", "SR-03.C4": "FAIL", "SR-03.C7": "JUDGE", "SR-04.C2": "PASS"}),
    "m_right": (letters_moved(m="translate(120 0)"), {"SR-04.C2": "FAIL"}),
    "m_touches_j": (letters_moved(m="translate(-56 0)"), {"SR-02.C9": "JUDGE", "SR-02.C10": "JUDGE"}),
    "m_small": (letters_moved(m="translate(215 501) scale(.62) translate(-215 -501)"), {"SR-04.C3": "JUDGE"}),        # no longer at the right edge
    "m_flat": (letters_moved(m="translate(0 501) scale(1 .62) translate(0 -501)"), {"SR-04.C3": "FAIL"}),
    "m_lower": (letters_moved(m="translate(0 160)"), {"SR-04.C4": "FAIL"}),
    "thin_strokes": (letters_moved(j="translate(108 0) scale(.55 1) translate(-108 0)", m="translate(215 0) scale(.55 1) translate(-215 0)"),
                     {"SR-02.C3": "JUDGE"}),             # the m no longer reaches the right edge: the Judge decides
    "no_dot": (swap(('<rect class="dot"', '<rect class="dot" display="none"')), {"SR-03.C1": "JUDGE", "SR-03.C2": "JUDGE"}),
    "round_dot": (swap(('<rect class="dot"', '<rect class="dot" rx="52"')), {"SR-03.C2": "JUDGE", "SR-03.C1": "PASS"}),
    "narrow_dot": (swap(('class="dot" width="102.35"', 'class="dot" width="60"')), {"SR-03.C3": "FAIL", "SR-03.C2": "JUDGE"}),
    "dot_right": (swap(('x="56.75" y="233.14"', 'x="96" y="233.14"')), {"SR-03.C4": "FAIL", "SR-03.C3": "PASS"}),
    "dot_high": (swap(('y="233.14"', 'y="110"')), {"SR-03.C5": "FAIL", "SR-03.C6": "FAIL"}),
    "third_stem": (swap((JM_AT, '<path transform="translate(-14.18 394) translate(217 0) scale(.72 1) translate(-217 0)" class="jm"')),
                   {"SR-04.C12": "JUDGE"}),
    "slanted_feet": (swap((LAST, '<path fill="red" d="M216 838 L320 800 V840 H216z"/>' + LAST)), {"SR-04.C5": "JUDGE"}),
    # the black a
    "grey_a": (swap(('fill="#00000A"', 'fill="#555"')), {"SR-05.C2": "JUDGE", "SR-06.C3": "JUDGE"}),
    "a_right": (swap((A_AT, A_AT.replace("-14.18 394", "40 394"))), {"SR-05.C11": "FAIL"}),
    "a_low": (swap((A_AT, A_AT.replace("-14.18 394", "-14.18 520"))), {"SR-06.C7": "JUDGE"}),
    "no_a": (swap(('<path class="a"', '<path class="a" display="none"')), {**only([k for k in LETTERS if k[:5] in ("SR-05", "SR-06")], "JUDGE"), "SR-03.C1": "PASS"}),
    "a_uncut": (swap((LAST, '<path fill="#00000A" transform="translate(-14.18 394)" d="' + a_path + '"/>' + LAST)), {"SR-06.C1": "JUDGE"}),
    "a_on_top_of_dot": (swap(('fill="#DDE1D4"/>\n        </g>\n    </svg>', 'fill="#DDE1D4"/><circle cx="110" cy="285" r="20" fill="#000"/>\n        </g>\n    </svg>')),
                        {"SR-06.C12": "JUDGE"}),
    # small text
    "left_text": (css(".intro{width:275px;margin-left:auto;text-align:left}"), {"SR-07.C4": "FAIL"}),
    "text_at_edge": (css(".content{padding-right:4px}.guests{right:4px}"), {"SR-07.C5": "FAIL"}),
    "loose_groups": (css(".intro span+span{margin-top:52px}.intro p,.intro h1{margin-bottom:10px}"), {"SR-07.C6": "FAIL"}),
    "uneven_groups": (css(".band{margin-bottom:110px}"), {"SR-07.C7": "FAIL"}),
    "tight_groups": (css(".intro p,.intro h1{margin-bottom:6px}"), {"SR-07.C8": "FAIL"}),
    "text_at_top": (css(".content{padding-top:4px}"), {"SR-07.C9": "FAIL", "SR-07.C10": "FAIL"}),
    "guests_on_letters": (css(".guests{bottom:200px;right:130px}"), {"SR-07.C3": "JUDGE", "SR-07.C11": "JUDGE"}),
    "one_line_missing": (swap(("<span>the jam</span>", "")), {**only([k for k in TEXT if k not in ("SR-08.C2", "SR-08.C3", "SR-08.C4")], "JUDGE"), "SR-08.C2": "PASS"}),
    "wrong_word": (swap(("at clouds disco", "at cloud disco")), {"SR-08.C3": "JUDGE", "SR-08.C1": "PASS"}),
    "capitals": (css(".content{text-transform:uppercase}"), {"SR-08.C5": "FAIL", "SR-08.C1": "PASS"}),
    "small_capitals": (css(".content{font-variant:small-caps}"), {"SR-08.C5": "JUDGE"}),
    "regular_weight": (css(".content,.band{font-weight:400}"), {"SR-08.C7": "FAIL"}),
    "big_title": (css(".band{font-size:29px}"), {"SR-08.C8": "FAIL"}),
    "large_text": (css(".content,.band{font-size:38px}"), {"SR-08.C9": "FAIL"}),
    "white_text": (css(".content,.band{color:#fff}"), {"SR-08.C10": "FAIL"}),
    "invisible_text": (css(".content,.band{color:red}"), only(TEXT, "JUDGE")),
    "transparent_text": (css(".content{opacity:.6}"), {"SR-08.C10": "JUDGE", "SR-08.C1": "PASS"}),
    "letters_split_text": (gt.replace("<span>the jam</span>", "<span>" + "".join("<i style='font-style:normal'>%s</i>" % c for c in "the jam") + "</span>"), ALL),
    "nothing_drawn": (css(".container{display:none}"), {**only(LETTERS + TEXT, "JUDGE"), "SR-01.C2": "JUDGE", "SR-01.C4": "JUDGE"}),
}


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c262t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")],
                   check=True, timeout=240)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    return {eid: proofs.decide_row(eid, facts) for eid in IDS}, facts


picked = [n for n in cases if n in sys.argv[1:]] or list(cases)       # names on the command line: a quick look, nothing is written
report, ok = {}, True
with ThreadPoolExecutor(4 * (os.cpu_count() or 4)) as pool:
    results = dict(zip(picked, pool.map(lambda n: probe(cases[n][0]), picked)))
for name in picked:
    expected, (decided, facts) = cases[name][1], results[name]
    got = {eid: (r[0] if r else "JUDGE") for eid, r in decided.items()}
    match = all(got[k] == v for k, v in expected.items())
    ok &= match
    wide = facts["viewports"]["wide"]
    report[name] = {"got": got, "expected": expected, "match": match, "poster": {k: v["poster"] for k, v in facts["viewports"].items()},
                    "parts": (wide.get("letters") or {}).get("parts"), "lines": [[l["text"], l["ink"]] for l in wide["lines"]]}
    print("ok      " if match else "MISMATCH", name, {k: (got[k], v) for k, v in expected.items() if got[k] != v},
          "| other changes:", {k: got[k] for k in IDS if got[k] == "FAIL" and expected.get(k) != "FAIL"})
if len(picked) < len(cases):
    sys.exit(0 if ok else 1)

# Judge images: what one request really gets, for GT and some variants
import build_light_plan
import judge_images
from playwright.sync_api import sync_playwright
from PIL import Image
import swiftshader_launch
swiftshader_launch.install()
from scripts.eval_rules_generation.runtime import light_judge as legacy
from scripts.eval_rules_generation.runtime.common import sha
keys, work = build_light_plan.RUNTIME_KEYS, Path(tempfile.mkdtemp(prefix="c262v_"))
SHOWN = {"gt": True, "rebuilt": True, "hidden_overflow": True, "always_small": True, "nothing_drawn": False}
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chromium", headless=True)
    for name in SHOWN:
        (work / (name + ".html")).write_text(cases[name][0], encoding="utf-8")
        page = browser.new_page(viewport=keys["visible_page"]["state_viewports"]["wide"])
        page.goto((work / (name + ".html")).as_uri())
        page.wait_for_timeout(500)
        page.screenshot(path=work / (name + ".png"), full_page=True)
    browser.close()
judge_images._ORIGINAL = lambda request, directory, config: request["assets"]
report["judge_images"] = {}
for name, shown in SHOWN.items():
    judge_images.SUBJECT_HTML = str(work / (name + ".html"))
    sent = {}
    for eid in ("SR-01.C12", "SR-05.C8", "SR-08.C6"):
        request = {"evidence_id": eid, "samples": [{"sample_id": "s", "state_templates": ["wide"], "asset_ids": ["doc"]}],
                   "assets": [{"asset_id": "doc", "kind": "document_context", "path": name + ".png", "sha256": sha(work / (name + ".png"))}]}
        judge_images.image_sources(request, work, {**keys, "light_asset_directory": str(work / "crops")})
        by_id = {a["asset_id"]: a for a in request["assets"]}
        sent[eid] = [by_id[a] for a in request["samples"][0]["asset_ids"]]
    page_size = Image.open(legacy._source_path(sent["SR-05.C8"][0], work)).size
    good = page_size == (1280, 800) and len(sent["SR-01.C12"]) == len(sent["SR-08.C6"]) == 1 and len(sent["SR-05.C8"]) == 1 + shown
    entry = {"page_image": page_size}
    if shown and len(sent["SR-05.C8"]) == 2:
        view, dark = sent["SR-05.C8"][1], results[name][1]["viewports"]["wide"]
        b, p, d = view["crop_box_css_px"], dark["poster"], dark["letters"]["dark_box_px"]
        good &= b[0] <= p[0] + d[0] and b[1] <= p[1] + d[1] and b[2] >= p[0] + d[2] and b[3] >= p[1] + d[3]
        entry.update(view=[view["width"], view["height"]], scale=view["device_scale_factor"], crop=b)
    ok &= good
    report["judge_images"][name] = {**entry, "match": bool(good)}
report["all_match"] = bool(ok)
(HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(report["judge_images"])
print("all_match", report["all_match"], len(cases), "variants")
sys.exit(0 if ok else 1)
