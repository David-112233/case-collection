"""Case-247 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Copied in structure from case-243 (separate-process probe, SwiftShader flags). Measures only; verdicts are
made in case_program_proofs.py. Nothing is located by the model's selectors, class names or DOM structure:
- Scroll (SR-01.C3), at 1280x800 and 500x800: the window's scroll range and scrollbar gutters, and whether a
  programmatic window.scrollTo moves the view (as case-243).
- One click sequence at 1280x800 (DR-01.C1/C2/C3, DR-03.C1/C6). Click points come from the case-frozen
  locators (locators/locate_light.js, locate_zoom.js, locate_zoom_back.js: accessibility names, pointer
  cursor, bottom-right placement); the pointer leaves the page after every click. Screenshots: on load,
  after 2 s and 4 s; click light, 100 ms / 2 s / 4 s / 6 s after; click light again (2 s); click light and
  click light once more (2 s each); click zoom, 100 ms / 2 s / 4 s / 6 s after; click zoom again (2 s); click
  zoom and zoom again once more (2 s each). Reported: the changed-pixel share of named screenshot pairs and
  each locator's point (null when it found none).
- Sound (DR-01.C2): an init script counts AudioContext constructions, media play() calls and speech
  synthesis calls; after the sequence, the state of every audio/video element and audio context.
Written 2026-12-22 after the rules freeze and before reading any case-247 model output; GT and synthetic
GT variants were used only to check the probe.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case247-page-facts/1.0"
CHANGE_TOLERANCE = 8    # per-channel difference that counts a pixel as changed between two screenshots
HERE = Path(__file__).resolve().parent
SCROLL_JS = """()=>{const d=document.documentElement;
 const before=[window.scrollX,window.scrollY]; window.scrollTo(100000,100000);
 const moved=[window.scrollX,window.scrollY]; window.scrollTo(0,0);
 return {inner:[window.innerWidth,window.innerHeight],client:[d.clientWidth,d.clientHeight],
         scroll:[d.scrollWidth,d.scrollHeight],before:before,after_scroll_to:moved};}"""
AUDIO_HOOK = """(()=>{const c={audio_context:0,media_play:0,speech:0};window.__case247Sound=c;window.__case247Ctx=[];
 for(const n of ['AudioContext','webkitAudioContext']){const O=window[n];if(!O)continue;
  const W=function(...a){c.audio_context++;const x=new O(...a);window.__case247Ctx.push(x);return x;};
  W.prototype=O.prototype;Object.setPrototypeOf(W,O);window[n]=W;}
 const play=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(...a){c.media_play++;return play.apply(this,a);};
 if(window.speechSynthesis){const s=speechSynthesis.speak.bind(speechSynthesis);speechSynthesis.speak=u=>{c.speech++;return s(u);};}})();"""
SOUND_JS = """()=>({counts:window.__case247Sound||null,
 media:[...document.querySelectorAll('audio,video')].map(m=>({tag:m.tagName,paused:m.paused,muted:m.muted,volume:m.volume,
   current_time:m.currentTime,autoplay:m.autoplay,has_source:!!(m.currentSrc||m.src)})),
 contexts:(window.__case247Ctx||[]).map(x=>x.state)})"""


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


def locate(page, mode):
    try:
        return page.evaluate((HERE / "locators" / ("locate_" + mode + ".js")).read_text(encoding="utf-8"))
    except Exception:
        return None


def sequence(page, vp):
    shots, points = {}, {}
    page.mouse.move(vp["width"] - 1, 1)
    page.mouse.move(-10, -10)

    def shot(name):
        shots[name] = page.screenshot()

    def click(mode, label):
        point = locate(page, mode)
        points[label] = point
        if not point:
            return False
        page.mouse.click(point["x"], point["y"])
        page.mouse.move(-10, -10)
        return True

    shot("d0"); page.wait_for_timeout(2000); shot("d2"); page.wait_for_timeout(2000); shot("d4")
    light_ok = click("light", "light_1")
    if light_ok:
        page.wait_for_timeout(100); shot("n100"); page.wait_for_timeout(1900); shot("n2")
        page.wait_for_timeout(2000); shot("n4"); page.wait_for_timeout(2000); shot("n6")
        if click("light", "light_2"):
            page.wait_for_timeout(2000); shot("back1")
            if click("light", "light_3"):
                page.wait_for_timeout(2000); shot("n_again")
                if click("light", "light_4"):
                    page.wait_for_timeout(2000); shot("back2")
    # The zoom part starts from the day view; skip it if the light toggles left the page in another state.
    zoom_from_day = (not light_ok) or "back2" in shots
    if zoom_from_day and click("zoom", "zoom_1"):
        page.wait_for_timeout(100); shot("z100"); page.wait_for_timeout(1900); shot("z2")
        page.wait_for_timeout(2000); shot("z4"); page.wait_for_timeout(2000); shot("z6")
        if click("zoom_back", "zoom_back_1"):
            page.wait_for_timeout(2000); shot("zback1")
            if click("zoom", "zoom_2"):
                page.wait_for_timeout(2000); shot("z_again")
                if click("zoom_back", "zoom_back_2"):
                    page.wait_for_timeout(2000); shot("zback2")
    pairs = {}
    for a, b in (("d0", "d2"), ("d2", "d4"), ("d4", "n100"), ("n100", "n2"), ("d4", "n2"), ("n2", "n4"), ("n4", "n6"),
                 ("d4", "back1"), ("n2", "back1"), ("n2", "n_again"), ("d4", "back2"),
                 ("d4", "z100"), ("z100", "z2"), ("d4", "z2"), ("z2", "z4"), ("z4", "z6"),
                 ("d4", "zback1"), ("z2", "zback1"), ("z2", "z_again"), ("d4", "zback2")):
        if a in shots and b in shots:
            pairs[a + "->" + b] = changed_share(shots[a], shots[b])
    return {"viewport": vp, "points": points, "pairs": pairs, "shots": sorted(shots)}


def main(request_path, response_path):
    sys.path.insert(0, str(HERE))
    import swiftshader_launch
    swiftshader_launch.install()
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    env = request.get("environment", {})
    facts = {"version": VERSION, "viewports": {}, "dynamic": None, "sound": None}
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
            page.add_init_script(AUDIO_HOOK)
            page.goto(url, wait_until="load", timeout=30000)
            settle(page)
            facts["dynamic"] = sequence(page, vp)
            facts["sound"] = page.evaluate(SOUND_JS)
            page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
