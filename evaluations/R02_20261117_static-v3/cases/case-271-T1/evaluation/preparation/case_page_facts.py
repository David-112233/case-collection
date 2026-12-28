"""Case-271 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. No selector, class name or DOM structure is read (box_picture.py).
- opening: screenshots right after load and 0.3, 0.7, 1.2, 2.0, 3.1 and 4.0 s later at 1280x900, each compared with the last one;
  the page opens fresh for it, so a box that falls, bounces or opens on load is caught;
- pointing: the pointer rests on the two walls, the inside and the four flaps, then clicks each once;
- every viewport: how far real wheel and key input moves the window, whether a wheel changes the picture, box position and size;
- 1280x900 again at 3x: the corners of the box.
Page images are first cut to the part a person can reach. Written 2026-12-28 before any case-271 model output existed.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case271-page-facts/1.0"
MOMENTS = (0, 300, 400, 500, 800, 1100, 900)       # waits between the opening screenshots, ms
# Where to point, as shares of the box's bounding rectangle: walls, inside, flaps (back left/right, front left/right).
SPOTS = {"left_wall": (.38, .74), "right_wall": (.66, .74), "inside_left": (.40, .33), "inside_right": (.60, .33),
         "back_left": (.24, .16), "back_right": (.76, .16), "front_left": (.22, .43), "front_right": (.78, .42)}


def picture_change(a_png, b_png):
    """Pixels that changed, counted only where a whole 2x2 block changed: without a GPU slanted edges can differ by one pixel."""
    import numpy as np
    from PIL import Image
    with Image.open(io.BytesIO(a_png)) as a, Image.open(io.BytesIO(b_png)) as b:
        if a.size != b.size:
            return a.size[0] * a.size[1]
        d = abs(np.asarray(a.convert("RGB")).astype(int) - np.asarray(b.convert("RGB")).astype(int)).max(2) > 12
    return int((d[:-1, :-1] & d[1:, :-1] & d[:-1, 1:] & d[1:, 1:]).sum())


def main(request_path, response_path):
    here = Path(__file__).resolve()
    sys.path[:0] = [str(here.parent), str(here.parents[6] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    from PIL import Image
    from playwright.sync_api import sync_playwright
    import box_picture
    import visible_page
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url, env = Path(request["html"]).resolve().as_uri(), request.get("environment", {})
    facts = {"version": VERSION, "viewports": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)

        def opened(vp, scale=1, settle=1000):
            page = browser.new_page(viewport=vp, device_scale_factor=scale, **env)
            page.goto(url, wait_until="load", timeout=30000)
            if settle:
                page.evaluate("async()=>{await document.fonts.ready;}")
                page.wait_for_timeout(settle)
            return page
        try:
            wide = request["viewports"]["wide"]
            page, shots = opened(wide, settle=0), []
            for wait in MOMENTS:
                page.wait_for_timeout(wait)
                shots.append(page.screenshot())
            facts["opening_changed_px"] = [picture_change(s, shots[-1]) for s in shots[:-1]]
            with Image.open(io.BytesIO(shots[-1])) as image:
                box = box_picture.locate(image)["box"]
            if box:
                hover, click, last = {}, {}, shots[-1]
                for name, (fx, fy) in SPOTS.items():
                    x, y = box[0] + fx * (box[2] - box[0]), box[1] + fy * (box[3] - box[1])
                    page.mouse.move(x, y)
                    page.wait_for_timeout(350)
                    hover[name] = picture_change(page.screenshot(), last)
                    page.mouse.click(x, y)
                    page.wait_for_timeout(350)
                    click[name] = picture_change(page.screenshot(), last)
                facts["hover_changed_px"], facts["click_changed_px"] = hover, click
            page.close()
            for name, vp in request["viewports"].items():
                page = opened(vp)
                full, before = page.screenshot(full_page=True), page.screenshot()
                page.wait_for_timeout(400)
                moving = picture_change(before, page.screenshot())
                page.mouse.move(vp["width"] / 2, vp["height"] / 2)
                page.mouse.wheel(0, 600)
                page.wait_for_timeout(400)
                wheel = picture_change(before, page.screenshot())
                extent = visible_page.reach(page)
                page.close()
                with Image.open(io.BytesIO(full)) as image:
                    found = box_picture.locate(visible_page.cut(image.convert("RGB"), extent))
                facts["viewports"][name] = {"viewport": vp, "max_scroll": [extent[0] - vp["width"], extent[1] - vp["height"]],
                    "wheel_changed_px": wheel, "moving_px": moving, "background": list(found["background"]), "box": found["box"],
                    "size": [min(image.size[0], extent[0]), min(image.size[1], extent[1])],
                    "other_share": round(found["other_share"], 5), "stray_share": round(found["stray_share"], 6)}
            page = opened(wide, scale=3)
            with Image.open(io.BytesIO(page.screenshot())) as image:
                corners = box_picture.read_box(image)
            page.close()
            facts["corners"] = {k: [round(v[0] / 3, 2), round(v[1] / 3, 2)] if v else None for k, v in corners.items()} if corners else None
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
