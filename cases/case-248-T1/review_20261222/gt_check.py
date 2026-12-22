"""case-248 GT 核对（2026-12-22）：在 1280×900、768×900、375×812 下截整页，
记录图片是否加载、海报与原图的位置尺寸、内容区宽度和页面是否横向溢出。
用法（仓库根目录）：python cases/case-248-T1/review_20261222/gt_check.py [输出目录]
截图不入库。云端没有 GPU，按评测脚本的做法用 ANGLE SwiftShader 软件渲染。"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
GT = Path(__file__).resolve().parent.parent / "ground_truth.html"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/case-248-gt")
OUT.mkdir(parents=True, exist_ok=True)

JS = """() => {
  const r = e => { const b = e.getBoundingClientRect(); return [Math.round(b.x), Math.round(b.y), Math.round(b.width), Math.round(b.height)]; };
  return {
    page: [document.documentElement.scrollWidth, document.documentElement.scrollHeight],
    container: r(document.querySelector('.container')),
    images: [...document.images].map(i => ({loaded: i.complete && i.naturalWidth > 0, box: r(i), in_poster: !!i.closest('.poster')})),
    posters: [...document.querySelectorAll('.poster')].map(r),
    body_margin: getComputedStyle(document.body).margin,
    animations: document.getAnimations().length,
  };
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chromium", args=GL_ARGS)
    for w, h in [(1280, 900), (768, 900), (375, 812)]:
        page = browser.new_page(viewport={"width": w, "height": h})
        failed = []
        page.on("requestfailed", lambda req: failed.append(req.url))
        page.goto(GT.as_uri(), wait_until="networkidle")
        page.screenshot(path=str(OUT / f"gt_{w}.png"), full_page=True)
        info = page.evaluate(JS)
        info["failed_requests"] = failed
        print(w, json.dumps(info, ensure_ascii=False))
        page.close()
    browser.close()
