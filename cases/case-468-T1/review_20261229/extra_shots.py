"""Narrow-window sweep for case-468-T1 (2026-12-30): looks for gaps between the cabinet parts when the scene shrinks.

    python cases/case-468-T1/review_20261229/extra_shots.py OUTDIR

Opens the GT at many widths and counts, inside the cabinet, pixels that show what lies behind it (the sky, or the side
wall behind the front panel). Writes sweep.json and enlarged pictures of a few widths. Needs Playwright chromium and Pillow.
"""
import io
import json
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

GT = Path(__file__).resolve().parent.parent / "ground_truth.html"
SKY, WALL = (161, 214, 230), (0, 150, 182)
# at 942px wide: left, top, right, bottom, colours that must not show there
PARTS = [(390, 182, 620, 360, (SKY, WALL)), (436, 360, 620, 716, (SKY, WALL)), (620, 420, 640, 716, (SKY, WALL)),
         (216, 130, 350, 716, (SKY,)), (658, 370, 684, 716, (SKY,)),
         # right-hand edge strip, across each joint
         (727, 128, 735, 139, (SKY,)), (678, 180, 690, 369, (SKY,)), (722, 402, 732, 510, (SKY,)), (698, 524, 710, 600, (SKY,))]


def leaks(img: Image.Image, u: float) -> int:
    n = 0
    for x0, y0, x1, y1, colours in PARTS:
        for r, g, b in img.crop(tuple(round(v * u) for v in (x0, y0, x1, y1))).getdata():
            n += any(abs(r - c[0]) + abs(g - c[1]) + abs(b - c[2]) < 60 for c in colours)
    return n


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    out.mkdir(parents=True, exist_ok=True)
    html = GT.read_text(encoding="utf-8")
    result = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for dpr, step in ((1, 6), (2, 12), (3, 30)):
            page = browser.new_page(viewport={"width": 942, "height": 800}, device_scale_factor=dpr)
            page.set_content(html)
            bad, scroll = {}, []
            for w in range(320, 943, step):
                page.set_viewport_size({"width": w, "height": 800})
                img = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
                u = min(1, w / 942)
                n = leaks(img, u * dpr)
                if n:
                    bad[w] = n
                    img.save(out / f"leak_{w}_{dpr}x.png")
                if dpr == 1 and w in (320, 362, 410, 500, 530, 620, 740, 860):
                    img.crop((0, 0, w, round(740 * u))).resize((w * 2, round(740 * u) * 2), 0).save(out / f"sweep_{w}.png")
                if page.evaluate("document.documentElement.scrollWidth") > w:
                    scroll.append(w)
            result[f"{dpr}x"] = {"widths": len(range(320, 943, step)), "leaks": bad, "sideways_scroll": scroll}
            page.close()
        browser.close()
    (out / "sweep.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
