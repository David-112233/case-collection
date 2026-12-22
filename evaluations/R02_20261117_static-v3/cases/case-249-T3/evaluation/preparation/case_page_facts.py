"""Case-249 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Structure copied from case-246's probe (separate process, SwiftShader flags). Measures only; verdicts are made
in case_program_proofs.py. The play key is found by the case-frozen point locator (locators/locate_play.js, the
same file the collector uses), never by the model's selectors, class names or DOM structure. Measurements:
- Scroll (SR-01.C3), at 1280x800 and 500x800: scroll range, scrollbar gutters, and whether window.scrollTo moves.
- At 1280x800, pointer outside the page content (bottom-right corner):
  default on load and after 2 s idle (DR-01.C1); click the play key, pointer outside, screenshots started about
  0, 100, 200 and 400 ms after the click (DR-01.C4), then the playing state 1 s after the click and 2 s later
  (DR-01.C1); click again, 1 s (back); the whole toggle done a second time (DR-02.C1); then a press-and-drag of
  200 px across the middle of the page, where the input puts the walkman, with a screenshot mid-drag and after
  release (DR-01.C2).
- Sound (DR-01.C3): an init script records media-element play/playing events, AudioContext creation and
  start() of Web Audio source nodes during the whole sequence.
Written 2026-12-22 before any case-249 model output was read; GT was used only to check the probe.
"""
import io
import json
import sys
import time
from pathlib import Path

VERSION = "case249-page-facts/1.0"
CHANGE_TOLERANCE = 8    # per-channel difference that counts a pixel as changed between two screenshots
SCROLL_JS = """()=>{const d=document.documentElement;
 const before=[window.scrollX,window.scrollY]; window.scrollTo(100000,100000);
 const moved=[window.scrollX,window.scrollY]; window.scrollTo(0,0);
 return {inner:[window.innerWidth,window.innerHeight],client:[d.clientWidth,d.clientHeight],
         scroll:[d.scrollWidth,d.scrollHeight],before:before,after_scroll_to:moved};}"""
SOUND_INIT = """(()=>{const log=[];window.__c249_sound=log;
 const M=HTMLMediaElement.prototype, play=M.play;
 M.play=function(){log.push({kind:'media_play_call',tag:this.tagName,muted:!!this.muted});return play.apply(this,arguments);};
 document.addEventListener('playing',e=>log.push({kind:'media_playing',tag:e.target&&e.target.tagName}),true);
 for(const name of ['AudioContext','webkitAudioContext']){const C=window[name]; if(!C) continue;
   window[name]=new Proxy(C,{construct(t,a){log.push({kind:'audio_context'});return Reflect.construct(t,a);}});}
 for(const name of ['AudioScheduledSourceNode','AudioBufferSourceNode','OscillatorNode','ConstantSourceNode']){
   const C=window[name]; if(!C||!C.prototype||!Object.prototype.hasOwnProperty.call(C.prototype,'start')) continue;
   const s=C.prototype.start; C.prototype.start=function(){log.push({kind:'source_start',node:name});return s.apply(this,arguments);};}
 const sp=window.speechSynthesis; if(sp&&sp.speak){const k=sp.speak.bind(sp); sp.speak=function(u){log.push({kind:'speech'});return k(u);};}
})();"""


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


def drag(page, W, H, outside, before, playing):
    """Press and drag 200 px across the middle of the page (where the input puts the walkman)."""
    cx, cy = round(W * 0.5), round(H * 0.55)
    page.mouse.move(cx, cy)
    page.mouse.down()
    page.mouse.move(cx + 100, cy, steps=10)
    mid = page.screenshot()
    page.mouse.move(cx + 200, cy, steps=10)
    page.mouse.up()
    page.mouse.move(*outside)
    page.wait_for_timeout(500)
    after = page.screenshot()
    return {"start": [cx, cy], "end": [cx + 200, cy], "mid_vs_before": changed_share(before, mid),
            "after_vs_before": changed_share(before, after),
            "after_vs_playing": changed_share(playing, after) if playing else None}


def dynamic(browser, url, vp, env, locator):
    W, H = vp["width"], vp["height"]
    context = browser.new_context(viewport=vp, device_scale_factor=1, **env)
    context.add_init_script(SOUND_INIT)
    page = context.new_page()
    out = {"viewport": vp}
    try:
        page.goto(url, wait_until="load", timeout=30000)
        settle(page)
        outside = (W - 1, H - 1)
        page.mouse.move(*outside)
        shots = {"default": page.screenshot()}
        page.wait_for_timeout(2000)
        shots["default_2s"] = page.screenshot()
        out["idle_default_share"] = changed_share(shots["default"], shots["default_2s"])
        point = page.evaluate(locator)
        out["locator"] = point
        if not point:
            out["drag"] = drag(page, W, H, outside, shots["default_2s"], None)
            return out, shots
        x, y = point["x"], point["y"]

        def toggle(label, timeline=False):
            page.mouse.click(x, y)
            clicked = time.monotonic()
            page.mouse.move(*outside)
            if timeline:
                frames = []
                for target_ms in (0, 100, 200, 400):
                    wait = target_ms - (time.monotonic() - clicked) * 1000
                    if wait > 0:
                        page.wait_for_timeout(wait)
                    started = (time.monotonic() - clicked) * 1000
                    png = page.screenshot()
                    frames.append({"target_ms": target_ms, "started_ms": round(started, 1),
                                   "ended_ms": round((time.monotonic() - clicked) * 1000, 1), "png": png})
                out["timeline"] = frames
            wait = 1000 - (time.monotonic() - clicked) * 1000
            if wait > 0:
                page.wait_for_timeout(wait)
            shots[label] = page.screenshot()

        toggle("playing", timeline=True)
        page.wait_for_timeout(2000)
        shots["playing_2s"] = page.screenshot()
        out["idle_playing_share"] = changed_share(shots["playing"], shots["playing_2s"])
        toggle("back")
        toggle("playing_b")
        toggle("back_b")
        out["toggle"] = {
            "default_vs_playing": changed_share(shots["default"], shots["playing"]),
            "playing_vs_back": changed_share(shots["playing"], shots["back"]),
            "default_vs_back": changed_share(shots["default"], shots["back"]),
            "playing_vs_playing_b": changed_share(shots["playing"], shots["playing_b"]),
            "default_vs_playing_b": changed_share(shots["default"], shots["playing_b"]),
            "default_vs_back_b": changed_share(shots["default"], shots["back_b"]),
            "back_vs_playing_b": changed_share(shots["back"], shots["playing_b"]),
            "playing_b_vs_back_b": changed_share(shots["playing_b"], shots["back_b"])}
        frames = out.pop("timeline")
        out["switching"] = [{"target_ms": f["target_ms"], "started_ms": f["started_ms"], "ended_ms": f["ended_ms"],
                             "vs_default": changed_share(shots["default"], f["png"]),
                             "vs_playing": changed_share(shots["playing"], f["png"])} for f in frames]
        out["drag"] = drag(page, W, H, outside, shots["back_b"], shots["playing"])
        return out, shots
    finally:
        try:
            out["sound_events"] = page.evaluate("()=>window.__c249_sound||null")
        except Exception:
            out["sound_events"] = None
        context.close()


def main(request_path, response_path):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import swiftshader_launch
    swiftshader_launch.install()
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    env = request.get("environment", {})
    locator = Path(request["locator"]).read_text(encoding="utf-8")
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
            facts["dynamic"], shots = dynamic(browser, url, request["dynamic_viewport"], env, locator)
            if request.get("save_dir"):
                for key, png in shots.items():
                    Path(request["save_dir"], key + ".png").write_bytes(png)
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
