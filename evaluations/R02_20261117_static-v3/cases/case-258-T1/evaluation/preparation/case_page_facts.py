"""Case-258 fact probe, run as a separate process by case_program_proofs (structure from case-254).

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. Everything is read from screenshots; nothing is located by
selectors, class names or DOM structure:
- Scroll (SR-01.C9), at 1280x900, 1920x1080 and 500x800: scrollbar gutters, and the scroll position after real mouse
  wheel movement and the End / PageDown / arrow keys. window.scrollTo is not used: it can move a page that
  overflow:hidden keeps still for a person (rules: 用真实的鼠标滚轮和键盘试着滚动，不用脚本滚动).
- Lit area at the three viewports (SR-01.C3-C5, C7, C8): bounding box of the pixels brighter than LIT on a black page.
- Floor edges at 1280x900 (SR-03.C6, C7): straight-line fit to the first and last lit pixel of each column over the
  middle part of the lit area.
- Coloured boxes at 1280x900 and 500x800 (SR-01.C6, C8, SR-08.C2): bounding box of the coral pixels, centroid of the orange-yellow ones.
- Still view and no interaction (DR-01), at 1280x900: changed-pixel share after 2 s idle, with the pointer resting on
  points of the boxes and the floor (found from the picture), and after clicking them.
Chromium runs with the SwiftShader flags (swiftshader_launch.py), as for every capture of this case.
Written 2026-12-27 before any case-258 model output existed; GT was used only to check the probe.
"""
import colorsys
import io
import json
import sys
from pathlib import Path

VERSION = "case258-page-facts/1.0"
CHANGE_TOLERANCE = 8    # per-channel difference that counts a pixel as changed between two screenshots
LIT = 12                # brightest channel above this counts as lit
EDGE_LIT = 25           # brightest channel above this counts as floor when fitting an edge
SCROLL_JS = """()=>{const d=document.documentElement;
 return {inner:[window.innerWidth,window.innerHeight],client:[d.clientWidth,d.clientHeight],
         scroll:[d.scrollWidth,d.scrollHeight],position:[window.scrollX,window.scrollY]};}"""


def changed_share(a_png, b_png):
    from PIL import Image, ImageChops
    with Image.open(io.BytesIO(a_png)) as a, Image.open(io.BytesIO(b_png)) as b:
        a, b = a.convert("RGB"), b.convert("RGB")
        if a.size != b.size:
            return 1.0
        diff = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > CHANGE_TOLERANCE else 0)
        return round(diff.histogram()[255] / (a.size[0] * a.size[1]), 6)


def brightest(image):
    from PIL import ImageChops
    r, g, b = image.convert("RGB").split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b)


def lit_area(image):
    W, H = image.size
    top = brightest(image)
    corners = [top.crop(c).getextrema()[1] for c in
               ((0, 0, 20, 20), (W - 20, 0, W, 20), (0, H - 20, 20, H), (W - 20, H - 20, W, H))]
    return {"corner_max": max(corners), "box": top.point(lambda v: 255 if v > LIT else 0).getbbox(), "size": [W, H]}


def fit_line(points):
    n = len(points)
    mx, my = sum(p[0] for p in points) / n, sum(p[1] for p in points) / n
    sxx = sum((p[0] - mx) ** 2 for p in points)
    slope = sum((p[0] - mx) * (p[1] - my) for p in points) / sxx
    rms = (sum((p[1] - my - slope * (p[0] - mx)) ** 2 for p in points) / n) ** .5
    return slope, rms


def floor_edges(image, box):
    import math
    top = brightest(image)
    px = top.load()
    x0, y0, x1, y1 = box
    width = x1 - x0
    upper, lower = [], []
    for x in range(round(x0 + .35 * width), round(x0 + .65 * width), 4):
        rows = [y for y in range(y0, y1) if px[x, y] > EDGE_LIT]
        if len(rows) > 5:
            upper.append((x, rows[0]))
            lower.append((x, rows[-1]))
    if len(upper) < 20:
        return None
    result = {}
    for name, points in (("upper", upper), ("lower", lower)):
        slope, rms = fit_line(points)
        result[name] = {"rise_deg": round(-math.degrees(math.atan(slope)), 2), "fit_rms_px": round(rms, 2), "columns": len(points)}
    return result


def coloured(image):
    """Orange-yellow and coral pixels by hue; the input names these two colours as the bright ones."""
    W, H = image.size
    px = image.convert("RGB").load()
    found = {"yellow": [], "coral": []}
    for y in range(0, H, 1):
        for x in range(0, W, 1):
            r, g, b = px[x, y]
            if max(r, g, b) < 130 or max(r, g, b) - min(r, g, b) < 70:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if 30 <= h * 360 <= 52 and s > .7:
                found["yellow"].append((x, y))
            elif (h * 360 >= 345 or h * 360 <= 14) and s > .45:
                found["coral"].append((x, y))
    out = {}
    for name, points in found.items():
        if len(points) < 60:
            out[name] = None
            continue
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        out[name] = {"pixels": len(points), "box": [min(xs), min(ys), max(xs) + 1, max(ys) + 1],
                     "centroid": [round(sum(xs) / len(xs), 1), round(sum(ys) / len(ys), 1)]}
    return out


def settle(page):
    page.evaluate("async()=>{await document.fonts.ready;}")
    page.wait_for_timeout(1000)


def real_scroll(page, vp):
    before = page.evaluate(SCROLL_JS)
    page.mouse.move(vp["width"] / 2, vp["height"] / 2)
    page.mouse.wheel(0, 600)
    page.wait_for_timeout(200)
    page.mouse.wheel(600, 0)
    page.wait_for_timeout(200)
    after_wheel = page.evaluate(SCROLL_JS)["position"]
    for key in ("PageDown", "End", "ArrowDown", "ArrowRight"):
        page.keyboard.press(key)
        page.wait_for_timeout(100)
    page.wait_for_timeout(200)
    return dict(before, after_wheel=after_wheel, after_keys=page.evaluate(SCROLL_JS)["position"])


def main(request_path, response_path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[6] / "scripts/case_tools/evaluation_common"))
    import swiftshader_launch
    swiftshader_launch.install()
    from PIL import Image
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    env = request.get("environment", {})
    facts = {"version": VERSION, "viewports": {}, "dynamic": None}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            for name, vp in request["viewports"].items():
                page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
                page.goto(url, wait_until="load", timeout=30000)
                settle(page)
                image = Image.open(io.BytesIO(page.screenshot()))
                entry = {"viewport": vp, "lit": lit_area(image)}
                if name != "xwide":
                    entry["coloured"] = coloured(image)
                if name == "wide":
                    if entry["lit"]["box"]:
                        entry["edges"] = floor_edges(image, entry["lit"]["box"])
                entry["scroll"] = real_scroll(page, vp)
                facts["viewports"][name] = entry
                page.close()
            vp = request["dynamic_viewport"]
            wide = facts["viewports"]["wide"]
            x0, y0, x1, y1 = wide["lit"]["box"] or (0, 0, vp["width"], vp["height"])
            points = [c["centroid"] for c in wide["coloured"].values() if c]
            points += [[x0 + fx * (x1 - x0), y0 + fy * (y1 - y0)] for fx, fy in ((.3, .5), (.5, .65), (.75, .25), (.85, .12))]
            page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
            page.goto(url, wait_until="load", timeout=30000)
            settle(page)
            page.mouse.move(vp["width"] - 1, vp["height"] - 1)
            first = page.screenshot()
            page.wait_for_timeout(2000)
            second = page.screenshot()
            hover_shares = []
            for x, y in points:
                page.mouse.move(x, y, steps=6)
                page.wait_for_timeout(400)
                hover_shares.append(changed_share(second, page.screenshot()))
            click_shares = []
            for x, y in points:
                page.mouse.click(x, y)
                page.mouse.move(vp["width"] - 1, vp["height"] - 1)
                page.wait_for_timeout(600)
                click_shares.append(changed_share(second, page.screenshot()))
            facts["dynamic"] = {"viewport": vp, "idle_2s_changed_share": changed_share(first, second),
                                "hover_changed_share": max(hover_shares), "hover_changed_shares": hover_shares,
                                "click_changed_share": max(click_shares), "click_changed_shares": click_shares,
                                "points": [[round(x), round(y)] for x, y in points]}
            page.close()
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
