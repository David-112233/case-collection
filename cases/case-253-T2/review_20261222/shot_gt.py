"""case-253 确认 GT 的截图与交互核对脚本（2026-12-22）。

用法（仓库根目录）：
    python cases/case-253-T2/review_20261222/shot_gt.py [输出目录]

用软件渲染 3D 的参数启动 Chromium，在多个视口下截默认态；在每个视口用真实键盘按住“5”和“+”截按住态，
松开后再截一次核对复原；记录外部请求、脚本报错、动画数和滚动尺寸。截图和 measure.json 写到输出目录
（默认 /tmp/case-253-gt），不入库。
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

GT = (Path(__file__).resolve().parent.parent / "ground_truth.html").as_uri()
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/case-253-gt")
GL = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
      "--autoplay-policy=no-user-gesture-required"]
VIEWPORTS = [(1280, 900), (1280, 800), (1280, 640), (1920, 1080), (768, 1024), (500, 800), (375, 667)]

STATE = """() => ({
  keys: [...document.querySelectorAll('.key')].map(k => ({char: k.textContent, cls: k.className,
         rect: (r => [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)])(k.querySelector('.top').getBoundingClientRect())})),
  board: (r => [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)])(document.querySelector('.keyboard').getBoundingClientRect()),
  animations: document.getAnimations().length,
  scroll: [document.documentElement.scrollWidth, document.documentElement.scrollHeight],
  font: document.fonts.check('700 64px BioRhyme')})"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=GL)
        for w, h in VIEWPORTS:
            pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
            errors, requests, console = [], [], []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("console", lambda m: console.append(f"{m.type}: {m.text}"))
            pg.on("requestfinished", lambda r: requests.append(f"{r.url} {r.response().status if r.response() else ''}"))
            pg.on("requestfailed", lambda r: requests.append(f"{r.url} FAILED {r.failure}"))
            pg.goto(GT)
            pg.wait_for_timeout(2500)
            pg.screenshot(path=str(OUT / f"gt_{w}x{h}_default.png"))
            rec = {"default": pg.evaluate(STATE)}
            for key, name in (("5", "5"), ("+", "plus")):
                pg.keyboard.down(key)
                pg.wait_for_timeout(300)
                pg.screenshot(path=str(OUT / f"gt_{w}x{h}_hold_{name}.png"))
                rec[f"hold_{name}"] = pg.evaluate(STATE)
                pg.keyboard.up(key)
                pg.wait_for_timeout(300)
                rec[f"after_{name}"] = pg.evaluate(STATE)
            pg.screenshot(path=str(OUT / f"gt_{w}x{h}_released.png"))
            rec["errors"] = errors
            rec["console"] = console
            rec["requests"] = sorted({u for u in requests if not u.startswith("file:")})
            result[f"{w}x{h}"] = rec
            pg.close()
        b.close()
    (OUT / "measure.json").write_text(json.dumps(result, ensure_ascii=False, indent=1))
    print(json.dumps({k: {kk: (vv if kk not in ("default", "hold_5", "hold_plus", "after_5", "after_plus") else {"board": vv["board"], "scroll": vv["scroll"], "anim": vv["animations"], "font": vv["font"], "active": [x["char"] for x in vv["keys"] if "active" in x["cls"]]}) for kk, vv in v.items()} for k, v in result.items()}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
