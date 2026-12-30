"""Narrow-window sweep for case-468-T1 (2026-12-30): looks for gaps between the cabinet parts when the scene shrinks.

    python cases/case-468-T1/review_20261229/extra_shots.py OUTDIR

Opens the GT at many widths and counts, inside the front panel, pixels that show what lies behind it (the sky or the
side wall). Writes sweep.json and enlarged pictures of a few widths. Needs Playwright chromium and Pillow.
"""
import io
import json
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

GT = Path(__file__).resolve().parent.parent / "ground_truth.html"
SKY, WALL = (161, 214, 230), (0, 150, 182)
# front panel at 942px wide: left, top, right, bottom
PARTS = [(390, 182, 620, 360), (436, 360, 620, 716), (620, 420, 640, 716)]


def leaks(img: Image.Image, u: float) -> int:
    n = 0
    for x0, y0, x1, y1 in PARTS:
        for r, g, b in img.crop(tuple(round(v * u) for v in (x0, y0, x1, y1))).getdata():
            n += any(abs(r - c[0]) + abs(g - c[1]) + abs(b - c[2]) < 60 for c in (SKY, WALL))
    return n


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    out.mkdir(parents=True, exist_ok=True)
    html = GT.read_text(encoding="utf-8")
    variants = {"gt": html, **TRIAL(html)}
    result = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, text in variants.items():
            result[name] = {}
            for dpr, step in ((1, 6), (2, 30)):
                page = browser.new_page(viewport={"width": 942, "height": 800}, device_scale_factor=dpr)
                page.set_content(text)
                bad = {}
                for w in range(320, 1001, step):
                    page.set_viewport_size({"width": w, "height": 800})
                    img = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
                    u = min(1, w / 942)
                    n = leaks(img, u * dpr) if w <= 942 else 0
                    if n:
                        bad[w] = n
                    if dpr == 1 and w in (320, 362, 410, 500, 560, 620, 740, 860):
                        img.crop((0, 0, w, round(740 * u))).resize((w * 2, round(740 * u) * 2), 0).save(out / f"sweep_{name}_{w}.png")
                    if page.evaluate("document.documentElement.scrollWidth") > w:
                        result[name].setdefault("sideways_scroll", []).append(w)
                result[name][f"leaks_{dpr}x"] = bad
                page.close()
        browser.close()
    (out / "sweep.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")


def TRIAL(html):
    a = "box-shadow: inset 0 calc(5 * var(--u)) calc(2 * var(--u)) #64828d;"
    assert html.count(a) == 1
    return {"shim": html.replace(a, a[:-1] + ", 0 calc(-1 * var(--u)) 0 #264042;"),
            "shim2": html.replace(a, a[:-1] + ", 0 calc(-3 * var(--u)) 0 #264042;")}


if __name__ == "__main__":
    main()
