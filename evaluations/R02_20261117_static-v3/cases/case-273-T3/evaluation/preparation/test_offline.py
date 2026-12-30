"""Case-273 checks that need no browser and no API: python test_offline.py

- case_scene.py on pictures drawn here with PIL from known cameras: the ground's corners, every click point and the
  blank spots must land where the drawing has them; a page without a ground must not be taken for one.
- case_program_proofs.decide_row on recorded facts of GT (gt_facts_recorded.json, one probe run of 2026-12-28) and on
  edited copies: each edit must turn its row into FAIL or hand it to the Judge (None), and touch no other row.
The changed-page tests with real clicks are in test_program_proofs.py and do need a browser.
"""
import copy
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import case_program_proofs as proofs
import case_scene as cs

errors = []


def check(ok, text):
    if not ok:
        errors.append(text)


def known_camera(size, tilt, turn, focal, distance, shift=(0, 0)):
    a, b = math.radians(tilt), math.radians(turn)
    rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    rz = np.array([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1]])
    ground = np.array([[1, 0, 0], [0, -1, 0], [0, 0, 1.0]])          # u right, w up the page, z towards the viewer
    turned = rx @ rz @ ground
    turned[2] *= -1                                                   # depth grows away from the viewer
    t = -turned @ np.array([1.5, 1.5, 0]) + np.array([0, 0, distance])
    return focal, np.column_stack([turned, t]), (size[0] / 2 + shift[0], size[1] / 2 + shift[1])


def draw(size, cam, ground=True):
    image = Image.new("RGB", size)
    pen = ImageDraw.Draw(image)
    at = lambda *p: tuple(cs.project(cam, [p])[0][0])
    if ground:
        for k in range(4):
            pen.line([at(k, 0, 0), at(k, 3, 0)], fill=(136, 255, 102), width=3 if k in (1, 2) else 2)
            pen.line([at(0, k, 0), at(3, k, 0)], fill=(136, 255, 102), width=3 if k in (1, 2) else 2)
    for chest in cs.ORDER:
        outline = cs.hull(cs.project(cam, cs.closed_solid(chest))[0])
        pen.polygon([tuple(p) for p in outline], fill=(0, 0, 0), outline=(68, 0, 255))
    return np.asarray(image).astype(np.int16)


for name, size, args in (("like_gt", (1280, 900), (60, -60, 920, 4.6)), ("flatter_turned", (1280, 900), (66, -50, 1100, 5.6)),
                         ("small", (640, 450), (58, -62, 460, 4.6)), ("off_centre", (1280, 900), (60, -60, 800, 4.8, (-130, 60)))):
    cam = known_camera(size, *args)
    scene = cs.Scene(draw(size, cam))
    check(scene.facts["ok"], name + ": ground not found " + json.dumps(scene.facts))
    if not scene.facts["ok"]:
        continue
    truth = cs.project(cam, [(0, 0, 0), (3, 0, 0), (3, 3, 0), (0, 3, 0)])[0]
    off = np.abs(np.array(scene.facts["ground"]["corners"]) - truth).max(1)
    check(off[[0, 1, 3]].max() <= 4 and off[2] <= 8, name + ": corners off by " + str(off.round(1)))
    fills = {c: cs.fill(cs.hull(cs.project(cam, cs.closed_solid(c))[0]), scene.shape) for c in cs.CHESTS}
    depth = {c: cs.project(cam, [(*cs.centre(c), 0.2)])[1][0] for c in cs.CHESTS}
    for chest in cs.CHESTS:
        for part in ("body", "lid"):
            x, y = scene.points(chest, part)[0]
            top = min((c for c in cs.CHESTS if fills[c][int(y), int(x)]), key=depth.get, default=None)
            check(top == chest, "%s: %s point of %s falls on %s" % (name, part, chest, top))
    spot = scene.blank_ground()
    u, w = (lambda q: (q[0] / q[2], q[1] / q[2]))(np.linalg.inv(scene.H) @ np.array([*spot, 1]))
    check(0 < u < 3 and 0 < w < 3 and not any(f[int(spot[1]), int(spot[0])] for f in fills.values()), name + ": blank ground spot is not blank")
    x, y = scene.blank_background()
    check(not scene.content[int(y), int(x)], name + ": background spot is drawn on")
empty = cs.Scene(draw((1280, 900), known_camera((1280, 900), 60, -60, 920, 4.6), ground=False))
check(not empty.facts["ok"], "a page without a ground was taken for one")
check(len(empty.points(cs.NEAR, "body")) >= 1, "no fallback point without a ground")
check(not cs.Scene(np.zeros((900, 1280, 3), np.int16)).facts["ok"], "an empty page has a ground")

GT = json.loads((HERE / "gt_facts_recorded.json").read_text(encoding="utf-8"))
decide = lambda facts: {e: (o[0] if o else None) for e in sorted(proofs.PROGRAM_IDS) for o in [proofs.decide_row(e, facts)]}
base = decide(GT)
check(set(base.values()) == {"PASS"}, "GT: " + str({e: v for e, v in base.items() if v != "PASS"}))
F, J = "FAIL", None
wide = lambda f: f["viewports"]["wide"]["scene"]
SLOW = [[5, 9000, 9000], [110, 12000, 7000], [210, 15000, 4000], [310, 17948, 0], [1500, 17948, 0]]


def edit(path, value):
    def run(f):
        for key in path[:-1]:
            f = f[key]
        f[path[-1]] = value
    return run


EDITS = {
    "grey page": (edit(["viewports", "wide", "scene", "background"], [28, 28, 28]), {"SR-01.C1": F, "SR-04.C6": J}),
    "scrolls": (edit(["viewports", "wide", "scroll", "wheel"], [0, 200]), {"SR-01.C3": F}),
    "scrolls on phones only": (edit(["viewports", "narrow", "scroll", "wheel"], [0, 200]), {"SR-01.C3": J}),
    "same size near and far": (edit(["viewports", "wide", "scene", "near_to_far"], 1.1), {"SR-02.C2": F}),
    "near corner in the middle": (lambda f: wide(f)["ground"]["corners"][0].__setitem__(0, 590), {"SR-02.C4": F}),
    "edge to the viewer": (lambda f: wide(f)["ground"]["corners"][0].__setitem__(1, 455), {"SR-02.C3": F}),
    "to one side": (lambda f: wide(f).update(content_box=[6, 155, 850, 746]), {"SR-03.C1": F}),
    "at the top": (lambda f: wide(f).update(content_box=[174, 5, 1018, 596]), {"SR-03.C2": F}),
    "small": (lambda f: wide(f).update(content_box=[360, 252, 860, 602]), {"SR-03.C3": F, "SR-03.C4": F, "SR-03.C5": "ANY"}),
    "grows": (lambda f: f["viewports"]["xwide"]["scene"].update(content_box=[368, 157, 1465, 925]), {"SR-03.C4": F}),
    "cut on phones": (lambda f: f["viewports"]["narrow"]["scene"].update(content_box=[0, 90, 375, 667]), {"SR-03.C5": F}),
    "squeezed": (lambda f: f["viewports"]["narrow"]["scene"].update(content_box=[25, 60, 349, 600]), {"SR-03.C5": F}),
    "yellow ground": (edit(["detail", "ground_line_colours"], [[[255, 221, 0], 0.8]]), {"SR-04.C4": F}),
    "even lines": (edit(["detail", "inner_line_width", "median"], 0.011), {"SR-04.C5": F}),
    "filled cells": (edit(["viewports", "wide", "scene", "cell_tone"], {"samples": 4000, "median": 68, "p99": 68}), {"SR-04.C6": F}),
    "filled faces": (lambda f: f["detail"].update(face_tone=[[32, 48, 80]] * 2, chest_black_share=0.3), {"SR-06.C8": F}),
    "one shaded face": (lambda f: f["detail"].update(face_tone=[[30, 30, 30], [0, 0, 0]], chest_grey_share=0.2), {"SR-06.C8": J}),
    "blue body": (edit(["detail", "body", "line_colours"], [[[0, 136, 255], 0.9]]), {"SR-07.C2": F}),
    "violet lid": (edit(["detail", "lid", "line_colours"], [[[51, 0, 255], 0.9]]), {"SR-08.C5": F}),
    "one chest dead": (lambda f: f["dynamic"]["nine"]["steps"][4].update(changed=0), {"DR-01.C1": J, "DR-01.C6": J}),
    "all dead": (lambda f: [s.update(changed=0, elsewhere=0) for s in f["dynamic"]["nine"]["steps"]], {"DR-01.C1": F, "DR-01.C6": J}),
    "closes the others": (lambda f: f["dynamic"]["nine"]["steps"][3].update(elsewhere=7000), {"DR-01.C1": J, "DR-01.C6": J}),
    "raised lid dead": (lambda f: f["dynamic"]["spots"].update(to_closed=[0, 17948, 17948, 0, 17948], to_open=[17948, 0, 0, 17948, 0]), {"DR-01.C2": J}),
    "slow lid": (edit(["dynamic", "times", "open", "frames"], SLOW), {"DR-01.C3": F}),
    "closes by itself": (lambda f: f["dynamic"]["near"].update(changed_later=0, drift=17948), {"DR-01.C4": F, "DR-01.C5": J}),
    "closed again at once": (lambda f: f["dynamic"]["near"].update(changed=0, changed_later=0), {"DR-01.C4": F, "DR-01.C5": J, "DR-02.C4": J}),
    "never opened": (lambda f: f["dynamic"]["near"].update(changed=0, changed_later=0, clicks=[["open", "c20", [800, 562], 0]]), {"DR-01.C4": J, "DR-01.C5": J, "DR-02.C4": J}),
    "not restored": (edit(["dynamic", "near", "restored_diff"], 900), {"DR-01.C5": F}),
    "body moves": (edit(["dynamic", "near", "body_changed"], 1500), {"DR-02.C4": J}),
    "moves by itself": (lambda f: f["dynamic"]["idle"].update(closed=4000, open=4000), {"DR-05.C1": F, "DR-05.C2": J, "DR-05.C3": J, "DR-01.C3": J, "DR-01.C5": J}),
    "hover effect": (edit(["dynamic", "pointing", "lid"], 3000), {"DR-05.C2": F}),
    "ground opens": (edit(["dynamic", "blank", "ground"], 17948), {"DR-05.C3": F}),
    "no ground found": (lambda f: [v["scene"].update(ok=False) for v in f["viewports"].values()], {e: J for e in proofs.PROGRAM_IDS if e[:4] == "SR-0" and e[:5] != "SR-01"} | {"DR-01.C1": J, "DR-01.C6": J, "DR-02.C4": J, "DR-05.C3": J}),
    "a group did not run": (lambda f: f["dynamic"].pop("idle"), {"DR-01.C3": J, "DR-01.C5": J, "DR-05.C1": J, "DR-05.C2": J, "DR-05.C3": J}),
}
for name, (change, expected) in EDITS.items():
    facts = copy.deepcopy(GT)
    change(facts)
    got = decide(facts)
    for e in base:
        want = expected.get(e, "PASS")
        check(want == "ANY" or got[e] == want, "%s: %s is %s, expected %s" % (name, e, got[e], want))
print("%d checks failed" % len(errors) if errors else "all offline checks passed: 4 drawn scenes, 2 pages without a ground, %d edited fact sets" % len(EDITS))
print("\n".join(errors))
sys.exit(1 if errors else 0)
