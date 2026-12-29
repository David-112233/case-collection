"""GT check for case-460-T3 (2026-12-29): screenshots (lights on, lights off, notice hover) plus measurements.json.

    python cases/case-460-T3/review_20261229/shot_gt.py [outdir]

Needs Playwright chromium. Software-rendering flags keep 3D layers correct without a GPU. Not run yet, see static_check.md.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GT = HERE.parent / "ground_truth.html"
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1920, 1080), (1280, 900), (900, 900), (768, 1024), (500, 800), (375, 667)]
IS_OFF = "document.getElementById('lightswitch').checked"


def centre(page, selector: str) -> tuple[float, float]:
    box = page.locator(selector).first.bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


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
            tag = f"{w}x{h}"
            page.screenshot(path=str(outdir / f"gt_{tag}_on.png"))
            page.mouse.move(*centre(page, "notice a"))
            page.screenshot(path=str(outdir / f"gt_{tag}_on_hover.png"))
            page.mouse.click(*centre(page, "wall4 label"))
            off_after_click = page.evaluate(IS_OFF)
            page.mouse.move(1, 1)
            page.screenshot(path=str(outdir / f"gt_{tag}_off.png"))
            page.mouse.move(*centre(page, "notice a"))
            page.screenshot(path=str(outdir / f"gt_{tag}_off_hover.png"))
            page.mouse.click(*centre(page, "wall4 label"))
            out[tag] = page.evaluate("""() => ({
                scroll_w: document.documentElement.scrollWidth, scroll_h: document.documentElement.scrollHeight,
                running_animations: document.getAnimations().length, scripts: document.scripts.length})""")
            out[tag].update(off_after_click=off_after_click, on_after_second_click=not page.evaluate(IS_OFF),
                            requests=[u for u in reqs if not u.startswith("file:")])
            page.close()
        browser.close()
    (HERE / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
