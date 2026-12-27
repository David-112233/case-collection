"""Case-256 cloud rendering: add ANGLE SwiftShader software-rendering flags to every Chromium launch.

Copied from case-243/254 (the cloud container has no GPU). The shared runtime and preparation code launch
Chromium themselves and are not edited; this case-local module wraps Playwright's BrowserType.launch in the
current process so every launch (preparation, evidence collector, program probe) carries the same flags
(rules render_baseline), for GT and every model output alike. Nothing else about the launch changes.
"""
from __future__ import annotations

FLAGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
_INSTALLED = False


def install():
    global _INSTALLED
    if _INSTALLED:
        return True
    from playwright.sync_api._generated import BrowserType
    original = BrowserType.launch

    def launch(self, *args, **kwargs):
        extra = list(kwargs.get("args") or [])
        kwargs["args"] = extra + [flag for flag in FLAGS if flag not in extra]
        return original(self, *args, **kwargs)
    launch.__wrapped__ = original
    BrowserType.launch = launch
    _INSTALLED = True
    return True
