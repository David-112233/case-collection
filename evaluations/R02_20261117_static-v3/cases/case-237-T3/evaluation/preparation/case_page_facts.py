"""Case-237 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Adapted from case-236 (separate-process probe). Measures only; verdicts are made
in case_program_proofs.py. Nothing is located by the model's selectors, class
names or DOM structure:
- SR-01.C4 (desktop 1280x800): the document scroll extent, the space classic
  scrollbars take (innerWidth/innerHeight minus clientWidth/clientHeight; zero
  with overlay scrollbars), and the viewport's computed overflow (taken from html,
  or from body when html is visible, as browsers propagate it).
- DR-03.C1 (desktop): screenshots on load, after 2 s and after 4 s idle; then the
  power key is clicked at the point the case-frozen locator (locators/locate_power.js,
  visible text and pointer cursor only) returns, the pointer leaves, and screenshots
  follow 1 s, 3 s and 5 s after the click. Reported: the changed-pixel share of each
  pair, and whether the locator found a point.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case237-page-facts/1.0"
CHANGE_TOLERANCE = 8    # per-channel difference that counts a pixel as changed between two screenshots
HERE = Path(__file__).resolve().parent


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


def open_page(browser, html, vp, env):
    context = browser.new_context(viewport=vp, device_scale_factor=1, **env)
    page = context.new_page()
    page.goto(Path(html).resolve().as_uri(), wait_until="load", timeout=60000)
    settle(page)
    return context, page


def document_facts(browser, html, vp, env):
    context, page = open_page(browser, html, vp, env)
    facts = page.evaluate("""()=>{const se=document.scrollingElement||document.documentElement;
      return {inner_width:innerWidth,inner_height:innerHeight,client_width:se.clientWidth,client_height:se.clientHeight,
              scroll_width:se.scrollWidth,scroll_height:se.scrollHeight,
              vertical_scrollbar_px:innerWidth-se.clientWidth,horizontal_scrollbar_px:innerHeight-se.clientHeight,
              viewport_overflow:(()=>{const h=getComputedStyle(document.documentElement),b=getComputedStyle(document.body);
                const src=(h.overflowX==='visible'&&h.overflowY==='visible')?b:h;
                const v=x=>x==='visible'?'auto':x;return {x:v(src.overflowX),y:v(src.overflowY),
                from:src===h?'html':'body'}})()}}""")
    facts["viewport"] = vp
    context.close()
    return facts


def idle_facts(browser, html, vp, env):
    context, page = open_page(browser, html, vp, env)
    shots = {"default_0": page.screenshot()}
    page.wait_for_timeout(2000)
    shots["default_2s"] = page.screenshot()
    page.wait_for_timeout(2000)
    shots["default_4s"] = page.screenshot()
    point = page.evaluate((HERE / "locators/locate_power.js").read_text(encoding="utf-8"))
    out = {"viewport": vp, "power_point": point, "pairs": {}}
    if point:
        page.mouse.click(point["x"], point["y"])
        page.mouse.move(-10, -10)
        page.wait_for_timeout(1000)
        shots["power_on_1s"] = page.screenshot()
        page.wait_for_timeout(2000)
        shots["power_on_3s"] = page.screenshot()
        page.wait_for_timeout(2000)
        shots["power_on_5s"] = page.screenshot()
    context.close()
    for a, b in (("default_0", "default_2s"), ("default_2s", "default_4s"), ("default_0", "power_on_1s"),
                 ("power_on_1s", "power_on_3s"), ("power_on_3s", "power_on_5s")):
        if a in shots and b in shots:
            out["pairs"][a + "->" + b] = changed_share(shots[a], shots[b])
    return out


def main(request_path, response_path):
    from playwright.sync_api import sync_playwright
    req = json.loads(Path(request_path).read_text(encoding="utf-8"))
    env = {k: v for k, v in req.get("environment", {}).items() if k in ("locale", "timezone_id")}
    vp = req["viewport"]
    out = {"version": VERSION, "document": None, "idle": None}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            out["document"] = document_facts(browser, req["html"], vp, env)
            out["idle"] = idle_facts(browser, req["html"], vp, env)
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
