"""GT check for case-245-T1 (2026-12-22, DEC-054 preparation).

    python cases/case-245-T1/review_20261222/shot_gt.py

Needs Playwright chromium. Uses the ANGLE SwiftShader flags of the R02 cloud
scripts (without them some 3D faces may be missing on machines without a GPU).
Writes screenshots (not committed) and measurements.json next to this script.
"""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GT = HERE.parent / "ground_truth.html"
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1280, 900), (1440, 1100), (1280, 800), (768, 1024), (500, 800), (375, 667)]
PROBE = """() => {
  const f = document.querySelector('.frame').getBoundingClientRect();
  const s = f.width / 1416;  // 1176 + 2 × 120 border; the frame is scaled down when the viewport is small
  const bw = 120 * s;  // .frame border, same colour as the page background
  return {
    scale: Math.round(s * 1000) / 1000,
    scroll_w: document.documentElement.scrollWidth,
    scroll_h: document.documentElement.scrollHeight,
    running_animations: document.getAnimations().length,
    pattern_rect: {x: f.x + bw, y: f.y + bw, w: f.width - 2 * bw, h: f.height - 2 * bw},
    rows: document.querySelectorAll('.row').length,
    cells: document.querySelectorAll('.inverse-cube').length,
    external: [...document.querySelectorAll('link[href],script[src],img[src],iframe[src]')].length,
  };
}"""


def background_pixels(png: Path, rect: dict) -> int:
    """Count page-background pixels (#141518) inside the pattern rectangle."""
    from PIL import Image

    im = Image.open(png).convert("RGB")
    x0, y0 = max(0, int(rect["x"])), max(0, int(rect["y"]))
    x1, y1 = min(im.width, int(rect["x"] + rect["w"])), min(im.height, int(rect["y"] + rect["h"]))
    n = 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            r, g, b = im.getpixel((x, y))
            if abs(r - 0x14) < 4 and abs(g - 0x15) < 4 and abs(b - 0x18) < 4:
                n += 1
    return n


def main() -> None:
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        for w, h in VIEWPORTS:
            page = browser.new_page(viewport={"width": w, "height": h})
            page.goto(GT.as_uri(), wait_until="networkidle")
            page.wait_for_timeout(300)
            png = HERE / f"gt_{w}x{h}.png"
            page.screenshot(path=str(png))
            m = page.evaluate(PROBE)
            m["background_pixels_inside_pattern"] = background_pixels(png, m["pattern_rect"])
            out[f"{w}x{h}"] = m
            page.close()
        browser.close()
    (HERE / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
