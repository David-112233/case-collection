"""GT check for case-458-T1 (2026-12-29, narrow screens changed 2026-12-30): screenshots, measurements.json and a comparison with the source.

    python cases/case-458-T1/review_20261229/shot_gt.py [outdir]
    python cases/case-458-T1/review_20261229/shot_gt.py [outdir] --compare

--compare also opens source.html at 1920x1080 and 1280x900 (the GT scales differently from the source below that), pauses every animation at 52 s, hides the parts that the GT leaves out
(menu, title words, signature, insects) and writes gt/source pairs plus the size of the difference to compare.json.
Needs Playwright chromium and Pillow. One screenshot can take about half a minute with software rendering.
Not run yet: the cloud session that wrote it could not start a browser.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GT = HERE.parent / "ground_truth.html"
SOURCE = HERE.parent / "source.html"
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1920, 1080), (1280, 900), (900, 900), (768, 1024), (500, 800), (375, 667)]
COMPARE = {(1920, 1080), (1280, 900)}
FROZEN_AT_MS = 52000
HIDE = "#graphics, text, sig, bugs { display: none !important; }"
TIMEOUT = 240000


def shoot(page, path: Path) -> None:
    page.screenshot(path=str(path), timeout=TIMEOUT)


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "--compare"]
    outdir = Path(args[0]) if args else HERE
    outdir.mkdir(parents=True, exist_ok=True)
    out, cmp = {}, {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        for w, h in VIEWPORTS:
            page = browser.new_page(viewport={"width": w, "height": h})
            reqs = []
            page.on("request", lambda r: reqs.append(r.url))
            page.goto(GT.as_uri(), wait_until="load", timeout=TIMEOUT)
            shoot(page, outdir / f"gt_{w}x{h}.png")
            out[f"{w}x{h}"] = page.evaluate("""() => ({
                scroll_w: document.documentElement.scrollWidth, scroll_h: document.documentElement.scrollHeight,
                running_animations: document.getAnimations().length, scripts: document.scripts.length})""")
            out[f"{w}x{h}"]["requests"] = [u for u in reqs if not u.startswith("file:")]
            page.close()
            if "--compare" in sys.argv and (w, h) in COMPARE:
                from PIL import Image, ImageChops
                page = browser.new_page(viewport={"width": w, "height": h})
                page.route("**/*", lambda r: r.continue_() if r.request.url.startswith("file:") else r.abort())
                page.goto(SOURCE.as_uri(), wait_until="load", timeout=TIMEOUT)
                page.evaluate("t => document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; })", FROZEN_AT_MS)
                page.add_style_tag(content=HIDE)
                shoot(page, outdir / f"source_{w}x{h}.png")
                page.close()
                a, b = (Image.open(outdir / f"{n}_{w}x{h}.png").convert("RGB") for n in ("gt", "source"))
                diff = ImageChops.difference(a, b).convert("L")
                cmp[f"{w}x{h}"] = {"max": diff.getextrema()[1], "pixels_over_40": sum(diff.histogram()[41:])}
        browser.close()
    (HERE / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if cmp:
        (outdir / "compare.json").write_text(json.dumps(cmp, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
