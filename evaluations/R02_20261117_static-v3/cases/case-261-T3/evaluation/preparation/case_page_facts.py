"""Case-261 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. Screenshot pixels, real pointer and wheel input, plus the
list of running animations right after an action; no selectors.
- Each viewport of the rules: case_scene.scene() of the default view, and how far a real mouse wheel, End and the
  arrow keys move the page.
- At 1280x900, one fresh page per group: pointing (staircase, away, ball, away); the first 1.2 s after pointing and
  after leaving; one click with the pointer moved away, 2 s later, pointing at the turned staircase, a second click;
  a click on the ball; the first 1.5 s after each click; 2 s of stillness in both views.
Written 2026-12-27 before any case-261 model output existed; GT was used only to check the probe.
"""
import json
import sys
import time
from pathlib import Path

VERSION = "case261-page-facts/1.0"
RUNNING = """()=>document.getAnimations().filter(a=>a.playState==='running'||a.pending).map(a=>{
  const t=a.effect&&a.effect.getComputedTiming?a.effect.getComputedTiming():{};
  return {duration:Number(t.duration)||0,infinite:t.iterations===Infinity};})"""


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
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)

        def fresh(vp):
            page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
            page.goto(url, wait_until="load", timeout=45000)
            page.evaluate("async()=>{await document.fonts.ready;}")
            act.outside(page)
            page.wait_for_timeout(1200)
            return page

        def group(name, run):
            page = fresh(request["viewports"]["wide"])
            try:
                facts["dynamic"][name] = run(page)
            except Exception as error:
                facts["gaps"][name] = type(error).__name__ + ": " + str(error)[:200]
            finally:
                page.close()

        def pointing(page):
            a = shot(page); scene, masks = cs.scene(a)
            act.op_hover_stairs(page); b = shot(page); act.op_leave(page); c = shot(page)
            act.op_hover_ball(page); d = shot(page); act.op_leave(page); e = shot(page)
            return {"scene": scene, "stairs": cs.arrow(a, b, masks)[0], "ball": cs.arrow(a, d, masks)[0],
                    "stairs_changed": cs.changed_px(a, b), "ball_changed": cs.changed_px(a, d),
                    "left_changed": [cs.changed_px(a, c), cs.changed_px(a, e)]}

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
            a = shot(page); x, y = act.target(page, "stairs")
            on, b = follow(page, lambda: page.mouse.move(x, y), a, 1200)
            off, _ = follow(page, lambda: act.outside(page), b, 1200)
            return {"on": on, "off": off}

        def click_time(page):
            x, y = act.target(page, "stairs"); page.mouse.move(x, y); page.wait_for_timeout(600); a = shot(page)
            first, _ = follow(page, lambda: page.mouse.click(x, y), a, 1500)
            act.op_leave(page); x, y = act.target(page, "stairs"); page.mouse.move(x, y); page.wait_for_timeout(600); b = shot(page)
            second, _ = follow(page, lambda: page.mouse.click(x, y), b, 1500)
            return {"first": first, "second": second}

        def click(page):
            a = shot(page); scene_a, masks_a = cs.scene(a)
            act.op_hover_stairs(page); arrow_a, mask_a = cs.arrow(a, shot(page), masks_a); act.op_leave(page)
            x, y = act.target(page, "stairs"); page.mouse.click(x, y); page.wait_for_timeout(500); on = shot(page)
            act.outside(page); page.wait_for_timeout(400); b = shot(page); page.wait_for_timeout(2000); later = shot(page)
            scene_b, masks_b = cs.scene(later)
            result = {"before": scene_a, "after": scene_b, "changed": cs.changed_px(a, b), "changed_later": cs.changed_px(a, later),
                      "drift": cs.changed_px(b, later), "changed_with_pointer": cs.changed_px(a, on), "arrow_before": arrow_a}
            act.op_hover_stairs(page); arrow_b, mask_b = cs.arrow(later, shot(page), masks_b); act.op_leave(page)
            result["arrow_after"] = arrow_b
            if mask_a is not None and mask_b is not None:
                result["arrow_same"], result["arrow_mirrored"] = cs.overlap(mask_a, mask_b), cs.overlap(mask_a[:, ::-1], mask_b)
                third = max(1, mask_b.shape[1] // 3)
                result["arrow_after_thirds"] = [int(mask_b[:, :third].sum()), int(mask_b[:, -third:].sum())]
            act.op_click_stairs_away(page); twice = shot(page)
            result.update(second_changed=cs.changed_px(later, twice), restored_diff=cs.changed_px(a, twice))
            return result

        def click_ball(page):
            a = shot(page); act.op_click_ball_away(page); b = shot(page)
            return {"changed": cs.changed_px(a, b)}

        def idle(page):
            a = shot(page); page.wait_for_timeout(2000); b = shot(page)
            act.op_click_stairs_away(page); c = shot(page); page.wait_for_timeout(2000); d = shot(page)
            return {"default": cs.changed_px(a, b), "clicked": cs.changed_px(c, d)}

        try:
            for name, vp in request["viewports"].items():
                page = fresh(vp)
                rest = shot(page); record = {"viewport": vp, "scene": cs.scene(rest)[0], "scroll": {}, "moved": {}}
                page.mouse.move(vp["width"] - 5, vp["height"] - 5); page.wait_for_timeout(300); rest = shot(page)
                for key, act_ in (("wheel", lambda: page.mouse.wheel(0, 800)), ("wheel_x", lambda: page.mouse.wheel(400, 0)),
                                  ("End", lambda: page.keyboard.press("End")), ("ArrowDown", lambda: page.keyboard.press("ArrowDown")),
                                  ("ArrowRight", lambda: page.keyboard.press("ArrowRight"))):
                    act_(); page.wait_for_timeout(300)
                    record["scroll"][key] = page.evaluate("()=>[scrollX,scrollY]"); record["moved"][key] = cs.changed_px(rest, shot(page))
                record["gutter"] = page.evaluate("()=>[innerWidth-document.documentElement.clientWidth,innerHeight-document.documentElement.clientHeight]")
                facts["viewports"][name] = record
                page.close()
            for name, run in (("pointing", pointing), ("pointing_time", pointing_time), ("click", click), ("click_ball", click_ball),
                              ("click_time", click_time), ("idle", idle)):
                group(name, run)
        finally:
            browser.close()
    facts["points_used"] = sorted({(u[0], u[2]) for u in act.USED})
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
