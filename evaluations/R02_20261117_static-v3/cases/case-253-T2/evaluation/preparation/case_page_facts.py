"""Case-253 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Copied in structure from case-243 (separate-process probe). Measures only; verdicts are made in
case_program_proofs.py. Nothing is located by the model's selectors, class names or DOM structure:
- Scroll (SR-01.C8), at 1280x800, 1920x1080 and 375x667: scroll range, scrollbar gutters and whether
  window.scrollTo moves the view.
- Content box (SR-01.C6), at 1280x800 and 1920x1080: bounding box of pixels that differ from the
  top-left pixel by more than a fixed tolerance.
- Key timing (DR-01.C3/C5/C7/C8), at 1280x800, keyboard focus on the page: screenshot with no key held;
  key 5 held: animations running right after keydown, screenshots right after keydown, at 0.3 s and at
  1.2 s; key 5 released: animations right after keyup, screenshots right after keyup and 0.3 s later;
  letter A and Space held: screenshots at 0.3 s. Each comparison is the share of changed pixels.
- Still view (DR-02.C1/C2), at 1280x800: changed-pixel share between load and 2 s idle, and between the
  2 s idle screenshot and the screenshots with the pointer on the page centre and after a click there.
Chromium runs with the SwiftShader flags (swiftshader_launch.py), as for every capture of this case.
Written 2026-12-22 before any case-253 model output existed; GT was used only to check the probe.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case253-page-facts/1.0"
CHANGE_TOLERANCE = 8    # per-channel difference that counts a pixel as changed between two screenshots
BOX_TOLERANCE = 12      # per-channel difference from the top-left pixel that counts as content
SCROLL_JS = """()=>{const d=document.documentElement;
 const before=[window.scrollX,window.scrollY]; window.scrollTo(100000,100000);
 const moved=[window.scrollX,window.scrollY]; window.scrollTo(0,0);
 return {inner:[window.innerWidth,window.innerHeight],client:[d.clientWidth,d.clientHeight],
         scroll:[d.scrollWidth,d.scrollHeight],before:before,after_scroll_to:moved};}"""
RUNNING = "()=>document.getAnimations().filter(a=>a.playState==='running').length"


def changed_share(a_png, b_png):
    from PIL import Image, ImageChops
    with Image.open(io.BytesIO(a_png)) as a, Image.open(io.BytesIO(b_png)) as b:
        a, b = a.convert("RGB"), b.convert("RGB")
        if a.size != b.size:
            return 1.0
        diff = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > CHANGE_TOLERANCE else 0)
        return round(diff.histogram()[255] / (a.size[0] * a.size[1]), 6)


def content_box(png):
    from PIL import Image, ImageChops
    with Image.open(io.BytesIO(png)) as image:
        rgb = image.convert("RGB")
        background = Image.new("RGB", rgb.size, rgb.getpixel((0, 0)))
        mask = ImageChops.difference(rgb, background).convert("L").point(lambda v: 255 if v > BOX_TOLERANCE else 0)
        box = mask.getbbox()
        return {"size": list(rgb.size), "box": list(box) if box else None}


def settle(page):
    page.evaluate("async()=>{await document.fonts.ready;}")
    page.wait_for_timeout(1000)


def main(request_path, response_path):
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here))
    sys.path.insert(0, str(here.parents[5]))
    import swiftshader_launch
    swiftshader_launch.install()
    from key_actions import key
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    env = request.get("environment", {})
    facts = {"version": VERSION, "viewports": {}, "keys": None, "still": None}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            for name, vp in request["viewports"].items():
                page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
                page.goto(url, wait_until="load", timeout=30000)
                settle(page)
                page.mouse.move(vp["width"] - 1, vp["height"] - 1)
                facts["viewports"][name] = {"viewport": vp, "scroll": page.evaluate(SCROLL_JS),
                                            "content": content_box(page.screenshot())}
                page.close()
            vp = request["dynamic_viewport"]
            page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
            page.goto(url, wait_until="load", timeout=30000)
            settle(page)
            page.mouse.move(vp["width"] - 1, vp["height"] - 1)
            default = page.screenshot()
            key(page, "down", "5")
            running_down = page.evaluate(RUNNING)
            early = page.screenshot()
            page.wait_for_timeout(300)
            held = page.screenshot()
            page.wait_for_timeout(900)
            held_long = page.screenshot()
            key(page, "up", "5")
            running_up = page.evaluate(RUNNING)
            released_early = page.screenshot()
            page.wait_for_timeout(300)
            released = page.screenshot()
            others = {}
            for name in ("a", "Space"):
                key(page, "down", name)
                page.wait_for_timeout(300)
                shot = page.screenshot()
                key(page, "up", name)
                page.wait_for_timeout(300)
                others[name] = changed_share(default, shot)
            facts["keys"] = {"viewport": vp, "running_after_keydown": running_down, "running_after_keyup": running_up,
                             "held_vs_default": changed_share(default, held),
                             "early_vs_held": changed_share(early, held),
                             "held_long_vs_held": changed_share(held, held_long),
                             "held_long_vs_default": changed_share(default, held_long),
                             "released_early_vs_released": changed_share(released_early, released),
                             "released_vs_default": changed_share(default, released),
                             "other_keys_vs_default": others}
            page.close()
            page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
            page.goto(url, wait_until="load", timeout=30000)
            settle(page)
            page.mouse.move(vp["width"] - 1, vp["height"] - 1)
            first = page.screenshot()
            page.wait_for_timeout(2000)
            second = page.screenshot()
            page.mouse.move(vp["width"] / 2, vp["height"] / 2)
            page.wait_for_timeout(300)
            hover = page.screenshot()
            page.mouse.click(vp["width"] / 2, vp["height"] / 2)
            page.mouse.move(vp["width"] - 1, vp["height"] - 1)
            page.wait_for_timeout(300)
            clicked = page.screenshot()
            facts["still"] = {"viewport": vp, "idle_2s_changed_share": changed_share(first, second),
                              "hover_changed_share": changed_share(second, hover),
                              "click_changed_share": changed_share(second, clicked)}
            page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
