"""Case-263 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. No selector, class name or page code is read.
- 1280x900 at 2x: every part of the drawing (school_picture.read_wide).
- 1920x1080 and 500x800: building, trees and ground again, and the drawing laid over the 1280x900 one after scaling (same proportions?).
- All three sizes: whether real wheel and key input moves the page.
- 1280x900: screenshots over 2 s; then the pointer rests on the building, door, windows, clock, flag and trees and clicks each once,
  with a screenshot after every step. The places come from the picture, so they are right for any layout; a coarse grid is added.
Written 2026-12-27 before any case-263 model output existed; GT was used only to check the probe.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case263-page-facts/1.0"
SCALES = {"wide": 2, "xwide": 1, "narrow": 2}


def changed(a, b):
    """Number of pixels that clearly differ and belong to a patch at least 2 px wide and high. Without a GPU the browser now and then draws a
    slanted edge of the very same page one pixel differently (GT: up to 363 px in thin lines at 2x); such thin lines are not a change."""
    import numpy as np
    if a.shape != b.shape:
        return a.shape[0] * a.shape[1]
    d = np.abs(a.astype(int) - b.astype(int)).max(-1) > 12
    return int((d[1:, 1:] & d[:-1, 1:] & d[1:, :-1] & d[:-1, :-1]).sum())


def overlay(wide, other):
    """Share of the drawing (building with trees, ground below it) that differs when the wide drawing is scaled onto the other one."""
    import numpy as np
    from PIL import Image
    crops = []
    for picture, facts in (wide, other):
        x0, y0, x1, _ = facts["silhouette"]["box"]
        crops.append(picture[y0:, x0:x1])
    a, b = crops
    h, w = b.shape[:2]
    small = np.asarray(Image.fromarray(a.astype("uint8")).resize((w, h), Image.BOX)).astype(int)
    b = b.astype(int)
    best = None
    pad = np.pad(small, ((2, 2), (2, 2), (0, 0)), mode="edge")
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            d = np.abs(pad[2 + dy:2 + dy + h, 2 + dx:2 + dx + w] - b).max(-1)
            best = d if best is None else np.minimum(best, d)
    return round(float((best > 40).mean()), 5)


def places(f, vp, scale):
    """Where to point: parts found in the picture (in CSS px), then a coarse grid over the building."""
    out = []
    mid = lambda b: [(b[0] + b[2]) / 2 / scale, (b[1] + b[3]) / 2 / scale]
    for w in ((f.get("windows") or {}).get("left") or [])[:1] + (f.get("tower_windows_right") or [])[:1]:
        out.append(mid(w["box"]))
    if f.get("door"):
        b = f["door"]["box"]
        out.append([(b[0] + .3 * (b[2] - b[0])) / scale, (b[1] + .7 * (b[3] - b[1])) / scale])
    if (f.get("pediment") or {}).get("clock"):
        out.append(mid(f["pediment"]["clock"]["box"]))
    if (f.get("small_tower") or {}).get("flag"):
        out.append(mid(f["small_tower"]["flag"]["box"]))
    out += [mid(t["box"]) for t in (f.get("trees") or [])[:2]]
    x0, y0, x1, y1 = [v / scale for v in (f.get("silhouette") or {"box": [.2 * vp["width"] * scale, .4 * vp["height"] * scale, .8 * vp["width"] * scale, vp["height"] * scale]})["box"]]
    out += [[x0 + u * (x1 - x0), y0 + v * (y1 - y0)] for v in (.45, .75) for u in (.28, .5, .72)]
    return [[round(min(max(x, 1), vp["width"] - 2)), round(min(max(y, 1), vp["height"] - 2))] for x, y in out]


def main(request_path, response_path):
    here = Path(__file__).resolve()
    sys.path[:0] = [str(here.parent), str(here.parents[6] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    import numpy as np
    from PIL import Image
    from playwright.sync_api import sync_playwright
    import school_picture
    import visible_page
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    facts = {"version": VERSION, "viewports": {}}
    env = request.get("environment", {})
    skip = request.get("skip", [])          # only the variant tests leave parts out
    pixels = lambda png: np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            pages = {}
            for name, vp in request["viewports"].items():
                pages[name] = browser.new_page(viewport=vp, device_scale_factor=SCALES[name], **env)
                pages[name].goto(url, wait_until="load", timeout=30000)
                pages[name].evaluate("async()=>{await document.fonts.ready;}")
            pages[name].wait_for_timeout(1000)
            shots = {name: pixels(page.screenshot()) for name, page in pages.items()}
            pages[name].wait_for_timeout(500)
            moving = {name: changed(shots[name], pixels(page.screenshot())) for name, page in pages.items()}
            for name, page in pages.items():
                vp = page.viewport_size
                page.mouse.move(vp["width"] / 2, vp["height"] / 2)
                page.mouse.wheel(0, 600)
            page.wait_for_timeout(400)
            read = {}
            for name, page in pages.items():
                vp = page.viewport_size
                wheel = changed(shots[name], pixels(page.screenshot()))
                extent = [vp["width"], vp["height"]] if "scroll" in skip else visible_page.reach(page)
                read[name] = school_picture.read_wide(shots[name]) if name == "wide" else school_picture.read_size(shots[name])
                facts["viewports"][name] = {"viewport": vp, "scale": SCALES[name], "max_scroll": [extent[0] - vp["width"], extent[1] - vp["height"]],
                                            "wheel_changed": wheel, "moving": moving[name], "picture": read[name]}
                page.close()
            for name in ("xwide", "narrow"):
                if all((read[k].get("silhouette") for k in ("wide", name))):
                    facts["viewports"][name]["differs_from_wide"] = overlay((shots["wide"], read["wide"]), (shots[name], read[name]))
            if "dynamic" in skip:
                facts["dynamic"] = None
                raise StopIteration
            vp = request["viewports"]["wide"]
            away = (vp["width"] - 1, 1)
            page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
            page.goto(url, wait_until="load", timeout=30000)
            page.evaluate("async()=>{await document.fonts.ready;}")
            page.mouse.move(*away)
            page.wait_for_timeout(700)
            first = pixels(page.screenshot())
            idle = []
            for ms in (300, 450, 550, 700):          # uneven steps up to 2 s: a loop cannot be in the same phase every time
                page.wait_for_timeout(ms)
                second = pixels(page.screenshot())
                idle.append(changed(first, second))
            spots, hover, click = places(read["wide"], vp, SCALES["wide"]), [], []
            for x, y in spots:
                page.mouse.move(x, y, steps=3)
                page.wait_for_timeout(200)
                hover.append(changed(second, pixels(page.screenshot())))
            for x, y in spots:
                page.mouse.click(x, y)
                page.mouse.move(*away)
                page.wait_for_timeout(300)
                click.append(changed(second, pixels(page.screenshot())))
            facts["dynamic"] = {"idle_2s_changed_px": max(idle), "idle_steps": idle, "places": spots, "hover_changed_px": hover, "click_changed_px": click}
        except StopIteration:
            pass
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
