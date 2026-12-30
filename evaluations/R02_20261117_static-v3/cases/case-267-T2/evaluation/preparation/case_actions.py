"""Case-267 pointer operations: point at the sandwich, at its raised top, and move away.

One implementation for the capture sequences (build_case.py), the program probe (case_page_facts.py) and the enlarged
views (detail_views.py), the same for GT and every model output. The sandwich is found in a screenshot taken with the
pointer in the page corner (sandwich_picture.py). input.json says "hover the sandwich", so the pointer goes to the food
nearest to its middle; `hover_top` then goes straight up to the top of what is on screen at that moment, which on a
spread sandwich is the raised slice of bread. A page without a sandwich is pointed at in its middle, so every state is
still captured. install() lets a `press` step whose value starts with "case:" run an operation here.
Written 2026-12-28 before any case-267 model output existed.
"""
import sandwich_picture as pic

VERSION = "case267-actions/1.0"
CORNER = (3, 3)
_INSTALLED = False
USED = []


def outside(page):
    page.mouse.move(*CORNER)


def point(page, share=.5, name="middle"):
    facts, masks = pic.scene(pic.load(page.screenshot(scale="css")))
    where, source = pic.sandwich_point(facts, masks, share)
    USED.append((name, where, source))
    return where


def settle(page, least=500, most=3000):
    """Wait until two pictures 150 ms apart are the same, so that a slow transition is not caught half way."""
    page.wait_for_timeout(least); before = pic.load(page.screenshot(scale="css"))
    for _ in range((most - least) // 150):
        page.wait_for_timeout(150); now = pic.load(page.screenshot(scale="css"))
        if pic.changed_px(before, now) <= 5:
            return
        before = now


def op_leave(page):
    outside(page); settle(page)


def op_leave_100ms(page):
    outside(page); page.wait_for_timeout(100)


def op_hover(page):
    page.mouse.move(*point(page)); settle(page)


def op_hover_100ms(page):
    page.mouse.move(*point(page)); page.wait_for_timeout(100)


def op_hover_top(page):
    page.mouse.move(*point(page, .1, "top")); settle(page)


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
