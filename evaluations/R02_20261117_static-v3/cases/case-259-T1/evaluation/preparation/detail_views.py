"""Case-259 enlarged views for the Judge, rendered natively (rules render_baseline.detail_crops).

Usage: python -I detail_views.py <request.json> <response.json>

Why this case needs them: at 1280x900 a band is 10 px wide, its outline 1 px and the space at a gap 5 px, and the figure is
drawn only by about seventy such gaps over most of the page. Three kinds of question need three kinds of view:
- "portrait" (2x): the middle of the page from top to bottom, where input.json places the figure (head two fifths of the
  page width in the middle, shoulders half the page width, leaning left). It is symmetric about the page centre, so a
  figure facing the wrong way fits too. For the outline and for where the gaps are.
- "weave", "gap_top", "gap_nape", "gap_chest" (4x): plain weave in the top left corner, and three places on the outline
  that the rules name (top of the head, nape, chest). For crossings, outlines, colours and band ends.
- "lower_part" (3x, 500x800 page): the part under the shoulders on a tall page.
- "page_wide", "page_large", "page_narrow" (1x): the window as it is, to check the pipeline's full-page images against
  (judge_images.py). Every capture is the first one of a fresh page and of the whole window, and views are cut out of it:
  a second capture, or one of a resized page, can come out with misdrawn tiles here (SVG mask and pattern, software
  rendering; found 2026-12-27 with a variant).
The regions are fixed page positions, the same for GT and every output; nothing is looked up in the page. A figure drawn
elsewhere can miss the three 4x places, but its gaps are still all in "portrait" at 2x.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case259-detail-views/1.0"
WIDE, TALL, LARGE = {"width": 1280, "height": 900}, {"width": 500, "height": 800}, {"width": 1920, "height": 1080}
VIEWS = {   # name: (state, viewport, scale, x, y, width, height) in CSS px
    "portrait": ("wide", WIDE, 2, 225, 0, 830, 900),
    "weave": ("wide", WIDE, 4, 20, 20, 220, 165),
    "gap_top": ("wide", WIDE, 4, 530, 25, 240, 165),
    "gap_nape": ("wide", WIDE, 4, 400, 480, 220, 180),
    "gap_chest": ("wide", WIDE, 4, 690, 600, 240, 180),
    "lower_part": ("narrow", TALL, 3, 0, 480, 500, 320),
    "page_wide": ("wide", WIDE, 1, 0, 0, 1280, 900),
    "page_large": ("large", LARGE, 1, 0, 0, 1920, 1080),
    "page_narrow": ("narrow", TALL, 1, 0, 0, 500, 800),
}


def main(request_path, response_path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[6] / "scripts/case_tools/evaluation_common"))
    import swiftshader_launch
    swiftshader_launch.install()
    from PIL import Image
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url, out = Path(request["html"]).resolve().as_uri(), Path(request["out"])
    result = {"version": VERSION, "views": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            for scale, viewport in ((2, WIDE), (4, WIDE), (3, TALL), (1, WIDE), (1, LARGE), (1, TALL)):
                page = browser.new_page(viewport=viewport, device_scale_factor=scale, locale="zh-CN", timezone_id="America/New_York")
                page.goto(url, wait_until="load", timeout=30000)
                page.evaluate("async()=>{await document.fonts.ready;}")
                page.wait_for_timeout(1000)
                window = Image.open(io.BytesIO(page.screenshot(scale="device"))).convert("RGB")
                for name, (state, vp, s, x, y, w, h) in VIEWS.items():
                    if (vp, s) != (viewport, scale):
                        continue
                    target = out / (name + ".png")
                    image = window.crop((x * s, y * s, (x + w) * s, (y + h) * s))
                    image.save(target)
                    result["views"][name] = {"file": target.name, "state": state, "scale": s, "crop_box_css_px": [x, y, x + w, y + h],
                                             "width": image.width, "height": image.height}
                page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
