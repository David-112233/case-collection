"""Clicks every door of case-478-T3 that is on screen, open and closed again; run by scripts/case_tools/actions_shots/run_case.py.

    python cases/case-478-T3/review_20261230/extra_shots.py <outdir>

Writes extra_*.png and extra.json to <outdir>; the pictures are kept on branch case-shots. Changes nothing in the case.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

CASE = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1])
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
LOOK = """() => [...document.querySelectorAll('.door')].map((d, n) => {
    const r = d.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2;
    if (r.width < 2 || x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) return null;
    return {n, left: d.closest('#house').style.left || '5vmin', x, y, open: d.classList.contains('openDoor')};
}).filter(Boolean)"""
COUNT = "document.querySelectorAll('.openDoor').length"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    found = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=GL_ARGS)
        for w, h in ((1280, 900), (1920, 1080), (900, 900), (768, 1024), (500, 800), (375, 667)):
            page = browser.new_page(viewport={"width": w, "height": h})
            page.goto((CASE / "ground_truth.html").as_uri(), wait_until="load")
            page.wait_for_timeout(1000)
            doors = page.evaluate(LOOK)
            for d in doors:                      # open them one by one; exactly one more door must be open each time
                before = page.evaluate(COUNT)
                page.mouse.click(d["x"], d["y"])
                d["opened"] = page.evaluate(COUNT) - before
            page.mouse.move(1, 1)
            page.screenshot(path=str(OUT / f"extra_gt_{w}x{h}_all_clicked.png"))
            # an open door can have its centre off screen; those are left open and listed
            again = [d for d in page.evaluate(LOOK) if d["open"]]
            for d in again:
                before = page.evaluate(COUNT)
                page.mouse.click(d["x"], d["y"])
                d["closed"] = before - page.evaluate(COUNT)
            page.evaluate("window.hits = 0; document.addEventListener('click', () => hits++)")
            before = page.evaluate(COUNT)
            page.mouse.click(w * 0.75, h * 0.9)  # grass: nothing may open
            found[f"{w}x{h}"] = {"doors": doors, "all_open": all(d["opened"] == 1 for d in doors),
                                 "clicked_again": len(again), "all_closed": all(d["closed"] == 1 for d in again),
                                 "grass_click_changes": page.evaluate(COUNT) - before}
            page.close()
        page = browser.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=3)
        page.goto((CASE / "ground_truth.html").as_uri(), wait_until="load")
        page.wait_for_timeout(1000)
        page.screenshot(path=str(OUT / "extra_gt_door_closeup_3x.png"), clip={"x": 60, "y": 480, "width": 520, "height": 400})
        browser.close()
    (OUT / "extra.json").write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
