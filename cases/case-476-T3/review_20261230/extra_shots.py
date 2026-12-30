"""Extra pictures for case-476-T3 (the source after its opening and with a timeline open), run by scripts/case_tools/actions_shots/run_case.py.

    python cases/case-476-T3/review_20261230/extra_shots.py <outdir>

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
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    page.goto(source_page(), wait_until="load")
    page.wait_for_timeout(16000)
    page.mouse.move(1279, 899)
    page.screenshot(path=str(OUT / "extra_source_planets.png"))
    for name in ("demos", "development", "rollout"):
        page.evaluate("window.scrollTo(0, 0)")
        page.locator(f'.planet-wrapper[data-tl="{name}"]').click()
        page.mouse.move(1279, 899)
        page.wait_for_timeout(2000)
        page.screenshot(path=str(OUT / f"extra_source_{name}.png"))
        result[name] = page.evaluate("""() => ({
            items: document.querySelectorAll('.timeline-item').length,
            stars_over_cards: [...document.querySelectorAll('.star')].filter(s => { const r = s.getBoundingClientRect();
                const top = document.elementsFromPoint(r.x + r.width / 2, r.y + r.height / 2);
                const c = top.findIndex(e => e.closest('.timeline-content')), i = top.indexOf(s); return c >= 0 && i >= 0 && i < c; }).length,
            star_z: getComputedStyle(document.querySelector('.star')).zIndex})""")
    page.close()



if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    found = {}
    with sync_playwright() as pw:
        chromium = pw.chromium.launch(args=GL_ARGS)
        run(chromium, found)
        chromium.close()
    (OUT / "extra.json").write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
