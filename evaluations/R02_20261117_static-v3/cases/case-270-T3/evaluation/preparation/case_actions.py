"""Case-270 real pointer operations: point at / click the button, move away, point at and click other places.

One implementation for the capture sequences (build_case.py), the program probe (case_page_facts.py) and the detail
renders (detail_render.py), identical for GT and every model output. The button is found by its rendered words
(case_scene.button); a page without one gets the pointer where the input puts the button, so every state is still
captured; the point used is logged. "Away" is the lower right page corner, the farthest place from the button.

install() wraps the shared action driver in the current process: a `press` step whose value starts with "case:" runs
the named operation; every other step goes to the shared driver unchanged (interface as in case-255).
Written 2026-12-28 before any case-270 model output existed.
"""
import case_scene

VERSION = "case270-actions/1.0"
_INSTALLED = False
USED = []                        # (target, point, source) of the operations run in this process


def outside(page):
    size = page.viewport_size
    page.mouse.move(size["width"] - 3, size["height"] - 3)


def target(page):
    b = case_scene.button(page)
    point, source = ([(b["box"][0] + b["box"][2]) / 2, (b["box"][1] + b["box"][3]) / 2], b["source"]) if b else ([120, 40], "expected_place")
    USED.append(("button", point, source))
    return point


def places(page):
    """Heart, base and empty background, found once with the pointer away (loaded page)."""
    found = case_scene.points(case_scene.scene(case_scene.load(page.screenshot()), case_scene.button(page)))
    USED.extend((k, v, "scene") for k, v in found.items())
    return found


def op_leave(page):
    outside(page); page.wait_for_timeout(500)


def op_leave_100ms(page):
    outside(page); page.wait_for_timeout(100)


def op_hover_button(page):
    page.mouse.move(*target(page)); page.wait_for_timeout(500)


def op_hover_button_100ms(page):
    page.mouse.move(*target(page)); page.wait_for_timeout(100)


def op_click_button_away(page):
    page.mouse.click(*target(page)); page.wait_for_timeout(500); outside(page); page.wait_for_timeout(1500)


def op_click_button_100ms(page):
    page.mouse.click(*target(page)); page.wait_for_timeout(100)


def _elsewhere(page, name):
    x, y = places(page)[name]
    page.mouse.move(x, y, steps=8); page.wait_for_timeout(500)
    return x, y


def op_point_heart(page):
    _elsewhere(page, "heart")


def op_point_base(page):
    _elsewhere(page, "base")


def op_point_empty(page):
    _elsewhere(page, "empty")


def op_press_here(page):
    """Click where the pointer is now."""
    page.mouse.down(); page.mouse.up(); page.wait_for_timeout(700)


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
            before = len(USED)
            OPS[value[5:]](rec.page)
            rec.action("press", declaration=step, case_action={"operation": value[5:], "implementation": VERSION,
                                                               "points": [list(u) for u in USED[before:]]})
            return
        return original(rec, step)
    act.__wrapped__ = original
    driver.act = act
    _INSTALLED = True
    return True
