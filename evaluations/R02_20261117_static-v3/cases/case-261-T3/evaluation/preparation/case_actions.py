"""Case-261 real pointer operations: point at / click the staircase or the ball, and move away.

One implementation for the capture sequences (build_case.py), the program probe (case_page_facts.py) and the detail
renders (detail_render.py), identical for GT and every model output. Targets are found in a screenshot taken with the
pointer in the page corner (case_scene.py), so no class, id or DOM structure is used. The GT has blank areas near the
staircase that also react; the operations only use points on the staircase itself or on the ball, as the input says.
On a page without a red ball the ball operations use the staircase, and on a page without a clear staircase the
operations use the middle of what is there, so every state is still captured; the point used is logged.

install() wraps the shared action driver in the current process: a `press` step whose value starts with "case:" runs
the named operation; every other step goes to the shared driver unchanged (interface as in case-255).
Written 2026-12-27 before any case-261 model output existed.
"""
import case_scene

VERSION = "case261-actions/1.0"
CORNER = (3, 3)
_INSTALLED = False
USED = []                        # (target, point, source) of the operations run in this process


def outside(page):
    page.mouse.move(*CORNER)


def look(page):
    return case_scene.scene(case_scene.load(page.screenshot()))


def target(page, name):
    """Point of `name` in the current view; the pointer must already be away."""
    point, source = (case_scene.stairs_point if name == "stairs" else case_scene.ball_point)(*look(page))
    USED.append((name, point, source))
    return point


def _hover(page, name, wait):
    page.mouse.move(*target(page, name)); page.wait_for_timeout(wait)


def _click(page, name, wait):
    page.mouse.click(*target(page, name)); page.wait_for_timeout(wait)


def op_leave(page):
    outside(page); page.wait_for_timeout(500)


def op_leave_100ms(page):
    outside(page); page.wait_for_timeout(100)


def op_hover_stairs(page):
    _hover(page, "stairs", 500)


def op_hover_stairs_100ms(page):
    _hover(page, "stairs", 100)


def op_hover_ball(page):
    _hover(page, "ball", 500)


def op_click_stairs_away(page):
    _click(page, "stairs", 500); outside(page); page.wait_for_timeout(1500)


def op_click_ball_away(page):
    _click(page, "ball", 500); outside(page); page.wait_for_timeout(1500)


def op_click_stairs_100ms(page):
    _click(page, "stairs", 100)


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
