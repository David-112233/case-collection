"""Case-246 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Copied from case-243's probe (separate process, SwiftShader flags) with one addition. Measures only;
verdicts are made in case_program_proofs.py. Nothing is located by the model's selectors, class names
or DOM structure:
- Scroll (SR-01.C8), at 500x800, 1280x900 and 1920x1080: the window's scroll range and scrollbar gutters
  (window.innerWidth/innerHeight against documentElement.clientWidth/clientHeight), and whether a
  programmatic window.scrollTo moves the view.
- Still view (DR-01.C1), at 1280x900: the share of changed pixels between the screenshot on load and the
  screenshot after 2 s idle with the pointer outside.
- Hover and click (DR-01.C2, case-246 addition), at 1280x900 after the idle screenshot: the pointer rests
  in turn on five fixed points of the middle of the page, where the input puts the bookcase and the books,
  then on the walls near the top-left and top-right, a screenshot is taken while it rests on the middle
  point; then two clicks in the middle and one on the wall, pointer moved out, screenshot. Each is compared
  with the 2 s idle screenshot.
Chromium runs with the SwiftShader flags (swiftshader_launch.py), as for every capture of this case.
Written 2026-12-22 before any case-246 model output existed; GT was used only to check the probe.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case246-page-facts/1.0"
CHANGE_TOLERANCE = 8    # per-channel difference that counts a pixel as changed between two screenshots
SCROLL_JS = """()=>{const d=document.documentElement;
 const before=[window.scrollX,window.scrollY]; window.scrollTo(100000,100000);
 const moved=[window.scrollX,window.scrollY]; window.scrollTo(0,0);
 return {inner:[window.innerWidth,window.innerHeight],client:[d.clientWidth,d.clientHeight],
         scroll:[d.scrollWidth,d.scrollHeight],before:before,after_scroll_to:moved};}"""
# fractions of the 1280x900 viewport: middle of the page (bookcase and books), then the two upper corners (walls)
HOVER_POINTS = [(0.5, 0.5), (0.38, 0.4), (0.62, 0.3), (0.45, 0.65), (0.6, 0.55), (0.08, 0.08), (0.92, 0.08)]
CLICK_POINTS = [(0.5, 0.5), (0.4, 0.6), (0.08, 0.08)]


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
            W, H = vp["width"], vp["height"]
            page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
            page.goto(url, wait_until="load", timeout=30000)
            settle(page)
            page.mouse.move(W - 1, H - 1)
            first = page.screenshot()
            page.wait_for_timeout(2000)
            idle = page.screenshot()
            hover_shares = []
            for fx, fy in HOVER_POINTS:
                page.mouse.move(round(fx * W), round(fy * H), steps=5)
                page.wait_for_timeout(400)
                hover_shares.append(changed_share(idle, page.screenshot()))
            for fx, fy in CLICK_POINTS:
                page.mouse.click(round(fx * W), round(fy * H))
                page.wait_for_timeout(300)
            page.mouse.move(W - 1, H - 1)
            page.wait_for_timeout(1000)
            after_click = page.screenshot()
            facts["dynamic"] = {"viewport": vp, "idle_2s_changed_share": changed_share(first, idle),
                                "hover_changed_shares": hover_shares,
                                "after_click_changed_share": changed_share(idle, after_click),
                                "hover_points": HOVER_POINTS, "click_points": CLICK_POINTS}
            page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
