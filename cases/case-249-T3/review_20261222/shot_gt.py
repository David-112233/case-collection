"""case-249 确认 GT 的截图与交互核对脚本（2026-12-22）。

用法（仓库根目录）：
    python cases/case-249-T3/review_20261222/shot_gt.py [输出目录]

用软件渲染 3D 的参数启动 Chromium，在多个视口下截默认态，再用真实鼠标点击播放键截播放态；
在 1280×800 下核对：播放期间再点无反应、音乐播完自动复原、复原后可再次播放。
截图和 measure.json 写到输出目录（默认 /tmp/case-249-gt），不入库。
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

GT = (Path(__file__).resolve().parent.parent / "ground_truth.html").as_uri()
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/case-249-gt")
GL = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
      "--autoplay-policy=no-user-gesture-required"]
VIEWPORTS = [(1280, 900), (1280, 800), (1280, 640), (1920, 1080), (768, 1024), (500, 800), (375, 667)]

STATE = """() => { const q = s => document.querySelector(s), a = q('#a');
  return {button: q('.button5').className, lid: q('.c').className, waves: q('.waves').className,
          paused: a.paused, t: +a.currentTime.toFixed(2), duration: a.duration,
          animations: document.getAnimations().length,
          scroll: [document.documentElement.scrollWidth, document.documentElement.scrollHeight]}; }"""

# 播放键在画面上很窄，用命中测试找出落在 .button5 上的所有点，取中间一个，再用真实鼠标点击
FIND_BUTTON = """() => { const pts = []; for (let x = 0; x < innerWidth; x += 2) for (let y = 0; y < innerHeight; y += 2) {
  const e = document.elementFromPoint(x, y); if (e && e.closest('.button5')) pts.push([x, y]); } if (!pts.length) return null; const m = pts[Math.floor(pts.length / 2)]; return m; }"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=GL)
        for w, h in VIEWPORTS:
            pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            requests = []
            pg.on("request", lambda r: requests.append(r.url))
            pg.goto(GT)
            pg.wait_for_timeout(800)
            pg.screenshot(path=str(OUT / f"gt_{w}x{h}_default.png"))
            rec = {"default": pg.evaluate(STATE)}
            pt = pg.evaluate(FIND_BUTTON)
            rec["button_point"] = pt
            pg.mouse.click(*pt)
            pg.wait_for_timeout(1200)
            pg.screenshot(path=str(OUT / f"gt_{w}x{h}_playing.png"))
            rec["playing"] = pg.evaluate(STATE)
            if (w, h) == (1280, 800):
                pg.mouse.click(*pt)
                pg.wait_for_timeout(300)
                rec["click_again_while_playing"] = pg.evaluate(STATE)
                pg.evaluate("document.querySelector('#a').currentTime = document.querySelector('#a').duration - 1")
                pg.wait_for_timeout(2500)
                rec["after_music_ends"] = pg.evaluate(STATE)
                pg.mouse.click(*pt)
                pg.wait_for_timeout(500)
                rec["play_again"] = pg.evaluate(STATE)
            rec["errors"] = errors
            rec["external_requests"] = sorted({u for u in requests if not u.startswith("file:")})
            result[f"{w}x{h}"] = rec
            pg.close()
        b.close()
    (OUT / "measure.json").write_text(json.dumps(result, ensure_ascii=False, indent=1))
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
