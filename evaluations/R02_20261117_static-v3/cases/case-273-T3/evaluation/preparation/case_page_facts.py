"""Case-273 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>
("groups" in the request limits the run to some parts, so that case_program_proofs.probe can run three at once.)

Measures only; verdicts are made in case_program_proofs.py. Screenshot pixels, real pointer and wheel input, plus the
list of running animations right after a click; no selectors.
- Each viewport of the rules: ground, camera and size of the scene (case_scene.py), what is drawn outside it, and how
  far a real mouse wheel, End and the arrow keys move the page.
- One 3x picture at 1280x900: line colour and line width on the ground (in cell units), colours of the nearest chest's
  body and lid, how black its faces are.
- At 1280x900, one fresh page per group: the nine chests opened one by one from far to near; one click each on body,
  raised lid, lid, body of the nearest chest; open, wait 2 s, close; the first 1.5 s after an opening and a closing
  click; pointing without clicking; clicks on blank ground and background; 2 s of stillness, closed and open.
Written 2026-12-28 before any case-273 model output existed; GT was used only to check the probe.
"""
import json
import sys
import time
from pathlib import Path

VERSION = "case273-page-facts/1.0"
RUNNING = """()=>document.getAnimations().filter(a=>a.playState==='running'||a.pending).map(a=>{
  const t=a.effect&&a.effect.getComputedTiming?a.effect.getComputedTiming():{};
  return {duration:Number(t.duration)||0,infinite:t.iterations===Infinity};})"""


def main(request_path, response_path):
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(here.parents[5] / "scripts/case_tools/evaluation_common")]
    import numpy as np
    import swiftshader_launch
    swiftshader_launch.install()
    import case_actions as act
    import case_scene as cs
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    env = request.get("environment", {})
    facts = {"version": VERSION, "scene_version": cs.VERSION, "actions_version": act.VERSION, "viewports": {}, "detail": {}, "dynamic": {}, "gaps": {}}
    shot = act.shot
    groups = request.get("groups")

    def palette(a, mask, share=0.02):
        """Flat colours of the masked pixels: [[r, g, b], share], colours within 8 merged."""
        values, counts = np.unique(a[mask], axis=0, return_counts=True)
        found = []
        for i in np.argsort(-counts)[:300]:
            for entry in found:
                if np.abs(values[i] - entry[0]).max() <= 8:
                    entry[1] += int(counts[i]); break
            else:
                found.append([values[i], int(counts[i])])
        total = max(1, int(mask.sum()))
        return [[[int(v) for v in c], round(n / total, 4)] for c, n in found if n / total >= share]

    def region(s, points, scale=1, margin=0):
        polygon = [(x * scale, y * scale) for x, y in cs.hull(cs.project(s.cam, points)[0])]
        return cs.fill(polygon, (s.shape[0] * scale, s.shape[1] * scale), margin)

    def faces(chest, z1, z2, inset=0.0):
        """Outer front and end face of a chest's body between two heights."""
        u, w = cs.centre(chest)
        u1, u2, w1, w2 = u - cs.LENGTH / 2 + inset, u + cs.LENGTH / 2 - inset, w - cs.DEPTH / 2, w + cs.DEPTH / 2
        return [[(x, w1, z) for x in (u1, u2) for z in (z1, z2)], [(u1 - inset, y, z) for y in (w1 + inset, w2 - inset) for z in (z1, z2)]]

    def outside_scene(s):
        """Drawn pixels outside the ground and the space of the nine chests."""
        inside = cs.fill([tuple(p) for p in s.facts["ground"]["corners"]], s.shape, 10)
        for chest in cs.CHESTS:
            inside |= cs.fill(s.hull(chest, open_=True), s.shape, 8)
        return int((s.content & ~inside).sum())

    def look(s):
        out = dict(s.facts)
        far = ~cs.grow(s.content, 4)
        out["background_max"] = int(np.percentile(s.image[far].max(1), 99.9)) if far.any() else None
        out["content_px"] = int(s.content.sum())
        if s.facts["ok"]:
            out["stray_px"] = outside_scene(s)
            out["near_to_far"] = round(s.distance((0, 2)) / s.distance(cs.NEAR), 3)
            gy, gx = np.mgrid[0:s.shape[0]:3, 0:s.shape[1]:3]
            back = np.linalg.inv(s.H) @ np.stack([gx.ravel(), gy.ravel(), np.ones(gx.size)])
            u, w = back[0] / back[2], back[1] / back[2]
            edge = 0.07
            cell = (u > 0) & (u < 3) & (w > 0) & (w < 3) & (np.abs(u - np.round(u)) > edge) & (np.abs(w - np.round(w)) > edge)
            free = cell & ~cs.grow(s.hidden, 3)[gy.ravel(), gx.ravel()]
            tone = s.image[gy.ravel()[free], gx.ravel()[free]].max(1)
            if len(tone) >= 200:
                out["cell_tone"] = {"samples": int(len(tone)), "median": int(np.median(tone)), "p99": int(np.percentile(tone, 99))}
        return out

    def detail(s, a):
        """The 3x picture: ground lines and the nearest chest."""
        k = 3
        bg = s.bg
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        drawn = np.abs(a - bg).max(2) > cs.CONTENT
        out = {}
        H = np.diag([k, k, 1.0]) @ s.H
        hidden = np.zeros(a.shape[:2], bool)
        for chest in cs.CHESTS:
            hidden |= cs.fill([(x * k, y * k) for x, y in s.hull(chest)], a.shape[:2], 6)
        lines = np.zeros(a.shape[:2], bool)
        xy = cs.on_page(H, cs.GRID)
        for x, y in xy[~cs.hits(hidden, xy)]:
            lines[max(0, int(y) - 9):int(y) + 10, max(0, int(x) - 9):int(x) + 10] = True
        lines &= drawn & ~hidden
        if lines.sum() >= 300:
            out["ground_line_colours"] = palette(a, lines, 0.05)

        def width(kind, at, along):
            """Width of one grid line in cell units, measured across it on the ground plane."""
            span = np.arange(-0.07, 0.0701, 0.001)
            pts = np.array([[along, at + d] if kind == "w" else [at + d, along] for d in span])
            page = cs.on_page(H, pts)
            if cs.hits(hidden, page).any():
                return None
            return float(cs.hits(drawn, page).sum() * 0.001)
        for name, at in (("outer", 0), ("inner", 1)):
            values = [v for kind in "uw" for along in np.arange(0.06, 3, 0.03) if abs(along - round(along)) > 0.09
                      for v in [width(kind, at, along)] if v]
            out[name + "_line_width"] = {"samples": len(values), "median": round(float(np.median(values)), 4) if values else None}
        chest = cs.NEAR
        u, w = cs.centre(chest)
        lid = [(x, w - cs.DEPTH / 2 * np.cos(t), cs.BODY + cs.LID * np.sin(t)) for x in (u - 0.33, u + 0.33) for t in np.radians((20, 50, 80, 110))]
        body = region(s, faces(chest, 0.0, 0.36)[0], k, 3) | region(s, faces(chest, 0.0, 0.36)[1], k, 3)
        saturated = drawn & (a.max(2) - a.min(2) > 60)
        for name, area in (("body", body), ("lid", region(s, lid, k))):
            coloured = area & saturated
            out[name] = {"line_share": round(float(coloured.sum() / max(1, area.sum())), 4), "line_colours": palette(a, coloured, 0.05) if coloured.sum() >= 200 else []}
        inner = [region(s, f, k) for f in faces(chest, 0.1, 0.3, 0.08)]
        out["face_tone"] = [[int(v) for v in np.median(a[m], axis=0)] for m in inner if m.sum() >= 200]
        whole = cs.fill([(x * k, y * k) for x, y in s.hull(chest)], a.shape[:2], -6)
        found = palette(a, whole, 0.004)
        out["chest_palette"] = found
        tone = a[whole].max(1)
        out["chest_black_share"] = round(float((tone <= 4).mean()), 4)
        # pixels that are neither black nor as saturated as a line: shading, tints, glow
        soft = (tone > 12) & ((a[whole].max(1) - a[whole].min(1)) < 60)
        out["chest_grey_share"] = round(float(soft.mean()), 4)
        return out

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)

        def fresh(vp, scale=1):
            page = browser.new_page(viewport=vp, device_scale_factor=scale, **env)
            page.goto(url, wait_until="load", timeout=45000)
            page.evaluate("async()=>{await document.fonts.ready;}")
            act.outside(page)
            page.wait_for_timeout(1000)
            return page

        def group(name, run):
            if groups and name not in groups:
                return
            page = fresh(request["viewports"]["wide"])
            before = len(act.USED)
            try:
                facts["dynamic"][name] = run(page)
                facts["dynamic"][name]["clicks"] = [list(u) for u in act.USED[before:]]
            except Exception as error:
                facts["gaps"][name] = type(error).__name__ + ": " + str(error)[:200]
            finally:
                page.close()

        def nine(page):
            s, last, steps = act.scene(page), shot(page), []
            start = last
            for n, chest in enumerate(cs.ORDER):
                act.OPS["open_%d" % (n + 1)](page)
                now = shot(page)
                diff = cs.changed(last, now)
                step = {"chest": "c%d%d" % chest, "changed": int(diff.sum())}
                if s.facts["ok"]:
                    step["elsewhere"] = int((diff & ~cs.fill(s.hull(chest, open_=True), s.shape, 6)).sum())
                steps.append(step)
                last = now
            return {"steps": steps, "end_changed": cs.changed_px(start, last)}

        def spots(page):
            pictures = [shot(page)]
            for part in ("body", "raised", "lid", "body"):
                act.OPS["spot_" + part](page); pictures.append(shot(page))
            return {"to_closed": [cs.changed_px(pictures[0], p) for p in pictures], "to_open": [cs.changed_px(pictures[1], p) for p in pictures]}

        def open_close(name):
            def run(page):
                s, a = act.scene(page), shot(page)
                act.OPS["open_" + name](page); b = shot(page)
                page.wait_for_timeout(2000); later = shot(page)
                chest = cs.NEAR if name == "near" else cs.LEFT
                out = {"changed": cs.changed_px(a, b), "changed_later": cs.changed_px(a, later), "drift": cs.changed_px(b, later)}
                if s.facts["ok"]:
                    body = region(s, faces(chest, 0.0, 0.36)[0]) | region(s, faces(chest, 0.0, 0.36)[1])
                    nearer = [c for c in cs.CHESTS if c != chest and s.distance(c) < s.distance(chest)]
                    for c in nearer:
                        body &= ~cs.fill(s.hull(c), s.shape, 3)
                    out["body_px"], out["body_changed"] = int(body.sum()), int((cs.changed(a, b) & body).sum())
                    out["body_drawn"] = int((s.content & body).sum())
                if name == "near":
                    act.op_close_near(page); c = shot(page)
                    out["closed_changed"], out["restored_diff"] = cs.changed_px(later, c), cs.changed_px(a, c)
                return out
            return run

        def follow(page, action, start, until):
            """Screenshots taken as fast as possible after a click, compared with the start and the final picture."""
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

        def times(page):
            act.op_find_near(page)
            point = act.quick_point(page)
            first = follow(page, lambda: page.mouse.click(*point), shot(page), 1500)
            page.wait_for_timeout(300)
            second = follow(page, lambda: page.mouse.click(*point), shot(page), 1500)
            return {"open": first, "close": second}

        def pointing(page):
            a = shot(page)
            act.op_hover_body(page); b = shot(page); act.op_hover_lid(page); c = shot(page)
            return {"body": cs.changed_px(a, b), "lid": cs.changed_px(a, c)}

        def blank(page):
            a = shot(page); ground = act.scene(page).blank_ground()
            act.op_click_ground(page); b = shot(page); act.op_click_background(page); c = shot(page)
            return {"ground_point": ground, "ground": cs.changed_px(a, b), "background": cs.changed_px(b, c)}

        def idle(page):
            a = shot(page); page.wait_for_timeout(2000); b = shot(page)
            act.op_open_near(page); c = shot(page); page.wait_for_timeout(2000); d = shot(page)
            return {"closed": cs.changed_px(a, b), "open": cs.changed_px(c, d)}

        try:
            for name, vp in (request["viewports"].items() if not groups or "views" in groups else ()):
                page = fresh(vp)
                rest = shot(page); s = cs.Scene(rest); record = {"viewport": vp, "scene": look(s), "scroll": {}, "moved": {}}
                page.mouse.move(vp["width"] - 5, vp["height"] - 5); page.wait_for_timeout(200); rest = shot(page)
                for key, go in (("wheel", lambda: page.mouse.wheel(0, 800)), ("wheel_x", lambda: page.mouse.wheel(400, 0)),
                                ("End", lambda: page.keyboard.press("End")), ("ArrowDown", lambda: page.keyboard.press("ArrowDown")),
                                ("ArrowRight", lambda: page.keyboard.press("ArrowRight"))):
                    go(); page.wait_for_timeout(250)
                    record["scroll"][key] = page.evaluate("()=>[scrollX,scrollY]"); record["moved"][key] = cs.changed_px(rest, shot(page))
                record["gutter"] = page.evaluate("()=>[innerWidth-document.documentElement.clientWidth,innerHeight-document.documentElement.clientHeight]")
                facts["viewports"][name] = record
                page.close()
                if name == "wide" and s.facts["ok"]:
                    page = fresh(vp, 3)
                    try:
                        facts["detail"] = detail(s, cs.load(page.screenshot(scale="device")))
                    except Exception as error:
                        facts["gaps"]["detail"] = type(error).__name__ + ": " + str(error)[:200]
                    page.close()
            for name, run in (("nine", nine), ("spots", spots), ("near", open_close("near")), ("left", open_close("left")), ("times", times),
                              ("pointing", pointing), ("blank", blank), ("idle", idle)):
                group(name, run)
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
