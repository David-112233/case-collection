"""Extra pictures for case-485-T3 (the Full Screen button clicked, clicked again and hovered), run by scripts/case_tools/actions_shots/run_case.py.

    python cases/case-485-T3/review_20261230/extra_shots.py <outdir>

Writes extra_*.png and extra.json to <outdir>; the pictures are kept on branch case-shots. Changes nothing in the case.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

CASE = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1])
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]


def run(browser, result):
    gt = (CASE / "ground_truth.html").as_uri()
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    page.goto(gt, wait_until="networkidle")
    state = "[!!document.fullscreenElement, document.getElementById('fscreen').style.textDecoration, innerWidth, innerHeight]"
    for name in ("click1", "click2"):
        page.click("#fscreen")
        page.mouse.move(5, 5)
        page.wait_for_timeout(800)
        result[name] = page.evaluate(state)
        page.screenshot(path=str(OUT / f"extra_gt_{name}.png"))
    page.hover("#fscreen")
    page.wait_for_timeout(500)
    page.screenshot(path=str(OUT / "extra_gt_hover.png"))
    page.close()



if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    found = {}
    with sync_playwright() as pw:
        chromium = pw.chromium.launch(args=GL_ARGS)
        run(chromium, found)
        chromium.close()
    (OUT / "extra.json").write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
