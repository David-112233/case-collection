"""GT check for case-456-T2 (2026-12-30): rest and each note pointed at, plus measurements.json.

    python cases/case-456-T2/review_20261229/shot_gt.py [outdir]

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


def states(page, shoot, w) -> dict:
    shoot("rest")
    hit = []
    for i in range(6):
        box = page.locator(".note").nth(i).bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        hit.append(page.evaluate("[...document.querySelectorAll('.note')].findIndex(e => e.matches(':hover'))"))
        if w == 1280 or i == 1:
            shoot(f"point_{i}")
    page.mouse.move(1, 1)
    page.keyboard.press("Tab")
    shoot("keyboard_focus")
    return {"note_under_pointer": hit}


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
            m["note_text"] = page.evaluate("""() => ({
                inter_loaded: [...document.fonts].map(f => `${f.family} ${f.weight} ${f.status}`),
                lines: [...document.querySelectorAll('.flap p')].map(p => Math.round(p.offsetHeight / parseFloat(getComputedStyle(p).lineHeight))),
                fits_width: [...document.querySelectorAll('.flap p')].every(p => p.scrollWidth <= p.clientWidth)})""")
            m["requests"] = [u for u in reqs if not u.startswith("file:")]
            out[f"{w}x{h}"] = m
            page.close()
        browser.close()
    (HERE / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
