"""GT check for case-455-T3 (2026-12-30): August, a column pointed at, September, August again, plus measurements.json.

    python cases/case-455-T3/review_20261229/shot_gt.py [outdir]

Needs Playwright chromium. Software-rendering flags keep 3D layers correct without a GPU.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GT = HERE.parent / "ground_truth.html"
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1920, 1080), (1280, 900), (900, 900), (768, 1024), (500, 800), (375, 667)]

STATE = """() => ({caption: document.querySelector('.waterfall output').textContent,
    ticks: [...document.querySelectorAll('.wall span')].map(e => e.textContent),
    chosen: document.querySelector('.controls [aria-pressed=true]').textContent, tip: document.querySelector('.tip').textContent})"""


def states(page, shoot, w) -> dict:
    shoot("aug")
    m = {"aug": page.evaluate(STATE)}
    for i in range(7):
        box = page.locator(".step > span").nth(i).bounding_box()      # the name under the column belongs to the column
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.wait_for_timeout(50)
        m[f"tip_{i}"] = page.evaluate("[document.querySelector('.tip').textContent, document.querySelector('.step:hover') && getComputedStyle(document.querySelector('.step:hover')).getPropertyValue('--i')]")
        if i in (1, 3):
            shoot(f"aug_point_{i}")
    page.mouse.move(1, 1)
    page.wait_for_timeout(400)
    page.locator('button[data-month="Sep"]').click()
    page.mouse.move(1, 1)
    shoot("sep")
    m["sep"] = page.evaluate(STATE)
    page.locator('button[data-month="Aug"]').click()
    page.mouse.move(1, 1)
    shoot("aug_again")
    m["aug_again"] = page.evaluate(STATE)
    return m


def main() -> None:
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    outdir.mkdir(parents=True, exist_ok=True)
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        for w, h in VIEWPORTS:
            page = browser.new_page(viewport={"width": w, "height": h})
            reqs = []
            page.on("request", lambda r: reqs.append(r.url))
            page.goto(GT.as_uri(), wait_until="networkidle")

            def shoot(state: str) -> None:
                page.wait_for_timeout(100)
                page.screenshot(path=str(outdir / f"gt_{w}x{h}_{state}.png"))

            m = states(page, shoot, w)
            m.update(page.evaluate("""() => ({
                scroll_w: document.documentElement.scrollWidth, scroll_h: document.documentElement.scrollHeight,
                running_animations: document.getAnimations().length, scripts: document.scripts.length})"""))
            m["requests"] = [u for u in reqs if not u.startswith("file:")]
            out[f"{w}x{h}"] = m
            page.close()
        browser.close()
    (HERE / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
