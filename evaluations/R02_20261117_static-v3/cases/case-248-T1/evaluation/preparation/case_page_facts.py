"""Case-248 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Adapted from case-244 (separate-process probe). Measures only; verdicts are made in
case_program_proofs.py. Nothing is located by the model's selectors or class names:
- Static viewports (wide 1280x800, narrow 375x812): the top-left background pixel and
  samples along the top, left and right viewport edges (screenshot; the bottom edge cuts
  through the scrolling content); document scroll size, and whether the
  page actually scrolls under the mouse wheel (read the scroll position back).
- Images: every rendered <img> element (generic DOM API, document.images) with its
  absolute URL, alt attribute, natural size, rendered box and object-fit; CSS
  background images that use one of the input's three image URLs are counted too.
  Images are grouped by the input's three URLs; per URL the leftmost one is the
  original and the rightmost one the folded poster.
- DR-01 (wide): screenshots on load, after 2 s idle, with the pointer resting over the
  first row's two images, and after one click on each (pointer moved out); for each the
  share of changed pixels against the load screenshot.
Written 2026-12-22 before any case-248 model output exists; GT was used only to
check that the probe measures what it should.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case248-page-facts/1.0"
CHANGE_TOLERANCE = 8    # per-channel difference that counts a pixel as changed between two screenshots
EDGE_STEP = 40          # spacing of the viewport-edge samples
URLS = ["https://assets.codepen.io/1025350/schitts-creek.png",
        "https://assets.codepen.io/1025350/newfoundglory.png",
        "https://assets.codepen.io/1025350/paper-heart.png"]

IMAGES_JS = """(urls) => {
  const box = e => { const b = e.getBoundingClientRect();
    return {x: b.left + scrollX, y: b.top + scrollY, w: b.width, h: b.height}; };
  const imgs = [...document.images].map(i => ({src: i.currentSrc || i.src, alt: i.getAttribute('alt'),
    natural: [i.naturalWidth, i.naturalHeight], complete: i.complete, box: box(i),
    object_fit: getComputedStyle(i).objectFit, visible: getComputedStyle(i).visibility !== 'hidden' &&
    getComputedStyle(i).display !== 'none'}));
  const bg = [];
  for (const e of document.querySelectorAll('*')) {
    const v = getComputedStyle(e).backgroundImage;
    if (v && v !== 'none') for (const u of urls) if (v.includes(u)) bg.push({url: u, box: box(e)});
  }
  return {imgs, bg};
}"""


def pixel_facts(png_bytes):
    from PIL import Image
    with Image.open(io.BytesIO(png_bytes)) as image:
        rgb = image.convert("RGB")
    w, h = rgb.size
    bg = rgb.getpixel((0, 0))
    edge = []
    for x in range(0, w, EDGE_STEP):       # top edge only: the bottom edge cuts through scrolling content
        edge += [rgb.getpixel((x, 0))]
    for y in range(0, h, EDGE_STEP):
        edge += [rgb.getpixel((0, y)), rgb.getpixel((w - 1, y))]
    edge_spread = max(max(abs(p[i] - bg[i]) for i in range(3)) for p in edge)
    return {"size": [w, h], "background_pixel": list(bg), "edge_samples": len(edge),
            "edge_max_channel_difference": edge_spread}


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


def scroll_facts(page, vp):
    """Scroll as a user would (mouse wheel), not by script: overflow:hidden blocks the wheel but not scrollTo()."""
    out = page.evaluate("""() => { const d = document.documentElement;
      return {scroll_width: d.scrollWidth, scroll_height: d.scrollHeight, inner_width: innerWidth, inner_height: innerHeight}; }""")
    page.mouse.move(vp["width"] / 2, vp["height"] / 2)
    page.mouse.wheel(0, 5000)
    page.wait_for_timeout(600)
    out["max_scroll_y"] = page.evaluate("() => scrollY")
    page.mouse.wheel(5000, 0)
    page.wait_for_timeout(600)
    out["max_scroll_x"] = page.evaluate("() => scrollX")
    page.evaluate("() => scrollTo(0, 0)")
    page.mouse.move(-10, -10)
    page.wait_for_timeout(300)
    return out


def static_facts(browser, html, vp, env):
    context = browser.new_context(viewport=vp, device_scale_factor=1, **env)
    page = context.new_page()
    failed = []
    page.on("requestfailed", lambda r: failed.append({"url": r.url, "type": r.resource_type}))
    page.goto(Path(html).resolve().as_uri(), wait_until="load", timeout=60000)
    settle(page)
    facts = pixel_facts(page.screenshot(full_page=False))
    facts["viewport"] = vp
    facts["doc"] = scroll_facts(page, vp)
    facts["images"] = page.evaluate(IMAGES_JS, URLS)
    facts["failed_requests"] = failed
    context.close()
    return facts


def first_row_points(images):
    pts = []
    for url in URLS[:1]:
        same = [i for i in images["imgs"] if i["src"] == url and i["box"]["w"] > 0]
        for i in same:
            b = i["box"]
            pts.append((b["x"] + b["w"] / 2, b["y"] + min(b["h"], 600) / 2))
    return pts


def dynamic_facts(browser, html, vp, env, images):
    context = browser.new_context(viewport=vp, device_scale_factor=1, **env)
    page = context.new_page()
    page.goto(Path(html).resolve().as_uri(), wait_until="load", timeout=60000)
    settle(page)
    points = [(x, y) for x, y in first_row_points(images) if 0 <= x < vp["width"] and 0 <= y < vp["height"]]
    if not points:
        points = [(vp["width"] * 0.37, vp["height"] * 0.35), (vp["width"] * 0.63, vp["height"] * 0.35)]
    shots = {"load": page.screenshot()}
    page.wait_for_timeout(2000)
    shots["idle_2s"] = page.screenshot()
    for x, y in points:
        page.mouse.move(x, y, steps=6)
        page.wait_for_timeout(400)
    page.wait_for_timeout(500)
    shots["hover"] = page.screenshot()
    url_before = page.url
    for x, y in points:
        page.mouse.click(x, y)
        page.wait_for_timeout(300)
    page.mouse.move(-10, -10)
    page.wait_for_timeout(1000)
    shots["click"] = page.screenshot()
    navigated = page.url != url_before or len(context.pages) > 1
    context.close()
    out = {"viewport": vp, "points": points, "navigated_after_click": navigated, "steps": {}}
    for key, png in shots.items():
        out["steps"][key] = {"changed_share_vs_load": changed_share(shots["load"], png),
                             "background_pixel": pixel_facts(png)["background_pixel"]}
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
                out["viewports"][name] = static_facts(browser, req["html"], vp, env)
            if req.get("dynamic_viewport"):
                out["dynamic"] = dynamic_facts(browser, req["html"], req["dynamic_viewport"], env,
                                               out["viewports"].get("wide", {}).get("images", {"imgs": []}))
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
