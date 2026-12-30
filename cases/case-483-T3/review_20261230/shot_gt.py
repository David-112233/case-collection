"""GT check for case-483-T3 (2026-12-30): screenshots plus measurements.json.

    python cases/case-483-T3/review_20261230/shot_gt.py [outdir]

Needs Playwright chromium and network access for the logo font.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GT = HERE.parent / "ground_truth.html"
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1920, 1080), (1280, 900), (900, 900), (768, 1024), (500, 800), (430, 932), (429, 932), (375, 667), (320, 568)]


def main() -> None:
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    outdir.mkdir(parents=True, exist_ok=True)
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        for w, h in VIEWPORTS:
            page = browser.new_page(viewport={"width": w, "height": h})
            failed, status = [], {}
            page.on("requestfailed", lambda r: failed.append(r.url))
            page.on("response", lambda r: status.__setitem__(r.url, r.status) if not r.url.startswith("file:") else None)
            page.goto(GT.as_uri(), wait_until="load")
            page.wait_for_timeout(1500)
            page.mouse.move(1, 1)
            page.screenshot(path=str(outdir / f"gt_{w}x{h}.png"))
            values = "[...document.querySelectorAll('.dial')].map(e => e.style.getPropertyValue('--value'))"
            opacity = "getComputedStyle(document.querySelector('.off')).opacity"
            power = page.locator(".button").nth(1)
            before = page.evaluate(opacity)
            power.click()
            page.mouse.move(1, 1)
            off = page.evaluate(opacity)
            page.screenshot(path=str(outdir / f"gt_{w}x{h}_off.png"))
            power.click()
            again = page.evaluate(opacity)
            page.locator(".channel-button").click()
            page.locator(".volume-button").click(button="right")
            page.mouse.move(1, 1)
            page.screenshot(path=str(outdir / f"gt_{w}x{h}_dials.png"))
            out[f"{w}x{h}"] = {
                "requests": status, "failed": failed,
                "font_loaded": page.evaluate("[...document.fonts].map(f => f.family + ' ' + f.status)"),
                "screen_cover_opacity": {"default": before, "power_once": off, "power_twice": again},
                "dials_after_left_and_right_click": page.evaluate(values),
                "running_animations": page.evaluate("document.getAnimations().length"),
                "tv": page.locator(".tv").bounding_box(),
                "television": page.locator(".television").bounding_box(),
                "screen": page.locator(".television-screen").bounding_box(),
                "scroll": page.evaluate("[document.documentElement.scrollWidth, document.documentElement.scrollHeight]"),
            }
            page.close()
        browser.close()
    (HERE / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
