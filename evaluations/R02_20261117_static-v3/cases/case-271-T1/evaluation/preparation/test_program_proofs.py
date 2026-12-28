"""Local directed checks for the case-271 program checks and Judge images (0 API); never reads model outputs.

Variants are GT with one thing changed on purpose, plus the same box drawn in a completely different way (one inline SVG with other
numbers). An expected value may name several allowed answers ("FAIL|JUDGE"): the point is then that it must not pass.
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
OUTLINE = {k: "JUDGE" for k in proofs.OUTLINE_IDS}
gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")


def css(extra, body=""):
    assert gt.count("<body>") == 1
    head, tail = gt.rsplit("</style>", 1)
    return (head + extra + "\n</style>" + tail).replace("<body>", "<body>" + body)


def swap(old, new):
    assert old in gt, old
    return gt.replace(old, new)


def script(code):
    return gt.replace("</body>", "<script>" + code + "</script></body>")


def svg_box():
    """The same picture as flat polygons: nothing in common with GT's HTML, and every size a little different."""
    left, right, back, front = (62, 82), (292, 78), (170, 50), (190, 116)
    bl, b, br = (72, 200), (190, 243), (284, 192)
    flap = lambda p, q, dx, dy, ex, ey: [p, q, (q[0] + dx, q[1] + dy), (p[0] + ex, p[1] + ey)]
    shapes = [([left, back, front], "#5a3d18"), ([back, right, front], "#a06c28"), (flap(left, back, -42, -46, -44, -52), "url(#v)"),
              (flap(back, right, 34, -52, 36, -48), "url(#h)"), ([left, front, b, bl], "url(#w)"), ([front, right, br, b], "url(#w)"),
              (flap(left, front, -58, 34, -58, 28), "url(#h)"), (flap(front, right, 64, 26, 72, 31), "url(#r)")]
    stops = lambda a, z: '<stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/>' % (a, z)
    yellow, orange = "#f5e85a", "#fbaf3a"
    defs = ('<linearGradient id="v" x2="0" y2="1">' + stops(orange, yellow) + '</linearGradient><linearGradient id="h">' + stops(yellow, orange)
            + '</linearGradient><linearGradient id="w">' + stops(orange, yellow) + '</linearGradient><linearGradient id="r" y2="1">' + stops(orange, yellow) + "</linearGradient>")
    polygons = "".join('<polygon fill="%s" points="%s"/>' % (c, " ".join("%g,%g" % p for p in s)) for s, c in shapes)
    return ("<!DOCTYPE html><html><head><style>html,body{margin:0;height:100%;overflow:hidden;background:#f0067c}svg{display:block;margin:130px auto 0;width:360px}"
            "@media(max-width:420px){svg{width:88vw}}</style></head><body><svg viewBox=\"0 0 360 250\"><defs>" + defs + "</defs>" + polygons + "</svg></body></html>")


VIEW = "rotate3d(1, 0, 0, -23deg) rotate3d(0, 1, 0, 50deg)"
SCENE = ".hCqOlD{transform:%s scale3d(0.6,0.5,0.6)}"
cases = {
    "gt": (gt, ALL),
    "svg_box": (svg_box(), ALL),
    "far_left": (css(SCENE % "translateX(-22vw)"), {"SR-02.C3": "FAIL", "SR-02.C5": "PASS", "SR-04.C1": "PASS"}),
    "slightly_left": (css(SCENE % "translateX(-5vw)"), {"SR-02.C3": "JUDGE", "SR-02.C4": "PASS"}),
    "vertically_centred": (css("#root{position:fixed;inset:0;display:flex;align-items:center;justify-content:center}"),
                           {"SR-02.C4": "FAIL", "SR-02.C7": "FAIL", "SR-02.C3": "PASS", "SR-02.C6": "PASS"}),
    "too_big": (css(".hCqOlD{transform:scale3d(1.05,.875,1.05)}"), {"SR-02.C5": "FAIL", "SR-04.C1": "PASS", "SR-03.C2": "PASS"}),
    "too_small": (css(".hCqOlD{transform:scale3d(.3,.25,.3)}"), {"SR-02.C5": "FAIL", "SR-02.C3": "PASS"}),
    "grows_with_page": (css("#root{zoom:calc(100vw / 1280px)}"), {"SR-02.C6": "FAIL", "SR-02.C5": "PASS", "SR-02.C8": "PASS"}),
    "phone_cut_off": (css("#root{zoom:1}.hCqOlD{transform:scale3d(.7,.583,.7)}"), {"SR-02.C8": "FAIL", "SR-02.C6": "PASS"}),
    "phone_squeezed": (css("@media(max-width:419px){.hCqOlD{transform:scale3d(.45,.5,.6)}}"), {"SR-02.C8": "JUDGE", "SR-02.C6": "PASS"}),
    "scrolls": (css("body{height:1500px}"), {"SR-01.C4": "FAIL", "SR-01.C1": "PASS", "SR-02.C6": "PASS"}),
    "inner_scroller": (css("", '<div style="position:fixed;inset:0;overflow:auto;z-index:9"><div style="height:3000px;padding:500px 60px;color:#333">notes</div></div>'), {"SR-01.C4": "JUDGE"}),
    # overflow that the page hides must not count as scrolling, nor move or resize the page image
    "hidden_overflow": (css("html{overflow:hidden}", '<div style="position:absolute;left:0;top:0;width:2300px;height:1500px"></div>'), ALL),
    "other_magenta": (css("body{background:#ff1493}"), {"SR-01.C1": "PASS", "SR-01.C2": "PASS", "SR-03.C2": "PASS"}),
    "red": (css("body{background:#e01818}"), {"SR-01.C1": "FAIL", "SR-01.C2": "PASS"}),
    "pale_pink": (css("body{background:#ffc9dc}"), {"SR-01.C1": "FAIL"}),
    "purple": (css("body{background:#7a1fd0}"), {"SR-01.C1": "FAIL"}),
    "gradient": (css("body{background:linear-gradient(#ff2a90,#d00260);min-height:100vh}"), {"SR-01.C2": "JUDGE"}),
    "title_added": (css("", '<h1 style="position:absolute;top:4px;left:40px;margin:0;color:#fff;font:700 40px sans-serif">Open box</h1>'), {"SR-01.C2": "JUDGE", "SR-01.C4": "PASS", "DR-01.C1": "PASS"}),
    "shadow_below": (css("", '<div style="position:absolute;left:calc(50% - 130px);top:375px;width:260px;height:60px;border-radius:50%;background:rgba(0,0,0,.35)"></div>'),
                     {**OUTLINE, "SR-01.C1": "PASS", "SR-02.C6": "PASS"}),
    "no_flaps": (css(".ekMwXW,.fujrhZ,.jRAgJu,.gpuqLL{display:none}"), {**OUTLINE, "SR-02.C3": "PASS", "SR-01.C2": "PASS"}),
    "one_flap_missing": (css(".gpuqLL{display:none}"), OUTLINE),
    "no_perspective": (gt.replace("perspective(1500px)", "perspective(400000px)"), {"SR-02.C10": "FAIL", "SR-03.C1": "PASS"}),
    "strong_perspective": (gt.replace("perspective(1500px)", "perspective(520px)"), {"SR-02.C10": "FAIL|JUDGE"}),
    "tall_box": (css(".hCqOlD{transform:scale3d(.6,.95,.6)}"), {"SR-02.C11": "FAIL", "SR-04.C1": "JUDGE"}),
    "even_walls": (swap(VIEW, VIEW.replace("50deg", "45deg")), {"SR-03.C2": "FAIL", "SR-03.C1": "PASS"}),
    "right_wall_wider": (swap(VIEW, VIEW.replace("50deg", "38deg")), {"SR-03.C2": "FAIL"}),
    "seen_from_far_above": (swap(VIEW, VIEW.replace("-23deg", "-62deg")), {"SR-04.C1": "FAIL|JUDGE", "SR-02.C11": "FAIL|JUDGE"}),
    "seen_level": (swap(VIEW, VIEW.replace("-23deg", "-1deg")), {"SR-04.C1": "FAIL|JUDGE", "SR-03.C1": "JUDGE"}),
    "one_back_flap_low": (swap("rotate3d(0, 1, 0, 140deg)", "rotate3d(0, 1, 0, 172deg)"), {"SR-06.C2": "FAIL|JUDGE"}),
    "long_front_flaps": (css(".ekMwXW{width:110%;transform-origin:150px center}.gpuqLL{height:110%;bottom:auto;top:-10%;transform-origin:center 180px}"), {"SR-07.C2": "FAIL|JUDGE"}),
    "same_wall_colours": (css(".ldKBkL,.kLAltZ{background:#f6cf58}"), {"SR-02.C11": "JUDGE", "SR-04.C1": "JUDGE", "SR-03.C2": "PASS", "SR-07.C2": "PASS"}),
    "falls_on_load": (css("@keyframes f{0%{transform:translateY(-190px)}}#root{animation:f .9s ease-in}"), {"DR-01.C1": "FAIL", "DR-01.C2": "PASS"}),
    "flaps_open_late": (css("@keyframes o{0%,50%{opacity:0}}.ekMwXW,.gpuqLL{animation:o 2.6s}"), {"DR-01.C1": "FAIL"}),
    "floats_forever": (css("@keyframes l{50%{transform:translateY(9px)}}#root{animation:l 2s infinite}"), {"DR-01.C1": "FAIL", "DR-01.C2": "JUDGE"}),
    "grows_on_hover": (css(".kGQype:hover{transform:scale(1.06)}"), {"DR-01.C1": "PASS", "DR-01.C2": "FAIL"}),
    "flap_folds_on_click": (script("document.querySelector('.fujrhZ').onclick=e=>e.target.style.opacity=.2"), {"DR-01.C1": "PASS", "DR-01.C2": "FAIL"}),
    "pointer_cursor_only": (css(".kGQype *{cursor:pointer}"), ALL),
    "nothing_drawn": (css("#root{display:none}"), {**{k: "JUDGE" for k in IDS}, "SR-01.C1": "PASS", "SR-01.C4": "PASS", "DR-01.C1": "PASS"}),
}
SHOWN = {"gt": 3, "far_left": 3, "hidden_overflow": 3, "too_big": 2.5, "nothing_drawn": None}


def probe(html_text):
    work = Path(tempfile.mkdtemp(prefix="c271t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")], check=True, timeout=280)
    return json.loads((work / "f.json").read_text(encoding="utf-8"))


def variants(names):
    out = {}
    with ThreadPoolExecutor(os.cpu_count() or 4) as pool:
        for name, facts in zip(names, pool.map(lambda n: probe(cases[n][0]), names)):
            out[name] = decided(name, facts)
    return out


def decided(name, facts):
    got = {eid: (r[0] if r else "JUDGE") for eid, r in ((eid, proofs.decide_row(eid, facts)) for eid in IDS)}
    return {"got": got, "expected": cases[name][1], "match": all(got[k] in v.split("|") for k, v in cases[name][1].items()), "facts": facts}


def judge_image_checks(report):
    """What one request really gets: SR-01 the page only, a box condition the page and the view, a multi-size condition pages only."""
    import build_light_plan
    import judge_images
    from playwright.sync_api import sync_playwright
    from PIL import Image
    import swiftshader_launch
    swiftshader_launch.install()
    from scripts.eval_rules_generation.runtime import light_judge as legacy
    from scripts.eval_rules_generation.runtime.common import sha
    keys, work, out = build_light_plan.RUNTIME_KEYS, Path(tempfile.mkdtemp(prefix="c271v_")), {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        for name in SHOWN:
            (work / (name + ".html")).write_text(cases[name][0], encoding="utf-8")
            page = browser.new_page(viewport=keys["visible_page"]["state_viewports"]["wide"])
            page.goto((work / (name + ".html")).as_uri())
            page.wait_for_timeout(300)
            page.screenshot(path=work / (name + ".png"), full_page=True)
            page.close()
        browser.close()
    judge_images._ORIGINAL = lambda request, directory, config: request["assets"]
    for name, scale in SHOWN.items():
        judge_images.SUBJECT_HTML = str(work / (name + ".html"))
        sent = {}
        for eid, st in (("SR-01.C3", ["wide"]), ("SR-05.C5", ["wide"]), ("SR-02.C6", ["wide", "xwide"])):
            request = {"evidence_id": eid, "samples": [{"sample_id": s, "state_templates": [s], "asset_ids": ["doc" + s]} for s in st],
                       "assets": [{"asset_id": "doc" + s, "kind": "document_context", "path": name + ".png", "sha256": sha(work / (name + ".png"))} for s in st]}
            judge_images.image_sources(request, work, {**keys, "light_asset_directory": str(work / "crops")})
            by_id = {a["asset_id"]: a for a in request["assets"]}
            sent[eid] = [by_id[a] for a in request["samples"][0]["asset_ids"]]
        size = Image.open(legacy._source_path(sent["SR-05.C5"][0], work)).size
        good = list(size) == report[name]["facts"]["viewports"]["wide"]["size"] and len(sent["SR-01.C3"]) == len(sent["SR-02.C6"]) == 1 and len(sent["SR-05.C5"]) == (1 if scale is None else 2)
        entry = {"page_image": size}
        if scale is not None:
            view, box = sent["SR-05.C5"][1], report[name]["facts"]["viewports"]["wide"]["box"]
            b = view["crop_box_css_px"]
            good &= view["device_scale_factor"] == scale and b[0] <= box[0] and b[1] <= box[1] and b[2] >= box[2] and b[3] >= box[3]
            entry.update(view=[view["width"], view["height"]], scale=view["device_scale_factor"], crop=b, box=box)
        out[name] = {**entry, "match": bool(good)}
    return out


if __name__ == "__main__":
    # Parts keep each call short: "part <i> <n> <folder>" probes every n-th variant, "join <folder>" checks the images and writes the report.
    if sys.argv[1:2] == ["part"]:
        i, n, folder = int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
        folder.mkdir(parents=True, exist_ok=True)
        done = variants(list(cases)[i::n])
        (folder / f"part{i}.json").write_text(json.dumps(done, ensure_ascii=False), encoding="utf-8")
    else:
        merged = {}
        if sys.argv[1:2] == ["join"]:
            for f in sorted(Path(sys.argv[2]).glob("part*.json")):
                merged.update({n: decided(n, r["facts"]) for n, r in json.loads(f.read_text(encoding="utf-8")).items()})   # measured facts, today's decisions
        else:
            merged = variants(list(cases))
        report = done = {name: merged[name] for name in cases}
        images = judge_image_checks(report)
        ok = all(r["match"] for r in report.values()) and all(r["match"] for r in images.values())
        (HERE / "technical_tests_program_proofs.json").write_text(json.dumps({**report, "judge_images": images, "all_match": ok}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(images)
        print("all_match", ok, len(cases), "variants")
    for name, r in done.items():
        if not r["match"]:
            print("MISMATCH", name, {k: (r["got"][k], v) for k, v in r["expected"].items() if r["got"][k] not in v.split("|")}, json.dumps(r["facts"])[:1500])
