() => {
  // case-237 frozen point locator (generated from template.js.txt by build_case.py; do not edit the .js copies).
  // Finds where a person would click, from visible text and pointer affordance only: no model class names,
  // ids or DOM structure. Returns {x, y, audit} in viewport CSS px, or null (an evaluator-side gap).
  const MODE = 'power';            // 'power', or a tick number such as '5'
  const norm = s => (s || '').replace(/\s+/g, ' ').trim().toLowerCase();
  const W = innerWidth, H = innerHeight;
  const onScreen = r => r && r.width > 0 && r.height > 0 && r.right > 0 && r.bottom > 0 && r.left < W && r.top < H;
  const centre = r => ({x: r.left + r.width / 2, y: r.top + r.height / 2});
  const unquote = c => { if (!c || c === 'none' || c === 'normal') return null; const m = c.match(/^["']([\s\S]*)["']$/); return m ? m[1] : null; };
  function runs(want) {
    const found = [];
    for (const el of document.querySelectorAll('body *')) {
      if (['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'].includes(el.tagName)) continue;
      const cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.visibility === 'hidden') continue;
      if (typeof SVGTextElement !== 'undefined' && el instanceof SVGTextElement) {
        if (norm(el.textContent) === want) { const r = el.getBoundingClientRect(); if (onScreen(r)) found.push({el, rect: r, kind: 'svg_text'}); }
        continue;
      }
      if (el instanceof SVGElement) continue;
      for (const n of el.childNodes) {
        if (n.nodeType !== 3 || norm(n.textContent) !== want) continue;
        const range = document.createRange(); range.selectNode(n);
        const r = range.getBoundingClientRect();
        if (onScreen(r)) found.push({el, rect: r, kind: 'text_node'});
      }
      for (const pseudo of ['::before', '::after']) {
        if (norm(unquote(getComputedStyle(el, pseudo).content)) === want) {
          const r = el.getBoundingClientRect();
          if (onScreen(r)) found.push({el, rect: r, kind: 'generated_content' + pseudo});
        }
      }
    }
    return found;
  }
  const isRoot = el => !el || el === document.body || el === document.documentElement;
  // The element that declares the pointer cursor (topmost ancestor still showing it), or null.
  function pointerOwner(hit) {
    if (isRoot(hit) || getComputedStyle(hit).cursor !== 'pointer') return null;
    let owner = hit;
    while (!isRoot(owner.parentElement) && getComputedStyle(owner.parentElement).cursor === 'pointer') owner = owner.parentElement;
    return owner;
  }
  const area = el => { const r = el.getBoundingClientRect(); return r.width * r.height; };
  const at = (x, y) => (x >= 0 && y >= 0 && x < W && y < H) ? document.elementFromPoint(x, y) : null;
  const nearest = (list, p) => list.slice().sort((a, b) => Math.hypot(centre(a.rect).x - p.x, centre(a.rect).y - p.y) - Math.hypot(centre(b.rect).x - p.x, centre(b.rect).y - p.y))[0];
  const round = v => Math.round(v * 10) / 10;

  if (MODE === 'power') {
    const labels = runs('power');
    if (!labels.length) return null;
    const label = labels[0], lc = centre(label.rect);
    const notLabel = el => !(el.contains(label.el) || label.el.contains(el));
    // 1) Right of the POWER text on its line (rule: light and POWER to the left of the button): first pointer owner.
    for (let dx = 2; dx <= 300; dx += 2) for (const dy of [0, -4, 4, -8, 8]) {
      const x = label.rect.right + dx, y = lc.y + dy, hit = at(x, y), owner = pointerOwner(hit);
      if (owner && notLabel(owner) && area(owner) >= 100 && area(owner) <= 40000)
        return {x, y, audit: {route: 'pointer_right_of_power_text', label_kind: label.kind, label_count: labels.length, owner_tag: owner.tagName, dx, dy}};
    }
    // 2) Above CLICK ME (rule: the hint sits right under the button).
    const hints = runs('click me');
    if (hints.length) {
      const h = hints[0], hc = centre(h.rect);
      for (let dy = 2; dy <= 300; dy += 2) {
        const x = hc.x, y = h.rect.top - dy, hit = at(x, y), owner = pointerOwner(hit);
        if (owner && notLabel(owner) && area(owner) >= 100 && area(owner) <= 40000)
          return {x, y, audit: {route: 'pointer_above_click_me', label_count: labels.length, owner_tag: owner.tagName, dy}};
      }
    }
    // 3) No pointer cursor: the largest near-square element right of the POWER text on its line.
    let best = null;
    for (let dx = 2; dx <= 300; dx += 2) {
      const x = label.rect.right + dx, y = lc.y, hit = at(x, y);
      for (let el = hit, depth = 0; el && !isRoot(el) && depth < 4; el = el.parentElement, depth++) {
        if (!notLabel(el)) break;
        const r = el.getBoundingClientRect(), ratio = r.width / r.height;
        if (r.width >= 14 && r.width <= 160 && ratio >= 0.7 && ratio <= 1.4 && (!best || area(el) > best.a))
          best = {a: area(el), c: centre(r), tag: el.tagName};
      }
    }
    if (best) return {x: best.c.x, y: best.c.y, audit: {route: 'near_square_right_of_power_text', label_count: labels.length, owner_tag: best.tag}};
    return null;
  }

  // Tick MODE: the number's run nearest the VOL text; then the pointer owner nearest the number's centre within
  // 30 px (the tick mark itself, wherever the page put it), else the number's centre.
  const numbers = runs(MODE);
  if (!numbers.length) return null;
  const vols = runs('vol');
  const knob = vols.length ? centre(vols[0].rect) : {x: W / 2, y: H / 2};
  const num = nearest(numbers, knob), n = centre(num.rect);
  const offsets = [];
  for (let dx = -30; dx <= 30; dx += 2) for (let dy = -30; dy <= 30; dy += 2)
    if (Math.hypot(dx, dy) <= 30) offsets.push([dx, dy]);
  offsets.sort((a, b) => Math.hypot(a[0], a[1]) - Math.hypot(b[0], b[1]));
  for (const [dx, dy] of offsets) {
    const x = n.x + dx, y = n.y + dy, hit = at(x, y), owner = pointerOwner(hit);
    if (owner && area(owner) <= 6400 && !(vols.length && owner.contains(vols[0].el)))
      return {x, y, audit: {route: 'pointer_nearest_number', number_kind: num.kind, number_count: numbers.length, vol_found: vols.length > 0, owner_tag: owner.tagName, distance_px: round(Math.hypot(dx, dy))}};
  }
  return {x: n.x, y: n.y, audit: {route: 'number_centre', number_kind: num.kind, number_count: numbers.length, vol_found: vols.length > 0}};
}
