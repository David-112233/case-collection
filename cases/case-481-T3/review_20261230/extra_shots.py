"""Extra pictures for case-481-T3 (the source with jQuery loaded, on each shelf), run by scripts/case_tools/actions_shots/run_case.py.

    python cases/case-481-T3/review_20261230/extra_shots.py <outdir>

Writes extra_*.png and extra.json to <outdir>; the pictures are kept on branch case-shots. Changes nothing in the case.
"""
import json
import re
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

CASE = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1])
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]


def source_page():
    """The source with protocol-relative addresses made https, so that its libraries load from a local file."""
    text = (CASE / "source.html").read_text(encoding="utf-8")
    text = re.sub(r"""((?:src|href)=["'])//""", r"\1https://", text)
    path = Path(tempfile.mkdtemp()) / "source.html"
    path.write_text(text, encoding="utf-8")
    return path.as_uri()


def run(browser, result):
    gt = (CASE / "ground_truth.html").as_uri()
    for w, h in ((1280, 900), (375, 667)):
        page = browser.new_page(viewport={"width": w, "height": h})
        page.goto(source_page(), wait_until="networkidle")
        page.wait_for_timeout(3000)
        page.screenshot(path=str(OUT / f"extra_source_{w}x{h}.png"))
        links = page.locator(".nav a")
        for i in range(links.count()):
            links.nth(i).evaluate("e => e.click()")
            page.mouse.move(w - 1, h - 1)
            page.wait_for_timeout(3000)
            page.screenshot(path=str(OUT / f"extra_source_{w}x{h}_shelf{i + 1}.png"))
        result[f"{w}x{h}"] = {"links": links.count(), "jquery": page.evaluate("typeof jQuery")}
        page.close()



if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    found = {}
    with sync_playwright() as pw:
        chromium = pw.chromium.launch(args=GL_ARGS)
        run(chromium, found)
        chromium.close()
    (OUT / "extra.json").write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
