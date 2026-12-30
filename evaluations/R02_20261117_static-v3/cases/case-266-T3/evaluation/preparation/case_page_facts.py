"""Case-266 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. Screenshot pixels, the eight names' text boxes and text
style, real pointer, wheel and key input, plus the list of running animations right after an action; no selectors.
- Four independent parts run side by side, each in its own browser.
- Each viewport of the rules: case_scene.scene() of the default view, and how far wheel, End and arrow keys move it.
- At 1280x900: for every switch, on a fresh page, one click on the switch, then a second click; for every name one
  click; the first 1.5 s after clicking Patty and Onion; a click left alone for 3 s; everything on; everything off; 2 s of
  stillness by default and with everything on; the pointer resting on a switch, a name and the burger.
Written 2026-12-28 before any case-266 model output existed; GT was used only to check the probe.
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VERSION = "case266-page-facts/1.1"
RUNNING = """()=>document.getAnimations().filter(a=>a.playState==='running'||a.pending).map(a=>{
  const t=a.effect&&a.effect.getComputedTiming?a.effect.getComputedTiming():{};
  return {duration:Number(t.duration)||0,infinite:t.iterations===Infinity};})"""


# Stops every finite animation halfway; the picture then shows the middle of the change, however slow the machine is.
HALFWAY = """()=>{let n=0;for(const a of document.getAnimations()){const t=a.effect&&a.effect.getComputedTiming?a.effect.getComputedTiming():{};
  if(t.iterations===Infinity||!(Number(t.duration)>50))continue;a.pause();a.currentTime=(Number(t.delay)||0)+Number(t.duration)/2;n++;}return n;}"""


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

    def work(part):
        """One of the independent parts, in its own browser."""
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chromium", headless=True)
            try:
                measure(browser, part)
            finally:
                browser.close()

    def measure(browser, part):
        def fresh(vp):
            page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
            page.goto(url, wait_until="load", timeout=45000)
            page.evaluate("async()=>{await document.fonts.ready;}")
            act.outside(page)
            page.wait_for_timeout(700)
            return page

        def reload(page):
            act.run(page, "fresh")

        def group(name, run):
            page = fresh(request["viewports"]["wide"])
            try:
                facts["dynamic"][name] = run(page)
            except Exception as error:
                facts["gaps"][name] = type(error).__name__ + ": " + str(error)[:200]
            finally:
                page.close()

        def brief(scene):
            return {"rows": {n: r["track"] for n, r in scene["rows"].items()}, "card": scene.get("card"), "burger": scene.get("burger")}

        def split(a, b, box):
            """Changed pixels [in the list, everywhere else]."""
            mask = cs.changed(a, b)
            if not box:
                return [0, int(mask.sum())]
            x1, y1, x2, y2 = (int(v) for v in box)
            inside = int(mask[max(0, y1 - 4):y2 + 5, max(0, x1 - 4):x2 + 5].sum())
            return [inside, int(mask.sum()) - inside]

        def clicks(page, names):
            out = {}
            for i, name in enumerate(names):
                if i:
                    reload(page)
                a = act.shot(page); before = act.look(page)
                source = act.press(page, name, wait=500); b = act.shot(page); after = act.look(page)
                act.press(page, name, wait=500); c = act.shot(page)
                reload(page); d = act.shot(page)
                name_source = act.press(page, name, "name", wait=500); e = act.shot(page)
                out[name] = {"before": brief(before), "after": brief(after), "point": source, "changed": cs.changed_px(a, b),
                             "changed_beside": split(a, b, before["list_box"])[1], "second_changed": cs.changed_px(b, c), "restored_diff": cs.changed_px(a, c),
                             "reload_diff": cs.changed_px(a, d), "name_point": name_source, "name_changed": cs.changed_px(d, e), "name_vs_switch": cs.changed_px(b, e)}
            return out

        def follow(page, name):
            """Screenshots taken as fast as possible after a click, compared with the start and the final picture."""
            facts_ = act.look(page); point, _ = act.switch_point(facts_, name)
            if not point:
                return None
            page.mouse.move(*point); page.wait_for_timeout(500); start = act.shot(page)
            page.mouse.click(*point); t0 = time.monotonic(); running = page.evaluate(RUNNING); taken = []
            while True:
                now = (time.monotonic() - t0) * 1000
                taken.append((round(now), act.shot(page)))
                if now > 1500:
                    break
                page.wait_for_timeout(20 if now < 500 else 200)
            final, box = taken[-1][1], facts_["list_box"]
            # the list and the rest separately: a sliding knob is tiny beside the change of the burger
            whole, first, last = split(start, final, box), [split(im, start, box) for _, im in taken], [split(im, final, box) for _, im in taken]
            half = None
            if running:
                reload(page)
                page.mouse.move(*point); page.wait_for_timeout(500); start = act.shot(page)
                page.mouse.click(*point)
                if page.evaluate(HALFWAY):
                    middle = act.shot(page)
                    half = [split(middle, start, box), split(middle, final, box)]
            return {"running": running, "parts": {part: {"changed": whole[i], "halfway": [h[i] for h in half] if half else None,
                                                         "frames": [[t, first[j][i], last[j][i]] for j, (t, _) in enumerate(taken)]}
                                                  for i, part in enumerate(("list", "beside"))}}

        def timing(page):
            out = {"Patty": follow(page, "Patty")}
            reload(page)
            out["Onion"] = follow(page, "Onion")
            return out

        def keep(page):
            """Straight after the click, 0.8 s after the pointer left, and 2.5 s after that."""
            out = {}
            for i, name in enumerate(("Patty", "Onion")):
                if i:
                    reload(page)
                a = act.shot(page); act.press(page, name, wait=0, leave=False); b = act.shot(page)
                act.outside(page); page.wait_for_timeout(800); c = act.shot(page)
                page.wait_for_timeout(2500); d = act.shot(page)
                out[name] = {"at_once": cs.changed_px(a, b), "changed": cs.changed_px(a, c), "changed_later": cs.changed_px(a, d), "drift": cs.changed_px(c, d)}
            return out

        def states(page):
            out = {"default": brief(act.look(page))}
            for name in ("all_on", "all_off"):
                act.run(page, name); out[name] = brief(act.look(page))
            return out

        def idle(page):
            a = act.shot(page); page.wait_for_timeout(2000); b = act.shot(page)
            act.run(page, "all_on"); c = act.shot(page); page.wait_for_timeout(2000); d = act.shot(page)
            return {"default": cs.changed_px(a, b), "all_on": cs.changed_px(c, d)}

        def hover(page):
            a = act.shot(page); out = {}
            for name in ("hover_switch", "hover_name", "hover_burger"):
                source = act.run(page, name); out[name] = [source, cs.changed_px(a, act.shot(page))]; act.run(page, "leave")
            return out

        def views(names):
            for name in names:
                vp = request["viewports"][name]
                page = fresh(vp)
                record = {"viewport": vp, "scene": act.look(page), "scroll": {}, "moved": {}}
                page.mouse.move(vp["width"] - 5, vp["height"] - 5); page.wait_for_timeout(200); rest = act.shot(page)
                for key, act_ in (("wheel", lambda: page.mouse.wheel(0, 800)), ("wheel_x", lambda: page.mouse.wheel(400, 0)),
                                  ("End", lambda: page.keyboard.press("End")), ("ArrowDown", lambda: page.keyboard.press("ArrowDown")),
                                  ("ArrowRight", lambda: page.keyboard.press("ArrowRight"))):
                    act_(); page.wait_for_timeout(250)
                    record["scroll"][key] = page.evaluate("()=>[scrollX,scrollY]"); record["moved"][key] = cs.changed_px(rest, act.shot(page))
                record["gutter"] = page.evaluate("()=>[innerWidth-document.documentElement.clientWidth,innerHeight-document.documentElement.clientHeight]")
                facts["viewports"][name] = record
                page.close()

        if part == "views":
            views(request["viewports"])
            group("hover", hover)
            group("idle", idle)
        elif part == "single":
            for name, run in (("timing", timing), ("keep", keep), ("states", states)):
                group(name, run)
        else:
            group("clicks_" + part, lambda page: clicks(page, act.NAMES[:4] if part == "1" else act.NAMES[4:]))

    with ThreadPoolExecutor(4) as pool:
        for done in [pool.submit(work, part) for part in ("views", "single", "1", "2")]:
            done.result()
    halves = [facts["dynamic"].pop("clicks_" + k, None) for k in "12"]
    if all(halves):
        facts["dynamic"]["clicks"] = {**halves[0], **halves[1]}
    facts["points_used"] = sorted({(u[0], u[2]) for u in act.USED if u[2] not in ("track", "name", "burger")})
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
