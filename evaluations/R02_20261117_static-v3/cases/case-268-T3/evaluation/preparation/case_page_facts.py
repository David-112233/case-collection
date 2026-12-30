"""Case-268 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. Screenshot pixels, the page's own text runs, real pointer
and wheel input, plus the list of running animations right after an action; no selectors.
- Each viewport of the rules: body box, hint words and drawn letters, and how far wheel, End and the arrow keys move
  the page, with the envelope closed and after a click on it.
- At 1280x900, one fresh page per group: a click on the envelope (picture, text, hint and letter still drawn?), closing
  by the envelope and by the letter, a click on the flap, clicks on the hint and on blank places in both states, the
  first 1.5 s after opening and closing, pointing at the envelope, 2 s of stillness in both states.
- The groups run in four browsers side by side; the two that measure time run alone afterwards.
- Font files or font stylesheets that failed to load are listed: text widths then say nothing about the page.
Written 2026-12-28 before any case-268 model output existed; GT was used only to check the probe.
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VERSION = "case268-page-facts/1.0"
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
    lost = set()
    shot = lambda page: cs.load(page.screenshot())
    text = lambda page: page.evaluate(cs.TEXT_JS)

    def session(jobs):
        """Run jobs [(name, viewport, function)] one after another in a browser of their own."""
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chromium", headless=True)
            try:
                for name, vp, run in jobs:
                    page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
                    page.on("requestfailed", lambda r: lost.add(r.url[:160]) if r.resource_type in ("font", "stylesheet") else None)
                    page.on("response", lambda r: lost.add(r.url[:160]) if r.status >= 400 and r.request.resource_type in ("font", "stylesheet") else None)
                    try:
                        page.goto(url, wait_until="load", timeout=45000)
                        page.evaluate("async()=>{await document.fonts.ready;}")
                        act.outside(page)
                        page.wait_for_timeout(1200)
                        done = run(page)
                        (facts["viewports"] if name in request["viewports"] else facts["dynamic"])[name] = done
                    except Exception as error:
                        facts["gaps"][name] = type(error).__name__ + ": " + str(error)[:200]
                    finally:
                        page.close()
            finally:
                browser.close()

    def drawn(page, found, before):
        """Pixels that change when these words are painted transparent (0: nobody could see them), and the smallest
        share of changed pixels in one line of the words (0: that line is covered or cut)."""
        if not found:
            return 0, 0
        page.evaluate(cs.HIDE_JS, found["runs"]); page.wait_for_timeout(1200)
        mask = cs.changed(before, shot(page)); parts = []
        for q in found["rects"]:
            part = mask[max(0, int(q[1])):max(0, int(q[3]) + 1), max(0, int(q[0])):max(0, int(q[2]) + 1)]
            parts.append(float(part.mean()) if part.size else 0.0)
        return int(mask.sum()), round(min(parts), 4)

    def opened(page):
        a = shot(page); scene_a = cs.scene(a)[0]; act.op_open(page); b = shot(page); page.wait_for_timeout(1500); later = shot(page)
        runs = text(page)
        result = {"before": scene_a, "after": cs.scene(later)[0], "changed": cs.changed_px(a, b), "changed_later": cs.changed_px(a, later), "drift": cs.changed_px(b, later),
                  "letter": cs.find(runs, cs.LETTER), "hint": cs.find(runs, cs.HINT), "plain": cs.join(runs)[2][:600]}
        result["hint_drawn_px"], _ = drawn(page, result["hint"], later)
        middle = shot(page)
        result["letter_drawn_px"], result["letter_line_share"] = drawn(page, result["letter"], middle)
        return result

    def closing(page):
        a = shot(page); act.op_open(page); b = shot(page); act.op_close(page); c = shot(page)
        return {"opened": cs.changed_px(a, b), "second": cs.changed_px(b, c), "restored_diff": cs.changed_px(a, c)}

    def closing_by_letter(page):
        a = shot(page); act.op_open(page); b = shot(page); found = act.op_close_by_letter(page); c = shot(page)
        return {"opened": cs.changed_px(a, b), "second": cs.changed_px(b, c), "restored_diff": cs.changed_px(a, c), "found": found}

    def flap(page):
        a = shot(page); act._click(page, "flap"); b = shot(page); act.op_leave(page)
        return {"changed": cs.changed_px(a, b), "changed_later": cs.changed_px(a, shot(page))}

    def outside(page):
        a = shot(page); result = {}
        for name in ("hint", "blank"):
            found = act.OPS["click_" + name](page); result[name] = cs.changed_px(a, shot(page)); result[name + "_found"] = found
        act.op_fresh(page); start = shot(page); act.op_open(page); b = shot(page); result["opened"] = cs.changed_px(start, b)
        for name in ("blank_left", "blank_right", "blank_above"):
            found = act.OPS["click_" + name](page); result[name] = cs.changed_px(b, shot(page)); result[name + "_found"] = found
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
                "frames": [[t, cs.changed_px(im, start), cs.changed_px(im, final)] for t, im in taken]}

    def click_time(page):
        x, y = act.target(page, "envelope"); page.mouse.move(x, y); page.wait_for_timeout(600)
        first = follow(page, lambda: page.mouse.click(x, y), shot(page), 1500)
        act.op_leave(page); u, v = act.target(page, "open_envelope"); page.mouse.move(u, v); page.wait_for_timeout(600)
        second = follow(page, lambda: page.mouse.click(u, v), shot(page), 1500)
        return {"open": first, "close": second}

    def hover(page):
        a = shot(page); act.op_hover_envelope(page)
        return {"changed": cs.changed_px(a, shot(page))}

    def idle(page):
        a = shot(page); page.wait_for_timeout(2000); b = shot(page)
        act.op_open(page); c = shot(page); page.wait_for_timeout(2000); d = shot(page)
        return {"closed": cs.changed_px(a, b), "open": cs.changed_px(c, d)}

    def scroll(page, vp):
        record = {"scroll": {}, "moved": {}}
        page.mouse.move(vp["width"] - 5, vp["height"] - 5); page.wait_for_timeout(300); rest = shot(page)
        for key, act_ in (("wheel", lambda: page.mouse.wheel(0, 800)), ("wheel_x", lambda: page.mouse.wheel(400, 0)),
                          ("End", lambda: page.keyboard.press("End")), ("ArrowDown", lambda: page.keyboard.press("ArrowDown")),
                          ("ArrowRight", lambda: page.keyboard.press("ArrowRight"))):
            act_(); page.wait_for_timeout(250)
            record["scroll"][key] = page.evaluate("()=>[scrollX,scrollY]"); record["moved"][key] = cs.changed_px(rest, shot(page))
        record["gutter"] = page.evaluate("()=>[innerWidth-document.documentElement.clientWidth,innerHeight-document.documentElement.clientHeight]")
        return record

    def outside_body(a):
        """Drawn pixels that do not belong to the largest body."""
        _, masks = cs.scene(a)
        return int((masks["content"] & ~cs.grow(masks["body"], 2)).sum())

    def viewport(vp):
        def run(page):
            a = shot(page); s = cs.scene(a)[0]; runs = text(page); hint = cs.find(runs, cs.HINT)
            record = {"viewport": vp, "scene": s, "hint": hint, "hint_ink": cs.ink(a, s, hint["box"]) if hint else None,
                      "text": cs.join(runs)[2][:600], "outside_px": outside_body(a), "pictures": page.evaluate("()=>document.querySelectorAll('svg,canvas,img,object,iframe').length"),
                      "closed": scroll(page, vp)}
            if record["hint_ink"]:
                record["hint_colour"] = cs.darkest(a, record["hint_ink"])
            act.op_fresh(page); act.op_open(page)
            record["open"] = scroll(page, vp)
            return record
        return run

    views, wide = request["viewports"], request["viewports"]["wide"]
    side_by_side = [[("wide", wide, viewport(wide)), ("hover", wide, hover)],
                    [("xwide", views["xwide"], viewport(views["xwide"])), ("flap", wide, flap)],
                    [("narrow", views["narrow"], viewport(views["narrow"])), ("closing", wide, closing), ("closing_by_letter", wide, closing_by_letter)],
                    [("outside", wide, outside), ("opened", wide, opened)]]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(session, side_by_side))
    session([("click_time", wide, click_time), ("idle", wide, idle)])
    facts["fonts_lost"] = sorted(lost)
    facts["points_used"] = sorted({(u[0], u[2]) for u in act.USED})
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
