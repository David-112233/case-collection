"""GT check for case-478-T3 (2026-12-30): screenshots plus measurements.json.

    python cases/case-478-T3/review_20261230/shot_gt.py [outdir]

Needs Playwright chromium and network access for the two images. Software-rendering flags keep 3D layers correct without a GPU.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GT = HERE.parent / "ground_truth.html"
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1920, 1080), (1280, 900), (900, 900), (768, 1024), (375, 667)]


def main() -> None:
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    outdir.mkdir(parents=True, exist_ok=True)
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        for w, h in VIEWPORTS:
            page = browser.new_page(viewport={"width": w, "height": h})
            failed, images = [], {}
            page.on("requestfailed", lambda r: failed.append(r.url))
            page.on("response", lambda r: images.__setitem__(r.url, r.status) if not r.url.startswith("file:") else None)
            page.goto(GT.as_uri(), wait_until="load")
            page.wait_for_timeout(1500)
            page.screenshot(path=str(outdir / f"gt_{w}x{h}.png"))
            # house 4 (left: 240vmin) is fully visible in every viewport; click the centre of its door
            box = page.locator(".door").evaluate_all("""els => { const e = els.find(x => x.closest('#house').style.left === '240vmin');
                const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }""")
            count = "document.querySelectorAll('.openDoor').length"
            opened_by_itself = page.evaluate(count)
            page.mouse.click(*box)
            after_click = page.evaluate(count)
            page.mouse.move(1, 1)
            page.screenshot(path=str(outdir / f"gt_{w}x{h}_door_open.png"))
            open_box = page.locator(".openDoor").first.bounding_box() if after_click else None
            if open_box:
                page.mouse.click(open_box["x"] + open_box["width"] / 2, open_box["y"] + open_box["height"] / 2)
            out[f"{w}x{h}"] = {"images": images, "failed": failed, "houses": page.locator("[id=house]").count(),
                               "open_before_click": opened_by_itself, "open_after_click": after_click,
                               "open_after_second_click": page.evaluate(count)}
            page.close()
        browser.close()
    (HERE / "measurements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
