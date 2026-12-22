"""Case-253 key holds for the shared action_sequence driver (case-local; shared files untouched).

The input asks what the page shows *while* a key is held, so the DR-01 capture sequence has to keep a key
down during a capture. The shared driver only has `press` (keyboard.press: down and up at once). This module
wraps scripts.eval_rules_generation.preparation.multi_case.driver.act in the current process: a `press` step
whose value starts with "keydown:" or "keyup:" holds or releases that key with Playwright's real keyboard
(keyboard.down / keyboard.up). Every other step goes to the shared act unchanged.

Numeric keypad keys are pressed with NumLock on, as a person typing digits would: Chromium's emulated
keyboard has NumLock off, so Playwright's "Numpad5" sends key "Clear", not "5". "keydown:NumLock5" sends a
trusted CDP key event with key "5", code "Numpad5" and keypad location (windowsVirtualKeyCode 101), which is
what a real keypad sends with NumLock on (rules DR-01 applies_when). Installed by build_case.py, collect_gt.py,
run_paid_evaluation.py and the program probe; identical for GT and every model output.
"""
from __future__ import annotations

_INSTALLED = False
NUMPAD = {"NumLock5": {"key": "5", "code": "Numpad5", "windowsVirtualKeyCode": 101, "nativeVirtualKeyCode": 101,
                       "location": 3, "text": "5"}}


def _cdp(page):
    session = getattr(page, "_case253_cdp", None)
    if session is None:
        session = page.context.new_cdp_session(page)
        page._case253_cdp = session
    return session


def key(page, direction, name):
    """direction: 'down' or 'up'. Real keyboard input; NumLock keypad keys via CDP."""
    if name in NUMPAD:
        params = dict(NUMPAD[name])
        if direction == "down":
            _cdp(page).send("Input.dispatchKeyEvent", {"type": "keyDown", **params})
        else:
            params.pop("text")
            _cdp(page).send("Input.dispatchKeyEvent", {"type": "keyUp", **params})
    elif direction == "down":
        page.keyboard.down(name)
    else:
        page.keyboard.up(name)


def install():
    global _INSTALLED
    if _INSTALLED:
        return True
    from scripts.eval_rules_generation.preparation.multi_case import driver
    original = driver.act

    def act(rec, step):
        value = step.get("value")
        if step.get("action") == "press" and isinstance(value, str) and value.split(":", 1)[0] in {"keydown", "keyup"}:
            direction, name = value.split(":", 1)
            key(rec.page, "down" if direction == "keydown" else "up", name)
            rec.action("press", declaration=step, case_key_hold={"direction": direction, "key": name,
                                                                  "implementation": "case253-key-actions/1.0"})
            return
        return original(rec, step)
    act.__wrapped__ = original
    driver.act = act
    _INSTALLED = True
    return True
