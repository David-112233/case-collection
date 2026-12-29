"""GT check for case-466-T1 (2026-12-29): screenshots, measurements.json and a comparison with the source.

    python cases/case-466-T1/review_20261229/shot_gt.py [outdir]
    python cases/case-466-T1/review_20261229/shot_gt.py [outdir] --compare

--compare also opens source.html, pauses every animation at 15.4 s, hides the two link buttons that the GT leaves out
and writes gt/source pairs plus the size of the difference to compare.json (needs Pillow and network access, because
the source loads its reset stylesheet from CodePen; both pages load their fonts from Google).
Needs Playwright chromium. Not run yet: the cloud session that wrote it could not start a browser.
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
FROZEN_AT_MS = 15400
HIDE = ".links-block { display: none !important; }"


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
            page.goto(GT.as_uri(), wait_until="load")
            page.evaluate("document.fonts.ready")
            page.screenshot(path=str(outdir / f"gt_{w}x{h}.png"))
            out[f"{w}x{h}"] = page.evaluate("""() => ({
                scroll_w: document.documentElement.scrollWidth, scroll_h: document.documentElement.scrollHeight,
                running_animations: document.getAnimations().length, scripts: document.scripts.length,
                rammetto_loaded: document.fonts.check('50px "Rammetto One"'), lato_loaded: document.fonts.check('25px Lato')})""")
            out[f"{w}x{h}"]["requests"] = [u for u in reqs if not u.startswith("file:")]
            page.close()
            if "--compare" in sys.argv:
                from PIL import Image, ImageChops
                page = browser.new_page(viewport={"width": w, "height": h})
                page.route("https://cpwebassets.codepen.io/**", lambda r: r.abort())
                page.goto(SOURCE.as_uri(), wait_until="load")
                page.evaluate("t => document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; })", FROZEN_AT_MS)
                page.add_style_tag(content=HIDE)
                page.evaluate("document.fonts.ready")
                page.screenshot(path=str(outdir / f"source_{w}x{h}.png"))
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
