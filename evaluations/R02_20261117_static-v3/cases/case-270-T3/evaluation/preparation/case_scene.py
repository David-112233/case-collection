"""Case-270 measurements of one page: the button (rendered text and computed styles) and the ornament (pixels).

Used by the capture operations (case_actions.py), the program probe (case_page_facts.py) and the detail renders
(detail_render.py), the same way for GT and every model output. No class, id or GT structure is used.
- button: the element that renders the words "Wire frame" (any case or spacing), its painted box and its text; when no
  element renders them, a small clickable element in the upper left quarter;
- ornament (heart, base and shadow, and the wire frame when it is on): the page background is a smooth dark gradient, so
  the ornament is the largest connected cluster of sharp colour edges outside the button;
- heart: the largest connected body of clearly coloured pixels.
load, grow, shrink, label and box_of are the generic pixel helpers of case-261. Written 2026-12-28 before any case-270
model output existed.
"""
import io

import numpy as np
from PIL import Image

VERSION = "case270-scene/1.0"
EDGE, CHANGE, COLOURED = 7, 12, 45      # channel step over 2 px / difference of two screenshots / channel spread

BUTTON_JS = r"""()=>{
 const norm=s=>(s||'').toLowerCase().replace(/[^a-z]/g,''), WORD='wireframe';
 const text=e=>e.tagName==='INPUT'?(e.type==='checkbox'||e.type==='radio'?'':e.value):(e.innerText!==undefined?e.innerText:e.textContent);
 const shown=e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);return r.width>2&&r.height>2&&c.visibility!=='hidden'&&Number(c.opacity)>0.05&&c.display!=='none';};
 const area=e=>{const r=e.getBoundingClientRect();return r.width*r.height;};
 const all=[...document.querySelectorAll('body *')].filter(e=>!['SCRIPT','STYLE','NOSCRIPT','TEMPLATE'].includes(e.tagName));
 const words=all.filter(e=>shown(e)&&norm(text(e))===WORD).sort((a,b)=>area(a)-area(b));
 let el=words.find(e=>!words.some(o=>o!==e&&e.contains(o)))||null, source='text';
 if(!el){source='corner';
  el=all.filter(e=>{if(!shown(e))return false;const r=e.getBoundingClientRect(),c=getComputedStyle(e);
   return (e.matches('button,label,a,[role=button],input,summary')||c.cursor==='pointer')&&r.width<=500&&r.height<=160&&area(e)>=200&&r.left+r.width/2<innerWidth/2&&r.top+r.height/2<innerHeight/2;}).sort((a,b)=>area(a)-area(b))[0]||null;}
 if(!el)return null;
 const own=norm(text(el)), painted=e=>{const c=getComputedStyle(e);return (c.backgroundColor!=='rgba(0, 0, 0, 0)'&&c.backgroundColor!=='transparent')||c.backgroundImage!=='none'||(parseFloat(c.borderTopWidth)>0&&c.borderTopStyle!=='none');};
 let box=null;
 for(let e=el;e&&e!==document.body;e=e.parentElement){const r=e.getBoundingClientRect();
  if(r.width>500||r.height>160||norm(text(e))!==own)break; if(painted(e)){box=e;break;}}
 const b=box||el, r=b.getBoundingClientRect(), c=getComputedStyle(b), t=getComputedStyle(el), range=document.createRange();
 range.selectNodeContents(el); let q=range.getBoundingClientRect(); if(!q.width)q=el.getBoundingClientRect();
 return {source, painted:!!box, words:words.filter(e=>!words.some(o=>o!==e&&e.contains(o))).length, box:[r.left,r.top,r.right,r.bottom], text:(text(el)||'').trim(), text_box:[q.left,q.top,q.right,q.bottom],
  radius:parseFloat(c.borderTopLeftRadius)*(c.borderTopLeftRadius.endsWith('%')?r.height/100:1)||0, colour:t.color, fill:t.webkitTextFillColor, weight:Number(t.fontWeight), size:parseFloat(t.fontSize), family:t.fontFamily};}"""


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
    parent, rows = [], []

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    previous = []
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


def button(page):
    return page.evaluate(BUTTON_JS)


def button_paint(a, b):
    """Median colour and spread of the button between its left edge and its text; None when there is no room."""
    x0, y0, x1, y1 = b["box"]
    h = y1 - y0
    left, right = int(x0 + 0.2 * h), int(min(b["text_box"][0] - 3, x0 + 0.4 * (x1 - x0)))
    top, low = int(y0 + 0.25 * h), int(y1 - 0.25 * h)
    if right - left < 4 or low - top < 4 or left < 0 or top < 0:
        return None
    patch = a[top:low, left:right].reshape(-1, 3)
    return {"colour": [int(v) for v in np.median(patch, axis=0)], "spread": int(np.ptp(np.percentile(patch.mean(1), [2, 98])))}


def edges(a, b=None):
    out = np.zeros(a.shape[:2], bool)
    dx, dy = np.abs(a[:, 2:] - a[:, :-2]).max(2) > EDGE, np.abs(a[2:] - a[:-2]).max(2) > EDGE
    out[:, 1:-1] |= dx; out[1:-1] |= dy
    if b:
        x0, y0, x1, y1 = (int(v) for v in b["box"])
        out[max(0, y0 - 8):max(0, y1 + 8), max(0, x0 - 8):max(0, x1 + 8)] = False
    return out


def scene(a, b=None):
    """Ornament box, heart box and point, background samples. `ok`: one clear cluster holds nearly all edges."""
    h, w = a.shape[:2]
    e = edges(a, b)
    facts = {"size": [w, h], "ok": False, "edge_px": int(e.sum())}
    if e.sum() >= 50:
        lab, area = label(grow(e, 5))
        big = max(area, key=area.get)
        body = (lab == big) & e
        box = box_of(body)
        facts["box"] = box
        facts["edge_share"] = round(float(body.sum() / e.sum()), 4)
        facts["touches_edge"] = [box[0] <= 2, box[1] <= 2, box[2] >= w - 2, box[3] >= h - 2]
        facts["ok"] = bool(facts["edge_share"] >= 0.95 and box[2] - box[0] >= 60 and box[3] - box[1] >= 60)
    coloured = a.max(2) - a.min(2) > COLOURED
    if coloured.sum() >= 200:
        lab, area = label(coloured)
        big = lab == max(area, key=area.get)
        facts["heart_box"], facts["heart_share"] = box_of(big), round(float(big.sum() / coloured.sum()), 4)
        ys, xs = np.nonzero(big)
        i = int(np.argmin((xs - xs.mean()) ** 2 + (ys - ys.mean()) ** 2))
        facts["heart_point"] = [int(xs[i]), int(ys[i])]
    near = grow(e, 6)
    if b:
        x0, y0, x1, y1 = (int(v) for v in b["box"])
        near[max(0, y0 - 8):max(0, y1 + 8), max(0, x0 - 8):max(0, x1 + 8)] = True

    def sample(fx, fy):
        x, y = min(w - 4, max(3, int(fx * w))), min(h - 4, max(3, int(fy * h)))
        if near[y - 3:y + 4, x - 3:x + 4].any():
            return None
        return [round(float(v), 1) for v in a[y - 3:y + 4, x - 3:x + 4].reshape(-1, 3).mean(0)]
    facts["background"] = {k: sample(*p) for k, p in {
        "bottom": (0.5, 1), "bottom_left": (0, 1), "bottom_right": (1, 1), "left": (0, 0.5), "right": (1, 0.5), "top": (0.5, 0),
        "top_left": (0, 0), "top_right": (1, 0), "upper": (0.5, 0.25), "lower_left": (0.2, 0.9), "lower_right": (0.8, 0.9)}.items()}
    return facts


def points(facts):
    """Places other than the button for DR-04.C2: heart, base, empty background."""
    w, h = facts["size"]
    x0, y0, x1, y1 = facts.get("box") or [w // 3, h // 3, 2 * w // 3, h - 40]
    heart = facts.get("heart_point") or [(x0 + x1) // 2, (2 * y0 + y1) // 3]
    return {"heart": heart, "base": [int(x0 + 0.4 * (x1 - x0)), int(y0 + 0.75 * (y1 - y0))],
            "empty": [int(0.88 * w), int(0.3 * h)] if x1 < 0.85 * w else [int(0.6 * w), max(80, y0 // 2)]}


def changed(a, b):
    return np.abs(a - b).max(2) > CHANGE if a.shape == b.shape else np.ones(a.shape[:2], bool)


def changed_px(a, b):
    return int(changed(a, b).sum())


def changed_outside(a, b, button_facts):
    """Changed pixels outside the button."""
    m = changed(a, b)
    if button_facts:
        x0, y0, x1, y1 = (int(v) for v in button_facts["box"])
        m[max(0, y0 - 8):max(0, y1 + 8), max(0, x0 - 8):max(0, x1 + 8)] = False
    return int(m.sum())


def flat_share(a):
    """Share of the coloured pixels that belong to exact flat colours (each at least 0.3 % of them)."""
    coloured = a[a.max(2) - a.min(2) > COLOURED]
    if len(coloured) < 2000:
        return None
    _, counts = np.unique(coloured, axis=0, return_counts=True)
    return round(float(counts[counts >= 0.003 * len(coloured)].sum() / len(coloured)), 4)


def wire(a, b, facts, button_facts):
    """What a click added outside the button: box, tint and strength of the lines on the dark page, empty share."""
    m = changed(a, b)
    if button_facts:
        x0, y0, x1, y1 = (int(v) for v in button_facts["box"])
        m[max(0, y0 - 8):max(0, y1 + 8), max(0, x0 - 8):max(0, x1 + 8)] = False
    out = {"px": int(m.sum())}
    if out["px"] < 200:
        return out
    out["box"] = box = box_of(m)
    heart = grow(a.max(2) - a.min(2) > COLOURED, 6) | grow(b.max(2) - b.min(2) > COLOURED, 6)
    lines = m & ~heart
    out["darker_px"] = int((m & ((b - a).min(2) < -CHANGE)).sum())
    out["darker_off_heart_px"] = int((lines & ((b - a).min(2) < -CHANGE)).sum())
    if lines.sum() >= 200:
        added, final = (b - a)[lines], b[lines]
        out["added"] = [int(v) for v in np.median(added, axis=0)]
        out["added_tint_p95"] = round(float(np.percentile(np.ptp(added, axis=1), 95)), 1)
        out["tone"] = [round(float(v), 1) for v in np.percentile(final.mean(1), [50, 99])]
    w, h = box[2] - box[0], box[3] - box[1]
    inner = np.zeros(m.shape, bool)
    inner[box[1] + h // 4:box[3] - h // 4, box[0] + w // 4:box[2] - w // 4] = True
    inner &= ~heart
    if inner.sum() >= 500:
        out["untouched_share"] = round(float((np.abs(b - a).max(2) <= 2)[inner].mean()), 4)
    return out
