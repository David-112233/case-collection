"""GT check for case-481-T3 (2026-12-30): screenshots of every state plus measurements.json.

    python cases/case-481-T3/review_20261230/shot_gt.py [outdir]

Needs Playwright chromium. Software-rendering flags keep 3D layers correct without a GPU.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GT = HERE.parent / "ground_truth.html"
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1920, 1080), (1280, 900), (820, 900), (819, 900), (768, 1024), (375, 667), (375, 812), (320, 568)]


def main() -> None:
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    outdir.mkdir(parents=True, exist_ok=True)
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        for w, h in VIEWPORTS:
            page = browser.new_page(viewport={"width": w, "height": h})
            reqs = []
            page.on("request", lambda r: reqs.append(r.url))
            page.goto(GT.as_uri(), wait_until="networkidle")
            page.evaluate("document.fonts.ready")

            def shot(name: str) -> None:
                page.wait_for_timeout(200)
                page.screenshot(path=str(outdir / f"gt_{w}x{h}{name}.png"), full_page=True)

            shot("")
            out[f"{w}x{h}"] = page.evaluate("""() => ({
                scroll_w: document.documentElement.scrollWidth, scroll_h: document.documentElement.scrollHeight,
                running_animations: document.getAnimations().length,
                nav_font_loaded: document.fonts.check("20px Englebert"),
                images_loaded: [...document.images].map(i => i.naturalWidth > 0)})""")
            out[f"{w}x{h}"]["requests"] = [u for u in reqs if not u.startswith(("file:", "data:"))]
            for i, name in enumerate(("top", "middle", "bottom")):
                page.locator(f"#view-{name}-shelf").click(timeout=5000)
                page.mouse.move(w - 1, h - 1)
                shot(f"_shelf{i + 1}")
                out[f"{w}x{h}"][f"shelf{i + 1}"] = page.evaluate("""() => ({body: document.body.className,
                    boards: [...document.querySelectorAll(".shelf .left")].map(e => { const b = e.getBoundingClientRect();
                        return [b.left, b.right, b.top, b.bottom].map(v => Math.round(v * 10) / 10); }),
                    wall_bottom: Math.round(document.querySelector(".wallpaper").getBoundingClientRect().bottom)})""")
            page.close()
        browser.close()
    (outdir / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
