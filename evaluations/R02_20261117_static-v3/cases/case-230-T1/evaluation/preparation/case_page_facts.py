"""Case-230 fact probe, run as a separate process by case_program_proofs.

Usage: python -I case_page_facts.py <request.json> <response.json>

Measures only; verdicts are made in case_program_proofs.py. Nothing is located
by the model's selectors or class names: the title letters are the visible
G/L/E/N characters of text nodes (HTML or SVG), and pixel facts come from the
viewport screenshot (pixels differing from the top-left background pixel).
Rendered fonts are read per text node with CDP CSS.getPlatformFontsForNode.
Frozen 2026-11-24 before any case-230 model output was read. 1.1 (2026-12-01, before the
regenerated outputs exist): paper-layer statistics inside the ink box for SR-04.C1-C3.
"""
import io
import json
import sys
from pathlib import Path

VERSION = "case230-page-facts/1.1"
INK_TOLERANCE = 8   # channel difference from the background pixel that counts as content
NEUTRAL_SPREAD = 14  # max-min channel spread of a near-grey (paper) pixel
PAPER_BAND = 6       # +- grey levels around the mode that count as the paper fill
RUN_BAND = 12        # +- grey levels around the mode for gradient runs
RUN_MIN_PX = 40      # horizontal paper runs at least this long are profiled

PROBE_JS = r"""
() => {
  const W = innerWidth, H = innerHeight;
  const collapse = t => (t || '').replace(/\s+/g, ' ').trim();
  const shown = el => { for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.display === 'none' || s.visibility === 'hidden' || s.visibility === 'collapse' || parseFloat(s.opacity) === 0) return false; }
    return true; };
  const box = r => ({l: r.left, t: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height});
  window.__probe_nodes = [];
  const nodes = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const n = walker.currentNode, el = n.parentElement;
    if (!collapse(n.textContent) || el.closest('script,style,noscript,template,title')) continue;
    if (!shown(el)) continue;
    const g = document.createRange(); g.selectNodeContents(n);
    const rects = [...g.getClientRects()].filter(r => r.width > 0 && r.height > 0);
    if (!rects.length) continue;
    const s = getComputedStyle(el);
    const fill = s.webkitTextFillColor || s.color;
    // Each letter glyph box (for line / clipping checks).
    const chars = [];
    const raw = n.textContent;
    for (let i = 0; i < raw.length; i++) {
      if (!/[A-Za-z]/.test(raw[i])) continue;
      const cr = document.createRange(); cr.setStart(n, i); cr.setEnd(n, i + 1);
      const rr = [...cr.getClientRects()].filter(r => r.width > 0 && r.height > 0);
      if (rr.length) chars.push({ch: raw[i], box: box(rr[0])});
    }
    window.__probe_nodes.push(n);
    nodes.push({text: collapse(raw), tag: el.tagName.toLowerCase(), svg: !!el.closest('svg'),
      heading: !!el.closest('h1,h2,h3,h4,h5,h6,[role=heading]'),
      font_size: parseFloat(s.fontSize), font_weight: parseInt(s.fontWeight), font_family: s.fontFamily,
      text_transform: s.textTransform, color: s.color, fill, aria_hidden: !!el.closest('[aria-hidden=true]'),
      chars, node_index: window.__probe_nodes.length - 1});
  }
  const pseudo = [];
  for (const e of document.body.querySelectorAll('*')) for (const p of ['::before', '::after']) {
    const s = getComputedStyle(e, p);
    if (s.content && s.content !== 'none' && s.content !== 'normal' && s.content !== '""') pseudo.push({tag: e.tagName.toLowerCase(), pseudo: p, content: s.content.slice(0, 40)});
  }
  const headings = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6,[role=heading]')].filter(e => shown(e) && collapse(e.textContent));
  return {viewport: {width: W, height: H},
          doc: {scroll_width: document.documentElement.scrollWidth, body_scroll_width: document.body.scrollWidth,
                scroll_height: document.documentElement.scrollHeight},
          nodes, pseudo: pseudo.slice(0, 60), heading_count: headings.length,
          headings: headings.slice(0, 10).map(e => ({tag: e.tagName.toLowerCase(), text: collapse(e.textContent).slice(0, 60)})),
          media: [...document.querySelectorAll('img,svg,canvas,video')].filter(e => shown(e)).map(e => ({tag: e.tagName.toLowerCase(), box: box(e.getBoundingClientRect())})).slice(0, 20),
          register_count: window.__probe_nodes.length};
}
"""


def platform_fonts(page, count):
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    cdp.send("DOM.getDocument", {"depth": -1})
    result = []
    for i in range(count):
        try:
            obj = cdp.send("Runtime.evaluate", {"expression": f"window.__probe_nodes[{i}]"})["result"]["objectId"]
            node = cdp.send("DOM.requestNode", {"objectId": obj})["nodeId"]
            fonts = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
            result.append([{"family": f["familyName"], "glyphs": f["glyphCount"], "custom": f.get("isCustomFont")} for f in fonts])
        except Exception as exc:  # measurement gap only
            result.append({"error": type(exc).__name__})
    cdp.detach()
    return result


def pixel_facts(png_bytes):
    from PIL import Image, ImageChops
    with Image.open(io.BytesIO(png_bytes)) as image:
        rgb = image.convert("RGB")
    bg = rgb.getpixel((0, 0))
    corners = [rgb.getpixel(p) for p in ((0, 0), (rgb.width - 1, 0), (0, rgb.height - 1), (rgb.width - 1, rgb.height - 1))]
    mask = ImageChops.difference(rgb, Image.new("RGB", rgb.size, bg)).convert("L").point(lambda v: 255 if v > INK_TOLERANCE else 0)
    bbox = mask.getbbox()
    ink = None
    if bbox:
        ink = {"l": bbox[0], "t": bbox[1], "r": bbox[2], "b": bbox[3], "w": bbox[2] - bbox[0], "h": bbox[3] - bbox[1]}
    return {"size": list(rgb.size), "background_pixel": list(bg), "corner_pixels": [list(c) for c in corners],
            "ink_tolerance": INK_TOLERANCE, "ink_box": ink,
            "ink_pixel_count": int(mask.histogram()[255]),
            "paper": paper_facts(rgb, bbox) if bbox else None}


def paper_facts(rgb, bbox):
    """Most common near-grey fill inside the ink box (the paper layer) and its horizontal profile.

    Pure white (>= 252) is excluded because it cannot be told from the background. Each horizontal
    run of paper-band pixels >= RUN_MIN_PX is profiled: mean of its 10-25 % stretch minus mean of its
    75-90 % stretch (positive = right side greyer), away from the soft edges."""
    crop = rgb.crop(bbox)
    px = crop.load()
    w, h = crop.size

    def neutral(p):
        return max(p) - min(p) <= NEUTRAL_SPREAD and 120 <= p[1] <= 251
    hist = [0] * 256
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            if neutral(p):
                hist[p[1]] += 1

    def band(v):
        return sum(hist[max(0, v - PAPER_BAND):v + PAPER_BAND + 1])
    mode = max(range(120, 252), key=band)
    drops = []
    for y in range(0, h, 2):
        run = []
        for x in range(w + 1):
            p = px[x, y] if x < w else None
            if p is not None and neutral(p) and abs(p[1] - mode) <= RUN_BAND:
                run.append(p[1])
                continue
            if len(run) >= RUN_MIN_PX:
                n = len(run)
                left, right = run[n // 10:n // 4], run[3 * n // 4:9 * n // 10]
                drops.append(round(sum(left) / len(left) - sum(right) / len(right), 2))
            run = []
    return {"mode_grey": mode, "mode_share": round(band(mode) / (w * h), 4), "band": PAPER_BAND,
            "runs": len(drops), "drops": drops[:400]}


def main(request_path, response_path):
    from playwright.sync_api import sync_playwright
    req = json.loads(Path(request_path).read_text(encoding="utf-8"))
    out = {"version": VERSION, "viewports": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        for name, vp in req["viewports"].items():
            context = browser.new_context(viewport=vp, device_scale_factor=1,
                                          **{k: v for k, v in req.get("environment", {}).items()
                                             if k in ("locale", "timezone_id")})
            page = context.new_page()
            failed = []
            page.on("requestfailed", lambda r: failed.append({"url": r.url, "type": r.resource_type}))
            page.goto(Path(req["html"]).resolve().as_uri(), wait_until="networkidle", timeout=60000)
            page.evaluate("async()=>{await document.fonts.ready;}")
            page.wait_for_timeout(1000)
            facts = page.evaluate(PROBE_JS)
            facts["platform_fonts"] = platform_fonts(page, facts["register_count"])
            facts["pixels"] = pixel_facts(page.screenshot(full_page=False))
            facts["failed_requests"] = failed
            facts["font_request_failures"] = [f for f in failed if "font" in f["url"] or f["type"] == "font"]
            out["viewports"][name] = facts
            context.close()
        browser.close()
    Path(response_path).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
