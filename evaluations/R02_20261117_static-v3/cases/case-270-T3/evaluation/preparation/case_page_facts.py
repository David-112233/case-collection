"""Case-270 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. Sources: screenshot pixels, real pointer and wheel input,
the rendered text and computed style of the button (found by its words) and the list of running animations.
- Each viewport of the rules: case_scene.scene(), the button, how far a real wheel, End and the arrow keys move the page.
- At 1280x900, one fresh page per group: pointing at the button and leaving; one click, the pointer moved away, a second
  click; the first moments after pointing, leaving and each click; 2 s of stillness without and with the wire frame;
  pointing at and clicking the heart, the base and the empty background.
Written 2026-12-28 before any case-270 model output existed; GT was used only to check the probe.
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VERSION = "case270-page-facts/1.0"
RUNNING = """()=>document.getAnimations().filter(a=>a.playState==='running'||a.pending).map(a=>{
  const t=a.effect&&a.effect.getComputedTiming?a.effect.getComputedTiming():{};
  return {duration:Number(t.duration)||0,infinite:t.iterations===Infinity};})"""
OTHER_TEXT = r"""()=>{const out=[],walk=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
 while(walk.nextNode()){const n=walk.currentNode,e=n.parentElement;if(!n.data.trim()||e.closest('script,style,noscript,template,title,desc'))continue;
  const r=document.createRange();r.selectNodeContents(n);const b=r.getBoundingClientRect(),c=getComputedStyle(e);
  if(b.width>1&&b.height>1&&c.visibility!=='hidden'&&Number(c.opacity)>0.05&&b.right>0&&b.bottom>0&&b.left<innerWidth&&b.top<innerHeight)out.push(n.data.trim().slice(0,60));}
 return out.slice(0,40);}"""


def main(request_path, response_path):
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(here.parents[5] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    import case_actions as act
    import case_scene as cs
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    env = request.get("environment", {})
    facts = {"version": VERSION, "scene_version": cs.VERSION, "actions_version": act.VERSION, "viewports": {}, "dynamic": {}, "gaps": {}}
    shot = lambda page: cs.load(page.screenshot())

    def look(page):
        """Button facts and paint of the current state."""
        b, a = cs.button(page), shot(page)
        return dict(b, paint=cs.button_paint(a, b)) if b else None, a

    def fresh(browser, vp):
        page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
        page.goto(url, wait_until="load", timeout=45000)
        page.evaluate("async()=>{await document.fonts.ready;}")
        act.outside(page)
        page.wait_for_timeout(1200)
        return page

    def group(browser, name, run):
        page = fresh(browser, request["viewports"]["wide"])
        try:
            facts["dynamic"][name] = run(page)
        except Exception as error:
            facts["gaps"][name] = type(error).__name__ + ": " + str(error)[:200]
        finally:
            page.close()

    def pointing(page):
        default, a = look(page); act.op_hover_button(page); hover, b = look(page); act.op_leave(page); left, c = look(page)
        return {"default": default, "hover": hover, "left": left, "hover_px": cs.changed_px(a, b), "left_px": cs.changed_px(a, c)}

    def click(page):
        default, a = look(page); scene = cs.scene(a, default)
        act.op_hover_button(page); hover, _ = look(page); act.op_leave(page)
        page.mouse.click(*act.target(page)); page.wait_for_timeout(500); pressed, on = look(page)
        act.outside(page); page.wait_for_timeout(500); checked, b = look(page); page.wait_for_timeout(1500); later, c = look(page)
        result = {"default": default, "hover": hover, "pressed": pressed, "checked": checked, "later": later, "scene_before": scene, "scene_after": cs.scene(c, default),
                  "wire_with_pointer": cs.wire(a, on, scene, default), "wire": cs.wire(a, c, scene, default),
                  "changed": cs.changed_px(a, c), "changed_with_pointer": cs.changed_px(a, on),
                  "left_outside_px": cs.changed_outside(on, c, default), "drift_px": cs.changed_px(b, c)}
        act.op_click_button_away(page); off, d = look(page)
        result.update(off=off, restored_px=cs.changed_px(a, d), second_px=cs.changed_px(c, d))
        return result

    def follow(page, action, start, until):
        """Screenshots taken as fast as possible after an action, compared with the start and the final picture."""
        action(); t0 = time.monotonic(); running = page.evaluate(RUNNING); taken = []
        while True:
            now = (time.monotonic() - t0) * 1000
            taken.append((round(now), shot(page)))
            if now > until:
                break
            page.wait_for_timeout(20 if now < 500 else 200)
        final = taken[-1][1]
        return {"changed": cs.changed_px(start, final), "running": running,
                "frames": [[t, cs.changed_px(im, start), cs.changed_px(im, final)] for t, im in taken]}, final

    def pointing_time(page):
        a = shot(page); x, y = act.target(page)
        on, b = follow(page, lambda: page.mouse.move(x, y), a, 1200)
        off, _ = follow(page, lambda: act.outside(page), b, 1200)
        return {"on": on, "off": off}

    def click_time(page):
        x, y = act.target(page); page.mouse.move(x, y); page.wait_for_timeout(700); a = shot(page)
        first, b = follow(page, lambda: page.mouse.click(x, y), a, 1500)
        second, _ = follow(page, lambda: page.mouse.click(x, y), b, 1500)
        return {"first": first, "second": second}

    def idle(page):
        a = shot(page); page.wait_for_timeout(2000); b = shot(page)
        act.op_click_button_away(page); c = shot(page); page.wait_for_timeout(2000); d = shot(page)
        return {"default": cs.changed_px(a, b), "clicked": cs.changed_px(c, d)}

    def elsewhere(page):
        """The heart moves on some pages; every place is taken from the loaded page and tried from there."""
        a = shot(page); found, out = act.places(page), {}
        for name, (x, y) in found.items():
            page.mouse.move(x, y, steps=8); page.wait_for_timeout(400); out[name + "_point"] = cs.changed_px(a, shot(page))
            page.mouse.click(x, y); page.wait_for_timeout(700); out[name + "_click"] = cs.changed_px(a, shot(page))
        page.mouse.move(*found["heart"]); page.mouse.down(); page.mouse.move(found["heart"][0] + 120, found["heart"][1] + 40, steps=8)
        page.wait_for_timeout(300); out["heart_drag"] = cs.changed_px(a, shot(page)); page.mouse.up()
        return out

    def viewport(browser, name, vp):
        page = fresh(browser, vp)
        button, a = look(page); record = {"viewport": vp, "button": button, "scene": cs.scene(a, button), "scroll": {}, "moved": {}}
        if name == "wide":
            record.update(texts=page.evaluate(OTHER_TEXT), flat_share=cs.flat_share(a))
        page.mouse.move(vp["width"] - 5, vp["height"] - 5); page.wait_for_timeout(300); rest = shot(page)
        for key, act_ in (("wheel", lambda: page.mouse.wheel(0, 800)), ("wheel_x", lambda: page.mouse.wheel(400, 0)),
                          ("End", lambda: page.keyboard.press("End")), ("ArrowDown", lambda: page.keyboard.press("ArrowDown")),
                          ("ArrowRight", lambda: page.keyboard.press("ArrowRight"))):
            act_(); page.wait_for_timeout(300)
            record["scroll"][key] = page.evaluate("()=>[scrollX,scrollY]"); record["moved"][key] = cs.changed_px(rest, shot(page))
        record["gutter"] = page.evaluate("()=>[innerWidth-document.documentElement.clientWidth,innerHeight-document.documentElement.clientHeight]")
        facts["viewports"][name] = record
        page.close()

    def session(jobs):
        """Jobs of one browser, one after the other; sessions without timing run side by side."""
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chromium", headless=True)
            try:
                for job in jobs:
                    job(browser)
            finally:
                browser.close()

    view = lambda name: lambda browser: viewport(browser, name, request["viewports"][name])
    run = lambda name, fn: lambda browser: group(browser, name, fn)
    names = list(request["viewports"])
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(session, [[view(n) for n in names[::2]] + [run("pointing", pointing)], [view(n) for n in names[1::2]] + [run("idle", idle)],
                                [run("click", click), run("elsewhere", elsewhere)]]))
    session([run("pointing_time", pointing_time), run("click_time", click_time)])      # timing alone on the machine
    facts["viewports"] = {n: facts["viewports"][n] for n in names}
    facts["points_used"] = sorted({(u[0], u[2]) for u in act.USED})
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
