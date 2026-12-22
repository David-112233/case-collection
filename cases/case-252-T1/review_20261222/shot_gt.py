"""case-252 确认 GT 的截图与测量脚本（2026-12-22）。

用法（仓库根目录）：
    python cases/case-252-T1/review_20261222/shot_gt.py [输出目录] [--block-external]

用软件渲染参数启动 Chromium，在多个视口下截默认态（作品没有交互），记录外部请求、
是否出现横向滚动、横幅和各部分的位置大小，写到输出目录（默认 /tmp/case-252-gt），不入库。
--block-external 时拦截外部脚本，用来比较去掉 prefixfree 后画面是否变化。
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

GT = (Path(__file__).resolve().parent.parent / "ground_truth.html").as_uri()
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
BLOCK = "--block-external" in sys.argv
OUT = Path(ARGS[0] if ARGS else "/tmp/case-252-gt")
GL = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORTS = [(1280, 640), (1280, 800), (1920, 1080), (900, 800), (776, 800), (775, 800),
             (768, 1024), (500, 800), (375, 667), (240, 600)]

MEASURE = """() => {
  const r = e => { const b = e.getBoundingClientRect(); return [Math.round(b.x), Math.round(b.y), Math.round(b.width), Math.round(b.height)]; };
  const arts = [...document.querySelectorAll('article')].map(a => {
    const cs = getComputedStyle(a), before = getComputedStyle(a, '::before'), after = getComputedStyle(a, '::after');
    return {box: r(a), radius: cs.borderRadius, clip: cs.clipPath, font: cs.fontFamily, fontSize: cs.fontSize,
            before_content: before.content, before_h: before.height, before_w: before.width,
            after_content: after.content, after_w: after.width, after_h: after.height,
            h3: r(a.querySelector('h3')), p: r(a.querySelector('p')),
            h3_weight: getComputedStyle(a.querySelector('h3')).fontWeight, h3_color: getComputedStyle(a.querySelector('h3')).color};
  });
  return {articles: arts, scroll: [document.documentElement.scrollWidth, document.documentElement.scrollHeight],
          inner: [innerWidth, innerHeight], animations: document.getAnimations().length};
}"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=GL)
        for w, h in VIEWPORTS:
            pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
            errors, requests = [], []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("request", lambda r: requests.append(r.url))
            if BLOCK:
                pg.route("http*://**", lambda route: route.abort())
            pg.goto(GT)
            pg.wait_for_timeout(1000)
            suffix = "_blocked" if BLOCK else ""
            pg.screenshot(path=str(OUT / f"gt_{w}x{h}{suffix}.png"), full_page=True)
            rec = pg.evaluate(MEASURE)
            rec["errors"] = errors
            rec["external_requests"] = sorted({u for u in requests if not u.startswith("file:")})
            result[f"{w}x{h}"] = rec
            pg.close()
        b.close()
    name = "measure_blocked.json" if BLOCK else "measure.json"
    (OUT / name).write_text(json.dumps(result, ensure_ascii=False, indent=1))
    print(json.dumps({k: {"scroll": v["scroll"], "a0": v["articles"][0]["box"], "req": v["external_requests"], "err": v["errors"]} for k, v in result.items()}, ensure_ascii=False, indent=0))


if __name__ == "__main__":
    main()
