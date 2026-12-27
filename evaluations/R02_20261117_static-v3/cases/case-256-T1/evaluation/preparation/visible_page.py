"""Case-256: the part of a page a person can really reach, per viewport.

Usage: python -I visible_page.py <request.json> <response.json>

The collector's full-document image also contains overflow that the page hides (overflow:hidden): letters hanging past
the page edge make the image wider or taller than anything a person can see, and a border then no longer sits at the
image edge. Reachable size = viewport + how far real mouse wheel and End / ArrowRight input move the window.
window.scrollTo is not used: it also moves a page whose overflow is hidden. No selector or DOM fact is used; the same
for GT and every output. Used by light_content_zoom.py (Judge images) and case_page_facts.py (program checks).
"""
import json
import sys
from pathlib import Path

VERSION = "case256-visible-page/1.0"
POSITION = "()=>[window.scrollX,window.scrollY]"


def _settled(page):
    last = page.evaluate(POSITION)
    for _ in range(20):
        page.wait_for_timeout(150)
        now = page.evaluate(POSITION)
        if now == last:
            return now
        last = now
    return last


def user_scroll(page):
    """Largest [x, y] window scroll reached by real input; the page is left where the input moved it."""
    vp = page.viewport_size
    page.mouse.move(vp["width"] / 2, vp["height"] / 2)
    page.mouse.wheel(0, 100000)
    y = _settled(page)[1]
    if y == 0:
        page.keyboard.press("End")
        y = _settled(page)[1]
    page.mouse.wheel(100000, 0)
    x = _settled(page)[0]
    if x == 0:
        for _ in range(3):
            page.keyboard.press("ArrowRight")
        x = _settled(page)[0]
    return [round(x), round(y)]


def visible_crop(image, viewport, scroll):
    """Cut an image that starts at the document origin down to the reachable part (never enlarges)."""
    w = min(image.width, viewport["width"] + scroll[0])
    h = min(image.height, viewport["height"] + scroll[1])
    # 2 px slack: a rounded document size is not hidden overflow
    w = image.width if image.width - w <= 2 else w
    h = image.height if image.height - h <= 2 else h
    return image if (w, h) == image.size else image.crop((0, 0, w, h))


def main(request_path, response_path):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import swiftshader_launch
    swiftshader_launch.install()
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    out = {"version": VERSION, "scroll": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            for name, vp in request["viewports"].items():
                page = browser.new_page(viewport=vp, device_scale_factor=1, locale="zh-CN", timezone_id="America/New_York")
                page.goto(url, wait_until="load", timeout=30000)
                page.evaluate("async()=>{await document.fonts.ready;}")
                page.wait_for_timeout(500)
                out["scroll"][name] = user_scroll(page)
                page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
