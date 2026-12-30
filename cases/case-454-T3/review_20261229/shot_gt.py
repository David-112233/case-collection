"""GT check for case-454-T3 (2026-12-30): locked at 2 0 3, each digit moved up once (3 1 4, open), closed again, a button held down, plus measurements.json.

    python cases/case-454-T3/review_20261229/shot_gt.py [outdir]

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

DIGITS = "[...document.querySelectorAll('.wheel')].map(e => e.style.getPropertyValue('--t'))"


def states(page, shoot, w) -> dict:
    def press(direction: str, wheel: int) -> None:
        box = page.locator(f'.roll.{direction}[data-w="{wheel}"]').bounding_box()
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.mouse.move(1, 1)

    shoot("locked_203")
    m = {"start": page.evaluate(DIGITS)}
    press("up", 0)
    press("up", 1)
    shoot("locked_313")
    press("up", 2)
    m["after_three_ups"] = page.evaluate(DIGITS)
    shoot("open_314")
    press("down", 1)
    m["after_one_down"] = page.evaluate(DIGITS)
    shoot("closed_again")
    box = page.locator('.roll.up[data-w="1"]').bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    shoot("button_held")
    page.mouse.up()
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
