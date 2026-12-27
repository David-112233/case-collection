() => {
  // Case-255 inventory of what the page shows, located by the texts the input names (never by class, id or tag
  // structure). Written 2026-12-27 before any case-255 model output existed. Measures only.
  const W = innerWidth, H = innerHeight;
  const norm = s => (s || '').replace(/\s+/g, ' ').trim();
  const skip = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'HEAD', 'TITLE', 'META', 'LINK']);
  const r1 = v => Math.round(v * 100) / 100;
  const rgba = s => { const m = (s || '').match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(/[\s,\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const shown = el => { for (let e = el; e && e.nodeType === 1; e = e.parentElement) { const c = getComputedStyle(e);
      if (c.display === 'none') return false; }
    return getComputedStyle(el).visibility === 'visible'; };
  const opacity = el => { let o = 1; for (let e = el; e && e.nodeType === 1; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity); return o; };
  const inter = (a, b) => ({left: Math.max(a.left, b.left), top: Math.max(a.top, b.top), right: Math.min(a.right, b.right), bottom: Math.min(a.bottom, b.bottom)});
  // Part of a box left after the viewport and every overflow-clipping ancestor (boxes as painted).
  const clip = (el, q) => { let b = inter({left: q.left, top: q.top, right: q.right, bottom: q.bottom}, {left: 0, top: 0, right: W, bottom: H});
    for (let e = el; e && e !== document.body && e !== document.documentElement; e = e.parentElement) {
      const c = getComputedStyle(e); if (c.overflowX !== 'visible' || c.overflowY !== 'visible') b = inter(b, e.getBoundingClientRect()); }
    return b; };
  const arr = q => [r1(q.left), r1(q.top), r1(q.right), r1(q.bottom)];
  const area = b => Math.max(0, b.right - b.left) * Math.max(0, b.bottom - b.top);
  const style = el => { const c = getComputedStyle(el); const col = rgba(c.color), fill = rgba(c.webkitTextFillColor);
    return {color: fill || col, opacity: r1(opacity(el)), size: parseFloat(c.fontSize), weight: parseInt(c.fontWeight) || 400,
            family: c.fontFamily, transform: c.textTransform, background_clip: c.webkitBackgroundClip || c.backgroundClip}; };
  // Text runs: every visible text node.
  const runs = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const el = n.parentElement; if (!el || skip.has(el.tagName) || el.closest('textarea,select,script,style,noscript,template')) continue;
    const text = norm(n.nodeValue); if (!text || !shown(el)) continue;
    const range = document.createRange(); range.selectNodeContents(n);
    const q = range.getBoundingClientRect(); if (q.width <= 0 || q.height <= 0) continue;
    const vis = clip(el, q);
    runs.push({text, el, q, vis, visible_share: area(vis) / (q.width * q.height), ...style(el),
               lines: new Set([...range.getClientRects()].filter(c => c.width > 0).map(c => Math.round(c.top))).size});
  }
  const seen = r => r.visible_share > 0.03 && r.opacity > 0.05;
  // Elements whose whole text is exactly T (deepest one), or a text node that is exactly T.
  const all = [...document.body.querySelectorAll('*')].filter(e => !skip.has(e.tagName) && !(e.closest('svg') && e.tagName !== 'text'));
  const texts = new Map(all.map(e => [e, norm(e.innerText === undefined ? e.textContent : e.innerText)]));
  function exact(T) {
    const out = [];
    for (const r of runs) if (r.text === T && seen(r)) out.push({el: r.el, q: r.q, vis: r.vis, share: r.visible_share, lines: r.lines, style: r});
    if (out.length) return out;
    for (const e of all) {
      if (texts.get(e) !== T || [...e.children].some(c => texts.get(c) === T) || !shown(e)) continue;
      const own = runs.filter(r => e.contains(r.el) && seen(r)); if (!own.length) continue;
      const q = own.reduce((a, r) => ({left: Math.min(a.left, r.q.left), top: Math.min(a.top, r.q.top), right: Math.max(a.right, r.q.right), bottom: Math.max(a.bottom, r.q.bottom)}),
                           {left: 1e9, top: 1e9, right: -1e9, bottom: -1e9});
      const main = own.slice().sort((a, b) => b.text.length - a.text.length)[0];
      const vis = clip(e, q);
      out.push({el: e, q, vis, share: area(vis) / Math.max(1e-6, (q.right - q.left) * (q.bottom - q.top)), lines: null, style: main});
    }
    return out;
  }
  const pack = m => m && ({box: arr(m.q), visible_box: arr(m.vis), visible_share: r1(m.share), lines: m.lines, color: m.style.color, opacity: m.style.opacity,
                           size: m.style.size, weight: m.style.weight, family: m.style.family, text_transform: m.style.transform, background_clip: m.style.background_clip});
  const labels = {};
  for (const T of ['Paperfold CSS', 'Settings', 'Open', 'Show Helpers', 'Hint: drag to see the effect in 3D space', 'Time', 'Height Limit',
                   '3D Perspective', 'Buddycloud', 'See 5 More Posts', '60', '200', '1000']) labels[T] = exact(T).map(pack);
  // The nine posts and comments, each anchored on its location text and body.
  const ITEMS = __ITEMS__;
  const names = new Set(ITEMS.map(i => i.name)), places = new Set(ITEMS.map(i => i.place));
  const countIn = (e, set) => runs.filter(r => e.contains(r.el) && set.has(r.text)).length;
  function avatar(box, nameQ) {
    // Largest picture-like element left of the name: <img>, <svg>, <canvas> or an element with a background image.
    let best = null;
    for (const e of box.querySelectorAll('*')) {
      if (!shown(e) || e.closest('svg') && e.tagName.toLowerCase() !== 'svg') continue;
      const c = getComputedStyle(e), tag = e.tagName.toLowerCase();
      const pic = ['img', 'svg', 'canvas', 'picture'].includes(tag) || (c.backgroundImage && c.backgroundImage !== 'none');
      const q = e.getBoundingClientRect(); if (!pic || q.width < 12 || q.height < 4 || q.width > 160 || q.right > nameQ.left + 2) continue;
      const a = {tag, box: arr(q), layout: [e.offsetWidth ?? r1(q.width), e.offsetHeight ?? r1(q.height)], radius: c.borderTopLeftRadius,
                 source: tag === 'img' ? (e.currentSrc || e.src).slice(0, 200) + '#' + (e.currentSrc || e.src).length : c.backgroundImage.slice(0, 200) + '#' + c.backgroundImage.length,
                 loaded: tag === 'img' ? e.complete && e.naturalWidth > 0 : null, area: q.width * q.height};
      if (!best || a.area > best.area) best = a;
    }
    return best;
  }
  const items = ITEMS.map(item => {
    const found = [];
    for (const p of exact(item.place)) {
      let e = p.el;
      while (e && e !== document.body && !(countIn(e, names) >= 1 && texts.get(e) && texts.get(e).includes(item.body))) e = e.parentElement;
      if (!e || e === document.body || countIn(e, places) !== 1 || countIn(e, names) !== 1) continue;
      const inside = T => exact(T).filter(m => e.contains(m.el));
      const n = runs.filter(r => e.contains(r.el) && names.has(r.text))[0];
      const name = {q: n.q, vis: n.vis, share: n.visible_share, lines: n.lines, style: n};
      const time = runs.filter(r => e.contains(r.el) && /^\d+ (day|days|d|hours?|minutes?)( ago)?$/i.test(r.text))[0];
      const body = inside(item.body)[0];
      found.push({name_text: n.text, name: pack(name), place: pack(p), time_text: time ? time.text : null,
                  time: time ? pack({q: time.q, vis: time.vis, share: time.visible_share, lines: time.lines, style: time}) : null,
                  body: body ? pack(body) : null, avatar: avatar(e, n.q)});
    }
    const bodies = exact(item.body).sort((a, b) => b.share - a.share);
    return {...item, body_seen: bodies.length, body_any: pack(bodies[0]) || null, copies: found.sort((a, b) => a.name.box[1] - b.name.box[1])};
  });
  // Form controls (native ones only; anything custom stays with the Judge).
  const vis = e => shown(e) && opacity(e) > 0.05 && e.getBoundingClientRect().width > 0;
  const drag = [...document.querySelectorAll('input[type=range]')].filter(e => shown(e) && e.getBoundingClientRect().width > 40);
  const ranges = drag.map(e => { const q = e.getBoundingClientRect(), a = +(e.min || 0), b = +(e.max || 100);
    return {box: arr(q), fraction: (e.value - a) / (b - a), value: e.value, painted: opacity(e) > 0.05, layout: [e.offsetWidth, e.offsetHeight]}; }).sort((a, b) => a.box[1] - b.box[1]);
  const checks = [...document.querySelectorAll('input[type=checkbox]')].filter(vis).map(e => ({box: arr(e.getBoundingClientRect()), checked: e.checked}));
  const fields = [...document.querySelectorAll('textarea,input')].filter(e => vis(e) && (e.tagName === 'TEXTAREA' || ['text', 'search', ''].includes(e.type)))
    .map(e => { const c = getComputedStyle(e), p = getComputedStyle(e, '::placeholder');
      return {tag: e.tagName, box: arr(e.getBoundingClientRect()), placeholder: e.placeholder, value: e.value, background: rgba(c.backgroundColor), background_image: c.backgroundImage,
              radius: c.borderTopLeftRadius, align: c.textAlign, placeholder_color: rgba(p.webkitTextFillColor || p.color) || rgba(p.color), placeholder_opacity: parseFloat(p.opacity), family: c.fontFamily}; })
    .sort((a, b) => a.box[1] - b.box[1]);
  // Button box: nearest ancestor of the text "Open" that paints a background or a border.
  const open = exact('Open')[0]; let button = null;
  if (open) for (let e = open.el, i = 0; e && e !== document.body && i < 4; e = e.parentElement, i++) { const c = getComputedStyle(e), b = rgba(c.backgroundColor);
    if (e.tagName === 'BUTTON' || (b && b[3] > 0.5) || c.backgroundImage !== 'none') { button = {box: arr(e.getBoundingClientRect())}; break; } }
  // Card: smallest common ancestor of the two flat main posts.
  let card = null;
  const first = exact(ITEMS[0].place)[0], last = exact(ITEMS[ITEMS.length - 1].body)[0];
  if (first && last) { let e = first.el; while (e && !e.contains(last.el)) e = e.parentElement; if (e && e !== document.body && e !== document.documentElement) card = arr(e.getBoundingClientRect()); }
  const pseudo = all.map(e => ['::before', '::after'].map(p => getComputedStyle(e, p).content).filter(c => c && c !== 'none' && c !== 'normal' && c !== '""').join(' ')).filter(Boolean).join(' ');
  return {viewport: [W, H], client: [document.documentElement.clientWidth, document.documentElement.clientHeight], labels, items, ranges, checks, fields, button, card,
          runs: runs.filter(seen).map(r => ({text: r.text.slice(0, 60), box: arr(r.q), size: r.size, family: r.family})),
          page_text: norm(document.body.innerText) + ' ' + pseudo + ' ' + [...document.querySelectorAll('input,textarea')].filter(e => !['range', 'checkbox', 'radio', 'hidden'].includes(e.type)).map(e => (e.value || '') + ' ' + (e.placeholder || '')).join(' '),
          drawn_text_possible: !!document.querySelector('canvas,iframe,object,embed') || [...document.querySelectorAll('*')].some(e => e.shadowRoot)};
}
