"""Case-272 fact probe, run as a separate process by case_program_proofs.py.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. The drawing is read from screenshots (haunted_picture.py); from the page itself come
only what a person can do with it (scroll, point, click) and the text that is visible on it. No selector, id or class name is used.
- wide 1280x900 at 2x: every part of the drawing. xwide 1920x1080 and narrow 500x800: moon, sky, house, post, right fence and tomb again,
  with named points of the drawing for "scales as a whole" and "stays together".
- all three: does the page move with real wheel and key input?
- wide again at 1x: five screenshots within 2 s at uneven steps; then the pointer rests on each part of DR-01.C2 and clicks it, a screenshot each time.
  Each part is also tried at four more points, and where the page's own style rules react to the pointer inside one of the parts, at points that
  really reach that element (another element may lie over the middle of a part). "rules" counts such elements that no point can reach.
Written 2026-12-28 before any case-272 model output existed.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case272-page-facts/1.1"
SCALES = {"wide": 2, "xwide": 1, "narrow": 2}
VISIBLE_TEXT = """()=>{const out=[],w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
while(w.nextNode()){const n=w.currentNode,t=n.nodeValue.trim(),e=n.parentElement;if(!t||!e||/^(SCRIPT|STYLE|NOSCRIPT|TITLE|TEMPLATE)$/i.test(e.tagName))continue;
const s=getComputedStyle(e);if(s.visibility!=='visible'||s.display==='none')continue;const r=document.createRange();r.selectNodeContents(n);const b=r.getBoundingClientRect();
if(b.width<1||b.height<1||b.right<0||b.bottom<0||b.left>innerWidth||b.top>innerHeight)continue;let o=1;for(let p=e;p;p=p.parentElement)o*=+getComputedStyle(p).opacity;
const v=s.textTransform==='uppercase'?t.toUpperCase():s.textTransform==='lowercase'?t.toLowerCase():t;out.push({text:v.slice(0,60),box:[b.left,b.top,b.right,b.bottom],opacity:o});}return out;}"""


# Elements that a style rule changes under the pointer, each with up to two points where the pointer really reaches it. Asks the page, not the drawing.
REACTING = r"""()=>{const out=[],seen=new Set();let unreached=0;const walk=list=>{for(const r of list){try{if(r.cssRules&&r.cssRules.length)walk(r.cssRules);}catch(e){}
const s=r.selectorText;if(!s||!/:(hover|active|focus)/.test(s))continue;for(const one of s.split(',')){const m=one.match(/:(hover|active|focus(-within|-visible)?)/);if(!m)continue;
let base=one.slice(0,m.index);if(!base.trim()||/[\s>+~]$/.test(base))base+='*';let found=[];try{found=[...document.querySelectorAll(base)];}catch(e){continue;}
for(const e of found.slice(0,12)){if(seen.has(e)||seen.size>40)continue;seen.add(e);const b=e.getBoundingClientRect(),hit=[];
for(let i=1;i<16;i++)for(let j=1;j<16;j++){const x=b.left+b.width*i/16,y=b.top+b.height*j/16;if(x<1||y<1||x>innerWidth-2||y>innerHeight-2)continue;const t=document.elementFromPoint(x,y);if(t&&e.contains(t))hit.push([x,y]);}
if(hit.length)out.push(hit);else unreached++;}}}};
for(const s of document.styleSheets){try{walk(s.cssRules);}catch(e){}}return {points:out,unreached};}"""


def more_points(picture, reacting):
    """[part, x, y]: four more points of each part, then points of reacting elements that lie inside a part."""
    out, areas = [], picture.get("areas") or {}
    for n, (a, b, c, d) in areas.items():
        out += [[n, a + (c - a) * u, b + (d - b) * v] for u, v in ((.3, .3), (.7, .35), (.3, .75), (.7, .8))]
    for hit in reacting["points"]:
        for n, (a, b, c, d) in areas.items():
            inside = [q for q in hit if a <= q[0] <= c and b <= q[1] <= d]
            out += [[n, *q] for q in inside[::max(1, len(inside) // 2)][:2]]
    return out


def moved(a, b):
    """Pixels that clearly differ and belong to a patch of at least 2x2: software rendering may shift a slanted edge by one pixel."""
    import numpy as np
    if a.shape != b.shape:
        return a.shape[0] * a.shape[1]
    d = np.abs(a.astype(int) - b.astype(int)).max(-1) > 10
    return int((d[1:, 1:] & d[:-1, 1:] & d[1:, :-1] & d[:-1, :-1]).sum())


def main(request_path, response_path):
    here = Path(__file__).resolve()
    sys.path[:0] = [str(here.parent), str(here.parents[6] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    import numpy as np
    from PIL import Image
    from playwright.sync_api import sync_playwright
    import haunted_picture as reader
    import visible_page
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url, env = Path(request["html"]).resolve().as_uri(), request.get("environment", {})
    parts = request.get("parts", ["sizes", "scroll", "dynamic"])          # the variant tests leave out what a variant does not touch
    pixels = lambda png: np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))
    facts = {"version": VERSION, "viewports": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)

        def opened(vp, scale):
            page = browser.new_page(viewport=vp, device_scale_factor=scale, **env)
            page.goto(url, wait_until="load", timeout=30000)
            page.evaluate("async()=>{await document.fonts.ready;}")
            page.mouse.move(vp["width"] - 1, 1)
            page.wait_for_timeout(700)
            return page
        try:
            for name, vp in request["viewports"].items():
                if name != "wide" and "sizes" not in parts:
                    continue
                page = opened(vp, SCALES[name])
                shot = pixels(page.screenshot())
                item = {"viewport": vp, "picture": (reader.read if name == "wide" else reader.read_size)(shot, SCALES[name])}
                item["points"] = reader.key_points(item["picture"])
                if name == "wide":
                    item["texts"] = page.evaluate(VISIBLE_TEXT)
                if "scroll" in parts:
                    page.mouse.move(vp["width"] / 2, vp["height"] / 2)
                    page.mouse.wheel(0, 700)
                    page.wait_for_timeout(400)
                    item["wheel_changed"] = moved(shot, pixels(page.screenshot()))
                    extent = visible_page.reach(page)
                    item["max_scroll"] = [extent[0] - vp["width"], extent[1] - vp["height"]]
                    item["scrollbar"] = page.evaluate("()=>[innerWidth-document.documentElement.clientWidth,innerHeight-document.documentElement.clientHeight]")
                page.close()
                facts["viewports"][name] = item
            if "dynamic" in parts:
                vp = request["viewports"]["wide"]
                page = opened(vp, 1)
                first, idle = pixels(page.screenshot()), []
                for ms in (270, 430, 590, 760):                                # uneven, so that a loop is not caught in the same phase each time
                    page.wait_for_timeout(ms)
                    last = pixels(page.screenshot())
                    idle.append(moved(first, last))
                spots = {n: [round(min(max(x, 1), vp["width"] - 2)), round(min(max(y, 1), vp["height"] - 2))]
                         for n, (x, y) in (facts["viewports"]["wide"]["picture"].get("places") or {}).items()}
                hover, click, more = {}, {}, {}
                for n, (x, y) in spots.items():
                    page.mouse.move(x, y, steps=3)
                    page.wait_for_timeout(350)
                    hover[n] = moved(last, pixels(page.screenshot()))
                reacting = page.evaluate(REACTING)
                under = page.evaluate("ps=>Object.fromEntries(Object.entries(ps).map(([n,[x,y]])=>{const e=document.elementFromPoint(x,y);return [n,e?(e.tagName+' '+(e.getAttribute('class')||'')).slice(0,60):null];}))", spots)
                for n, x, y in more_points(facts["viewports"]["wide"]["picture"], reacting):
                    page.mouse.move(x, y)
                    page.wait_for_timeout(200)
                    more[n] = max(more.get(n, 0), moved(last, pixels(page.screenshot())))
                for n, (x, y) in spots.items():
                    page.mouse.click(x, y)
                    page.mouse.move(vp["width"] - 1, 1)
                    page.wait_for_timeout(350)
                    click[n] = moved(last, pixels(page.screenshot()))
                facts["dynamic"] = {"idle": idle, "places": spots, "hover": hover, "more": more, "click": click,
                                    "rules": {"reached": len(reacting["points"]), "unreached": reacting["unreached"]}, "under": under}
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(reader.plain(facts), ensure_ascii=False, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
