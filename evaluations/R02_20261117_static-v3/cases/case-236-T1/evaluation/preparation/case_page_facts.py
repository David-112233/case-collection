"""Case-236 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Adapted from case-230 (separate-process probe, pixels only). Measures only;
verdicts are made in case_program_proofs.py. Nothing is located by the model's
selectors, class names or DOM: every fact comes from viewport screenshots.
- Static viewports (desktop 1280x800, wide 1600x800, portrait 640x900): the
  top-left background pixel, samples along all four viewport edges, and two
  content boxes of pixels that differ from the background (a loose one that
  includes faint ground shadow, a core one that drops faint shadow halos).
- DR-01 (desktop): screenshots on load, after 2 s idle, after pointer move,
  after a press-drag-release on the page centre, and after a wheel roll over
  the page centre; for each, the share of changed pixels against the first
  screenshot and the content boxes.
Written 2026-12-08 before any case-236 model output exists; GT was used only to
check that the probe measures what it should.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case236-page-facts/1.0"
LOOSE_TOLERANCE = 8     # channel difference from the background pixel: any content, faint shadow included
CORE_TOLERANCE = 48     # stronger difference: the console and its dark contact shadow, not soft halos
CHANGE_TOLERANCE = 8    # per-channel difference that counts a pixel as changed between two screenshots
EDGE_STEP = 40          # spacing of the viewport-edge samples


def box_of(rgb, bg, tolerance):
    from PIL import Image, ImageChops
    mask = ImageChops.difference(rgb, Image.new("RGB", rgb.size, bg)).convert("L").point(
        lambda v: 255 if v > tolerance else 0)
    bbox = mask.getbbox()
    if not bbox:
        return None
    return {"l": bbox[0], "t": bbox[1], "r": bbox[2], "b": bbox[3], "w": bbox[2] - bbox[0], "h": bbox[3] - bbox[1],
            "pixels": int(mask.histogram()[255])}


def pixel_facts(png_bytes):
    from PIL import Image
    with Image.open(io.BytesIO(png_bytes)) as image:
        rgb = image.convert("RGB")
    w, h = rgb.size
    bg = rgb.getpixel((0, 0))
    edge = []
    for x in range(0, w, EDGE_STEP):
        edge += [rgb.getpixel((x, 0)), rgb.getpixel((x, h - 1))]
    for y in range(0, h, EDGE_STEP):
        edge += [rgb.getpixel((0, y)), rgb.getpixel((w - 1, y))]
    edge_spread = max(max(abs(p[i] - bg[i]) for i in range(3)) for p in edge)
    loose, core = box_of(rgb, bg, LOOSE_TOLERANCE), box_of(rgb, bg, CORE_TOLERANCE)

    def touches(b):
        return None if b is None else {"left": b["l"] <= 1, "top": b["t"] <= 1, "right": b["r"] >= w - 1,
                                       "bottom": b["b"] >= h - 1}
    return {"size": [w, h], "background_pixel": list(bg), "edge_samples": len(edge),
            "edge_max_channel_difference": edge_spread, "loose_box": loose, "core_box": core,
            "loose_touches": touches(loose), "core_touches": touches(core),
            "tolerances": {"loose": LOOSE_TOLERANCE, "core": CORE_TOLERANCE}}


def changed_share(a_png, b_png):
    from PIL import Image, ImageChops
    with Image.open(io.BytesIO(a_png)) as a, Image.open(io.BytesIO(b_png)) as b:
        a, b = a.convert("RGB"), b.convert("RGB")
        if a.size != b.size:
            return 1.0
        diff = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > CHANGE_TOLERANCE else 0)
        return round(diff.histogram()[255] / (a.size[0] * a.size[1]), 6)


def settle(page):
    page.evaluate("async()=>{await document.fonts.ready;}")
    page.wait_for_timeout(1000)


def static_facts(browser, html, name, vp, env):
    context = browser.new_context(viewport=vp, device_scale_factor=1, **env)
    page = context.new_page()
    failed = []
    page.on("requestfailed", lambda r: failed.append({"url": r.url, "type": r.resource_type}))
    page.goto(Path(html).resolve().as_uri(), wait_until="load", timeout=60000)
    settle(page)
    facts = pixel_facts(page.screenshot(full_page=False))
    facts["viewport"] = vp
    facts["doc"] = page.evaluate("()=>({scroll_width:document.documentElement.scrollWidth,"
                                 "scroll_height:document.documentElement.scrollHeight})")
    facts["failed_requests"] = failed
    context.close()
    return facts


def dynamic_facts(browser, html, vp, env):
    context = browser.new_context(viewport=vp, device_scale_factor=1, **env)
    page = context.new_page()
    page.goto(Path(html).resolve().as_uri(), wait_until="load", timeout=60000)
    settle(page)
    cx, cy = vp["width"] / 2, vp["height"] / 2
    shots = {"load": page.screenshot()}
    page.wait_for_timeout(2000)
    shots["idle_2s"] = page.screenshot()
    page.mouse.move(cx, cy, steps=5)
    page.mouse.move(cx + 0.12 * vp["width"], cy + 0.06 * vp["height"], steps=8)
    page.wait_for_timeout(500)
    shots["pointer_move"] = page.screenshot()
    page.mouse.move(cx, cy, steps=5)
    page.mouse.down()
    page.mouse.move(cx + 0.2 * vp["width"], cy + 0.1 * vp["height"], steps=12)
    page.mouse.move(cx - 0.15 * vp["width"], cy - 0.08 * vp["height"], steps=12)
    page.mouse.up()
    page.mouse.move(-10, -10)
    page.wait_for_timeout(500)
    shots["drag"] = page.screenshot()
    page.mouse.move(cx, cy)
    page.mouse.wheel(0, 400)
    page.wait_for_timeout(300)
    page.mouse.wheel(0, 400)
    page.wait_for_timeout(500)
    page.mouse.move(-10, -10)
    shots["wheel"] = page.screenshot()
    context.close()
    out = {"viewport": vp, "steps": {}}
    for key, png in shots.items():
        px = pixel_facts(png)
        out["steps"][key] = {"changed_share_vs_load": changed_share(shots["load"], png),
                             "background_pixel": px["background_pixel"],
                             "core_box": px["core_box"], "loose_box": px["loose_box"]}
    return out


def main(request_path, response_path):
    from playwright.sync_api import sync_playwright
    req = json.loads(Path(request_path).read_text(encoding="utf-8"))
    env = {k: v for k, v in req.get("environment", {}).items() if k in ("locale", "timezone_id")}
    out = {"version": VERSION, "viewports": {}, "dynamic": None}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for name, vp in req["viewports"].items():
                out["viewports"][name] = static_facts(browser, req["html"], name, vp, env)
            if req.get("dynamic_viewport"):
                out["dynamic"] = dynamic_facts(browser, req["html"], req["dynamic_viewport"], env)
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
