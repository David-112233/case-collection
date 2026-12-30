"""GT check for case-487-T2 (2026-12-30): front and hovered (back) screenshots of the GT and the source, plus measurements.json.

    python cases/case-487-T2/review_20261230/shot_gt.py [outdir]

Needs Playwright chromium, Pillow and network access (Montserrat; the source also loads its reset style sheet).
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1920, 1080), (1280, 900), (900, 900), (768, 1024), (500, 800), (441, 800), (440, 800), (390, 844), (375, 667), (320, 568)]
FACTS = """() => { const r = document.querySelector('.card').getBoundingClientRect(), t = document.querySelector('.terms');
    return {card: [r.x, r.y, r.width, r.height], scroll: [document.documentElement.scrollWidth, document.documentElement.scrollHeight],
            running_animations: document.getAnimations().length, scripts: document.scripts.length,
            terms_bottom: t.offsetTop + t.offsetHeight, fonts: [...document.fonts].map(f => [f.family, f.status])}; }"""


def main() -> None:
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    outdir.mkdir(parents=True, exist_ok=True)
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        for w, h in VIEWPORTS:
            key = f"{w}x{h}"
            out[key] = {}
            for name, file in (("source", "source.html"), ("gt", "ground_truth.html")):
                page = browser.new_page(viewport={"width": w, "height": h})
                failed = []
                page.on("requestfailed", lambda r: failed.append(r.url))
                page.goto((HERE.parent / file).as_uri(), wait_until="networkidle")
                page.evaluate("document.fonts.ready")
                page.mouse.move(1, 1)
                page.wait_for_timeout(3000 if name == "source" else 200)  # the source plays a 2.5 s opening flip
                page.screenshot(path=str(outdir / f"{name}_{key}_front.png"))
                facts = page.evaluate(FACTS)
                page.mouse.move(w / 2, h / 2)
                page.wait_for_timeout(1200 if name == "source" else 200)
                page.screenshot(path=str(outdir / f"{name}_{key}_back.png"))
                out[key][name] = {**facts, "failed": failed}
                page.close()
            for side in ("front", "back"):
                a, b = (Image.open(outdir / f"{n}_{key}_{side}.png").convert("RGB") for n in ("source", "gt"))
                d = ImageChops.difference(a, b)
                out[key][f"{side}_diff"] = {"box": d.getbbox(), "largest": max(x[1] for x in d.getextrema())}
        browser.close()
    (HERE / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
