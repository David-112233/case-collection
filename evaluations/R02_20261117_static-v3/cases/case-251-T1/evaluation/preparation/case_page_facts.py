"""Case-251 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Adapted from case-244 (separate-process probe). Measures only; verdicts are made in
case_program_proofs.py. Nothing is located by the model's selectors or class names:
- photo: whether the frozen photo file name (input F1) occurs in the HTML source, in the
  computed background-image of the root or body, and whether it was loaded;
- font: loaded FontFace families, and the first family of the computed font-family of
  every element that directly holds visible text (generic DOM walk);
- horizontal scroll at three viewports: try to scroll right and read scrollX back;
- DR-01 (1280x900): screenshots on load, after 2 s idle, with the pointer resting over
  points where the input puts the four cards, after clicking there (pointer moved out),
  and while resizing across the breakpoint (700 <-> 600 wide; 50 ms against 1 s after the
  resize); for each, the share of changed pixels.
Written 2026-12-22 before any case-251 model output exists; GT was used only to check
that the probe measures what it should.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case251-page-facts/1.0"
PHOTO = "kreator_rockharz_july_2018.jpg"
CHANGE_TOLERANCE = 8    # per-channel difference that counts a pixel as changed between two screenshots

FONTS_JS = r"""()=>[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family.replace(/["']/g,'').toLowerCase())"""

TEXT_FONTS_JS = r"""() => {
  const out = [];
  const walker = document.createTreeWalker(document.body || document.documentElement, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  while (walker.nextNode()) {
    const node = walker.currentNode;
    if (!node.textContent.trim()) continue;
    const el = node.parentElement;
    if (!el || seen.has(el)) continue;
    seen.add(el);
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    if (cs.visibility === 'hidden' || cs.display === 'none' || r.width === 0 || r.height === 0) continue;
    const first = cs.fontFamily.split(',')[0].trim().replace(/^["']|["']$/g, '').toLowerCase();
    out.push({tag: el.tagName.toLowerCase(), first_family: first, chars: node.textContent.trim().length});
  }
  return out;
}"""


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
    page.wait_for_timeout(1500)


def open_page(browser, html, vp, env, log=None):
    context = browser.new_context(viewport=vp, device_scale_factor=1, **env)
    page = context.new_page()
    if log is not None:
        page.on("requestfinished", lambda r: log.append({"url": r.url, "type": r.resource_type, "ok": True}))
        page.on("requestfailed", lambda r: log.append({"url": r.url, "type": r.resource_type, "ok": False}))
    page.goto(Path(html).resolve().as_uri(), wait_until="load", timeout=60000)
    settle(page)
    return context, page


def static_facts(browser, html, vp, env):
    log = []
    context, page = open_page(browser, html, vp, env, log)
    facts = {"viewport": vp}
    facts["background"] = page.evaluate("""()=>({root:getComputedStyle(document.documentElement).backgroundImage,
        body: document.body ? getComputedStyle(document.body).backgroundImage : null})""")
    facts["fonts_loaded"] = page.evaluate(FONTS_JS)
    facts["text_fonts"] = page.evaluate(TEXT_FONTS_JS)
    facts["scroll"] = page.evaluate("""()=>{const before=window.scrollX; window.scrollTo(400, window.scrollY);
        const after=window.scrollX; window.scrollTo(0, window.scrollY);
        return {scroll_width: document.documentElement.scrollWidth, inner_width: window.innerWidth, scroll_x_after_try: after, before};}""")
    facts["requests"] = log
    context.close()
    return facts


POINT_X = [640, 440, 900]
POINT_Y = [96, 272, 448, 624]   # where the input puts the four cards on a 1280x900 page (top 16, height ~160, gap 16)


def dynamic_facts(browser, html, env):
    vp = {"width": 1280, "height": 900}
    context, page = open_page(browser, html, vp, env)
    shots = {"load": page.screenshot()}
    page.wait_for_timeout(2000)
    shots["idle_2s"] = page.screenshot()
    hover_shares = []
    for y in POINT_Y:
        for x in POINT_X:
            page.mouse.move(x, y, steps=4)
            page.wait_for_timeout(250)
            hover_shares.append(changed_share(shots["idle_2s"], page.screenshot()))
    page.mouse.move(5, 895)
    page.wait_for_timeout(500)
    for y in POINT_Y:
        page.mouse.click(640, y)
        page.wait_for_timeout(150)
    page.mouse.move(5, 895)
    page.wait_for_timeout(1000)
    shots["click"] = page.screenshot()
    resize = {}
    for name, (w1, w2) in {"to_narrow": (700, 600), "to_wide": (600, 700)}.items():
        page.set_viewport_size({"width": w1, "height": 900})
        page.wait_for_timeout(1500)
        page.set_viewport_size({"width": w2, "height": 900})
        page.wait_for_timeout(50)
        early = page.screenshot()
        page.wait_for_timeout(1000)
        late = page.screenshot()
        resize[name] = changed_share(early, late)
    context.close()
    return {"viewport": vp, "idle_2s_changed_share": changed_share(shots["load"], shots["idle_2s"]),
            "hover_changed_shares": hover_shares, "hover_max_changed_share": max(hover_shares),
            "click_changed_share": changed_share(shots["idle_2s"], shots["click"]),
            "resize_changed_share": resize}


def main(request_path, response_path):
    from playwright.sync_api import sync_playwright
    req = json.loads(Path(request_path).read_text(encoding="utf-8"))
    env = {k: v for k, v in req.get("environment", {}).items() if k in ("locale", "timezone_id")}
    source = Path(req["html"]).read_text(encoding="utf-8", errors="replace")
    out = {"version": VERSION, "photo_in_source": PHOTO in source, "viewports": {}, "dynamic": None}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for name, vp in req["viewports"].items():
                out["viewports"][name] = static_facts(browser, req["html"], vp, env)
            if req.get("dynamic", True):
                out["dynamic"] = dynamic_facts(browser, req["html"], env)
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
