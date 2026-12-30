"""Case-267 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. Pixels, real pointer and wheel input, and the list of
running animations right after the pointer moved; no selectors.
- three page sizes: what is on the page (sandwich_picture.scene) and whether wheel or keys move it;
- 1280x900 at double scale: the closed and the spread sandwich, layer by layer;
- 1280x900 on fresh pages: three rounds of pointing and leaving; the first 1.5 s after each; staying on the spread
  sandwich, first in its middle, then on the raised top; 2 s of stillness in both states.
Written 2026-12-28 before any case-267 model output existed; GT was used only to check the probe.
"""
import json
import sys
import time
from pathlib import Path

VERSION = "case267-page-facts/1.0"
RUNNING = """()=>document.getAnimations().filter(a=>a.playState==='running'||a.pending).map(a=>{
  const t=a.effect&&a.effect.getComputedTiming?a.effect.getComputedTiming():{};
  return {duration:Number(t.duration)||0,infinite:t.iterations===Infinity};})"""


def main(request_path, response_path):
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(here.parents[5] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    import case_actions as act
    import sandwich_picture as pic
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url, env, sizes = Path(request["html"]).resolve().as_uri(), request.get("environment", {}), request["viewports"]
    facts = {"version": VERSION, "picture_version": pic.VERSION, "actions_version": act.VERSION, "viewports": {}, "dynamic": {}, "gaps": {}}
    shot = lambda page: pic.load(page.screenshot())

    def look(page):
        """Closed and spread sandwich at double scale."""
        s = 2
        a = shot(page); closed, m = pic.scene(a, s)
        act.op_hover(page); b = shot(page); spread, n = pic.scene(b, s)
        out = {"closed": closed, "spread": spread, "changed": pic.changed_px(a, b) / s / s}
        if closed["sandwich"]:
            upper = pic.upper_slice_closed(m, s)
            if upper is not None:
                closed["upper"] = pic.front_edge(upper, a, s); closed["cheese_shadow"] = pic.cheese_shadow(a, m, upper, s)
                closed["back_edge"] = pic.back_edge(a, upper, s)
            closed["holes"] = pic.holes(a, m, s)
            closed["shadow"] = pic.shadow_facts(a, m, s, m["sandwich"] & m["tan"])
            closed["rim"] = pic.tomato_rim(a, m, s)
        if spread["sandwich"]:
            two = pic.slices(n, s)
            if two:
                spread["upper"], spread["lower"] = (pic.front_edge(x, b, s) for x in two)
                closed["shadow"] = pic.shadow_facts(a, m, s, two[1])
                spread["cheese_tones"] = pic.cheese_tones(b, n)
            spread["holes"], spread["tomato"] = pic.holes(b, n, s), pic.tomato_facts(b, n, s)
            spread["lettuce"] = pic.lettuce_facts(b, n, s); spread["rim"] = pic.tomato_rim(b, n, s)
        both = pic.changed(a, b)
        if closed["bubble"]:
            out["bubble_changed"] = round(float((both & pic.grow(m["bubble"], 3 * s)).sum() / m["bubble"].sum()), 4)
        if closed["sandwich"]:
            x0, y0, x1, y1 = closed["sandwich"]; cut = int((y1 - .12 * (y1 - y0)) * s)
            low = m["sandwich"].copy(); low[:cut] = False
            out["foot_changed"] = round(float((both & low).sum() / max(1, low.sum())), 4)
            out["shadow_changed"] = round(float((both & pic.shrink(m["shadow"] & ~n["sandwich"], s)).sum() / max(1, m["shadow"].sum())), 4)
        return out

    def rounds(page):
        a = shot(page); on, off, same = [], [], []; first = None
        for _ in range(3):
            act.op_hover(page); b = shot(page); act.op_leave(page); c = shot(page)
            first = b if first is None else first
            on.append(pic.changed_px(a, b)); off.append(pic.changed_px(a, c)); same.append(pic.changed_px(first, b))
        return {"on": on, "left": off, "same_as_first": same}

    def follow(page, move, start, until):
        move(); t0 = time.monotonic(); running = page.evaluate(RUNNING); taken = []
        while True:
            now = (time.monotonic() - t0) * 1000
            taken.append((round(now), shot(page)))
            if now > until:
                break
            page.wait_for_timeout(20 if now < 500 else 200)
        final = taken[-1][1]
        return {"changed": pic.changed_px(start, final), "running": running,
                "frames": [[t, pic.changed_px(im, start), pic.changed_px(im, final)] for t, im in taken]}, final

    def timing(page):
        a = shot(page); x, y = act.point(page)
        on, b = follow(page, lambda: page.mouse.move(x, y), a, 1500)
        off, _ = follow(page, lambda: act.outside(page), b, 1500)
        return {"on": on, "off": off}

    def hold(page):
        """Stay in the middle, with one-pixel moves as a real hand makes them; then on the raised top."""
        a = shot(page); x, y = act.point(page); page.mouse.move(x, y); act.settle(page); b = shot(page)
        middle = []
        for i in range(18):
            page.mouse.move(x + i % 2, y); page.wait_for_timeout(110); now = shot(page); middle.append(pic.changed_px(b, now))
        closed_again = pic.changed_px(a, now)
        act.op_hover_top(page); tx, ty = act.USED[-1][1]; c = shot(page); top = [pic.changed_px(b, c)]
        for i in range(12):
            page.mouse.move(tx + i % 2, ty); page.wait_for_timeout(110); top.append(pic.changed_px(b, shot(page)))
        return {"spread_px": pic.changed_px(a, b), "middle": middle, "last_against_closed": closed_again, "top": top, "top_point": [tx, ty]}

    def idle(page):
        out = {}
        for name in ("closed", "spread"):
            if name == "spread":
                act.op_hover(page)
            a = shot(page); d = []
            for wait in (300, 700, 1000):
                page.wait_for_timeout(wait); d.append(pic.changed_px(a, shot(page)))
            out[name] = max(d)
        return out

    def size(name):
        def run(page):
            vp = sizes[name]
            record = {"viewport": vp, "scene": pic.scene(shot(page))[0], "scroll": {}, "moved": {}}
            page.mouse.move(vp["width"] - 4, vp["height"] - 4); page.wait_for_timeout(200); rest = shot(page)
            for key, move in (("wheel", lambda: page.mouse.wheel(0, 800)), ("wheel_x", lambda: page.mouse.wheel(400, 0)),
                              ("End", lambda: page.keyboard.press("End")), ("ArrowRight", lambda: page.keyboard.press("ArrowRight"))):
                move(); page.wait_for_timeout(200)
                record["scroll"][key] = page.evaluate("()=>[scrollX,scrollY]"); record["moved"][key] = pic.changed_px(rest, shot(page))
            record["gutter"] = page.evaluate("()=>[innerWidth-document.documentElement.clientWidth,innerHeight-document.documentElement.clientHeight]")
            return record
        return run

    jobs = [("viewports", n, n, 1, size(n)) for n in sizes] + [("dynamic", n, "wide", scale, run) for n, scale, run in
            (("look", 2, look), ("rounds", 1, rounds), ("timing", 1, timing), ("hold", 1, hold), ("idle", 1, idle))]

    def worker(part):
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chromium", headless=True)
            try:
                for place, name, vp, scale, run in part:
                    page = browser.new_page(viewport=sizes[vp], device_scale_factor=scale, **env)
                    try:
                        page.goto(url, wait_until="load", timeout=45000)
                        page.evaluate("async()=>{await document.fonts.ready;}")
                        act.outside(page); page.wait_for_timeout(1000)
                        facts[place][name] = run(page)
                    except Exception as error:
                        facts["gaps"][name] = type(error).__name__ + ": " + str(error)[:300]
                    finally:
                        page.close()
            finally:
                browser.close()
    worker(jobs)          # one after another: a busy machine must not blur the timing group
    facts["points_used"] = sorted({(u[0], u[2]) for u in act.USED})
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
