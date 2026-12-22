"""Case-243 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Copied in structure from case-236 (separate-process probe). Measures only; verdicts are made in
case_program_proofs.py. Nothing is located by the model's selectors, class names or DOM structure:
- Scroll (SR-1.1.C3), at 1280x800 and 1000x800: the window's scroll range and scrollbar gutters
  (window.innerWidth/innerHeight against documentElement.clientWidth/clientHeight), and whether a
  programmatic window.scrollTo moves the view.
- Still view (DR-M1.C1), at 1280x800: the share of changed pixels between the screenshot on load and
  the screenshot after 2 s idle with the pointer outside.
Chromium runs with the SwiftShader flags (swiftshader_launch.py), as for every capture of this case.
Written 2026-12-22 before reading any case-243 model output; GT was used only to check the probe.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case243-page-facts/1.0"
CHANGE_TOLERANCE = 8    # per-channel difference that counts a pixel as changed between two screenshots
SCROLL_JS = """()=>{const d=document.documentElement;
 const before=[window.scrollX,window.scrollY]; window.scrollTo(100000,100000);
 const moved=[window.scrollX,window.scrollY]; window.scrollTo(0,0);
 return {inner:[window.innerWidth,window.innerHeight],client:[d.clientWidth,d.clientHeight],
         scroll:[d.scrollWidth,d.scrollHeight],before:before,after_scroll_to:moved};}"""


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


def main(request_path, response_path):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import swiftshader_launch
    swiftshader_launch.install()
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    env = request.get("environment", {})
    facts = {"version": VERSION, "viewports": {}, "dynamic": None}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            for name, vp in request["viewports"].items():
                page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
                page.goto(url, wait_until="load", timeout=30000)
                settle(page)
                facts["viewports"][name] = {"viewport": vp, "scroll": page.evaluate(SCROLL_JS)}
                page.close()
            vp = request["dynamic_viewport"]
            page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
            page.goto(url, wait_until="load", timeout=30000)
            settle(page)
            page.mouse.move(vp["width"] - 1, vp["height"] - 1)
            first = page.screenshot()
            page.wait_for_timeout(2000)
            second = page.screenshot()
            facts["dynamic"] = {"viewport": vp, "idle_2s_changed_share": changed_share(first, second)}
            page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
