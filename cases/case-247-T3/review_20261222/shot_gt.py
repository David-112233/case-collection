"""GT check for case-247-T3 (2026-12-22): screenshots of four states (default, night, night+zoom, zoom)
at 1280x640, 1280x800, 768x1024 and 375x667, plus the external requests the page makes.

    python cases/case-247-T3/review_20261222/shot_gt.py [out_dir]

Needs Playwright chromium. Uses ANGLE SwiftShader software rendering (cloud has no GPU; without it 3D faces can go missing).
Writes PNGs to out_dir (default: a shots/ folder next to this script, not committed) and prints a JSON summary.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GT = HERE.parent / "ground_truth.html"
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1280, 640), (1280, 800), (768, 1024), (375, 667)]
# The light label is hidden while zoomed, so the checkboxes are clicked directly.
STATES = [("default", []), ("night", ["dark"]), ("night_zoom", ["zoom"]), ("zoom", ["dark"])]


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "shots"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        for w, h in VIEWPORTS:
            page = browser.new_page(viewport={"width": w, "height": h})
            failed, external = [], []
            page.on("requestfailed", lambda r: failed.append(r.url))
            page.on("request", lambda r: None if r.url.startswith("file:") else external.append(r.url))
            page.goto(GT.as_uri(), wait_until="networkidle")
            page.wait_for_timeout(800)
            for state, clicks in STATES:
                for c in clicks:
                    page.evaluate("(id) => document.getElementById(id).click()", c)
                page.wait_for_timeout(400)
                page.screenshot(path=str(out_dir / f"gt_{w}x{h}_{state}.png"))
            summary[f"{w}x{h}"] = {
                "failed_requests": failed,
                "external_requests": external,
                "running_animations": page.evaluate("document.getAnimations().length"),
                "page_scrolls": page.evaluate("getComputedStyle(document.body).overflow"),
            }
            page.close()
        browser.close()
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
