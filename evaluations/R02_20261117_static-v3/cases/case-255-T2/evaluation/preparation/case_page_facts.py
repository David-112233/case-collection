"""Case-255 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Structure from case-253 (separate-process probe). Measures only; verdicts are made in case_program_proofs.py.
- Four viewports (rules render_baseline): page inventory (page_inventory.js: visible texts with box, colour, size,
  weight and font; the nine posts/comments anchored on their texts; native controls), scroll reach after a real
  mouse wheel and End key, and the changed-pixel share they cause.
- At 1280x900, one fresh page per group: 2 s idle; drag on blank space; Open hover/leave/press/release/click;
  sliders and checkbox; typing in the two fields; click on "See 5 More Posts". Operations are case_actions.py.
Screenshots are compared as the share of changed pixels, for the whole page, the feed side (right of 28 % of the
width) or the button area. Chromium runs with the SwiftShader flags. Written 2026-12-27 before any case-255 model
output existed; GT was used only to check the probe.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case255-page-facts/1.0"
CHANGE_TOLERANCE = 8
FEED_FROM = 0.28


def changed_share(a_png, b_png, box=None):
    from PIL import Image, ImageChops
    with Image.open(io.BytesIO(a_png)) as a, Image.open(io.BytesIO(b_png)) as b:
        a, b = a.convert("RGB"), b.convert("RGB")
        if box:
            box = [max(0, round(v)) for v in box]
            a, b = a.crop(box), b.crop(box)
        if a.size != b.size:
            return 1.0
        diff = ImageChops.difference(a, b)
        r, g, bl = diff.split()
        mask = ImageChops.lighter(ImageChops.lighter(r, g), bl).point(lambda v: 255 if v > CHANGE_TOLERANCE else 0)
        return round(mask.histogram()[255] / (a.size[0] * a.size[1]), 6)


def main(request_path, response_path):
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(here.parents[5] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    import case_actions as act
    from playwright.sync_api import sync_playwright
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    env = request.get("environment", {})
    facts = {"version": VERSION, "actions_version": act.VERSION, "viewports": {}, "dynamic": {}, "gaps": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)

        def fresh(vp):
            page = browser.new_page(viewport=vp, device_scale_factor=1, **env)
            page.goto(url, wait_until="load", timeout=45000)
            page.evaluate("async()=>{await document.fonts.ready;}")
            page.wait_for_timeout(1000)
            act.outside(page)
            page.wait_for_timeout(200)
            return page

        def group(name, run):
            page = fresh(request["viewports"]["wide"])
            try:
                facts["dynamic"][name] = run(page)
            except act.Gap as gap:
                facts["gaps"][name] = str(gap)
            except Exception as error:
                facts["gaps"][name] = type(error).__name__ + ": " + str(error)[:200]
            finally:
                page.close()

        try:
            for name, vp in request["viewports"].items():
                page = fresh(vp)
                before = page.screenshot()
                inv = act.inventory(page)
                page.mouse.move(vp["width"] * 0.6, vp["height"] * 0.5)
                rest = page.screenshot()
                page.mouse.wheel(0, 600); page.wait_for_timeout(300)
                page.mouse.wheel(300, 0); page.wait_for_timeout(300)
                wheel = page.screenshot()
                position = page.evaluate("()=>[scrollX,scrollY]")
                page.keyboard.press("End"); page.wait_for_timeout(300)
                end = page.screenshot()
                position2 = page.evaluate("()=>[scrollX,scrollY]")
                facts["viewports"][name] = {"viewport": vp, "inventory": inv, "scroll_after_wheel": position,
                                            "scroll_after_end": position2, "wheel_changed": changed_share(rest, wheel),
                                            "end_changed": changed_share(rest, end), "pointer_changed": changed_share(before, rest),
                                            "gutter": [vp["width"] - inv["client"][0], vp["height"] - inv["client"][1]]}
                page.close()
            W, H = request["viewports"]["wide"]["width"], request["viewports"]["wide"]["height"]
            feed = (W * FEED_FROM, 0, W, H)

            def idle(page):
                a = page.screenshot(); page.wait_for_timeout(2000); b = page.screenshot()
                return {"changed": changed_share(a, b)}

            def drag(page):
                a = page.screenshot(); act.op_drag_page_hold(page); b = page.screenshot()
                act.op_drag_page_release(page); c = page.screenshot()
                return {"hold_changed": changed_share(a, b), "released_changed": changed_share(a, c)}

            def open_(page):
                inv = act.inventory(page)
                if not inv["labels"]["Open"]:
                    raise act.Gap("no visible text Open")
                word = inv["labels"]["Open"][0]["box"]
                box = (inv["button"] or {}).get("box") or [word[0] - 40, word[1] - 15, word[2] + 40, word[3] + 15]
                area = [box[0] - 16, box[1] - 10, box[2] + 16, box[3] + 20]
                a = page.screenshot()
                act.op_hover_open(page); hover = page.screenshot()
                act.op_leave(page); left = page.screenshot()
                act.op_press_open(page); down = page.screenshot(); pressed = act.inventory(page)["labels"]["Open"]
                act.op_release_away(page); up = page.screenshot(); released = len(act.inventory(page)["labels"]["Open"])
                return {"area": area, "hover_changed": changed_share(a, hover, area), "left_changed": changed_share(a, left, area),
                        "press_changed": changed_share(a, down, area), "released_changed": changed_share(a, up, area),
                        "word_shift_on_press": round(pressed[0]["box"][1] - word[1], 2) if pressed else None, "released_word_seen": released}

            def click(page):          # its own page: releasing the held button above is already a click
                word = act.inventory(page)["labels"]["Open"]
                if not word:
                    raise act.Gap("no visible text Open")
                word = word[0]["box"]
                a = page.screenshot(); act.op_click_open(page); clicked = page.screenshot(); after = act.inventory(page)
                return {"click_feed_changed": changed_share(a, clicked, feed), "click_word_seen": len(after["labels"]["Open"]),
                        "click_word_box_same": bool(after["labels"]["Open"]) and max(abs(p - q) for p, q in zip(after["labels"]["Open"][0]["box"], word)) <= 1.5}

            def controls(page):
                start = act.inventory(page); a = page.screenshot()
                act.op_drag_sliders(page); b = page.screenshot(); moved = act.inventory(page)
                result = {"before": [r["fraction"] for r in start["ranges"]], "after": [r["fraction"] for r in moved["ranges"]],
                          "aimed_shift": [act.slider_shift(i) for i in range(3)],
                          "slider_changed": [changed_share(a, b, [r["box"][0] - 4, r["box"][1] - 4, r["box"][2] + 4, r["box"][3] + 4]) for r in start["ranges"]],
                          "numbers_before": {k: len(start["labels"][k]) for k in ("60", "200", "1000")},
                          "numbers_after": {k: len(moved["labels"][k]) for k in ("60", "200", "1000")},
                          "feed_changed_after_sliders": changed_share(a, b, feed)}
                return result

            def checkbox(page):
                a = page.screenshot(); start = act.inventory(page)["checks"]
                act.op_click_checkbox(page); on = act.inventory(page)["checks"]; b = page.screenshot()
                act.op_click_checkbox(page); off = act.inventory(page)["checks"]; c = page.screenshot()
                return {"states": [[k["checked"] for k in s] for s in (start, on, off)], "feed_changed_checked": changed_share(a, b, feed),
                        "feed_changed_unchecked": changed_share(a, c, feed), "panel_changed_checked": changed_share(a, b, (0, 0, W * FEED_FROM, H))}

            def typing(page):
                start = act.inventory(page)["fields"]; a = page.screenshot()
                act.op_type_fields(page); b = page.screenshot(); end = act.inventory(page)["fields"]
                return {"values": [f["value"] for f in end if f["box"][0] > W * FEED_FROM], "placeholders": [f["placeholder"] for f in start],
                        "field_changed": [changed_share(a, b, f["box"]) for f in start if f["box"][0] > W * FEED_FROM]}

            def more(page):
                a = page.screenshot(); act.op_click_more(page); b = page.screenshot()
                return {"changed": changed_share(a, b)}

            for name, run in (("idle", idle), ("drag", drag), ("open", open_), ("click", click), ("controls", controls), ("checkbox", checkbox),
                              ("typing", typing), ("more", more)):
                group(name, run)
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
