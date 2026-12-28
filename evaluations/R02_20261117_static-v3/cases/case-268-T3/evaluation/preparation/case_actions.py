"""Case-268 real pointer operations: click the envelope, its flap, the letter, the hint or a blank place, and move away.

One implementation for the capture sequences (build_case.py), the program probe (case_page_facts.py) and the detail
renders (detail_render.py), identical for GT and every model output. Places are found in a screenshot taken with the
pointer in the page corner (case_scene.py); the hint is found by its words. No class, id or DOM structure is used. On a
page without the thing asked for, the nearest sensible place is used, so every state is still captured; the point and
how it was found are logged.

install() wraps the shared action driver in the current process: a `press` step whose value starts with "case:" runs
the named operation; every other step goes to the shared driver unchanged (interface as in case-255).
Written 2026-12-28 before any case-268 model output existed.
"""
import case_scene

VERSION = "case268-actions/1.0"
CORNER = (3, 3)
_INSTALLED = False
USED = []                        # (place, point, source) of the operations run in this process


def outside(page):
    page.mouse.move(*CORNER)


def target(page, name):
    """Point of `name` in the current view; the pointer must already be away."""
    a = case_scene.load(page.screenshot())
    facts, masks = case_scene.scene(a)
    if name == "hint":
        found = case_scene.find(page.evaluate(case_scene.TEXT_JS), case_scene.HINT)
        if found and found["box"]:
            q = found["box"]; point, source = [(q[0] + q[2]) / 2, (q[1] + q[3]) / 2], "words"
        else:
            b = facts.get("body") or [0, 0, *facts["size"]]
            point, source = [(b[0] + b[2]) / 2, min(facts["size"][1] - 5, b[3] + 0.3 * (b[3] - b[1]))], "below_body"
    else:
        point, source = case_scene.place(name, facts, masks, a)
    USED.append((name, point, source))
    return point


def _click(page, name, wait=500):
    point = target(page, name); source = next((u[2] for u in reversed(USED) if u[1] is point), 'replayed')
    page.mouse.click(*point); page.wait_for_timeout(wait)
    return source                # how the place was found


def _click_away(page, name):
    source = _click(page, name); outside(page); page.wait_for_timeout(1500)
    return source


def op_leave(page):
    outside(page); page.wait_for_timeout(500)


def op_hover_envelope(page):
    page.mouse.move(*target(page, "envelope")); page.wait_for_timeout(700)


def op_open(page):
    return _click_away(page, "envelope")


def op_open_by_flap(page):
    return _click_away(page, "flap")


def op_open_100ms(page):
    return _click(page, "envelope", 100)


def op_close(page):
    return _click_away(page, "open_envelope")


def op_close_100ms(page):
    return _click(page, "open_envelope", 100)


def op_close_by_letter(page):
    return _click_away(page, "letter")


def op_click_hint(page):
    return _click_away(page, "hint")


def op_click_blank(page):
    return _click_away(page, "blank")


def op_click_blank_left(page):
    return _click_away(page, "blank_left")


def op_click_blank_right(page):
    return _click_away(page, "blank_right")


def op_click_blank_above(page):
    return _click_away(page, "blank_above")


def op_fresh(page):
    page.reload(wait_until="load"); page.evaluate("async()=>{await document.fonts.ready}")
    outside(page); page.wait_for_timeout(1000)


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
