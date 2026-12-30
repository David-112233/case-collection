"""Measures the case-269 GT for the self-check judged by the agent (no API).

measure_view() reads the native 4x view of the picture saved by the GitHub Actions run; it opens no browser. render() takes
a separate 10x picture and is only for the shared workflow (scripts/case_tools/actions_shots/), which runs this file; its
output is kept in gt_measurements_actions.json.

All numbers are CSS px inside the 300 px picture (x from its left edge, y from its top edge), read as runs of the flat
colours along rows and columns. gt_self_check.py quotes them; the ranges asserted here are the ones input.json states.
"""
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / "scripts/case_tools/evaluation_common"))
GT = Path(__file__).resolve().parents[2] / "ground_truth.html"
VIEWS = Path(__file__).resolve().parents[1] / "preparation/light_plan/future_crops"
NAMES = {(0, 0, 0): "black", (255, 255, 255): "white", (255, 0, 0): "red", (80, 80, 223): "far", (41, 41, 168): "mid", (17, 17, 78): "near"}


def render():
    import swiftshader_launch
    swiftshader_launch.install()
    from PIL import Image
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        page = browser.new_page(viewport={"width": 316, "height": 316}, device_scale_factor=10)
        page.goto(GT.as_uri())
        image = Image.open(io.BytesIO(page.screenshot(clip={"x": 8, "y": 8, "width": 300, "height": 300}))).convert("RGB")
        browser.close()
    return image, 10


def measure_view():
    from PIL import Image
    view, = VIEWS.glob("picture-*.png")
    image = Image.open(view).convert("RGB")
    assert image.size == (1296, 1280)              # 4x; the picture starts 48, 32 device px into the view
    return measure(image.crop((48, 32, 1248, 1232)), 4)


def measure(image, SCALE):
    px, size = image.load(), 300 * SCALE

    def runs(line, colour):
        """[start, end] of every run of the colour, in CSS px."""
        out, start = [], None
        for i, value in enumerate([*line, None]):
            on = value is not None and NAMES.get(value) == colour
            if on and start is None:
                start = i
            if not on and start is not None:
                if i - start > 1:
                    out.append([start / SCALE, i / SCALE])
                start = None
        return out
    row = lambda y, colour: runs([px[x, int(y * SCALE)] for x in range(size)], colour)
    column = lambda x, colour: runs([px[int(x * SCALE), y] for y in range(size)], colour)
    step = lambda crests: round((sum(crests[1]) - sum(crests[0])) / 2, 1)
    first = lambda colour, y0=0: next(y for y in range(int(y0 * SCALE), size) if any(NAMES.get(px[x, y]) == colour for x in range(0, size, 1))) / SCALE
    ship_left, ship_right = row(168.5, "black")[0][0], row(180, "black")[-1][1]
    length = ship_right - ship_left
    stacks, ports = row(145, "black"), [r for r in row(164.5, "black")]
    red_top, red_all = column(135, "red")[0], [column(x, "red")[0][1] - column(x, "red")[0][0] for x in (90, 220)]
    cabin = [row(152.5, "white")[0], row(176.5, "white")[-1]]
    window, bow_end = row(161, "black")[0], row(168.5, "black")[0][1]
    m = {
        "crest_y": {"far": first("far"), "mid": first("mid"), "near": first("near")},
        "arc_width": {"far": round(row(176.5, "far")[-1][0] - row(176.5, "far")[-2][0], 1), "mid": step(row(188, "mid")[1:3]), "near": step(row(220, "near"))},   # crest to next crest
        "ship_length_share": round(length / 300, 3), "ship_height_share": round((column(165, "black")[-1][1] - red_top[0]) / 300, 3),
        "ship_centre_share": round((ship_left + ship_right) / 600, 3),
        "stack": {"height": round(cabin_top(column) - red_top[0], 1), "width": round(stacks[0][1] - stacks[0][0], 1), "gap": round(stacks[1][0] - stacks[0][1], 1),
                  "red_share": round((red_top[1] - red_top[0]) / (cabin_top(column) - red_top[0]), 2)},
        "portholes": [[round(b - a, 1), a] for a, b in ports], "window": window, "cabin_top_row": cabin[0], "cabin_bottom_row_right": cabin[1][1],
        "stern_without_cabin_share": round((ship_right - cabin[1][1]) / length, 3), "raised_bow_share": round((bow_end - ship_left) / length, 3),
        "stripe_height": {"bow": round(red_all[0], 1), "rear": round(red_all[1], 1)},
        "stripe_pieces": len(row(192, "red")), "bottom_pieces": len(row(200, "black")),
    }
    s = m["stack"]
    assert abs(m["arc_width"]["mid"] - 60) < 1 and abs(m["arc_width"]["near"] - 120) < 1 and abs(m["arc_width"]["far"] - 30) < 1
    assert m["crest_y"]["far"] < m["crest_y"]["mid"] < m["crest_y"]["near"]
    assert .55 < m["crest_y"]["far"] / 300 < .65 and .67 < m["crest_y"]["near"] / 300 < .75
    assert .67 < m["ship_length_share"] < .73 and .27 < m["ship_height_share"] < .33 and abs(m["ship_centre_share"] - .5) < .05
    assert 1.4 < s["height"] / s["width"] < 1.6 and .2 < s["gap"] / s["width"] < .3 and .35 < s["red_share"] < .45
    assert len(m["portholes"]) == 3 and m["stripe_pieces"] == 4 and m["bottom_pieces"] == 3 and red_all[0] == 2 * red_all[1]
    assert .17 < m["stern_without_cabin_share"] < .23 and .25 < m["raised_bow_share"] < .33
    return m


def cabin_top(column):
    return column(180, "white")[0][0] if column(180, "white") else column(140, "white")[0][0]


if __name__ == "__main__":
    import json
    print(json.dumps(measure(*render()), indent=1))
