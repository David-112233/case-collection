"""Cloud rendering: add ANGLE SwiftShader software-rendering flags to every Chromium launch of this process.

The cloud container has no GPU. With Chromium's default flags CSS 3D scenes lose chunks of their faces (measured on
case-243: about 21,000 pixels differ at 1280x800). The runtime and preparation code launch Chromium themselves and are
not edited; install() wraps Playwright's BrowserType.launch in the current process, for GT and every output alike.
Nothing else about the launch changes. Same code as the copies in case-243 to case-258.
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
