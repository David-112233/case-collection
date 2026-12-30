"""Compare case-462 GT with its source in Chromium: same screenshots, same icon boxes.

    python cases/case-462-T1/review_20261229/compare_shots.py OUTDIR

Writes source_*.png, gt_*.png (viewport shots), icons_*.png (3x close-ups of the four icons, source left, GT right)
and compare.json. The source needs the network (Font Awesome and reset style sheets).
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

CASE = Path(__file__).resolve().parents[1]
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1920, 1080), (1280, 900), (900, 900), (768, 1024), (500, 800), (375, 667)]
ICONS = {"button_plus": ".plus_button i", "slider_minus": ".minus i", "slider_plus": ".plus i", "red_plus": ".text i"}
FACTS = """sel => {
  const box = s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map(v => +v.toFixed(3)); };
  const icons = {};
  for (const [k, s] of Object.entries(sel)) {
    const e = document.querySelector(s), b = getComputedStyle(e, '::before'), c = getComputedStyle(e);
    icons[k] = {box: box(s), glyph: b.content.codePointAt(1).toString(16), family: c.fontFamily, size: c.fontSize, color: c.color, shadow: c.textShadow};
  }
  const cam = box('.camera'), all = [...document.querySelectorAll('.camera, .camera *')].map(e => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map(v => +v.toFixed(2)); });
  return {icons, camera: cam, boxes: all, font_ready: document.fonts.check('900 16px "Font Awesome 5 Free"', '\\uf067'),
          fonts: [...document.fonts].map(f => [f.family, f.weight, f.status]),
          scroll: [document.documentElement.scrollWidth, document.documentElement.scrollHeight],
          texts: [...document.querySelectorAll('h1')].map(e => [e.innerText, e.getBoundingClientRect().x, e.getBoundingClientRect().width])};
}"""


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    report = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        report["chromium"] = browser.version
        for w, h in VIEWPORTS:
            key, facts, errors = f"{w}x{h}", {}, {}
            for name, file in (("source", "source.html"), ("gt", "ground_truth.html")):
                page = browser.new_page(viewport={"width": w, "height": h})
                errors[name] = []
                page.on("requestfailed", lambda r, n=name: errors[n].append(r.url))
                page.on("pageerror", lambda e, n=name: errors[n].append(str(e)))
                page.goto((CASE / file).as_uri(), wait_until="networkidle")
                page.evaluate("document.fonts.ready")
                facts[name] = page.evaluate(FACTS, ICONS)
                page.screenshot(path=str(out / f"{name}_{key}_view.png"))
                page.close()
                if key == "1280x900":
                    page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=3)
                    page.goto((CASE / file).as_uri(), wait_until="networkidle")
                    page.evaluate("document.fonts.ready")
                    page.screenshot(path=str(out / f"{name}_{key}_3x.png"))
                    page.close()
            a, b = (Image.open(out / f"{n}_{key}_view.png").convert("RGB") for n in ("source", "gt"))
            d = ImageChops.difference(a, b)
            report[key] = {
                "different_pixels": sum(1 for v in d.convert("L").getdata() if v), "diff_box": d.getbbox(),
                "largest_channel_difference": max(x[1] for x in d.getextrema()),
                "icons_same": facts["source"]["icons"] == facts["gt"]["icons"], "boxes_same": facts["source"]["boxes"] == facts["gt"]["boxes"],
                "font_ready": [facts[n]["font_ready"] for n in ("source", "gt")], "fonts": {n: facts[n]["fonts"] for n in facts},
                "scroll": {n: facts[n]["scroll"] for n in facts}, "camera": facts["gt"]["camera"], "icons": facts["gt"]["icons"],
                "texts": facts["gt"]["texts"], "errors": errors}
            if key == "1280x900":
                for icon, s in facts["gt"]["icons"].items():
                    x, y, iw, ih = s["box"]
                    crop = tuple(int(v * 3) for v in (x - 14, y - 14, x + iw + 14, y + ih + 14))
                    pair = [Image.open(out / f"{n}_{key}_3x.png").convert("RGB").crop(crop) for n in ("source", "gt")]
                    sheet = Image.new("RGB", (pair[0].width * 2 + 12, pair[0].height), "white")
                    sheet.paste(pair[0], (0, 0))
                    sheet.paste(pair[1], (pair[0].width + 12, 0))
                    sheet.resize((sheet.width * 3, sheet.height * 3), Image.LANCZOS).save(out / f"icons_{icon}.png")
        browser.close()
    (out / "compare.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: {q: v[q] for q in ("different_pixels", "largest_channel_difference", "icons_same", "boxes_same", "font_ready", "scroll", "errors")} if isinstance(v, dict) else v for k, v in report.items()}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
