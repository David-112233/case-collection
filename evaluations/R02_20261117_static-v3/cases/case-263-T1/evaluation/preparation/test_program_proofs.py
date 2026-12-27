"""Local directed checks for the case-263 program checks and Judge images (0 API); never reads model outputs.

Variants are GT with one thing changed on purpose, plus the same scene built in a completely different way (one inline SVG, other colours and
slightly other proportions). Expected values name the conditions the change is about: PASS / FAIL, or JUDGE when the program must not decide.
"No FAIL that is not expected" is checked for every variant.
Usage: test_program_proofs.py            all variants, then the Judge images; writes technical_tests_program_proofs.json
       test_program_proofs.py a b c      only these variants, nothing is written
"""
import json
import os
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
U = "* 1.3vmin"
gt = (CASE / "ground_truth.html").read_text(encoding="utf-8")
only = lambda ids, value: {k: value for i in ids.split() for k in IDS if k == i or k.startswith(i + ".")}


def css(extra, body=""):
    assert gt.count("<body>") == 1 and gt.count("</head>") == 1
    return gt.replace("</head>", "<style>" + extra.replace("u)", " * 1.3vmin)") + "</style></head>").replace("<body>", "<body>" + body)


def swap(*pairs, base=gt):
    for old, new in pairs:
        assert base.count(old) >= 1, old
        base = base.replace(old, new)
    return base


def rebuilt():
    """The same scene drawn by hand in units of 1.3vmin; x from the middle, y upwards from the foot of the walls."""
    o, deep, lit, glass, cream = [], "#f3a01f", "#ffb02e", "#505050", "#fff4d2"

    def rect(x, y, w, h, fill, extra=""):
        o.append('<rect x="%.3f" y="%.3f" width="%.3f" height="%.3f" fill="%s" %s/>' % (x, -y - h, w, h, fill, extra))

    def poly(points, fill, extra=""):
        o.append('<polygon points="%s" fill="%s" %s/>' % (" ".join("%.3f,%.3f" % (x, -y) for x, y in points), fill, extra))

    def window(x, y, w, h, t, nx, ny, frame=cream, pane=glass, bar=None):
        rect(x, y, w, h, frame)
        b = bar or t / 2
        pw, ph = (w - 2 * t - (nx - 1) * b) / nx, (h - 2 * t - (ny - 1) * b) / ny
        for i in range(nx):
            for j in range(ny):
                rect(x + t + i * (pw + b), y + t + j * (ph + b), pw, ph, pane)
    # roof, chimneys, wall
    poly([(-31, 19), (-27, 25), (27, 25), (31, 19)], "#565656")
    for x in (-19, -6.2, 6.2, 19):
        rect(x - 1, 25, 2, 2.6, "#707070"), rect(x - 1.3, 25, 2.6, .5, "#565656"), rect(x - 1.3, 27.1, 2.6, .5, "#808080")
    rect(-27.5, 0, 55, 19, lit)
    rect(-27.5, 18.9, 55, .7, "#ffffff"), rect(-27.5, 18.4, 55, .5, "#ffd896")
    for y in (7.1, 14.4):
        rect(-27.5, y, 55, .7, deep)
    for s in (-1, 1):
        for x in (13.6, 19, 24.4):
            for y in (1.2, 8.5):
                window(s * x - 1.25, y, 2.5, 5, .5, 2, 2)
        window(s * 7.1 - 1.25, 8.5, 2.5, 5, .5, 2, 2), window(s * 7.1 - 1.25, 1.2, 2.5, 5, .5, 2, 2)
        for x in (13.6, 24.4, 7.6):
            window(s * x - .8, 15.7, 1.5, 1.95, .22, 2, 2, "#ffe9b0", "#6b5c42", .2)
    o.append('<path d="M-2,-8.5 V-15.4 A2,2 0 0 1 2,-15.4 V-8.5Z" fill="%s"/>' % cream)
    o.append('<clipPath id="a"><path d="M-1.5,-9 V-15.4 A1.5,1.5 0 0 1 1.5,-15.4 V-9Z"/></clipPath><g clip-path="url(#a)">')
    for i in range(2):
        for j in range(4):
            rect(-1.5 + i * 1.62, 9 + j * 2.03, 1.38, 1.8, glass)
    o.append("</g>")
    # shadows: only on the wall
    o.append('<clipPath id="w"><rect x="-27.5" y="-18.4" width="55" height="18.4"/></clipPath><g clip-path="url(#w)" fill="#000" fill-opacity=".16">')
    poly([(-29, 0), (-7, 22), (15.5, 22), (-6.5, 0)], "#000"), poly([(6, 0), (28, 22), (40, 22), (40, 0)], "#000")
    o.append("</g>")
    # dormers with their windows
    for s in (-1, 1):
        x = s * 19
        poly([(x - 3, 21.2), (x, 24.4), (x + 3, 21.2)], "#737373"), poly([(x - 2.5, 14.9), (x - 2.5, 21.2), (x, 23.9), (x + 2.5, 21.2), (x + 2.5, 14.9)], lit)
        window(x - 1.25, 15.8, 2.5, 5, .5, 2, 2)
    # door
    o.append('<path d="M-2.75,0 V-3.7 A2.75,2.75 0 0 1 2.75,-3.7 V0Z" fill="#fff"/><path d="M-2.3,0 V-3.7 A2.3,2.3 0 0 1 2.3,-3.7 V0Z" fill="#ffe59c"/>')
    rect(-.06, 0, .12, 6, "#505050")
    o.append('<circle cx="-1.1" cy="-3" r=".25" fill="#505050"/><circle cx="1.1" cy="-3" r=".25" fill="#505050"/>')
    # small tower, flag
    rect(-2.5, 24, 5, 6.6, "#ffd250"), rect(-3, 30.4, 6, .5, "#ffffff"), rect(-3, 30.1, 6, .3, "#fff", 'fill-opacity=".5"')
    poly([(-2.5, 30.9), (0, 33), (2.5, 30.9)], "#525252"), rect(-.07, 32.9, .14, 2.1, "#525252"), rect(.07, 34, 2, 1, "#fb0505")
    window(-.8, 27.4, 1.5, 1.95, .22, 2, 2, "#ffeeb4", "#6b6147", .2)
    # columns, beam, pediment, clock
    for x in (-11.9, -4.75, 2.25, 9.4):
        rect(x, 0, 2.5, 19, "#fff0d8"), rect(x, 0, 1, 19, "#fce0b8")
        o.append('<path d="M%.2f,-1.5 h2.2 a.9,.9 0 0 1 .9,.9 V0 h-4 v-.6 a.9,.9 0 0 1 .9,-.9Z" fill="#fff"/>' % (x + .15))
        rect(x - .75, 0, 4, .5, "#e4e4e4")
        o.append('<path d="M%.2f,-19.9 h4 v.6 a.9,.9 0 0 1 -.9,.9 h-2.2 a.9,.9 0 0 1 -.9,-.9Z" fill="#fff"/>' % (x - .75))
    rect(-12.8, 19.5, 25.6, .5, "#e4e4e4")
    poly([(-12, 20), (0, 27), (12, 20)], "#ffffff"), poly([(-10, 20.5), (0, 26.4), (10, 20.5)], "#ffc21c"), poly([(-8, 20.5), (0, 25.3), (8, 20.5)], "#ffd154")
    o.append('<circle cx="0" cy="-22.9" r="1.5" fill="#505050"/><circle cx="0" cy="-22.9" r="1.25" fill="#fff"/>')
    for t in (105, 225):
        o.append('<rect x="-.12" y="-23.9" width=".24" height="1" fill="#505050" transform="rotate(%d 0 -22.9)"/>' % t)
    # end towers
    for s in (-1, 1):
        x = s * 31.5
        rect(x - 4.5, 0, 9, 22, "#fdc24c"), rect(x - 4.5, 21.5, 9, .5, deep), rect(x - 4.5, 7.1, 9, .7, deep), rect(x - 4.5, 14.4, 9, .7, deep)
        poly([(x - 5, 22), (x, 27), (x + 5, 22)], "#707070"), poly([(x - .25, 26.7), (x, 28.2), (x + .25, 26.7)], "#707070")
        window(x - .75, 23, 1.5, 1.95, .22, 2, 2, "#e4dcbe", "#4e4e4e", .2)
        for y in (1.4, 8.6, 15.9):
            for k in range(6):
                o.extend('<circle cx="%.2f" cy="%.2f" r=".22" fill="%s"/>' % (x + e * 2.6, -(y + .3 + k * .88), cream) for e in (-1, 1))
            window(x - 2.5, y, 5, 5, .45, 4, 4, bar=.12)
            rect(x - .2, y, .4, 5, cream), rect(x - 2.5, y + 2.3, 5, .4, cream)
    # ground and trees
    rect(-150, -1.6, 300, 1.6, "#a8b22e"), rect(-150, -4, 300, 2.4, "#525252"), rect(-2.4, -1.7, 4.8, 1.7, "#525252")
    for x, back, left, right in ((-7.1, "#33994f", "#1b4a28", "#27703c"), (11.8, "#1b4a28", "#316a4c", "#5caa62")):
        rect(x - .4, -1, .8, 3, "#533c37")
        for dx, y, c in ((0, 5.5, back), (-1.15, 3, left), (1.15, 3, right)):
            o.append('<circle cx="%.2f" cy="%.2f" r="2.45" fill="%s"/>' % (x + dx, -y, c))
    return ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;height:100%%;background:#7fcfc2;overflow:hidden}'
            'svg{position:absolute;bottom:0;left:50%%;transform:translateX(-50%%);width:calc(300*1.3vmin);height:calc(44*1.3vmin)}</style></head><body>'
            '<svg viewBox="-150 -40 300 44">%s</svg></body></html>') % "".join(o)


FIRST_TREE, LAST_TREE = ".ground .tree.tree1", ".ground .tree.tree2"
WALL = "SR-04 SR-05 SR-06 SR-13"
cases = {
    "gt": (gt, ALL, True),
    "rebuilt": (rebuilt(), {**ALL, "SR-06.C5": "PASS"}, True),
    # page and ground
    "white_sky": (css("body{background:#fff}"), {"SR-01.C1": "FAIL"}),
    "other_blue_sky": (css("body{background:#6cb4e8}"), {"SR-01.C1": "JUDGE"}),
    "gradient_sky": (css("body{background:linear-gradient(#80cec1,#d6f2ec)}"), {"SR-01.C2": "JUDGE"}),
    "clouds": (css(".c{position:absolute;left:200px;top:120px;width:160px;height:50px;border-radius:30px;background:#fff}", '<div class="c"></div>'), {"SR-01.C2": "JUDGE", "SR-01.C3": "JUDGE"}),
    "title": (css("h1{position:absolute;top:40px;left:0;right:0;text-align:center;font:700 40px Arial}", "<h1>Our School</h1>"), {"SR-01.C3": "JUDGE"}),
    "scrolls": (css("body{height:130vh;justify-content:flex-start}"), {"SR-01.C4": "FAIL"}, True),
    "hidden_overflow": (css("html{overflow:hidden}body{overflow:hidden}.x{position:absolute;left:0;top:0;width:3000px;height:2000px}", '<div class="x"></div>'), {"SR-01.C4": "PASS", "SR-14.C4": "PASS"}, True),
    "large_lawn": (css(".ground{height:calc(16u);background:linear-gradient(#aab32c 80%,#545454 80%)}"), {"SR-02.C1": "FAIL", "SR-02.C5": "FAIL"}),
    "no_grass": (css(".ground{background:#545454}"), {"SR-02.C1": "JUDGE", "SR-02.C2": "JUDGE"}),
    "short_lawn": (css(".ground{background:linear-gradient(#aab32c 40%,transparent 40%) 50% 0/80vmin 100% no-repeat,linear-gradient(#80cec1 40%,#545454 40%)}"), {"SR-02.C1": "JUDGE"}),
    "green_grass": (css(".ground{background:linear-gradient(#1f8f3a 40%,#545454 40%)}"), {"SR-02.C2": "FAIL"}),
    "black_road": (css(".ground{background:linear-gradient(#aab32c 40%,#0a0a0a 40%)}.ground .path{background:#0a0a0a}"), {"SR-02.C4": "FAIL"}),
    "road_marks": (css(".ground:after{content:'';position:absolute;left:0;right:0;bottom:calc(1u);height:calc(.2u);background:repeating-linear-gradient(90deg,#fff 0 30px,transparent 30px 60px)}"), {"SR-01.C3": "JUDGE", "SR-02.C3": "JUDGE"}),
    "no_path": (css(".ground .path{display:none}"), {"SR-02.C7": "JUDGE", "SR-02.C8": "JUDGE", "SR-02.C9": "JUDGE"}),
    "path_aside": (css(".ground .path{transform:translateX(calc(8u))}"), {"SR-02.C7": "JUDGE"}),
    "wide_path": (css(".ground .path{width:calc(11u)}"), {"SR-02.C8": "FAIL"}),
    "light_path": (css(".ground .path{background:#999}"), {"SR-02.C9": "JUDGE"}),
    # trees
    "one_tree": (css(LAST_TREE + "{display:none}"), {**only("SR-03", "JUDGE"), "SR-13.C8": "JUDGE"}),
    "left_tree_far": (css(FIRST_TREE + "{left:calc(50% - 26u)}"), {"SR-03.C2": "FAIL"}),
    "trees_mirrored": (css(LAST_TREE + "{left:calc(50% + 4u)}"), {"SR-03.C3": "JUDGE"}),
    "right_tree_far": (css(LAST_TREE + "{left:calc(50% + 22u)}"), {"SR-03.C3": "FAIL"}),
    "big_right_tree": (css(LAST_TREE + "{--tree-size:calc(9u);top:calc(-14u)}"), {"SR-03.C4": "FAIL"}),
    "low_trees": (css(FIRST_TREE + "," + LAST_TREE + "{--tree-size:calc(3u);top:calc(-4u)}"), {"SR-03.C5": "FAIL", "SR-03.C4": "PASS"}),
    "no_trunk": (css(".ground .tree .trunk{background:none}"), {"SR-03.C1": "JUDGE", "SR-03.C6": "JUDGE", "SR-03.C7": "JUDGE"}),
    "yellow_trunk": (css(".ground .tree .trunk{background:#e8c87a}"), {"SR-03.C7": "JUDGE"}),
    "left_disc_in_front": (css(FIRST_TREE + " .mid{z-index:9}"), {**only("SR-03.C10 SR-03.C13 SR-03.C14 SR-03.C15", "JUDGE"), "SR-03.C2": "PASS"}),
    "one_disc_each": (css(".ground .tree .top,.ground .tree .mid{display:none}"), only("SR-03.C10 SR-03.C13 SR-03.C14 SR-03.C15 SR-03.C16 SR-03.C17", "JUDGE")),
    "flat_discs": (css(".ground .tree .treeBody div{transform:scaleY(.75)}"), {"SR-03.C10": "JUDGE"}),
    "trees_swapped_colours": (swap((".ground .tree.tree1", ".ground .tree.treeX"), (".ground .tree.tree2", ".ground .tree.tree1"), (".ground .tree.treeX", ".ground .tree.tree2"),
                                    ("left: calc(50% - 10 * 1.3vmin);\n}\n.ground .tree.tree2 .top", "left: calc(50% + 9 * 1.3vmin);\n}\n.ground .tree.tree2 .top"),
                                    ("left: calc(50% + 9 * 1.3vmin);\n}\n.ground .tree.tree1 .top", "left: calc(50% - 10 * 1.3vmin);\n}\n.ground .tree.tree1 .top")),
                              {"SR-03.C13": "JUDGE", "SR-03.C14": "JUDGE", "SR-03.C15": "JUDGE", "SR-03.C16": "JUDGE", "SR-03.C17": "JUDGE", "SR-03.C10": "PASS"}),
    # roof and walls
    "red_roof": (css(".roof{border-bottom-color:#b03a2e}"), {"SR-04.C3": "JUDGE"}),
    "flat_roof": (css(".roof{border-bottom-width:calc(1.4u)}"), {"SR-04.C2": "FAIL"}),
    "three_chimneys": (css(".roof .chimney2{display:none}"), {"SR-04.C5": "FAIL", "SR-04.C6": "JUDGE"}),
    "one_big_chimney": (css(".roof .chimney4{width:calc(3u)}"), {"SR-04.C5": "PASS", "SR-04.C6": "JUDGE"}),
    "chimney_shifted": (css(".roof .chimney1{left:calc(13.5u)}"), {"SR-04.C9": "FAIL", "SR-04.C5": "PASS"}),
    "plain_chimneys": (css(".roof .chimney:before,.roof .chimney:after{display:none}"), only("SR-04.C10 SR-04.C12", "JUDGE")),
    "brick_chimneys": (css(".roof .chimney{background:#a5523b}"), {"SR-04.C11": "JUDGE"}),
    "no_eave": (css(".base:before{display:none}"), {"SR-05.C1": "JUDGE", "SR-05.C2": "JUDGE"}),
    "eave_one_tone": (css(".base:before{background:#fff}"), {"SR-05.C2": "JUDGE"}),
    "brick_wall": (css(".base .section{background:#b5533c}"), {"SR-05.C3": "JUDGE"}),
    "one_floor_line": (css(".base .section .floor3:before{display:none}"), {"SR-05.C4": "JUDGE", "SR-05.C6": "JUDGE", "SR-07.C8": "PASS"}),
    "equal_floors": (css(".base .section .floor1{height:calc(7.2u)}.base .section .floor2{height:calc(5.9u)}.base .section .floor3{height:calc(5.9u)}"), {"SR-05.C6": "FAIL", "SR-07.C9": "FAIL"}),
    "dormers_aside": (css(".section1 .miniTower,.section1 .floor1 .window{transform:translateX(calc(-4u))}.section3 .miniTower,.section3 .floor1 .window{transform:translateX(calc(4u))}"), {"SR-05.C7": "FAIL", "SR-06.C6": "FAIL"}),
    "white_dormers": (css(".base .miniTower{background:#fff}"), {"SR-05.C9": "JUDGE"}),
    "no_dormer_cover": (css(".base .miniTower:after{display:none}"), only("SR-05.C11 SR-05.C12", "JUDGE")),
    # windows
    "square_windows": (css(".base .section .floor .window{height:calc(3u);width:calc(2.8u)}"), {"SR-06.C7": "FAIL"}),
    "one_wide_window": (css(".section1 .floor2 .window:nth-child(1){width:calc(3.9u)!important}"), {"SR-06.C3": "FAIL", "SR-06.C1": "PASS"}),
    "windows_two_each": (css(".base .section1 .floor2 .window:nth-child(2),.base .section3 .floor2 .window:nth-child(2){visibility:hidden}"), {"SR-06.C1": "JUDGE", "SR-06.C4": "JUDGE"}),
    "floor_shifted": (css(".base .section .floor2 .window{transform:translateX(calc(1.6u))}"), {"SR-06.C5": "JUDGE", "SR-06.C1": "JUDGE"}),
    "blue_glass": (css(".base .section .floor .window{background:#3a7bd5}"), {"SR-06.C9": "JUDGE"}),
    "dark_frames": (css(".base .section .floor .window{border-color:#5a3a1a}"), {"SR-06.C8": "JUDGE"}),
    "no_small_windows": (css(".base .section .windowSmall{visibility:hidden}"), only("SR-06.C11 SR-06.C12 SR-06.C13", "JUDGE")),
    "large_small_windows": (css(".base .section .windowSmall{height:calc(3.4u);width:calc(2.4u);bottom:calc(.3u)}"), {"SR-06.C13": "JUDGE"}),
    # end towers
    "one_tower": (css(".tower.tower2{display:none}"), only("SR-07 SR-08", "JUDGE")),
    "wide_towers": (css(".tower{width:calc(17u)}.tower .towerRoof{border-left-width:calc(9u);border-right-width:calc(9u)}"), {"SR-07.C4": "FAIL"}),
    "low_towers": (css(".tower{height:calc(19u)}"), {"SR-07.C5": "FAIL", "SR-07.C9": "FAIL", "SR-08.C3": "FAIL"}),
    "high_towers": (css(".tower{height:calc(32u)}"), {"SR-07.C5": "FAIL", "SR-07.C9": "FAIL", "SR-09.C3": "FAIL"}),
    "tower_same_colour": (css(".tower{background:#ffb32a}"), {"SR-07.C6": "JUDGE"}),
    "tower_lines_off": (css(".towerBase .floor2:before,.towerBase .floor3:before{top:calc(-3.4u)}"), {"SR-07.C9": "FAIL"}),
    "dark_tower_roof": (css(".tower .towerRoof{border-bottom-color:#545454}"), {"SR-07.C11": "JUDGE"}),
    "narrow_big_windows": (css(".towerBase .towerWindow{width:calc(3u);left:calc(3u)}"), {"SR-08.C3": "FAIL", "SR-08.C4": "FAIL"}),
    "big_windows_aside": (css(".towerBase .towerWindow{left:calc(.2u)}.towerBase .towerWindow:before{display:none}"), {"SR-08.C2": "JUDGE", "SR-08.C8": "JUDGE"}),
    "four_panes": (css(".towerBase .towerWindow .window span{border:none!important}.towerBase .towerWindow .window span:before{display:none}"), {"SR-08.C5": "FAIL"}),
    "no_dots": (css(".towerBase .towerWindow:before{display:none}"), {"SR-08.C8": "JUDGE", "SR-08.C5": "PASS"}),
    # small tower and flag
    "small_tower_aside": (css(".front .mainTower{left:calc(50% - 9.5u)}"), {"SR-09.C1": "JUDGE"}),
    "no_small_tower": (css(".front .mainTower{display:none}"), only("SR-09", "JUDGE")),
    "low_small_tower": (css(".front .mainTower{top:calc(9.3u)}"), {"SR-09.C3": "JUDGE"}),
    "dark_small_tower": (css(".front .mainTower{background:#e08e0b}"), {"SR-09.C4": "FAIL"}),
    "wide_small_tower": (css(".front .mainTower{width:calc(9u);left:calc(50% - 4.5u)}"), {"SR-09.C5": "FAIL", "SR-09.C12": "JUDGE"}),
    "strip_flush": (css(".front .mainTower:before{left:0;width:100%}"), {"SR-09.C7": "FAIL", "SR-09.C6": "PASS"}),
    "steep_small_roof": (css(".front .towerRoof{border-bottom-width:calc(7u);top:calc(-7u + 1px)}"), {"SR-09.C9": "FAIL"}),
    "flag_left": (css(".front .towerRoof .flag{left:calc(-2.1u)}"), {"SR-09.C14": "JUDGE"}),
    "flag_low": (css(".front .towerRoof .flag{top:calc(-1.1u)}"), {"SR-09.C14": "JUDGE"}),
    "orange_flag": (css(".front .towerRoof .flag{background:#ff7a00}"), {"SR-09.C15": "JUDGE"}),
    "square_flag": (css(".front .towerRoof .flag{width:calc(1u)}"), {"SR-09.C16": "JUDGE"}),
    "pennant": (css(".front .towerRoof .flag{clip-path:polygon(0 0,100% 50%,0 100%)}"), {"SR-09.C16": "JUDGE"}),
    # portico
    "steep_pediment": (css(".front .mainTower{display:none}.front .triangle{transform:scaleY(1.9);transform-origin:0 calc(6.5u)}"), {"SR-10.C4": "FAIL"}),
    "low_pediment": (css(".front .triangle{top:calc(12u)}"), {"SR-10.C5": "JUDGE", "SR-10.C6": "FAIL"}),
    "no_white_edge": (css(".front .triangle .tr1{border-bottom-color:#ffc319}"), {"SR-10.C7": "JUDGE"}),
    "one_yellow": (css(".front .triangle .tr3{display:none}"), {"SR-10.C8": "JUDGE"}),
    "dark_inside": (css(".front .triangle .tr2{border-bottom-color:#ffd04c}.front .triangle .tr3{border-bottom-color:#ffc319}"), {"SR-10.C8": "JUDGE"}),
    "clock_aside": (css(".front .triangle .clock{left:calc(5u)}"), {"SR-10.C10": "JUDGE"}),
    "oval_clock": (css(".front .triangle .clock{width:calc(4u);left:calc(8u)}"), {"SR-10.C11": "JUDGE"}),
    "yellow_clock": (css(".front .triangle .clock{background:#ffe9a0}"), {"SR-10.C11": "JUDGE"}),
    "small_clock": (css(".front .triangle .clock{transform:scale(.5)}"), {"SR-10.C13": "FAIL"}),
    "ten_past_ten": (css(".front .triangle .clock .clockHand1{transform:rotate(-30deg)}.front .triangle .clock .clockHand2{transform:rotate(-150deg)}"), {"SR-10.C17": "FAIL"}),
    "three_oclock_sharp": (css(".front .triangle .clock .clockHand1{transform:rotate(-2deg)}"), {"SR-10.C17": "JUDGE"}),
    "short_hand": (css(".front .triangle .clock .clockHand1{width:calc(.55u)}"), {"SR-10.C16": "JUDGE"}),
    "one_hand": (css(".front .triangle .clock .clockHand2{display:none}"), only("SR-10.C16 SR-10.C17", "JUDGE")),
    "no_beam": (css(".columns:before{display:none}"), only("SR-11.C1 SR-11.C2 SR-11.C6", "JUDGE")),
    "three_columns": (css(".columns .column:nth-child(2){display:none}"), {"SR-11.C3": "FAIL"}),
    "uneven_columns": (css(".columns .column:nth-child(2){transform:translateX(calc(-1.7u))}"), {"SR-11.C5": "FAIL"}),
    "one_colour_columns": (css(".columns .column{background:#fff0d7}"), only("SR-11.C9 SR-11.C10", "JUDGE")),
    "mirrored_columns": (css(".columns .column{background:linear-gradient(90deg,#fff0d7 60%,#fde1b7 60%)}"), {"SR-11.C9": "JUDGE", "SR-11.C10": "FAIL"}),
    "mostly_dark_columns": (css(".columns .column{background:linear-gradient(90deg,#fde1b7 72%,#fff0d7 72%)}"), {"SR-11.C10": "FAIL", "SR-11.C9": "PASS"}),
    "narrow_capitals": (css(".columns .column .top,.columns .column .bottom,.columns .column .top:before,.columns .column .bottom:before{width:calc(2.5u)}.columns .column .top,.columns .column .bottom{left:0}"), {"SR-11.C12": "JUDGE", "SR-11.C13": "FAIL"}),
    "cream_capitals": (css(".columns .column .top{background:#f3deb0}"), {"SR-11.C14": "JUDGE"}),
    "plain_bases": (css(".columns .column .bottom:before{background:#fff}"), {"SR-11.C17": "JUDGE"}),
    # arched window and door
    "arched_low": (css(".base .section.section2 .centerWindow{top:calc(1.6u);height:calc(6.4u)}"), {"SR-12.C2": "JUDGE"}),
    "arched_short": (css(".base .section.section2 .centerWindow{height:calc(5.4u);top:calc(-2u)}"), {"SR-12.C5": "FAIL", "SR-12.C3": "JUDGE"}),
    "arched_no_bars": (css(".base .section.section2 .centerWindow span{display:none}"), {"SR-12.C6": "FAIL", "SR-12.C1": "PASS"}),
    "brown_door": (css(".base .section.section2 .doors:after{background:#7a4a22}"), {"SR-12.C10": "JUDGE"}),
    "low_door": (css(".base .section.section2 .doors{height:calc(3.4u);top:calc(1.9u)}.base .section.section2 .doors:after{height:calc(3.4u)}.base .section.section2 .doors:before{height:calc(3.9u)}"), {"SR-12.C9": "JUDGE"}),
    "no_door_line": (css(".base .section.section2 .doors span{width:0}"), {"SR-12.C11": "JUDGE"}),
    "one_knob": (css(".base .section.section2 .doors span:after{display:none}"), {"SR-12.C12": "JUDGE"}),
    "low_knobs": (css(".base .section.section2 .doors span:after,.base .section.section2 .doors span:before{top:calc(5u)}"), {"SR-12.C13": "FAIL"}),
    "no_door_edge": (css(".base .section.section2 .doors:before{display:none}"), {"SR-12.C14": "JUDGE"}),
    # shadows
    "no_shadows": (css(".shadowWrapper{display:none}"), only("SR-13", "JUDGE")),
    "one_shadow": (css(".shadowWrapper .shadow1{display:none}"), only("SR-13", "JUDGE")),
    "shadows_other_way": (css(".shadowWrapper{transform:scaleX(-1)}"), {"SR-13.C3": "JUDGE", "SR-13.C7": "JUDGE", "SR-13.C8": "JUDGE", "SR-13.C9": "JUDGE"}),
    "faint_shadows": (css(".shadowWrapper div{background:rgba(0,0,0,.03)!important}"), {"SR-13.C5": "JUDGE"}),
    "grey_shadows": (css(".shadowWrapper div{background:rgba(90,90,90,.75)!important}"), {"SR-13.C5": "JUDGE"}),
    "shadows_shifted": (css(".shadowWrapper{left:0}.shadowWrapper div{margin-right:calc(-7u)}"), {"SR-13.C7": "JUDGE", "SR-13.C8": "JUDGE"}),
    "narrow_first": (css(".shadowWrapper .shadow2{height:calc(4u);top:calc(6u);right:calc(-7.2u)}"), {"SR-13.C6": "JUDGE", "SR-13.C10": "PASS"}),
    "narrow_second": (css(".shadowWrapper .shadow1{clip-path:inset(0 0 calc(22u) 0)}"), {"SR-13.C10": "JUDGE"}),
    # whole page
    "left_aligned": (css("body{align-items:flex-start}"), {"SR-14.C4": "JUDGE"}),
    "in_the_middle": (css("body{justify-content:flex-start}.ground{margin-bottom:auto}body:after{content:''}"), {"SR-14.C5": "JUDGE"}),
    "small_building": (swap(("1.3vmin", ".85vmin")), {"SR-14.C7": "FAIL", "SR-14.C9": "PASS"}),
    "fixed_size": (swap(("1.3vmin", "11.7px")), {"SR-14.C9": "FAIL", "SR-14.C7": "PASS"}),
    "stretched": (css(".body{transform:scaleX(calc(1))}@media(min-width:1800px){.body{transform:scaleX(1.35)}}"), {"SR-14.C9": "FAIL", "SR-14.C10": "JUDGE"}),
    "fixed_trees": (css(FIRST_TREE + "," + LAST_TREE + "{--tree-size:70.2px;top:-105px}"), {"SR-14.C9": "JUDGE", "SR-14.C10": "JUDGE"}),
    "windows_misplaced": (css("@media(min-width:1800px){.base .section .floor .window{transform:translateX(12px)}}"), {"SR-14.C10": "JUDGE"}),
    # movement
    "waving_flag": (css("@keyframes w{50%{transform:skewY(12deg)}}.front .towerRoof .flag{animation:w 1.3s infinite}"), {"DR-01.C1": "FAIL", "DR-01.C2": "JUDGE"}, True),
    "tree_hover": (css(LAST_TREE + ":hover{transform:scale(1.05)}"), {"DR-01.C1": "PASS", "DR-01.C2": "FAIL"}, True),
    "door_click": (gt.replace("</body>", "<script>document.querySelector('.columns').onclick=()=>document.querySelector('.doors').style.opacity=.3</script></body>"), {"DR-01.C2": "FAIL"}, True),
    "nothing_drawn": (css(".body,.ground{display:none}"), {k: "JUDGE" for k in IDS if not k.startswith(("SR-01", "DR-01"))}),
}


def probe(name):
    html_text, _, *full = cases[name]
    work = Path(tempfile.mkdtemp(prefix="c263t_"))
    (work / "s.html").write_text(html_text, encoding="utf-8")
    (work / "req.json").write_text(json.dumps({"html": str(work / "s.html"), "viewports": proofs.VIEWPORTS, "skip": [] if full else ["dynamic", "scroll"]}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(HERE / "case_page_facts.py"), str(work / "req.json"), str(work / "f.json")], check=True, timeout=240)
    facts = json.loads((work / "f.json").read_text(encoding="utf-8"))
    return {eid: proofs.decide_row(eid, facts) for eid in IDS if full or not eid.startswith(("DR-", "SR-01.C4"))}, facts


def run(names):
    report, ok = {}, True
    with ThreadPoolExecutor(int(os.environ.get("WORKERS", 0)) or (os.cpu_count() or 4) + 1) as pool:
        for name, (decided, facts) in zip(names, pool.map(probe, names)):
            expected = cases[name][1]
            got = {eid: (r[0] if r else "JUDGE") for eid, r in decided.items()}
            wrong = {k: (got[k], v) for k, v in expected.items() if k in got and got[k] != v}
            extra = {k: decided[k][1:] for k in got if got[k] == "FAIL" and expected.get(k) != "FAIL"}
            ok &= not wrong and not extra
            report[name] = {"verdicts": {v: [k for k in got if got[k] == v] for v in ("PASS", "FAIL", "JUDGE")}, "expected": expected, "match": not wrong and not extra,
                            "reader_errors": facts["viewports"]["wide"]["picture"].get("errors")}
            report[name]["scroll"] = {k: [v["max_scroll"], v["wheel_changed"], v["moving"]] for k, v in facts["viewports"].items()}
            print("ok      " if not wrong and not extra else "MISMATCH", name, wrong or "", "| unexpected FAIL: " + str(extra) if extra else "",
                  "| to the Judge:", sum(v == "JUDGE" for v in got.values()), flush=True)
    return report, ok


def judge_images_check():
    """What one Judge request really gets: the page image, and the enlarged views only where a requirement needs them."""
    import build_light_plan
    import judge_images
    from PIL import Image
    from playwright.sync_api import sync_playwright
    import swiftshader_launch
    swiftshader_launch.install()
    from scripts.eval_rules_generation.runtime import light_judge as legacy
    from scripts.eval_rules_generation.runtime.common import sha
    keys, work, out, ok = build_light_plan.RUNTIME_KEYS, Path(tempfile.mkdtemp(prefix="c263v_")), {}, True
    names = ("gt", "hidden_overflow", "small_building", "nothing_drawn")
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
        for eid in ("SR-01.C3", "SR-04.C1", "SR-08.C6", "SR-10.C3", "SR-13.C2"):
            request = {"evidence_id": eid, "samples": [{"sample_id": "s", "state_templates": ["wide"], "asset_ids": ["doc"]}],
                       "assets": [{"asset_id": "doc", "kind": "document_context", "path": name + ".png", "sha256": sha(work / (name + ".png"))}]}
            judge_images.image_sources(request, work, {**keys, "light_asset_directory": str(work / "crops")})
            by_id = {a["asset_id"]: a for a in request["assets"]}
            sent[eid] = [by_id[a] for a in request["samples"][0]["asset_ids"]]
        kinds = {k: [a["kind"] for a in v] for k, v in sent.items()}
        size = Image.open(legacy._source_path(sent["SR-01.C3"][0], work)).size
        views = {a["kind"]: a for v in sent.values() for a in v if a["kind"].endswith("_view")}
        good = size == (1280, 900) and kinds["SR-01.C3"] == ["document_context"] and all(kinds[k] == ["document_context", *(n + "_view" for n in judge_images.VIEWS[k[:5]])] for k in kinds if k != "SR-01.C3")
        response, _ = judge_images.render()
        good = good and (response["found_by"].startswith("fixed") == (name == "nothing_drawn")) and all(a["width"] * a["height"] <= 3_300_000 for a in views.values())
        ok &= good
        out[name] = {"page_image": size, "views": {k: [a["width"], a["height"], a["crop_box_css_px"]] for k, a in views.items()}, "found_by": response["found_by"], "match": bool(good)}
    return out, ok


if __name__ == "__main__":
    picked = [n for n in cases if n in sys.argv[1:]]
    if picked:
        sys.exit(0 if run(picked)[1] else 1)
    images, fine = judge_images_check()
    print("Judge images", fine, images, flush=True)
    if sys.argv[1:] == ["images"]:
        sys.exit(0 if fine else 1)
    report, ok = run(list(cases))
    report = {"variants": report, "judge_images": images, "all_match": bool(ok and fine)}
    (HERE / "technical_tests_program_proofs.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("all_match", report["all_match"], len(cases), "variants")
    sys.exit(0 if report["all_match"] else 1)
