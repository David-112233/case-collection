"""Directed checks for the case-272 program checks (0 API); never reads model outputs.

Part 1 (no browser): the scene of input.json drawn from scratch (drawn_scenes.py) and about 100 versions with one fact changed on purpose.
Part 2 (needs the browser, `--pages`): GT and pages made from GT with one style or behaviour changed: scrolling, size, movement, hover, click, text.
Expected: PASS / FAIL, or JUDGE when the program must not decide. For every version it is also checked that nothing else becomes FAIL.
Usage: test_program_proofs.py [names]            part 1, all or only these; the full run writes technical_tests_program_proofs.json ("drawn")
       test_program_proofs.py --pages [names]    part 2, the same file ("pages")
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE, ROOT = HERE.parents[1], HERE.parents[5]
sys.path[:0] = [str(HERE), str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common")]
import case_program_proofs as proofs

IDS = sorted(proofs.PROGRAM_IDS)
WIDE = [e for e in IDS if e not in proofs.SEVERAL_SIZES | proofs.DYNAMIC]
REPORT = HERE / "technical_tests_program_proofs.json"
P, F, J = "PASS", "FAIL", "JUDGE"
group = lambda *names: [e for e in WIDE if e.split(".")[0] in names]

# name: (what is drawn differently, {condition: expected}); "" stands for the unchanged scene
DRAWN = {
    "as_described": ({}, {e: P for e in WIDE}),
    # sky, stars, clouds
    "one_colour_sky": (dict(sky="flat"), {"SR-01.C1": F, "SR-01.C4": F}),
    "sky_in_bands": (dict(sky="bands"), {"SR-01.C1": J}),
    "bright_upper_sky": (dict(sky="bright_top"), {"SR-01.C2": J}),
    "no_blue": (dict(sky="no_blue"), {"SR-01.C4": F}),
    "green_middle": (dict(sky="green_middle"), {"SR-01.C3": J, "SR-01.C4": F}),
    "bright_corner": (dict(sky="bright_corner"), {"SR-01.C5": F}),
    "no_stars": (dict(stars=False), {"SR-01.C6": J, "SR-01.C7": J}),
    "no_clouds": (dict(clouds=None), {"SR-01.C8": J, "SR-01.C11": J, "SR-01.C12": J}),
    "white_clouds": (dict(clouds="white"), {"SR-01.C10": J}),
    "clouds_to_the_edge": (dict(clouds="to_edge"), {"SR-01.C13": F, "SR-01.C5": F}),
    "cloud_only_left": (dict(clouds="left_only"), {"SR-01.C12": J}),
    "clouds_in_the_middle": (dict(clouds="middle"), {"SR-01.C8": J}),
    # moon
    "yellow_moon": (dict(moon_colour=(248, 214, 120)), {"SR-02.C4": F}),
    "flat_moon": (dict(moon_squash=.7), {"SR-02.C1": F}),
    "moon_cut_by_the_page_edge": (dict(moon=(-3., 20., 10.)), {"SR-02.C1": J, "SR-02.C5": J}),
    "small_moon": (dict(moon=(25., 20., 5.5)), {"SR-02.C3": F}),
    "large_moon": (dict(moon=(2., 6., 17.5)), {"SR-02.C3": F}),
    "moon_right": (dict(moon_side="right", clouds=None), {"SR-02.C2": F}),
    "no_moon_shade": (dict(moon_shade=False), {"SR-02.C5": F}),
    "moon_shade_right": (dict(moon_shade="right"), {"SR-02.C5": F}),
    "no_glow": (dict(glow=None), {"SR-02.C8": F, "SR-02.C9": J, "SR-02.C10": J}),
    "yellow_glow": (dict(glow="yellow"), {"SR-02.C9": F}),
    "thin_glow": (dict(glow="thin"), {"SR-02.C10": F}),
    # hill, tomb
    "ground_to_the_edges": (dict(hill_wide=True), {"SR-03.C3": F}),
    "high_hill": (dict(hill_top=16.5), {"SR-03.C2": J, "SR-13.C6": F}),
    "no_tomb": (dict(tomb=False), {"SR-04.C1": J, "SR-04.C2": J, "SR-04.C7": J}),
    "high_tomb": (dict(tomb_high=23), {"SR-04.C2": F}),
    "level_letters": (dict(tomb_tilt=0), {"SR-04.C11": F, "SR-04.C7": P}),
    "white_letters": (dict(tomb_colour=(235, 235, 240)), {"SR-04.C10": F}),
    "small_letters": (dict(tomb_text="rip"), {"SR-04.C7": J}),
    "no_letters": (dict(tomb_text=""), {"SR-04.C7": J, "SR-04.C10": J, "SR-04.C11": J}),
    # post, wires, bats
    "upright_post": (dict(pole_x=(-48., -48.)), {"SR-05.C3": F}),
    "post_leans_left": (dict(pole_x=(-46., -50.)), {"SR-05.C3": F}),
    "low_post": (dict(pole_top=38.), {"SR-05.C2": F}),
    "one_bar": (dict(arms=1), {"SR-05.C5": J, "SR-05.C7": J}),
    "three_bars": (dict(arms=3), {"SR-05.C5": J}),
    "level_bars": (dict(arm_slope=0.), {"SR-05.C6": F}),
    "bars_rise": (dict(arm_slope=.2), {"SR-05.C6": F}),
    "three_knobs": (dict(knobs=(-4.4, -2.5, 3.2)), {"SR-05.C7": J, "SR-05.C8": J}),
    "no_wires": (dict(wires=0, wires_left=0), {e: J for e in ("SR-05.C9", "SR-05.C10", "SR-05.C11", "SR-05.C13", "SR-05.C14", "SR-05.C16")}),
    "straight_wires": (dict(sag=0.), {"SR-05.C11": J}),
    "two_wires_right": (dict(wires=2), {"SR-05.C10": J}),
    "eight_wires_left": (dict(wires_left=8), {"SR-05.C14": J}),
    "wires_stop_in_the_air": (dict(wires_reach=False), {"SR-05.C16": J}),
    "two_bats": (dict(bats=((-40.0, .85, 0), (-37.0, 1.05, 0))), {"SR-05.C18": J, "SR-05.C22": J}),
    "bats_near_the_tower": (dict(bats=((-26.0, .85, 0), (-23.6, 1.05, 0), (-21.6, .7, 2.6))), {"SR-05.C19": F}),
    "first_bat_largest": (dict(bats=((-40.0, 1.15, 0), (-37.0, .9, 0), (-34.0, .7, 2.2))), {"SR-05.C22": F, "SR-05.C23": P}),
    "last_bat_not_smallest": (dict(bats=((-40.0, .7, 0), (-37.0, 1.1, 0), (-34.0, .95, 4.6))), {"SR-05.C23": F}),
    "last_bat_lower": (dict(bats=((-40.0, .85, 0), (-37.0, 1.05, 0), (-34.0, .7, -3.0))), {"SR-05.C24": F}),
    # fences, pumpkin
    "no_left_fence": (dict(left_boards=()), {"SR-06.C1": J, "SR-06.C3": J, "SR-06.C4": J}),
    "left_fence_narrow": (dict(left_boards=(-32.9, -31.3, -29.7, -28.1), left_end=-33.7), {"SR-06.C3": J}),
    "low_fences": (dict(fence_high=.5), {"SR-06.C4": J, "SR-06.C5": J}),
    "five_boards": (dict(left_boards=(-37.8, -35.0, -32.4, -29.8, -27.8)), {"SR-06.C6": J}),
    "one_rail": (dict(rails=1), {"SR-06.C7": J}),
    "three_rails": (dict(rails=3), {"SR-06.C7": J}),
    "boards_level": (dict(level_tops=True), {"SR-06.C8": F}),
    "rails_end_with_boards": (dict(overhang=False), {"SR-06.C10": J}),
    "no_pumpkin": (dict(pumpkin=None), {e: J for e in ("SR-07.C1", "SR-07.C2", "SR-07.C3", "SR-07.C10")}),
    "pumpkin_on_the_first_board": (dict(pumpkin=0), {"SR-07.C2": F}),
    "lit_pumpkin": (dict(pumpkin_face=(255, 170, 40)), {"SR-07.C10": F}),
    "small_pumpkin": (dict(pumpkin_size=1.45), {"SR-07.C3": F}),
    # house as a whole
    "house_as_dark_grey_as_the_sky": (dict(black=(16, 16, 17)), {"SR-09.C12": J}),
    "brown_house": (dict(black=(70, 45, 30)), {e: J for e in group("SR-09")}),
    "house_too_small": (dict(zoom=.7), {"SR-09.C7": F, "SR-05.C2": F}),
    "house_too_high": (dict(zoom=1.1), {"SR-09.C7": J}),
    "upright_walls": (dict(taper=0.), {"SR-09.C13": F}),
    "roofs_touch_the_walls": (dict(gap=0.), {"SR-09.C14": J, "SR-09.C15": J}),
    # front house
    "curved_front_roof": (dict(front_curve=.25), {"SR-10.C2": F}),
    "front_roof_no_overhang": (dict(front_ends=(-21.5, 5.7)), {"SR-10.C3": F}),
    "round_window_lit": (dict(round_lit=True), {"SR-10.C7": J, "SR-10.C8": J}),
    "round_window_one_colour": (dict(round_flat=True), {"SR-10.C8": J}),
    "round_window_small": (dict(round_window=(-8.4, 39.0, 1.8)), {"SR-10.C5": F}),
    "door_at_the_side": (dict(door=(-23., -9., 18.4)), {"SR-11.C1": F}),
    "door_low": (dict(door=(-12., -4., 9.5)), {"SR-11.C2": F}),
    "door_level": (dict(door_slope=0.), {"SR-11.C5": F}),
    "door_left_higher": (dict(door_slope=-.09), {"SR-11.C5": F}),
    "white_lamps": (dict(lamp=(245, 245, 235)), {"SR-12.C1": J}),
    "one_lamp_differs": (dict(lamp_door=(250, 120, 110)), {"SR-12.C1": J}),
    "black_figures": (dict(figure=(0, 0, 0)), {"SR-12.C2": J}),
    "straight_tower_roofs": (dict(high_bend=0., right_bend=0.), {"SR-12.C4": F}),
    "round_tower_roofs": (dict(high_bend=-.2, right_bend=-.2), {"SR-12.C4": F}),
    # right tower
    "right_tower_low": (dict(right_tip=(17.6, 44.)), {"SR-13.C2": F}),
    "right_roof_as_wide_as_the_wall": (dict(right_ends=(10.0, 22.6)), {"SR-13.C3": F}),
    "right_roof_lopsided": (dict(right_ends=(8.9, 31.5)), {"SR-13.C4": J}),
    "right_window_at_the_side": (dict(right_window=(17.2, 25.4, 32., 18.)), {"SR-13.C5": F}),
    "right_window_low": (dict(right_window=(14., 20., 25., 18.)), {"SR-13.C6": F, "SR-14.C8": F}),
    "right_figure_small": (dict(giant=.45), {"SR-13.C8": F}),
    # high tower
    "high_roof_even": (dict(high_ends=(-23.6, 12.2)), {"SR-14.C2": F}),
    "high_roof_very_wide": (dict(high_ends=(-33.0, 20.5), chimney=None), {"SR-14.C1": F, "SR-14.C2": F, "SR-14.C3": F}),
    "no_chimney": (dict(chimney=None), {"SR-14.C3": F}),
    "chimney_left": (dict(chimney="left"), {"SR-14.C3": F}),
    "high_window_large": (dict(high_window=(-12., -1.8, 66.3, 47.8), balcony_y=58.), {"SR-14.C8": F}),
    "witch_stands": (dict(witch_feet=0.), {"SR-14.C16": J}),
    # balcony, cat
    "no_balcony": (dict(balcony=False), {"SR-15.C1": F}),
    "balcony_left": (dict(balcony_side=-1, wires=0), {"SR-15.C1": F}),
    "balcony_low": (dict(balcony_y=48.), {"SR-15.C2": J}),
    "three_bars_only": (dict(bars=3), {"SR-15.C4": F}),
    "eight_bars": (dict(bars=8), {"SR-15.C4": F}),
    "thin_lower_rail": (dict(lower_rail=1.0), {"SR-15.C5": F}),
    "balcony_level": (dict(balcony_slope=0.), {"SR-15.C6": F}),
    "balcony_rises": (dict(balcony_slope=.12), {"SR-15.C6": F}),
    "upright_bars": (dict(bar_lean=0.), {"SR-15.C7": F}),
    "no_cat": (dict(cat=False), {"SR-15.C9": J, "SR-15.C10": J, "SR-15.C13": J}),
    "yellow_cat_eyes": (dict(cat_eyes=(250, 210, 60)), {"SR-15.C13": J}),
    "large_cat": (dict(cat_high=12.5), {"SR-15.C10": F}),
    # pipe, little monster
    "no_pipe_no_monster": (dict(pipe=False, monster=False), {"SR-16.C1": F, "SR-16.C4": J, "SR-16.C11": J}),
    "no_monster": (dict(monster=False), {"SR-16.C1": P, "SR-16.C4": J, "SR-16.C11": J, "SR-16.C15": J}),
    "eyes_alike": (dict(monster_eyes=((236, 150, 30), .75, .75)), {"SR-16.C12": F}),
    "left_eye_larger": (dict(monster_eyes=((236, 150, 30), .9, .62)), {"SR-16.C12": F}),
    "green_eyes": (dict(monster_eyes=((60, 200, 60), .62, .9)), {"SR-16.C11": J}),
    "small_mouth": (dict(mouth_wide=.8, spot=False), {"SR-16.C15": J}),
    "black_mouth": (dict(mouth=(0, 0, 0)), {"SR-16.C16": J}),
    "no_tongue": (dict(tongue=None), {"SR-16.C18": J, "SR-16.C19": J}),
    "no_spot": (dict(spot=False), {"SR-16.C19": J}),
}
# sizes: how the other two pages are drawn: factor on the house, shift, moon in vmin
SIZES = {
    "grows_with_the_page": ({}, {"SR-09.C5": P, "SR-09.C9": P, "SR-09.C10": P, "SR-09.C11": P}),
    "keeps_its_size": ("fixed", {"SR-09.C9": F}),
    "off_the_middle": (dict(shift=19.), {"SR-09.C5": F}),
    "far_off_the_middle": (dict(shift=24., pole_x=(-50., -45.), tomb=False), {"SR-09.C5": F}),
}


def drawn(name):
    import drawn_scenes
    import haunted_picture as reader
    change = DRAWN[name][0]
    pixels, texts = drawn_scenes.scene(**change)
    picture = reader.plain(reader.read(pixels, 2))
    facts = {"viewports": {"wide": {"picture": picture, "texts": texts}}}
    facts = json.loads(json.dumps(facts, default=float))
    return name, {e: proofs.decide_row(e, facts) for e in WIDE}, picture["errors"]


def drawn_sizes(name):
    import drawn_scenes
    import haunted_picture as reader
    change = SIZES[name][0]
    vs = {}
    for n, vp in proofs.VIEWPORTS.items():
        c = {} if change == "fixed" else dict(change)
        if change == "fixed":                         # everything keeps its px size
            m = min(vp["width"], vp["height"]) / 900
            c = dict(zoom=1 / m, moon=tuple(q / m for q in drawn_scenes.BASE["moon"]))
        scale = {"wide": 2, "xwide": 1, "narrow": 2}[n]
        pixels, texts = drawn_scenes.scene(vp["width"], vp["height"], scale, **c)
        picture = (reader.read if n == "wide" else reader.read_size)(pixels, scale)
        vs[n] = {"viewport": vp, "picture": reader.plain(picture), "points": reader.key_points(picture), "max_scroll": [0, 0], "wheel_changed": 0, "scrollbar": [0, 0]}
    facts = json.loads(json.dumps({"viewports": vs}, default=float))
    return name, {e: proofs.decide_row(e, facts) for e in proofs.SEVERAL_SIZES}, {n: v["picture"]["errors"] for n, v in vs.items()}


# ---- part 2: real pages
gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")


def css(extra, body=""):
    assert gt.count("</head>") == 1 and gt.count("<body>") == 1
    return gt.replace("</head>", "<style>" + extra + "</style></head>").replace("<body>", "<body>" + body)


PAGES = {
    "gt": (gt, {e: P for e in IDS}),
    "scrolls": (css("html{overflow:auto!important}html::after{content:'';position:absolute;left:0;top:100vh;width:1px;height:600px}"), {"SR-01.C15": F}),
    "stars_drift": (css("@keyframes q{to{transform:translateX(40px)}}.moon{animation:q 3s linear infinite alternate}"), {"DR-01.C1": F}),
    "short_loop": (css("@keyframes q{0%,40%{opacity:1}50%,90%{opacity:0}}.tomb{animation:q 1s infinite}"), {"DR-01.C1": F}),
    "door_reacts_to_the_pointer": (css(".door:hover{filter:brightness(1.6)}"), {"DR-01.C2": F}),
    "windows_react_to_the_pointer": (css(".window:hover{opacity:.3}"), {"DR-01.C2": F}),
    "drawing_reacts_to_the_pointer": (css(".content:hover{opacity:.5}"), {"DR-01.C2": F}),
    "click_changes_the_window": (gt.replace("</body>", "<script>document.body.addEventListener('click',()=>{document.querySelector('.moon').style.opacity=.3})</script></body>"), {"DR-01.C2": F}),
    "other_word_on_the_tomb": (gt.replace(">RIP<", ">BOO<"), {"SR-04.C7": J}),
    # the house and its hill move to the right on the large page only; the other sizes stay as in GT
    "house_off_the_middle": (css("@media(min-width:1900px){.content,body:after{left:16vw!important}}"), {"SR-09.C5": F, "SR-09.C9": J, "SR-09.C10": J}),
}


def page(name):
    work = Path(tempfile.mkdtemp(prefix="c272t_"))
    (work / "page.html").write_text(PAGES[name][0], encoding="utf-8")
    (work / "q.json").write_text(json.dumps({"html": str(work / "page.html"), "viewports": proofs.VIEWPORTS, "environment": {"locale": "zh-CN", "timezone_id": "America/New_York"}}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "q.json"), str(work / "r.json")], check=True, timeout=300, capture_output=True)
    facts = json.loads((work / "r.json").read_text(encoding="utf-8"))
    if "pointer" in name:
        print("  ", name, json.dumps({k: facts["dynamic"][k] for k in ("under", "hover", "more", "rules")}), flush=True)
    return name, {e: proofs.decide_row(e, facts) for e in IDS}, facts["viewports"]["wide"]["picture"]["errors"]


def compare(name, decided, expected, errors):
    got = {e: (r[0] if r else J) for e, r in decided.items()}
    wrong = {e: [got[e], v] for e, v in expected.items() if got[e] != v}
    extra = {e: decided[e][1] for e in got if got[e] == F and expected.get(e) != F}
    ok = not wrong and not extra
    print("ok      " if ok else "MISMATCH", name, wrong or "", extra or "", "| to the Judge:", sum(v == J for v in got.values()), errors or "", flush=True)
    return {"expected": expected, "verdicts": {v: [e for e in sorted(got) if got[e] == v] for v in (P, F, J)}, "match": ok, "not_read": errors}


def main(args):
    pages = "--pages" in args
    names = [a for a in args if not a.startswith("-")]
    workers = int(os.environ.get("WORKERS", 0)) or os.cpu_count() or 4
    out = {}
    if pages:
        with ThreadPoolExecutor(workers) as pool:
            for name, decided, errors in pool.map(page, [n for n in PAGES if not names or n in names]):
                out[name] = compare(name, decided, PAGES[name][1], errors)
    else:
        with ProcessPoolExecutor(workers) as pool:
            jobs = [pool.submit(drawn, n) for n in DRAWN if not names or n in names] + [pool.submit(drawn_sizes, n) for n in SIZES if not names or n in names]
            for job in jobs:
                name, decided, errors = job.result()
                out[name] = compare(name, decided, (DRAWN.get(name) or SIZES.get(name))[1], errors)
    good = all(v["match"] for v in out.values())
    if not names:
        report = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.exists() else {}
        report["pages" if pages else "drawn"] = {"all_match": good, "versions": out}
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("all_match", good, len(out), "versions")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
