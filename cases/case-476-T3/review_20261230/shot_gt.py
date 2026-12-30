"""GT check for case-476-T3 (2026-12-30): default and selected screenshots plus measurements.json.

    python cases/case-476-T3/review_20261230/shot_gt.py [outdir]

Needs Playwright chromium and network access for the two Google fonts.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GT = HERE.parent / "ground_truth.html"
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1920, 1080), (1280, 900), (900, 900), (768, 1024), (500, 800), (375, 667)]
PLANETS = ["demos", "development", "rollout"]


def main() -> None:
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    outdir.mkdir(parents=True, exist_ok=True)
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        for w, h in VIEWPORTS:
            page = browser.new_page(viewport={"width": w, "height": h})
            reqs, errors = [], []
            page.on("request", lambda r: reqs.append(r.url))
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(GT.as_uri(), wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            page.mouse.move(w - 1, h - 1)
            page.screenshot(path=str(outdir / f"gt_{w}x{h}.png"), full_page=True)
            m = {}
            for name in PLANETS:
                page.evaluate("window.scrollTo(0, 0)")
                page.locator(f'.planet-wrapper[data-tl="{name}"]').click()
                page.mouse.move(w - 1, h - 1)
                page.evaluate("document.fonts.ready")
                page.screenshot(path=str(outdir / f"gt_{w}x{h}_{name}.png"), full_page=True)
                m[name] = page.evaluate("""() => ({
                    items: document.querySelectorAll('.timeline-item').length,
                    scroll_w: document.documentElement.scrollWidth, scroll_h: document.documentElement.scrollHeight})""")
            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            page.locator(".scroll-top").click()
            m["scroll_y_after_top_button"] = page.evaluate("window.scrollY")
            m["running_animations"] = page.evaluate("document.getAnimations().length")
            m["requests"] = [u for u in reqs if not u.startswith("file:")]
            m["errors"] = errors
            out[f"{w}x{h}"] = m
            page.close()
        browser.close()
    (HERE / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
