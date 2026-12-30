"""Facts about a GT page that a screenshot alone does not show, and the source page next to it.

    python probe.py <case folder> <outdir>

Writes to <outdir>:
  probe_gt_<size>.png, probe_source_<size>.png   first view of GT and source.html (the source after 3 s; it may be moving)
  probe_gt_1280x900_2x.png                       GT at twice the pixels, for small parts
  probe.json                                     per size: requests that failed, fonts, pictures without content, page errors,
                                                 scroll size, running animations, and whether two pictures 2 s apart are equal
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
SIZES = [(1920, 1080), (1280, 900), (900, 900), (768, 1024), (500, 800), (375, 667)]
SOURCE_SIZES = {(1280, 900), (768, 1024), (375, 667)}
FACTS = """() => ({
  scroll: [document.documentElement.scrollWidth, document.documentElement.scrollHeight],
  overflow: [getComputedStyle(document.documentElement).overflow, document.body ? getComputedStyle(document.body).overflow : null],
  running_animations: document.getAnimations().filter(a => a.playState === 'running').length,
  scripts: document.scripts.length,
  webfonts: [...document.fonts].map(f => f.family.replace(/["']/g, '') + ' ' + f.weight + ' ' + f.style + ' ' + f.status),
  empty_pictures: [...document.images].filter(i => !i.complete || !i.naturalWidth).map(i => (i.currentSrc || i.src).slice(0, 200)),
  pictures: document.images.length})"""


def platform_fonts(page):
    """Font files really used for the visible text, with the number of glyphs."""
    client = page.context.new_cdp_session(page)
    client.send("DOM.enable")
    client.send("CSS.enable")
    root = client.send("DOM.getDocument", {"depth": -1})["root"]
    used, stack = {}, [root]
    while stack:
        node = stack.pop()
        children = node.get("children", [])
        stack += children
        if any(c["nodeType"] == 3 and c["nodeValue"].strip() for c in children) and node["nodeName"] not in ("STYLE", "SCRIPT", "TITLE"):
            for f in client.send("CSS.getPlatformFontsForNode", {"nodeId": node["nodeId"]})["fonts"]:
                key = f["familyName"] + (" (web)" if f["isCustomFont"] else "")
                used[key] = used.get(key, 0) + int(f["glyphCount"])
    return used


def visit(browser, path, size, out, name, wait, scale=1):
    page = browser.new_page(viewport={"width": size[0], "height": size[1]}, device_scale_factor=scale)
    page.set_default_timeout(120000)
    outside, failed, errors = set(), [], []
    page.on("request", lambda r: outside.add(r.url[:200]) if r.url.startswith("http") else None)
    page.on("requestfailed", lambda r: failed.append([r.url[:200], r.failure]))
    page.on("response", lambda r: failed.append([r.url[:200], r.status]) if r.status >= 400 else None)
    page.on("pageerror", lambda e: errors.append(str(e)[:300]))
    page.on("console", lambda m: errors.append(m.text[:300]) if m.type == "error" else None)
    row = {}
    try:
        page.goto(path.as_uri(), wait_until="load", timeout=120000)
        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            row["network"] = "still busy after 15 s"
        page.wait_for_timeout(wait)
        file = out / f"probe_{name}.png"
        page.screenshot(path=file, timeout=240000)
        row.update(page.evaluate(FACTS))
        if name.startswith("gt") and scale == 1 and size in ((1280, 900), (375, 667)):
            page.wait_for_timeout(2000)
            again = out / "again.png"
            page.screenshot(path=again, timeout=240000)
            difference = ImageChops.difference(Image.open(file).convert("RGB"), Image.open(again).convert("RGB"))
            row["same_after_2s"] = difference.getbbox() is None or {"box": difference.getbbox(), "largest": max(e[1] for e in difference.getextrema())}
            again.unlink()
        if size == (1280, 900) and scale == 1:
            row["fonts_used"] = platform_fonts(page)
    except Exception as error:
        row["probe_error"] = str(error)[:500]
    row.update(requests_outside=sorted(outside), failed=failed, errors=errors)
    page.close()
    return row


def main():
    case, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    report = {"gt": {}, "source": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=GL_ARGS)
        report["browser"] = browser.version
        for size in SIZES:
            key = f"{size[0]}x{size[1]}"
            report["gt"][key] = visit(browser, case / "ground_truth.html", size, out, "gt_" + key, 500)
            if size in SOURCE_SIZES:
                report["source"][key] = visit(browser, case / "source.html", size, out, "source_" + key, 3000)
        visit(browser, case / "ground_truth.html", (1280, 900), out, "gt_1280x900_2x", 500, scale=2)
        browser.close()
    (out / "probe.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(report["gt"]["1280x900"], ensure_ascii=False))


if __name__ == "__main__":
    main()
