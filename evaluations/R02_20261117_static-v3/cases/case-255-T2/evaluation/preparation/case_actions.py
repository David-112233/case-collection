"""Case-255 page inventory and real pointer/keyboard actions (case-local; shared files untouched).

One implementation for the capture sequences (build_case.py scenarios), the program probe (case_page_facts.py)
and the detail renders (detail_render.py), identical for GT and every model output. Targets are located by the
texts and native controls the input names (page_inventory.js), never by class, id or DOM structure. A target that
cannot be located raises an evaluator-side gap (UNRESOLVED), never a model FAIL.

install() wraps the shared action driver in the current process: a `press` step whose value starts with "case:"
runs the named operation below; every other step goes to the shared driver unchanged.
Written 2026-12-27 before any case-255 model output existed.
"""
from __future__ import annotations

import json
from pathlib import Path

VERSION = "case255-actions/1.0"
_JIGSAW = "I feel like a jigsaw puzzle missing a piece. And I'm not even sure what the picture should be."
_SEAFOOD = "Who knows? Maybe one day they will be. I like seafood."
_NEEDLE = "Finding a needle in a haystack isn't hard when every straw is computerized. I'm really more an apartment person."
ITEMS = [dict(zip(("key", "name", "place", "time", "body"), row)) for row in [
    ("post1", "Vera", "from Campus Library", "3 days", "Pretend. You pretend the feelings are there, for the world, for the people around you."),
    ("mona", "Mona", "from Cafe Extra", "3 days", _SEAFOOD),
    ("verena", "Verena", "from Home", "3 days", _NEEDLE),
    ("sebastian", "Sebastian", "from Passau", "3 days", _JIGSAW),
    ("tom", "Tom", "from Island", "3 days", _SEAFOOD),
    ("vera_fold", "Vera", "from Munich", "3 days", _NEEDLE),
    ("gero", "Gero", "from Regensburg", "3 days", _JIGSAW),
    ("betty", "Betty", "from Deggendorf", "3 days", "I'm going to tell you something that I've never told anyone before."),
    ("post2", "Vera", "from Home", "5 days", "Night time - sympathize - I've been working on white lies. So I'll tell the truth - I'll give it up to you. "
     "And when the day come, it will have all been fun. We'll talk about it soon."),
]]
SCRIPT = (Path(__file__).resolve().parent / "page_inventory.js").read_text(encoding="utf-8").replace(
    "__ITEMS__", json.dumps(ITEMS, ensure_ascii=False))
_INSTALLED = False


class Gap(ValueError):
    pass


def inventory(page):
    return page.evaluate(SCRIPT)


def centre(box):
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def label_point(page, text):
    found = inventory(page)["labels"].get(text)
    if not found:
        raise Gap("EVAL-LOCATOR-GAP: no visible text " + text)
    return centre(found[0]["visible_box"])


def outside(page):
    size = page.viewport_size
    page.mouse.move(size["width"] - 2, size["height"] - 2)


def clear_selection(page):
    page.evaluate("()=>{const s=getSelection&&getSelection();if(s)s.removeAllRanges();}")


def slider_grip(r):
    """Centre of the slider's grip, from its value (a grip about an eighth of the track long)."""
    left, top, right, bottom = r["box"]
    width = right - left
    return left + width * (0.06 + 0.88 * r["fraction"]), (top + bottom) / 2


def slider_shift(index):
    return -0.25 if index == 0 else 0.25       # Time to the left, the other two to the right


def op_hover_open(page):
    page.mouse.move(*label_point(page, "Open")); page.wait_for_timeout(400)


def op_press_open(page):
    page.mouse.move(*label_point(page, "Open")); page.mouse.down(); page.wait_for_timeout(300)


def op_release_away(page):
    page.mouse.up(); outside(page); page.wait_for_timeout(500)


def op_leave(page):
    outside(page); page.wait_for_timeout(500)


def op_click_open(page):
    page.mouse.click(*label_point(page, "Open")); outside(page); page.wait_for_timeout(1500)


def op_drag_page_hold(page):
    size = page.viewport_size
    x, y = size["width"] - 50, size["height"] * 0.28
    page.mouse.move(x, y); page.mouse.down()
    page.mouse.move(x - 60, y + 140, steps=6); page.mouse.move(x - 110, y + 280, steps=6)
    page.wait_for_timeout(300); clear_selection(page)


def op_drag_page_release(page):
    page.mouse.up(); outside(page); clear_selection(page); page.wait_for_timeout(500)


def op_drag_sliders(page):
    ranges = inventory(page)["ranges"]
    if len(ranges) != 3:
        raise Gap("EVAL-LOCATOR-GAP: three native sliders not found (%d)" % len(ranges))
    for index in range(3):
        x, y = slider_grip(inventory(page)["ranges"][index])
        width = ranges[index]["box"][2] - ranges[index]["box"][0]
        page.mouse.move(x, y); page.mouse.down()
        page.mouse.move(x + slider_shift(index) * width, y, steps=8); page.wait_for_timeout(100)
        page.mouse.up(); outside(page); page.wait_for_timeout(300)


def op_click_checkbox(page):
    inv = inventory(page)
    if inv["checks"]:
        point = centre(inv["checks"][0]["box"])
    elif inv["labels"]["Show Helpers"]:
        box = inv["labels"]["Show Helpers"][0]["box"]
        point = (box[2] + 14, (box[1] + box[3]) / 2)
    else:
        raise Gap("EVAL-LOCATOR-GAP: no checkbox")
    page.mouse.click(*point); outside(page); page.wait_for_timeout(400)


def op_type_fields(page):
    fields = [f for f in inventory(page)["fields"] if f["box"][0] > page.viewport_size["width"] * 0.28]
    if len(fields) != 2:
        raise Gap("EVAL-LOCATOR-GAP: two native text fields not found (%d)" % len(fields))
    for f in fields:
        page.mouse.click(*centre(f["box"])); page.keyboard.type("hello")
    page.evaluate("()=>document.activeElement&&document.activeElement.blur()")
    outside(page); page.wait_for_timeout(300)


def op_click_more(page):
    page.mouse.click(*label_point(page, "See 5 More Posts")); outside(page); page.wait_for_timeout(1500)


OPS = {name[3:]: fn for name, fn in list(globals().items()) if name.startswith("op_")}


def install():
    global _INSTALLED
    if _INSTALLED:
        return True
    from scripts.eval_rules_generation.preparation.multi_case import driver
    original = driver.act

    def act(rec, step):
        value = step.get("value")
        if step.get("action") == "press" and isinstance(value, str) and value.startswith("case:"):
            OPS[value[5:]](rec.page)
            rec.action("press", declaration=step, case_action={"operation": value[5:], "implementation": VERSION})
            return
        return original(rec, step)
    act.__wrapped__ = original
    driver.act = act
    _INSTALLED = True
    return True
