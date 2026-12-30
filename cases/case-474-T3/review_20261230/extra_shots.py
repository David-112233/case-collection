"""Extra pictures for case-474-T3 (the narrow dashboard scrolled down by wheel), run by scripts/case_tools/actions_shots/run_case.py.

    python cases/case-474-T3/review_20261230/extra_shots.py <outdir>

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
    for w, h in ((900, 900), (768, 1024), (500, 800), (375, 667)):
        page = browser.new_page(viewport={"width": w, "height": h})
        page.goto(gt, wait_until="networkidle")
        page.click("#startBtn")
        page.mouse.move(w / 2, h / 2)
        for step in range(1, 5):
            page.mouse.wheel(0, h * 0.85)
            page.wait_for_timeout(400)
            where = page.evaluate("[document.body.scrollTop, document.documentElement.scrollTop, document.body.scrollHeight, document.documentElement.scrollHeight]")
            result.setdefault(f"{w}x{h}", []).append(where)
            page.screenshot(path=str(OUT / f"extra_gt_{w}x{h}_down{step}.png"))
        page.close()



if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    found = {}
    with sync_playwright() as pw:
        chromium = pw.chromium.launch(args=GL_ARGS)
        run(chromium, found)
        chromium.close()
    (OUT / "extra.json").write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
