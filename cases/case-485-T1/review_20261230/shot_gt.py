"""GT check for case-485-T1 (2026-12-30): screenshots, measurements.json and a comparison with the source.

    python cases/case-485-T1/review_20261230/shot_gt.py [outdir]
    python cases/case-485-T1/review_20261230/shot_gt.py [outdir] --compare

--compare opens source.html with its protocol-relative font addresses changed to https, pauses every animation at 1.94 s and
compares it with the GT; the stars are hidden in both because the source places them at random, and so is the source's Full Screen button, which the GT leaves out.
Needs network (the title font is on db.onlinewebfonts.com), Playwright chromium and Pillow.
Run by the case-shots workflow, see scripts/case_tools/actions_shots/README.md.
"""
import json
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GT = HERE.parent / "ground_truth.html"
SOURCE = HERE.parent / "source.html"
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1920, 1080), (1280, 900), (900, 900), (768, 1024), (500, 800), (375, 667)]
FROZEN_AT_MS = 1940
TIMEOUT = 120000
FONT_OK = "async () => { await document.fonts.ready; return [...document.fonts].some(f => f.family.includes('Streamster') && f.status === 'loaded'); }"


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "--compare"]
    outdir = Path(args[0]) if args else HERE
    outdir.mkdir(parents=True, exist_ok=True)
    out, cmp = {}, {}
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        browser = p.chromium.launch(args=GL_ARGS)
        src_file = Path(tmp) / "source.html"
        src_file.write_text(SOURCE.read_text(encoding="utf-8").replace("(//db.", "(https://db.").replace('("//db.', '("https://db.'), encoding="utf-8")
        for w, h in VIEWPORTS:
            size = f"{w}x{h}"
            page = browser.new_page(viewport={"width": w, "height": h})
            reqs = []
            page.on("request", lambda r: reqs.append(r.url))
            page.goto(GT.as_uri(), wait_until="load", timeout=TIMEOUT)
            font = page.evaluate(FONT_OK)
            page.screenshot(path=str(outdir / f"gt_{size}.png"), timeout=TIMEOUT)
            out[size] = page.evaluate("""() => ({
                scroll_w: document.documentElement.scrollWidth, scroll_h: document.documentElement.scrollHeight,
                running_animations: document.getAnimations().length, scripts: document.scripts.length})""")
            out[size]["title_font_loaded"] = font
            out[size]["requests"] = [u for u in reqs if not u.startswith("file:")]
            if "--compare" in sys.argv:
                from PIL import Image, ImageChops
                src = browser.new_page(viewport={"width": w, "height": h})
                src.add_init_script("window.CP = { shouldStopExecution: () => false, exitedLoop() {} };")
                src.goto(src_file.as_uri(), wait_until="load", timeout=TIMEOUT)
                src_font = src.evaluate(FONT_OK)
                src.evaluate("t => document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; })", FROZEN_AT_MS)
                pair = {}
                for name, pg in (("gt", page), ("source", src)):
                    pg.add_style_tag(content=".stars, #fscreen { display: none !important; }")
                    path = outdir / f"{name}_nostars_{size}.png"
                    pg.screenshot(path=str(path), timeout=TIMEOUT)
                    pair[name] = Image.open(path).convert("RGB")
                diff = ImageChops.difference(pair["gt"], pair["source"]).convert("L")
                cmp[size] = {"max": diff.getextrema()[1], "pixels_over_40": sum(diff.histogram()[41:]), "source_font_loaded": src_font}
                src.close()
            page.close()
        browser.close()
    (HERE / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if cmp:
        (outdir / "compare.json").write_text(json.dumps(cmp, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
