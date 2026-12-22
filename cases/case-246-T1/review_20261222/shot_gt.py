"""GT self-check for case-246-T1 (2026-12-22).

    python cases/case-246-T1/review_20261222/shot_gt.py [out_dir]

Needs Playwright Chromium. Launches with ANGLE SwiftShader so CSS 3D renders
the same as a GPU browser; without these flags headless Chromium drops part of
the back wall and shows a band of the navy checker page background.
Writes PNGs and measurements.json to out_dir (default: next to this script).
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GT = HERE.parent / "ground_truth.html"
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1280, 900), (1280, 800), (1280, 640), (1600, 900), (1920, 1080), (768, 800), (500, 800)]
PROBE = """() => ({
  scroll_w: document.documentElement.scrollWidth,
  scroll_h: document.documentElement.scrollHeight,
  running_animations: document.getAnimations().length,
  shelves: document.querySelectorAll('.bookshelfTop').length,
  books: document.querySelectorAll('.book').length,
  scripts: document.scripts.length,
  external_stylesheets: [...document.querySelectorAll('link[rel=stylesheet]')].map(l => l.href),
})"""


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    out_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        for w, h in VIEWPORTS:
            page = browser.new_page(viewport={"width": w, "height": h})
            failed = []
            page.on("requestfailed", lambda r: failed.append(r.url))
            page.goto(GT.as_uri(), wait_until="networkidle")
            page.wait_for_timeout(500)
            page.screenshot(path=str(out_dir / f"gt_{w}x{h}.png"))
            out[f"{w}x{h}"] = page.evaluate(PROBE)
            out[f"{w}x{h}"]["failed_requests"] = failed
            page.close()
        browser.close()
    (out_dir / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
