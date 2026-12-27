"""Case-255: can a person scroll the page at each static size? Separate process, used by light_content_zoom.py.

Usage: python -I page_scroll.py <request.json> <response.json>

The collector's full-document image also shows what a page with hidden overflow never shows a person. Real mouse
wheel (both directions) and End key decide whether that extra area can be reached. Same procedure for GT and every
output. Idea from case-258 (2026-12-27); written before any case-255 model output existed.
"""
import json
import sys
from pathlib import Path


def main(request_path, response_path):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import swiftshader_launch
    swiftshader_launch.install()
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    result = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            for name, (width, height) in request["viewports"].items():
                page = browser.new_page(viewport={"width": width, "height": height}, locale="zh-CN", timezone_id="America/New_York")
                page.goto(Path(request["html"]).resolve().as_uri(), wait_until="load", timeout=45000)
                page.wait_for_timeout(300)
                page.mouse.move(width * 0.6, height * 0.5)
                for dx, dy in ((0, 600), (600, 0)):
                    page.mouse.wheel(dx, dy)
                    page.wait_for_timeout(200)
                page.keyboard.press("End")
                page.wait_for_timeout(300)
                result[name] = page.evaluate("()=>scrollX!==0||scrollY!==0")
                page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
