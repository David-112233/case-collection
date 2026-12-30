"""GT check for case-479-T1 (2026-12-30): screenshots, measurements.json and a comparison with the source.

    python cases/case-479-T1/review_20261230/shot_gt.py [outdir]
    python cases/case-479-T1/review_20261230/shot_gt.py [outdir] --compare

--compare opens source.html (needs network: it imports meanderer from esm.sh), pauses every animation at 2.56 s and compares
the truck (snow hidden, source wrapper given the GT's enlarging transform) and the snow (truck hidden) separately.
Needs Playwright chromium and Pillow.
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
FROZEN_AT_MS = 2560
ENLARGE = "position: absolute; transform: translate(-12.5vmin, 5vmin) scale(2.4)"
TIMEOUT = 240000


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "--compare"]
    outdir = Path(args[0]) if args else HERE
    outdir.mkdir(parents=True, exist_ok=True)
    out, cmp = {}, {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        for w, h in VIEWPORTS:
            size = f"{w}x{h}"
            page = browser.new_page(viewport={"width": w, "height": h})
            reqs = []
            page.on("request", lambda r: reqs.append(r.url))
            page.goto(GT.as_uri(), wait_until="load", timeout=TIMEOUT)
            page.screenshot(path=str(outdir / f"gt_{size}.png"), timeout=TIMEOUT)
            out[size] = page.evaluate("""() => ({
                scroll_w: document.documentElement.scrollWidth, scroll_h: document.documentElement.scrollHeight,
                running_animations: document.getAnimations().length, scripts: document.scripts.length})""")
            out[size]["requests"] = [u for u in reqs if not u.startswith("file:")]
            if "--compare" in sys.argv:
                from PIL import Image, ImageChops
                src = browser.new_page(viewport={"width": w, "height": h})
                src.goto(SOURCE.as_uri(), wait_until="load", timeout=TIMEOUT)
                src.wait_for_function("document.querySelector('.scene').style.getPropertyValue('--path') !== ''", timeout=TIMEOUT)
                src.evaluate("t => document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; })", FROZEN_AT_MS)
                for part, hidden in (("truck", ".snow"), ("snow", ".truck")):
                    css = hidden + " { visibility: hidden !important; }"      # display: none would restart the animations
                    pair = {}
                    for name, pg in (("gt", page), ("source", src)):
                        extra = " .scene__wrapper { " + ENLARGE + " }" if name == "source" and part == "truck" else ""
                        tag = pg.add_style_tag(content=css + extra)
                        path = outdir / f"{name}_{part}_{size}.png"
                        pg.screenshot(path=str(path), timeout=TIMEOUT)
                        tag.evaluate("e => e.remove()")
                        pair[name] = Image.open(path).convert("RGB")
                    diff = ImageChops.difference(pair["gt"], pair["source"]).convert("L")
                    cmp[f"{part}_{size}"] = {"max": diff.getextrema()[1], "pixels_over_40": sum(diff.histogram()[41:])}
                src.close()
            page.close()
        browser.close()
    (HERE / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if cmp:
        (outdir / "compare.json").write_text(json.dumps(cmp, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
