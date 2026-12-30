"""Case-273 real pointer operations: click a chest (body, lid, raised lid), blank ground or black background.

One implementation for the capture sequences (build_case.py), the program probe (case_page_facts.py) and the detail
renders (detail_render.py), identical for GT and every model output. All places come from the first screenshot of the
page, taken with the pointer in the page corner and every chest closed (case_scene.py); no class, id or DOM is used.
Opening a chest tries its visible body and lid places one after the other until the picture changes, so a chest that
is a little smaller than expected is still hit; whether every place works is a question of its own (`spots`). The point
used and the number of changed pixels are logged.

Chests are named c<column><row>: column 0-2 from the left, row 0-2 from the near side; c20 is the nearest of all and
c00 the nearest of the left column. The nine are opened from far to near, so no raised lid hides the next one.

install() wraps the shared action driver in the current process: a `press` step whose value starts with "case:" runs
the named operation; every other step goes to the shared driver unchanged (interface as in case-255).
Written 2026-12-28 before any case-273 model output existed.
"""
import case_scene as cs

VERSION = "case273-actions/1.1"
CORNER = (3, 3)
SETTLE, AWAY = 700, 1300             # ms after a click / after the pointer left: a fade of up to 2 s is over
REACT_PX = 40
_INSTALLED = False
USED = []                            # (operation, chest or place, point, changed pixels) of the operations in this process
_STATE = {}                          # scene and points of the page that is open now
_REPLAY = None                       # detail_render.py: the 1x points, used in the same order at a higher scale


def outside(page):
    page.mouse.move(*CORNER)


def shot(page):
    return cs.load(page.screenshot(scale="css"))


def scene(page):
    """Scene of this page load, from the screenshot before the first operation."""
    if _STATE.get("page") is not page or _STATE.get("url_time") != page.evaluate("()=>performance.timeOrigin"):
        outside(page)
        page.wait_for_timeout(200)
        _STATE.clear()
        _STATE.update(page=page, url_time=page.evaluate("()=>performance.timeOrigin"), scene=cs.Scene(shot(page)), body={}, raised={}, last={})
    return _STATE["scene"]


def _click(page, name, chest, point, wait):
    before = shot(page)
    page.mouse.click(*point)
    page.wait_for_timeout(wait)
    outside(page)
    page.wait_for_timeout(120)
    after = shot(page)
    n = cs.changed_px(before, after)
    USED.append([name, "c%d%d" % chest if isinstance(chest, tuple) else chest, [round(v, 1) for v in point], n])
    return before, after, n


def _next_replayed(name):
    return _REPLAY.pop(0) if _REPLAY is not None else None


def open_chest(page, chest, wait=SETTLE):
    """Click the chest until something changes; remembers the point and where its lid went."""
    name = "open"
    replayed = _next_replayed(name)
    if replayed:
        page.mouse.click(*replayed); page.wait_for_timeout(wait); outside(page)
        return
    s = scene(page)
    body, lid = s.points(chest, "body"), s.points(chest, "lid")
    tries = [p for pair in zip(body[:4], lid[:4]) for p in pair] or body
    for point in tries[:6]:
        before, after, n = _click(page, name, chest, point, wait)
        if n >= REACT_PX:
            break
        USED.pop()                               # only the click that counts is replayed and logged
    else:
        USED.append([name, "c%d%d" % chest, [round(v, 1) for v in tries[0]], 0])
        point = tries[0]
    _STATE["body"][chest] = point
    _STATE["raised"][chest] = cs.raised_lid_point(s, chest, before, after) if n >= REACT_PX else None


def _again(page, chest, wait=SETTLE):
    """Click an opened chest once more: where it was opened, then its raised lid and body, until something changes.

    A place that does not answer is the matter of `spots` (DR-01.C2), not of closing as such (DR-01.C5)."""
    replayed = _next_replayed("again")
    if replayed:
        page.mouse.click(*replayed); page.wait_for_timeout(wait); outside(page)
        return
    tries = [_STATE["body"][chest], _STATE["raised"].get(chest), *scene(page).points(chest, "body")[:2]]
    for point in [p for p in tries if p]:
        if _click(page, "again", chest, point, wait)[2] >= REACT_PX:
            return
        USED.pop()                               # only the click that counts is replayed and logged
    USED.append(["again", "c%d%d" % chest, [round(v, 1) for v in tries[0]], 0])


def op_leave(page):
    outside(page); page.wait_for_timeout(500)


def op_open_near(page):
    open_chest(page, cs.NEAR); page.wait_for_timeout(AWAY)


def op_open_left(page):
    open_chest(page, cs.LEFT); page.wait_for_timeout(AWAY)


def op_close_near(page):
    _again(page, cs.NEAR); page.wait_for_timeout(AWAY)


def _open_nth(n):
    def run(page):
        scene(page)
        open_chest(page, cs.ORDER[n])
    return run


for _n in range(9):
    globals()["op_open_%d" % (_n + 1)] = _open_nth(_n)


def op_open_all(page):
    for n in range(9):
        OPS["open_%d" % (n + 1)](page)
    page.wait_for_timeout(600)


# Clicking the nearest chest at its different places: exactly one click per operation, never a second try.
def _spot(page, part):
    s = scene(page)
    chest = cs.NEAR
    if part == "raised":
        point = _STATE["raised"].get(chest) or s.points(chest, "lid")[0]
    else:
        point = s.points(chest, part)[0]
    before, after, n = _click(page, "spot_" + part, chest, point, SETTLE)
    if part == "body" and n >= REACT_PX and not _STATE["raised"].get(chest):
        _STATE["raised"][chest] = cs.raised_lid_point(s, chest, before, after)


def op_spot_body(page):
    _spot(page, "body")


def op_spot_lid(page):
    _spot(page, "lid")


def op_spot_raised(page):
    _spot(page, "raised")


# Quick clicks: the pointer stays, the picture is taken as soon as possible afterwards.
def quick_point(page):
    """The body point that opens the nearest chest, found out once by opening and closing it."""
    if cs.NEAR not in _STATE.get("body", {}) or _STATE.get("page") is not page:
        scene(page)
        open_chest(page, cs.NEAR)
        _again(page, cs.NEAR)
        page.wait_for_timeout(AWAY)
    return _STATE["body"][cs.NEAR]


def op_find_near(page):
    x, y = quick_point(page)
    page.mouse.move(x, y); page.wait_for_timeout(500)


def op_click_near_100ms(page):
    page.mouse.click(*quick_point(page)); page.wait_for_timeout(100)


def op_hover_body(page):
    page.mouse.move(*scene(page).points(cs.NEAR, "body")[0]); page.wait_for_timeout(700)


def op_hover_lid(page):
    page.mouse.move(*scene(page).points(cs.NEAR, "lid")[0]); page.wait_for_timeout(700)


def op_click_ground(page):
    s = scene(page)
    _click(page, "ground", "ground", s.blank_ground() or s.blank_background(), SETTLE)


def op_click_background(page):
    _click(page, "background", "background", scene(page).blank_background(), SETTLE)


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
                                                               "clicks": [list(u) for u in USED[before:]]})
            return
        return original(rec, step)
    act.__wrapped__ = original
    driver.act = act
    _INSTALLED = True
    return True
