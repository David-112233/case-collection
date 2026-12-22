"""3x render of a case-246 page at 1280x900 (SwiftShader flags) for Claude's own judging.

    python render_zoom.py page.html out_dir
Writes full_3x.png and the bookcase region crop (page fraction [0.2,0.1,0.8,0.9], same as the Judge zoom).
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]


def main():
    page_path, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        page = browser.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=3)
        page.goto(page_path.as_uri())
        page.wait_for_timeout(1500)
        page.screenshot(path=str(out / "full_3x.png"))
        browser.close()
    from PIL import Image
    im = Image.open(out / "full_3x.png")
    w, h = im.size
    im.crop((int(w * .2), int(h * .1), int(w * .8), int(h * .9))).save(out / "region_3x.png")


if __name__ == "__main__":
    main()
