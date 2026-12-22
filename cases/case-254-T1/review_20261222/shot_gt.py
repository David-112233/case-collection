"""GT self-check for case-254-T1 (2026-12-22).

    python cases/case-254-T1/review_20261222/shot_gt.py [out_dir]

Needs Playwright Chromium. Launches with ANGLE SwiftShader so CSS 3D
(lighthouse tilt, beam rotateY, rail, stairs) renders like a GPU browser.
Writes PNGs and measurements.json to out_dir (default: next to this script).
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GT = HERE.parent / "ground_truth.html"
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1280, 640), (1280, 800), (1280, 900), (1600, 900), (1920, 1080), (768, 1024), (500, 800), (375, 667)]
PROBE = """() => {
  const box = s => { const e = document.querySelector(s); if (!e) return null;
    const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)]; };
  const all = s => [...document.querySelectorAll(s)].map(e => { const r = e.getBoundingClientRect();
    return [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)]; });
  return {
    scroll_w: document.documentElement.scrollWidth,
    scroll_h: document.documentElement.scrollHeight,
    running_animations: document.getAnimations().length,
    stars: document.querySelectorAll('.star').length,
    waves: document.querySelectorAll('.wave').length,
    external: [...document.querySelectorAll('link[href],script[src],img[src]')].map(e => e.href || e.src),
    lighthouse: box('.lighthouse'), top: box('.top'), light: box('.light'), land: box('.land'),
    moon: box('.moon'), boat: box('.boat'), sea: box('.sea'), mountains: all('.mountain'),
    windows: all('.window'), door: box('.door'), shadow: box('.lighthouse-holder .shadow'),
  };
}"""


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    out_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        for w, h in VIEWPORTS:
            page = browser.new_page(viewport={"width": w, "height": h})
            reqs = []
            page.on("request", lambda r: reqs.append(r.url))
            page.goto(GT.as_uri(), wait_until="networkidle")
            page.wait_for_timeout(500)
            page.screenshot(path=str(out_dir / f"gt_{w}x{h}.png"))
            m = page.evaluate(PROBE)
            m["requests"] = [u for u in reqs if not u.startswith("file:")]
            # click anywhere: the page has no interaction; confirm nothing changes
            before = page.screenshot()
            page.mouse.click(w // 2, h // 2)
            page.mouse.move(w // 3, h // 3)
            page.wait_for_timeout(300)
            m["unchanged_after_click_hover"] = before == page.screenshot()
            out[f"{w}x{h}"] = m
            page.close()
        browser.close()
    (out_dir / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
