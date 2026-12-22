"""GT check for case-250-T1 (2026-12-22, DEC-054 preparation).

    python cases/case-250-T1/review_20261222/shot_gt.py [outdir]

Needs Playwright chromium. Uses the ANGLE SwiftShader flags of the R02 cloud
scripts (without them 3D layers may be missing on machines without a GPU).
Writes screenshots (not committed) to outdir (default: next to this script)
and measurements.json next to this script.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GT = HERE.parent / "ground_truth.html"
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1920, 1080), (1280, 900), (1280, 640), (768, 900), (626, 900), (600, 900),
             (500, 900), (481, 900), (450, 900), (375, 667), (220, 600)]
PROBE = """() => {
  const r = el => { const b = el.getBoundingClientRect(); return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height)}; };
  const arts = [...document.querySelectorAll('article')].map(a => {
    const cs = getComputedStyle(a), bf = getComputedStyle(a, '::before');
    const h3 = a.querySelector('h3'), p = a.querySelector('p');
    return {
      rect: r(a), radius: cs.borderRadius, transform: cs.transform,
      bg: cs.backgroundImage.slice(0, 80),
      badge: {display: bf.display, w: bf.width, h: bf.height, fontSize: bf.fontSize, color: bf.color,
              bg: bf.backgroundImage.slice(0, 40), content: bf.content, gridColumn: bf.gridColumn},
      h3: {rect: r(h3), text: h3.textContent, icon: h3.dataset.icon, fontSize: getComputedStyle(h3).fontSize},
      p: {rect: r(p), fontSize: getComputedStyle(p).fontSize},
    };
  });
  return {
    scroll_w: document.documentElement.scrollWidth, scroll_h: document.documentElement.scrollHeight,
    client_w: document.documentElement.clientWidth, client_h: document.documentElement.clientHeight,
    running_animations: document.getAnimations().length,
    external: [...document.querySelectorAll('link[href],script[src],img[src],iframe[src]')].map(e => e.outerHTML),
    scripts: document.querySelectorAll('script').length,
    articles: arts,
  };
}"""


def main() -> None:
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    outdir.mkdir(parents=True, exist_ok=True)
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        for w, h in VIEWPORTS:
            page = browser.new_page(viewport={"width": w, "height": h})
            reqs = []
            page.on("request", lambda req: reqs.append(req.url))
            page.goto(GT.as_uri(), wait_until="networkidle")
            page.wait_for_timeout(300)
            page.screenshot(path=str(outdir / f"gt_{w}x{h}.png"))
            page.screenshot(path=str(outdir / f"gt_{w}x{h}_full.png"), full_page=True)
            m = page.evaluate(PROBE)
            m["requests"] = [u for u in reqs if not u.startswith("file:")]
            out[f"{w}x{h}"] = m
            page.close()
        browser.close()
    (HERE / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
