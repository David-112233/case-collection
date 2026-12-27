"""GT check for case-262-T1 (2026-12-27): screenshots plus measurements.json.

    python cases/case-262-T1/review_20261227/shot_gt.py [outdir]

Needs Playwright chromium. Software-rendering flags keep 3D layers correct without a GPU.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GT = HERE.parent / "ground_truth.html"
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(2560, 1440), (1920, 1080), (1536, 864), (1440, 900), (1366, 768), (1280, 900), (1280, 800), (900, 900), (768, 1024), (500, 800), (375, 667)]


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
            page.evaluate("document.fonts.ready")
            page.screenshot(path=str(outdir / f"gt_{w}x{h}.png"), full_page=True)
            out[f"{w}x{h}"] = page.evaluate("""() => ({
                scroll_w: document.documentElement.scrollWidth, scroll_h: document.documentElement.scrollHeight,
                running_animations: document.getAnimations().length, scripts: document.scripts.length})""")
            out[f"{w}x{h}"]["requests"] = [u for u in reqs if not u.startswith("file:")]
            page.close()
        browser.close()
    (HERE / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
