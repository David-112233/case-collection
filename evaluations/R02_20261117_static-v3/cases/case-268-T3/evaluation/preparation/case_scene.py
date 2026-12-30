"""Case-268 measurements of one screenshot and of the page's visible text.

Used by the capture operations (case_actions.py), the program probe (case_page_facts.py) and the detail renders
(detail_render.py), the same way for GT and every model output.
- background: median colour of the outermost ring of pixels;
- body: the largest connected body of pixels that differ from the background (the closed envelope, or the opened
  envelope with its letter);
- coral / white parts of the body, for places to click when it is open;
- text: TEXT_JS lists the page's text runs with rectangles, colour, family and effective size (no class or id);
  find() joins the runs and looks for a sentence, so text cut into single letters is found as well.
Written 2026-12-28 before any case-268 model output existed.
"""
import io
import re

import numpy as np
from PIL import Image

VERSION = "case268-scene/1.0"
CONTENT, CHANGE = 22, 12          # channel difference from the background / between two screenshots
HINT = "Click the envelope to open"
LETTER = ("I want to thank you for working on our marriage for 5 years. It is hard work. But its the best kind of work. "
          "And there is no one i would rather work with.")

TEXT_JS = r"""()=>{
  const out=[]; const walk=(root)=>{
    const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT|NodeFilter.SHOW_ELEMENT);
    for(let n=w.currentNode;n;n=w.nextNode()){
      if(n.nodeType===1){ if(n.shadowRoot) walk(n.shadowRoot); continue; }
      const p=n.parentElement; if(!p||!n.data.trim()||p.closest('script,style,noscript,template,title,desc')) continue;
      const cs=getComputedStyle(p); let shown=cs.visibility==='visible', scale=1, alpha=1;
      for(let e=p;e&&e.nodeType===1;e=e.parentElement||(e.getRootNode().host||null)){
        const s=getComputedStyle(e); if(s.display==='none'||Number(s.opacity)<0.05) shown=false; alpha*=Number(s.opacity);
        if(s.transform&&s.transform!=='none'){const m=new DOMMatrix(s.transform); scale*=Math.sqrt(Math.abs(m.m11*m.m22-m.m12*m.m21));}
        if(e.tagName.toLowerCase()==='svg'&&e.getScreenCTM&&!e.parentElement.closest('svg')&&p!==e){const v=e.viewBox&&e.viewBox.baseVal,b=e.clientWidth; if(v&&v.width&&b) scale*=Math.min(b/v.width,(e.clientHeight||b)/(v.height||v.width));}
      }
      const r=document.createRange(); r.selectNodeContents(n);
      const rects=[...r.getClientRects()].filter(q=>q.width>0.5&&q.height>0.5).map(q=>[q.x,q.y,q.right,q.bottom]);
      if(!rects.length) shown=false;
      const block=(()=>{let e=p;while(e&&getComputedStyle(e).display.startsWith('inline'))e=e.parentElement;return e;})();
      if(!walk.ids.has(block)) walk.ids.set(block,walk.ids.size);
      out.push({text:n.data,shown,alpha,rects,colour:p instanceof SVGElement?cs.fill:cs.color,family:cs.fontFamily,size:parseFloat(cs.fontSize)*scale,
                transform:cs.textTransform,variant:cs.fontVariantCaps,pre:cs.whiteSpace.startsWith('pre'),block:walk.ids.get(block)});
    }};
  walk.ids=new Map(); walk(document.body); return out; }"""
HIDE_JS = r"""(want)=>{ // paint the runs that hold `want` (indices into the TEXT_JS order) transparent, to see whether they were visible
  let i=0; const walk=(root)=>{const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT|NodeFilter.SHOW_ELEMENT);
    for(let n=w.currentNode;n;n=w.nextNode()){ if(n.nodeType===1){ if(n.shadowRoot) walk(n.shadowRoot); continue; }
      const p=n.parentElement; if(!p||!n.data.trim()||p.closest('script,style,noscript,template,title,desc')) continue;
      if(want.includes(i++)) for(const k of ['color','fill','stroke','-webkit-text-fill-color','text-shadow']) p.style.setProperty(k,k==='text-shadow'?'none':'transparent','important'); }};
  walk(document.body); }"""


def load(png):
    with Image.open(io.BytesIO(png)) as image:
        return np.asarray(image.convert("RGB")).astype(np.int16)


def grow(mask, n=1):
    for _ in range(n):
        out = mask.copy()
        out[1:] |= mask[:-1]; out[:-1] |= mask[1:]; out[:, 1:] |= mask[:, :-1]; out[:, :-1] |= mask[:, 1:]
        mask = out
    return mask


def shrink(mask, n=1):
    return ~grow(~mask, n)


def label(mask):
    """Connected components (run based, 8-neighbour); returns the label image and {label: area}."""
    parent, rows, previous = [], [], []

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for y in range(mask.shape[0]):
        edge = np.flatnonzero(np.diff(np.concatenate(([0], mask[y].view(np.int8), [0]))))
        current = []
        for a, b in zip(edge[::2], edge[1::2]):
            parent.append(len(parent)); me = len(parent) - 1
            for (c, d, other) in previous:
                if c <= b and a <= d:
                    parent[find(other)] = find(me)
            current.append((a, b, me)); rows.append((y, a, b, me))
        previous = current
    out, area = np.zeros(mask.shape, np.int32), {}
    for y, a, b, me in rows:
        root = find(me) + 1
        out[y, a:b] = root; area[root] = area.get(root, 0) + int(b - a)
    return out, area


def box_of(mask):
    ys, xs = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
    return None if not len(ys) else [int(xs[0]), int(ys[0]), int(xs[-1]) + 1, int(ys[-1]) + 1]


def main_colour(a, mask):
    """[most common colour, its share] of the masked pixels, colours within 6 counted together."""
    values, counts = np.unique(a[mask], axis=0, return_counts=True)
    top = values[int(np.argmax(counts))]
    return [int(v) for v in top], round(float(counts[np.abs(values - top).max(1) <= 6].sum() / counts.sum()), 4)


def scene(a):
    """Facts and masks of one screenshot. `ok`: one clear body that fills its own box like an unrotated rectangle."""
    h, w = a.shape[:2]
    ring = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    bg = np.median(ring, axis=0)
    content = np.abs(a - bg).max(2) > CONTENT
    facts = {"size": [w, h], "background": [int(v) for v in bg], "content_px": int(content.sum()), "ok": False}
    masks = {"content": content, "body": np.zeros((h, w), bool), "background": bg}
    far = ~grow(content, 6)
    if far.any():
        off = np.abs(a - bg).max(2)[far]
        facts["background_spread"] = int(np.percentile(off, 99.9))
    if not content.any():
        return facts, masks
    # A line in the page's own colour (a white string on a white page) must not cut the envelope in two.
    whole = shrink(grow(content, 4), 4)
    lab, area = label(whole)
    big = max(area, key=area.get)
    body = lab == big
    b = box_of(body)
    inside = np.zeros((h, w), bool); inside[b[1]:b[3], b[0]:b[2]] = True
    masks["body"] = body
    colour, share = main_colour(a, body)
    fill = float(whole[b[1]:b[3], b[0]:b[2]].mean())
    # Faint pixels right around the body: a soft shadow or glow on the page.
    ring_near = grow(inside, 12) & ~grow(inside, 2)
    facts.update(body=b, body_px=int(body.sum()), fill=round(fill, 4), colour=colour, colour_share=share,
                 near_body_spread=int(np.percentile(np.abs(a - bg).max(2)[ring_near], 90)) if ring_near.any() else None,
                 near_body_max=int(np.abs(a - bg).max(2)[ring_near].max()) if ring_near.any() else None,
                 edge=[b[0], b[1], w - b[2], h - b[3]])
    facts["ok"] = bool(fill >= 0.985 and b[2] - b[0] >= 60 and b[3] - b[1] >= 60)
    return facts, masks


# ---- places to click ------------------------------------------------------------------------------------------
def nearest(mask, x, y):
    ys, xs = np.nonzero(mask)
    if len(xs) < 40:
        return None
    i = int(np.argmin((xs - x) ** 2 + (ys - y) ** 2))
    return [int(xs[i]), int(ys[i])]


def place(name, facts, masks, a):
    """(point, source). Closed: envelope (low on it), flap (high in the middle). Open: envelope, letter, three blank places."""
    w, h = facts["size"]
    b = facts.get("body")
    if not b or facts["body_px"] < 3000:
        return [w // 2, h // 2], "page_centre"
    W, H = b[2] - b[0], b[3] - b[1]
    inner = shrink(masks["body"], 4)
    if name == "envelope":
        want = (b[0] + 0.5 * W, b[1] + 0.82 * H)
    elif name == "flap":
        want = (b[0] + 0.5 * W, b[1] + 0.12 * H)
    elif name == "open_envelope":
        want = (b[0] + 0.15 * W, b[1] + 0.62 * H)      # on the left fold, off the row where the hint stood
    elif name == "letter":
        white = shrink((a.min(2) >= 240) & masks["body"], 3)
        if white.sum() >= 400:
            lab, area = label(white); big = lab == max(area, key=area.get); q = box_of(big)
            return nearest(big, (q[0] + q[2]) / 2, (q[1] + q[3]) / 2), "white"
        want = (b[0] + 0.55 * W, b[1] + 0.25 * H)
    else:
        blank = shrink(~grow(masks["content"] | masks["body"], 3), 2)
        if min(facts["background"]) >= 235:            # a white letter looks like the page: keep out of the body's box
            blank[max(0, b[1] - 3):b[3] + 3, max(0, b[0] - 3):b[2] + 3] = False
        want = {"blank": (b[0] - 0.35 * W, b[1] + 0.5 * H), "blank_left": (b[0] - 0.12 * W, b[1] + 0.5 * H),
                "blank_right": (b[2] + 0.12 * W, b[1] + 0.5 * H), "blank_above": (b[0] + 0.06 * W, b[1] + 0.12 * H)}[name]
        return nearest(blank, *want) or [5, h // 2], "background"
    point = nearest(inner, *want)
    return (point, "body") if point else ([(b[0] + b[2]) // 2, (b[1] + b[3]) // 2], "box_middle")


# ---- text -----------------------------------------------------------------------------------------------------
def join(runs, shown=True):
    """The page's text as read, runs in document order; returns (characters without spaces, owner run of each, plain text)."""
    chars, owner, plain, last = [], [], "", None
    for i, r in enumerate(runs):
        if shown and not r["shown"]:
            continue
        if last is not None and r["block"] != last:
            plain += "\n"
        last = r["block"]
        plain += r["text"]
        for c in r["text"]:
            if not c.isspace():
                chars.append(c); owner.append(i)
    return "".join(chars), owner, re.sub(r"[ \t\r\f\v\u00a0]+", " ", re.sub(r"\s*\n\s*", " ", plain)).strip()


def find(runs, sentence, shown=True):
    """Runs that hold the sentence (spaces ignored for the search, `exact` when the spaces are right too), or None."""
    chars, owner, plain = join(runs, shown)
    key = re.sub(r"\s", "", sentence)
    at = chars.find(key)
    if at < 0:
        return None
    used = sorted(set(owner[at:at + len(key)]))
    rects = [q for i in used for q in runs[i]["rects"]]
    sizes = [runs[i]["size"] for i in used]
    lines = []
    for q in sorted(rects, key=lambda q: q[1] + q[3]):
        c = (q[1] + q[3]) / 2
        if not lines or c - lines[-1] > 0.6 * min(q[3] - q[1], 60):
            lines.append(c)
    return {"runs": used, "exact": sentence in plain and not any(runs[i]["transform"] != "none" or runs[i]["variant"] != "normal" for i in used),
            "box": [min(q[0] for q in rects), min(q[1] for q in rects), max(q[2] for q in rects), max(q[3] for q in rects)] if rects else None,
            "lines": len(lines), "size": round(float(np.median(sizes)), 2), "colours": sorted({runs[i]["colour"] for i in used}), "alpha": round(min(runs[i]["alpha"] for i in used), 3),
            "whole": chars_of_blocks(runs, used, shown) == key, "rects": [[round(v, 1) for v in q] for q in rects],
            "families": sorted({runs[i]["family"] for i in used})}


def chars_of_blocks(runs, used, shown):
    """All characters (without spaces) of the blocks these runs stand in: more than the sentence means extra words."""
    blocks = {runs[i]["block"] for i in used}
    return "".join(re.sub(r"\s", "", r["text"]) for r in runs if r["block"] in blocks and (r["shown"] or not shown))


def ink(a, facts, box, pad=6):
    """Box of the drawn letters: pixels unlike the background in the text's rectangle, outside the body."""
    if not box:
        return None
    h, w = a.shape[:2]
    x1, y1, x2, y2 = max(0, int(box[0]) - pad), max(0, int(box[1]) - pad), min(w, int(box[2]) + pad), min(h, int(box[3]) + pad)
    b = facts.get("body")
    if b and b[0] < x2 and x1 < b[2] and y1 < b[3] + 1 <= y2:
        y1 = b[3] + 1
    if x2 - x1 < 5 or y2 - y1 < 3:
        return None
    q = box_of(np.abs(a[y1:y2, x1:x2] - np.array(facts["background"])).max(2) > 30)
    return q and [q[0] + x1, q[1] + y1, q[2] + x1, q[3] + y1]


def darkest(a, box):
    """Median colour of the darkest 3% of the pixels in a box: the middle of the pen strokes."""
    part = a[box[1]:box[3], box[0]:box[2]].reshape(-1, 3)
    order = np.argsort(part.sum(1))[:max(5, len(part) * 3 // 100)]
    return [int(v) for v in np.median(part[order], axis=0)]


def changed(a, b):
    return np.abs(a - b).max(2) > CHANGE if a.shape == b.shape else np.ones(a.shape[:2], bool)


def changed_px(a, b):
    return int(changed(a, b).sum())
