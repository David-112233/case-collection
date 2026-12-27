"""Case-262 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. No selector or class name is read.
- Four viewports (1280x800, 1920x1080, 2560x1440, 500x800): the poster on the page (poster_picture.py), and whether real mouse
  wheel and keyboard input moves the window or changes the view.
- 1280x800 only: the letters on the poster (poster_picture.py) and the text a person can read, as visual lines. The text comes from
  every rendered text node of the page (HTML or SVG): each character's box, its size on screen after all scaling, weight, colour
  and capitals. A line only counts when the picture really shows ink in its box. Text drawn as paths or in a picture is not found, and
  the text conditions then stay with the Judge.
The page image is first cut to the part a person can reach. Written 2026-12-27 before any case-262 model output existed;
GT was used only to check the probe.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case262-page-facts/1.0"

TEXT_JS = """()=>{
 const out=[], walk=document.createTreeWalker(document.body||document.documentElement,NodeFilter.SHOW_TEXT), range=document.createRange();
 for(let n=walk.nextNode();n;n=walk.nextNode()){
  const e=n.parentElement; if(!e||!n.data.trim()||/^(SCRIPT|STYLE|NOSCRIPT|TITLE|DESC|TEMPLATE)$/i.test(e.tagName))continue;
  const s=getComputedStyle(e); if(s.visibility!=='visible'||s.display==='none')continue;
  let opacity=1; for(let p=e;p;p=p.parentElement)opacity*=+getComputedStyle(p).opacity;
  let scale=1;
  if(e.getScreenCTM){const m=e.getScreenCTM();if(m)scale=Math.hypot(m.b,m.d);}
  else{let h=e;while(h&&!(h.offsetHeight>0))h=h.parentElement;if(h)scale=h.getBoundingClientRect().height/h.offsetHeight;}
  const v=s.webkitTextFillColor||s.color, svg=!!e.getScreenCTM;
  let run=null;
  for(let i=0;i<n.data.length;i++){
   range.setStart(n,i);range.setEnd(n,i+1);
   const c=n.data[i], r=[...range.getClientRects()].find(r=>r.width>0&&r.height>0);
   if(!r){if(run)run.text+=' ';continue;}
   const box=[r.left+scrollX,r.top+scrollY,r.right+scrollX,r.bottom+scrollY];
   if(run&&Math.abs(run.box[1]-box[1])<r.height*.4){run.text+=c;run.box=[Math.min(run.box[0],box[0]),Math.min(run.box[1],box[1]),Math.max(run.box[2],box[2]),Math.max(run.box[3],box[3])];}
   else{run={text:c,box,size:parseFloat(s.fontSize)*scale,weight:+s.fontWeight,color:svg?s.fill:v,transform:s.textTransform,caps:s.fontVariantCaps,opacity,clip:s.webkitBackgroundClip||s.backgroundClip,family:s.fontFamily};out.push(run);}
  }}
 return out;}"""


def shown(run):
    text = run["text"]
    return {"uppercase": text.upper(), "lowercase": text.lower(), "capitalize": text.title()}.get(run["transform"], text)


def text_lines(runs, image):
    """Runs on the same height, close to each other, joined to visual lines from top to bottom."""
    import numpy as np
    a = np.asarray(image.convert("RGB")).astype(int)
    lines = []
    for run in sorted(runs, key=lambda r: (r["box"][1], r["box"][0])):
        x0, y0, x1, y1 = run["box"]
        for line in lines:
            lx0, ly0, lx1, ly1 = line["box"]
            overlap = min(y1, ly1) - max(y0, ly0)
            near = max(x0 - lx1, lx0 - x1) < 2 * run["size"]
            if overlap > .6 * min(y1 - y0, ly1 - ly0) and near:
                line["runs"].append(run)
                line["box"] = [min(x0, lx0), min(y0, ly0), max(x1, lx1), max(y1, ly1)]
                break
        else:
            lines.append({"box": list(run["box"]), "runs": [run]})
    out = []
    for line in lines:
        parts, text = sorted(line["runs"], key=lambda r: r["box"][0]), ""
        for before, run in zip([None, *parts], parts):
            text += (" " if before and run["box"][0] - before["box"][2] > .12 * run["size"] else "") + shown(run)
        x0, y0, x1, y1 = (int(round(v)) for v in line["box"])
        patch = a[max(0, y0):max(0, y1), max(0, x0):max(0, x1)]
        ink = 0.0
        if patch.size:
            ground = np.median(patch.reshape(-1, 3), axis=0)
            ink = float((abs(patch - ground).max(-1) > 60).mean())
        out.append({"text": " ".join(text.split()), "box": [round(v, 2) for v in line["box"]], "ink": round(ink, 4),
                    **{k: sorted({r[k] if not isinstance(r[k], float) else round(r[k], 2) for r in parts}, key=str)
                       for k in ("size", "weight", "color", "caps", "opacity", "clip")}})
    return [l for l in out if l["text"]]


def changed(a_png, b_png):
    from PIL import Image, ImageChops
    with Image.open(io.BytesIO(a_png)) as a, Image.open(io.BytesIO(b_png)) as b:
        return ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getbbox() is not None


def main(request_path, response_path):
    here = Path(__file__).resolve()
    sys.path[:0] = [str(here.parent), str(here.parents[6] / "scripts/case_tools/evaluation_common")]
    import swiftshader_launch
    swiftshader_launch.install()
    from PIL import Image
    from playwright.sync_api import sync_playwright
    import visible_page
    from poster_picture import read_picture
    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    url = Path(request["html"]).resolve().as_uri()
    facts = {"version": VERSION, "viewports": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        try:
            # the four pages are opened first and share their waiting time
            pages = {}
            for name, vp in request["viewports"].items():
                pages[name] = browser.new_page(viewport=vp, device_scale_factor=1, **request.get("environment", {}))
                pages[name].goto(url, wait_until="load", timeout=30000)
                pages[name].evaluate("async()=>{await document.fonts.ready;}")
            pages[name].wait_for_timeout(1000)
            full = {name: page.screenshot(full_page=True) for name, page in pages.items()}
            before = {name: page.screenshot() for name, page in pages.items()}
            runs = pages["wide"].evaluate(TEXT_JS)
            pages[name].wait_for_timeout(400)
            moving = {name: changed(before[name], page.screenshot()) for name, page in pages.items()}   # moves by itself: a wheel test proves nothing
            for name, page in pages.items():
                page.mouse.move(page.viewport_size["width"] / 2, page.viewport_size["height"] / 2)
                page.mouse.wheel(0, 600)
            page.wait_for_timeout(400)
            for name, page in pages.items():
                vp = page.viewport_size
                wheel = changed(before[name], page.screenshot())
                extent = visible_page.reach(page)
                with Image.open(io.BytesIO(full[name])) as image:
                    seen = visible_page.cut(image.convert("RGB"), extent)
                fact = {"viewport": vp, "max_scroll": [extent[0] - vp["width"], extent[1] - vp["height"]],
                        "wheel_changed": wheel, "moving": moving[name], **read_picture(seen, letters=name == "wide")}
                if name == "wide":
                    fact["lines"] = text_lines(runs, seen)
                facts["viewports"][name] = fact
        finally:
            browser.close()
    Path(response_path).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
