"""Case-265 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. No selector, class name or page code is read.
- 1280x900 at 3x: the papercut, its layers, moon, snow, trees and deer (papercut_picture.read).
- 1920x1080, 500x800 and 844x390: papercut and white shapes again, and the 1280x900 papercut laid over the small ones after scaling.
- 1280x900, 1920x1080 and 500x800: whether real wheel and key input moves the page.
- 1280x900 at 1x: screenshots over 2 s; then the pointer rests on deer, moon, trees and sky and clicks each once, a screenshot after each step.
Written 2026-12-28 before any case-265 model output existed; GT was used only to check the probe.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case265-page-facts/1.0"
SCALES = {"wide": 3, "xwide": 1, "narrow": 2, "short": 2}
SCROLLED = ("wide", "xwide", "narrow")
SPOTS = {"deer": (.58, .7), "moon": (.37, .35), "back_left": (.28, .6), "back_right": (.66, .33), "front_left": (.16, .7), "front_right": (.86, .7), "sky": (.5, .5), "page": (-.1, .5)}


def changed(a, b):
    """Clearly different px that sit in a 2x2 patch: single thin lines are the software renderer, not a change."""
    import numpy as np
    if a.shape != b.shape:
        return a.shape[0] * a.shape[1]
    d = np.abs(a.astype(int) - b.astype(int)).max(-1) > 12
    return int((d[1:, 1:] & d[:-1, 1:] & d[1:, :-1] & d[:-1, :-1]).sum())


def laid_over(wide, small):
    """Share of the small papercut that differs from the wide one scaled to its size, best of a few px of shift."""
    import numpy as np
    from PIL import Image
    (a, pa), (b, pb) = [(pic[f["box"][1]:f["box"][3], f["box"][0]:f["box"][2]], f) for pic, f in (wide, small)]
    h, w = b.shape[:2]
    a = np.asarray(Image.fromarray(a.astype("uint8")).resize((w, h), Image.BOX)).astype(int)
    b, pad, best = b.astype(int), np.pad(a, ((2, 2), (2, 2), (0, 0)), mode="edge"), None
    for dy in range(5):
        for dx in range(5):
            d = np.abs(pad[dy:dy + h, dx:dx + w] - b).max(-1)
            best = d if best is None else np.minimum(best, d)
    return round(float((best > 48).mean()), 5)


def places(f, vp, scale):
    box = (f.get("paper") or {}).get("box") or [.2 * vp["width"] * scale, .2 * vp["height"] * scale, .8 * vp["width"] * scale, .8 * vp["height"] * scale]
    x0, y0, x1, y1 = [v / scale for v in box]
    out = {k: [x0 + u * (x1 - x0), y0 + v * (y1 - y0)] for k, (u, v) in SPOTS.items()}
    for name, key in (("deer", "deer"), ("moon", "moon"), ("front_left", "left"), ("front_right", "right")):
        s = (f.get("white") or {}).get(key)
        if s:
            b = s["box"]
            out[name] = [x0 + (b[0] + b[2]) / 2 / scale, y0 + (.35 * b[1] + .65 * b[3]) / scale]
    return {k: [round(min(max(x, 1), vp["width"] - 2)), round(min(max(y, 1), vp["height"] - 2))] for k, (x, y) in out.items()}


def main(request_path, response_path):
    here = Path(__file__).resolve()
    sys.path[:0] = [str(here.parent), str(here.parents[6] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    import numpy as np
    from PIL import Image
    from playwright.sync_api import sync_playwright
    import papercut_picture
    import visible_page
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url, env, skip = Path(request["html"]).resolve().as_uri(), request.get("environment", {}), request.get("skip", [])
    facts = {"version": VERSION, "viewports": {}, "dynamic": None}
    pixels = lambda png: np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            def opened(vp, scale):
                page = browser.new_page(viewport=vp, device_scale_factor=scale, **env)
                page.goto(url, wait_until="load", timeout=30000)
                page.evaluate("async()=>{await document.fonts.ready;}")
                return page
            pages = {name: opened(vp, SCALES[name]) for name, vp in request["viewports"].items()}
            pages["wide"].wait_for_timeout(1000)
            shots = {name: pixels(page.screenshot()) for name, page in pages.items()}
            if request.get("keep"):           # tests only: the pictures behind an unexpected result
                [Image.fromarray(shot).save(Path(request["keep"]) / (name + ".png")) for name, shot in shots.items()]
            # An enlarged picture is used only when it shows the papercut like the 1x picture does: without a GPU, a page with SVG filters
            # sometimes comes out with black areas that were never painted.
            def like(name):
                small, large = [papercut_picture.paper(q[name].astype(int), name != "wide") for q in (plain, shots)]
                if not small or not large or not small["box"] or not large["box"]:
                    return bool(small and small["box"]) == bool(large and large["box"])
                s, area = SCALES[name], shots[name].shape[0] * shots[name].shape[1]
                return max(abs(a * s - b) for a, b in zip(small["box"], large["box"])) <= 3 * s and abs(small["others"] * s * s - large["others"]) <= .001 * area
            plain, unlike = {}, []
            for name in ("wide", "narrow", "short"):
                page = opened(request["viewports"][name], 1)
                page.wait_for_timeout(500)
                plain[name] = pixels(page.screenshot())
                page.close()
                for retry in range(3):
                    if like(name):
                        break
                    facts.setdefault("shot_again", []).append(name)
                    page = opened(request["viewports"][name], SCALES[name])
                    page.wait_for_timeout(1500)
                    shots[name] = pixels(page.screenshot())
                    page.close()
                if not like(name):
                    unlike.append(name)
            read = {name: papercut_picture.read(shot, name == "wide", name in ("narrow", "short")) for name, shot in shots.items()}
            for name in unlike:                    # no picture to rely on: the Judge decides
                facts.setdefault("not_used", []).append(name)
                read[name] = {**read[name], "paper": None}
            for name, page in pages.items():
                vp = page.viewport_size
                entry = facts["viewports"][name] = {"viewport": vp, "scale": SCALES[name], "picture": read[name]}
                if name in SCROLLED and "scroll" not in skip:
                    page.mouse.move(vp["width"] / 2, vp["height"] / 2)
                    page.mouse.wheel(0, 600)
                    page.wait_for_timeout(200)
                    extent = visible_page.reach(page)
                    entry["max_scroll"] = [extent[0] - vp["width"], extent[1] - vp["height"]]
                page.close()
            big = read["wide"]["paper"]
            for name in ("narrow", "short"):
                small = read[name]["paper"]
                if big and small and big["box"] and small["box"]:
                    facts["viewports"][name]["differs_from_wide"] = laid_over((shots["wide"], big), (shots[name], small))
            if "dynamic" not in skip:
                vp = request["viewports"]["wide"]
                away, page = (vp["width"] - 1, 1), opened(vp, 1)
                page.mouse.move(*away)
                page.wait_for_timeout(700)
                first, idle = pixels(page.screenshot()), []
                for ms in (300, 450, 550, 700):       # uneven steps: a loop cannot be in the same phase every time
                    page.wait_for_timeout(ms)
                    now = pixels(page.screenshot())
                    idle.append(changed(first, now))
                spots, hover, click = places(read["wide"], vp, SCALES["wide"]), {}, {}
                for k, (x, y) in spots.items():
                    page.mouse.move(x, y, steps=3)
                    page.wait_for_timeout(200)
                    hover[k] = changed(now, pixels(page.screenshot()))
                for k, (x, y) in spots.items():
                    page.mouse.click(x, y)
                    page.mouse.move(*away)
                    page.wait_for_timeout(300)
                    click[k] = changed(now, pixels(page.screenshot()))
                facts["dynamic"] = {"idle_changed_px": idle, "places": spots, "hover_changed_px": hover, "click_changed_px": click}
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
