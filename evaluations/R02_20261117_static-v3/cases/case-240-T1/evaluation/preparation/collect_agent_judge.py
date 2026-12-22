"""Evidence collection for the agent-judged run of case-238..242 (2026-12-22).

User 2026-12-22: "这次由你来作为评测Judge，不要调用API进行Judge，你来负责这5个案例15份输出的逐条件评测和判档。"
So there is no release package or Judge API here. This script only renders each subject (GT and the three model outputs)
in the cloud Chromium and saves what Claude reads when judging: screenshots per viewport and state, 2x crops, idle/hover/
click diffs, scroll and resource facts. It never edits an HTML file. Output: evaluation/agent_judge_01/<subject>/.

    python collect_agent_judge.py <case-dir-name>        # e.g. case-238-T1
"""
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

ROUND_CASES = Path(__file__).resolve().parents[3]
CFG = {
    "case-238-T1": {"viewports": [[1280, 800]], "probe": "nonwhite", "interact": True},
    "case-239-T2": {"viewports": [[1280, 800], [1000, 800]], "probe": "dark", "hover_test": True, "interact": True},
    "case-240-T1": {"viewports": [[1280, 800]], "probe": "nonwhite", "interact": True, "zoom": True},
    "case-241-T1": {"viewports": [[1280, 800]], "probe": None, "interact": False},
    "case-242-T1": {"viewports": [[1280, 800], [1000, 700]], "probe": None, "interact": False},
}
# Without these flags the headless shell drops large preserve-3d planes (case-242 GT showed white gaps); with ANGLE
# SwiftShader the GT renders completely. Used for every subject of every case.
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
SUBJECTS = {"GT": "ground_truth.html", "kimi-k3": "outputs/kimi-k3.html", "qwen3.8-max": "outputs/qwen3.8-max.html",
            "deepseek-v4-pro-0813": "outputs/deepseek-v4-pro-0813.html"}

FACTS_JS = """() => {
  const de = document.documentElement, b = document.body;
  const cs = e => e ? getComputedStyle(e) : null;
  const links = [...document.querySelectorAll('link[rel~=stylesheet]')].map(l => l.href);
  const scripts = [...document.querySelectorAll('script[src]')].map(s => s.src);
  const imgs = [...document.querySelectorAll('img')].map(i => i.src);
  return {scrollWidth: de.scrollWidth, scrollHeight: de.scrollHeight, innerWidth, innerHeight,
          bodyScrollWidth: b ? b.scrollWidth : null, bodyScrollHeight: b ? b.scrollHeight : null,
          htmlOverflow: [cs(de).overflowX, cs(de).overflowY], bodyOverflow: b ? [cs(b).overflowX, cs(b).overflowY] : null,
          htmlBg: cs(de).backgroundColor, bodyBg: b ? cs(b).backgroundColor : null, bodyBgImage: b ? cs(b).backgroundImage : null,
          stylesheets: links, scripts, images: imgs, svgCount: document.querySelectorAll('svg').length,
          canvasCount: document.querySelectorAll('canvas').length,
          fonts: [...document.fonts].map(f => f.family + ' ' + f.weight + ' ' + f.status)};
}"""


def diff_ratio(a, b):
    ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    if ia.size != ib.size:
        return 1.0
    d = ImageChops.difference(ia, ib).convert("L").point(lambda v: 255 if v > 24 else 0)
    return round(sum(1 for v in d.getdata() if v) / (ia.size[0] * ia.size[1]), 5)


def bbox(path, mode):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    px = im.load()
    bg = px[2, 2]
    xs, ys = [], []
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            r, g, b_ = px[x, y]
            if mode == "dark":
                hit = (r + g + b_) / 3 < 45
            else:
                hit = abs(r - bg[0]) + abs(g - bg[1]) + abs(b_ - bg[2]) > 40
            if hit:
                xs.append(x); ys.append(y)
    if not xs:
        return None
    return [min(xs), min(ys), max(xs), max(ys)]


def main(case):
    cfg = CFG[case]
    case_dir = ROUND_CASES / case
    out_root = case_dir / "evaluation/agent_judge_01"
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chromium", args=GL_ARGS)
        env = {"browser": "chromium " + browser.version, "playwright": "1.62.0", "headless": True, "gpu": "none (cloud container); WebGL/compositing through ANGLE SwiftShader", "launch_args": GL_ARGS}
        for subject, rel in SUBJECTS.items():
            html = case_dir / rel
            sd = out_root / subject
            sd.mkdir(parents=True, exist_ok=True)
            facts = {"subject": subject, "html": rel, "sha256": hashlib.sha256(html.read_bytes()).hexdigest(), "environment": env,
                     "viewports": {}}
            for (w, h) in cfg["viewports"]:
                tag = f"{w}x{h}"
                ctx = browser.new_context(viewport={"width": w, "height": h}, locale="zh-CN")
                page = ctx.new_page()
                failed, console = [], []
                page.on("requestfailed", lambda r: failed.append(r.url))
                page.on("console", lambda m: console.append(m.type + ": " + m.text[:200]) if m.type in ("error", "warning") else None)
                page.on("pageerror", lambda e: console.append("pageerror: " + str(e)[:200]))
                page.goto(html.as_uri(), wait_until="load", timeout=45000)
                page.wait_for_timeout(1000)
                vf = {"failed_requests": failed, "console": console}
                page.screenshot(path=str(sd / f"{tag}_t1.png"))
                page.screenshot(path=str(sd / f"{tag}_full.png"), full_page=True)
                page.wait_for_timeout(2000)
                page.screenshot(path=str(sd / f"{tag}_t3.png"))
                vf["idle_diff_ratio"] = diff_ratio(sd / f"{tag}_t1.png", sd / f"{tag}_t3.png")
                vf["facts"] = page.evaluate(FACTS_JS)
                if cfg.get("probe"):
                    vf["subject_bbox"] = bbox(sd / f"{tag}_t1.png", cfg["probe"])
                first = (w, h) == tuple(cfg["viewports"][0])
                if first and cfg.get("hover_test") and vf.get("subject_bbox"):
                    x0, y0, x1, y1 = vf["subject_bbox"]
                    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
                    page.mouse.move(cx, cy); page.wait_for_timeout(1000)
                    page.screenshot(path=str(sd / f"{tag}_hover.png"))
                    vf["hover_facts"] = page.evaluate(FACTS_JS)
                    page.wait_for_timeout(2000)
                    page.screenshot(path=str(sd / f"{tag}_hover_t3.png"))
                    vf["hover_idle_diff_ratio"] = diff_ratio(sd / f"{tag}_hover.png", sd / f"{tag}_hover_t3.png")
                    vf["hover_point"] = [cx, cy]
                    vf["hover_vs_default_ratio"] = diff_ratio(sd / f"{tag}_t3.png", sd / f"{tag}_hover.png")
                    page.mouse.move(3, 3); page.wait_for_timeout(1000)
                    page.screenshot(path=str(sd / f"{tag}_unhover.png"))
                    vf["unhover_vs_default_ratio"] = diff_ratio(sd / f"{tag}_t3.png", sd / f"{tag}_unhover.png")
                    page.mouse.click(cx, cy); page.wait_for_timeout(1000)
                    page.mouse.move(cx, cy); page.wait_for_timeout(300)
                    page.screenshot(path=str(sd / f"{tag}_after_click_hover.png"))
                    vf["click_hover_vs_hover_ratio"] = diff_ratio(sd / f"{tag}_hover.png", sd / f"{tag}_after_click_hover.png")
                elif first and cfg.get("interact") and vf.get("subject_bbox"):
                    x0, y0, x1, y1 = vf["subject_bbox"]
                    pts = [(int(x0 + (x1 - x0) * fx), int(y0 + (y1 - y0) * fy)) for fx in (0.15, 0.35, 0.5, 0.65, 0.85) for fy in (0.3, 0.7)]
                    changes = []
                    base = sd / f"{tag}_t3.png"
                    for i, (x, y) in enumerate(pts):
                        page.mouse.move(x, y); page.wait_for_timeout(400)
                        page.screenshot(path=str(sd / "_probe.png"))
                        rh = diff_ratio(base, sd / "_probe.png")
                        page.mouse.click(x, y); page.wait_for_timeout(400)
                        page.screenshot(path=str(sd / "_probe2.png"))
                        rc = diff_ratio(base, sd / "_probe2.png")
                        if rh > 0.0005 or rc > 0.0005:
                            (sd / "_probe2.png").rename(sd / f"{tag}_interact_{i:02d}.png")
                        changes.append({"point": [x, y], "hover_diff": rh, "click_diff": rc})
                    for f in ("_probe.png", "_probe2.png"):
                        if (sd / f).exists():
                            (sd / f).unlink()
                    vf["interaction_probes"] = changes
                if first and cfg.get("zoom") and vf.get("subject_bbox"):
                    ctx2 = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, locale="zh-CN")
                    p2 = ctx2.new_page(); p2.goto(html.as_uri(), wait_until="load", timeout=45000); p2.wait_for_timeout(1000)
                    x0, y0, x1, y1 = vf["subject_bbox"]
                    mid = (x0 + x1) // 2
                    p2.screenshot(path=str(sd / f"{tag}_zoom_left.png"), clip={"x": x0, "y": y0, "width": mid - x0 + 20, "height": y1 - y0})
                    p2.screenshot(path=str(sd / f"{tag}_zoom_right.png"), clip={"x": mid - 20, "y": y0, "width": x1 - mid + 20, "height": y1 - y0})
                    ctx2.close()
                facts["viewports"][tag] = vf
                ctx.close()
            (sd / "facts.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n")
            print(case, subject, json.dumps({k: {kk: vv for kk, vv in v.items() if kk in ("idle_diff_ratio", "subject_bbox", "failed_requests", "hover_vs_default_ratio")} for k, v in facts["viewports"].items()}, ensure_ascii=False))
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
