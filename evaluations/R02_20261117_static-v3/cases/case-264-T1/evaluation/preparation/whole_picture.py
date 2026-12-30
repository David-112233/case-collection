"""Screenshots of case-264 at 2x or 3x that are checked against the 1x picture of the same page.

Eight papers with shadows are eight page-sized layers. Drawn at 3x they need more tile memory than Chromium allows itself, and it then leaves
whole layers out without any error (seen 2026-12-30: 3x views of GT without three of its papers). So the browser gets more tile memory
(FLAGS), and a picture counts only if its calm areas have the same colours as at 1x; otherwise the next smaller scale is used.
The same for GT and every output.
"""
import io

FLAGS = ["--force-gpu-mem-available-mb=4096"]
BLOCK = 4               # css px
CALM = 30               # brightness range inside a block; blocks with edges or text are not compared
APART = 8               # colour levels
SHARE = .002            # of all blocks


def _blocks(a, n):
    import numpy as np
    h, w = a.shape[0] // n, a.shape[1] // n
    q = a[:h * n, :w * n].reshape(h, n, w, n, 3).astype(np.float32)
    return q.mean((1, 3)), (q.max((1, 3)) - q.min((1, 3))).max(-1)


def lost_share(small, large, scale):
    """Share of the page whose calm blocks have another colour in `large` (taken at `scale`) than in `small` (1x)."""
    import numpy as np
    (a, ra), (b, rb) = _blocks(small, BLOCK), _blocks(large, BLOCK * scale)
    calm = (ra <= CALM) & (rb <= CALM)
    return float((calm & (np.abs(a - b).max(-1) > APART)).mean())


def shot(browser, url, viewport, scale, env):
    """(open page, uint8 RGB picture, scale used, shares lost at the scales tried)"""
    import numpy as np
    from PIL import Image

    def take(k):
        page = browser.new_page(viewport=viewport, device_scale_factor=k, **env)
        page.goto(url, wait_until="load", timeout=30000)
        page.evaluate("async()=>{await document.fonts.ready;}")
        page.wait_for_timeout(1000)
        return page, np.asarray(Image.open(io.BytesIO(page.screenshot(scale="device"))).convert("RGB"))
    base, small = take(1)
    lost = {}
    for k in range(scale, 1, -1):
        page, large = take(k)
        lost[k] = round(lost_share(small, large, k), 5)
        if lost[k] <= SHARE:
            base.close()
            return page, large, k, lost
        page.close()
    return base, small, 1, lost
