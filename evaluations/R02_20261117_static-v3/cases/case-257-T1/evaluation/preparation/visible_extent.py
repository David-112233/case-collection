"""Case-257: how much of the page a person can actually reach, per static viewport.

A 3D scene can overflow a page whose overflow is hidden; full-page screenshots then also show that hidden part,
which nobody sees (problem found in case-258). `reach(page)` scrolls with a real mouse wheel and the End key and
returns the reachable extent [width, height] in CSS px: the viewport plus the largest scroll offsets reached. A
full-page screenshot (taken beyond the viewport, without a new layout) cut to that extent is what a person can see.
Used by case_page_facts.py (program proofs) and light_content_zoom.py (images sent to the Judge). No DOM or selector
is read; the same procedure runs for GT and every output.

Usage: python -I visible_extent.py <request.json> <response.json>
"""
import json
import sys
from pathlib import Path

VERSION = "case257-visible-extent/1.0"


def reach(page):
    """Leaves the page scrolled; call it on a page that is not used for screenshots afterwards."""
    size = page.viewport_size
    w, h = size["width"], size["height"]
    far = [0, 0]

    def note():
        page.wait_for_timeout(200)
        x, y = page.evaluate("()=>[window.scrollX,window.scrollY]")
        far[0], far[1] = max(far[0], x), max(far[1], y)
    for x, y in ((w / 2, h / 2), (w - 4, h - 4)):
        page.mouse.move(x, y)
        page.mouse.wheel(0, 20000)
        note()
        page.mouse.wheel(20000, 0)
        note()
    page.keyboard.press("End")
    note()
    return [w + round(far[0]), h + round(far[1])]


def main(request_path, response_path):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import swiftshader_launch
    swiftshader_launch.install()
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    extent = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            for name, vp in request["viewports"].items():
                page = browser.new_page(viewport=vp, device_scale_factor=1, locale="zh-CN", timezone_id="America/New_York")
                page.goto(url, wait_until="load", timeout=30000)
                page.wait_for_timeout(500)
                extent[name] = reach(page)
                page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps({"version": VERSION, "extent": extent}), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
