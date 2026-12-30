"""Extra pictures for case-478-T3 (which doors answer a click, and what lies on top of the others), run by scripts/case_tools/actions_shots/run_case.py.

    python cases/case-478-T3/review_20261230/extra_shots.py <outdir>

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
    look = """() => [...document.querySelectorAll('.door')].map(d => {
        const r = d.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2;
        if (r.width < 2 || x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) return null;
        const name = e => { let s = e.tagName; for (let n = e; n && n !== document.body; n = n.parentElement) if (n.id) { s += ' in #' + n.id; break; } return s; };
        return {left: d.closest('#house').style.left || '5vmin', x, y, w: r.width, h: r.height,
                on_top: document.elementsFromPoint(x, y).map(e => e === d ? 'THIS DOOR' : name(e))};
    }).filter(Boolean)"""
    for w, h in ((1280, 900), (1920, 1080), (375, 667)):
        for name, url in (("gt", gt), ("gt_container_lets_clicks_through", gt), ("source", source_page())):
            page = browser.new_page(viewport={"width": w, "height": h})
            page.goto(url, wait_until="load")
            page.wait_for_timeout(1000)
            if "container" in name:            # only here, to see whether this change alone would open every door
                page.add_style_tag(content="#container{pointer-events:none!important}.door{pointer-events:auto}")
            if name == "source":               # stop its random opening so that only clicks count
                page.evaluate("() => { for (let i = 1; i < 99; i++) clearInterval(i); document.querySelectorAll('.door').forEach(d => d.classList.remove('openDoor')); }")
                page.wait_for_timeout(1500)
            doors = page.evaluate(look)
            page.evaluate("window.hits = []; document.addEventListener('click', e => hits.push(e.target.id || e.target.tagName), true)")
            for d in doors:
                before = page.evaluate("document.querySelectorAll('.openDoor').length")
                page.mouse.click(d["x"], d["y"])
                d["click_hit"] = page.evaluate("hits.at(-1) || null")
                d["opened"] = page.evaluate("document.querySelectorAll('.openDoor').length") - before
            result[f"{name}_{w}x{h}"] = doors
            page.add_style_tag(content=".door{background:#a52!important;transition:none!important}")   # only to make the doors visible here
            page.wait_for_timeout(300)
            page.screenshot(path=str(OUT / f"extra_{name}_{w}x{h}_doors_painted_after_clicks.png"))
            page.close()



if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    found = {}
    with sync_playwright() as pw:
        chromium = pw.chromium.launch(args=GL_ARGS)
        run(chromium, found)
        chromium.close()
    (OUT / "extra.json").write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
