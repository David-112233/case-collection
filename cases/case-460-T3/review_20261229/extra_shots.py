"""Extra pictures for case-460-T3 (the source with the light off, next to GT), run by scripts/case_tools/actions_shots/run_case.py.

    python cases/case-460-T3/review_20261229/extra_shots.py <outdir>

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
    for name, url in (("source", source_page()), ("gt", gt)):
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(url, wait_until="networkidle")
        # the camera of the source keeps moving, so its switch is not always where a click can reach it
        page.evaluate("document.getElementById('lightswitch').click()")
        page.mouse.move(640, 450)             # the source turns towards the pointer: the middle faces the door
        page.wait_for_timeout(2500)
        page.screenshot(path=str(OUT / f"extra_{name}_off.png"))
        result[name] = {"off": page.evaluate("document.getElementById('lightswitch').checked")}
        page.close()



if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    found = {}
    with sync_playwright() as pw:
        chromium = pw.chromium.launch(args=GL_ARGS)
        run(chromium, found)
        chromium.close()
    (OUT / "extra.json").write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
