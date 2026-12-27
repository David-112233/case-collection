"""Independent count of what the GT picture shows at every crossing (case-259 GT self-check, no API).

Reads only pixels of a 4x capture at 1280x900: which strand is on top at each of the crossings, whether the strand below
is cut, how wide the space is, and how the cuts line up. Used as evidence in gt_self_check.py; not part of the release.
Running: python agent_judge_gt/gt_weave_check.py  -> prints the numbers
"""
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = 4


def capture():
    sys.path.insert(0, str(HERE.parents[5] / "scripts/case_tools/evaluation_common"))
    import swiftshader_launch
    swiftshader_launch.install()
    import numpy as np
    from PIL import Image
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=S)
        page.goto((HERE.parents[1] / "ground_truth.html").as_uri())
        page.wait_for_timeout(800)
        a = np.asarray(Image.open(io.BytesIO(page.screenshot(scale="device"))).convert("RGB")).astype(int)
        browser.close()
    return a


def measure():
    a = capture()
    light, black = a.min(2) > 150, a.max(2) < 40
    ground = ~light & (a[..., 2] > a[..., 0] + 40)
    # crossings: centre of the page square is (640,450), one every 30 px, 15 px off the centre lines
    xs, ys = [x for x in range(25, 1270, 30)], [y for y in range(15, 900, 30)]
    crossings, wrong, cuts, both, spaces, ends = 0, [], {}, 0, [], []
    peak = {"normal": [], "gap": []}
    for r, y in enumerate(ys):
        for c, x in enumerate(xs):
            cx, cy = x * S, y * S
            along = {"v": a[max(0, cy - 60):cy + 60, cx - 1:cx + 2], "h": a[cy - 1:cy + 2, max(0, cx - 60):cx + 60]}
            # black outline crossing the middle line on both sides = that strand runs on top, unbroken
            row, column = black[cy - 2:cy + 3, cx - 28:cx + 29].all(0), black[cy - 28:cy + 29, cx - 2:cx + 3].all(1)
            v_top, h_top = row[:28].any() and row[29:].any(), column[:28].any() and column[29:].any()
            crossings += 1
            if v_top == h_top:
                wrong.append((c, r, "top unclear"))
                continue
            top = "v" if v_top else "h"
            line = ground[cy, cx - 60:cx + 60] if top == "v" else ground[max(0, cy - 60):cy + 60, cx]
            cut = bool(line.any())
            middle = a[cy, cx].tolist()
            if (c + r) % 2 != (0 if top == "h" else 1):
                wrong.append((c, r, "not chessboard"))
            if cut:
                cuts[(c, r)] = "h" if top == "v" else "v"
                n = int(line.sum())
                spaces.append(n / 2 / S)
                peak["gap"].append(middle)
            else:
                peak["normal"].append(middle)
    todo, chain = [min(cuts)], set()
    while todo:
        k = todo.pop()
        if k in chain:
            continue
        chain.add(k)
        todo += [(k[0] + i, k[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (k[0] + i, k[1] + j) in cuts]
    row = {}
    for c, r in cuts:
        row.setdefault(r, []).append(c)
    px = lambda c: 25 + 30 * c
    return {"crossings": crossings, "unclear_or_not_chessboard": wrong, "cuts": len(cuts), "cut_horizontal": sum(v == "h" for v in cuts.values()),
            "cut_vertical": sum(v == "v" for v in cuts.values()), "cuts_in_one_chain": len(chain),
            "space_px": [round(min(spaces), 2), round(sum(spaces) / len(spaces), 2), round(max(spaces), 2)],
            "centre_colour_normal": [min(p[k] for p in peak["normal"]) for k in range(3)],
            "centre_colour_at_gaps": [max(p[k] for p in peak["gap"]) for k in range(3)],
            "outline_px_by_row": {15 + 30 * r: [px(min(v)), px(max(v))] for r, v in sorted(row.items())}}


if __name__ == "__main__":
    for key, value in measure().items():
        print(key, value)
