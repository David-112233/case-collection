() => {
  // case-247 frozen point locator (generated from template.js.txt by build_case.py; do not edit the .js copies).
  // Finds where a person would click the light or the zoom button, from what a person sees and the page's
  // accessibility names only: no model class names, ids or DOM structure. Returns {x, y, audit} in viewport
  // CSS px, or null (an evaluator-side gap, recorded as UNRESOLVED, never as a model failure).
  // Rule source (input F2): two small icon buttons in the bottom-right corner, one above the other; the lower
  // one switches the light (moon), the upper one zooms (magnifier). In the zoomed view the light button hides.
  const MODE = 'zoom_back';   // 'light' | 'zoom' (default view, both buttons shown) | 'zoom_back' (zoomed view)
  const W = innerWidth, H = innerHeight;
  const isRoot = el => !el || el === document.body || el === document.documentElement;
  const TAGS = ['BUTTON', 'LABEL', 'A', 'SUMMARY', 'INPUT'];
  const ROLES = ['button', 'switch', 'checkbox', 'menuitem', 'tab'];
  function shown(el) {
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.05) return false;
    }
    return true;
  }
  function clickable(el) {
    if (el instanceof SVGElement && !(el instanceof SVGSVGElement)) return false;
    const cs = getComputedStyle(el);
    if (cs.cursor === 'pointer') return true;
    if (TAGS.includes(el.tagName)) return !(el.tagName === 'INPUT' && ['hidden', 'text', 'number', 'range'].includes(el.type));
    return ROLES.includes((el.getAttribute('role') || '').toLowerCase());
  }
  const box = el => el.getBoundingClientRect();
  const centre = r => ({x: r.left + r.width / 2, y: r.top + r.height / 2});
  function inCorner(r) {
    const c = centre(r);
    return r.width >= 10 && r.height >= 10 && r.width <= 200 && r.height <= 200
      && c.x > 0.55 * W && c.y > 0.45 * H && c.x < W && c.y < H;
  }
  const qualifies = el => clickable(el) && shown(el) && inCorner(box(el));
  // Outermost qualifying element: a button's inner svg or span inherits the pointer cursor.
  const found = new Set();
  for (const el of document.querySelectorAll('body *')) {
    if (['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'].includes(el.tagName) || !qualifies(el)) continue;
    let top = el;
    while (!isRoot(top.parentElement) && qualifies(top.parentElement)) top = top.parentElement;
    found.add(top);
  }
  const at = (x, y) => (x >= 0 && y >= 0 && x < W && y < H) ? document.elementFromPoint(x, y) : null;
  function hitPoint(el) {
    const r = box(el), c = centre(r);
    const pts = [[c.x, c.y]];
    for (const fx of [0.3, 0.5, 0.7]) for (const fy of [0.3, 0.5, 0.7]) pts.push([r.left + fx * r.width, r.top + fy * r.height]);
    for (const [x, y] of pts) { const h = at(x, y); if (h && (h === el || el.contains(h))) return {x, y}; }
    return null;
  }
  const buttons = [...found].map(el => ({el, r: box(el), p: hitPoint(el)})).filter(b => b.p);
  if (!buttons.length) return null;
  buttons.sort((a, b) => centre(b.r).y - centre(a.r).y);   // lowest first
  const name = el => [el.getAttribute('aria-label'), el.getAttribute('title'), el.innerText,
    ...[...el.querySelectorAll('title')].map(t => t.textContent)].filter(Boolean).join(' ').toLowerCase();
  const ZOOM = /zoom|magnif|放大|缩放|缩小|拉近/, LIGHT = /light|dark|night|moon|sun|lamp|theme|灯|夜|白天|月|日间/;
  const zoomNamed = buttons.filter(b => ZOOM.test(name(b.el)) && !LIGHT.test(name(b.el)));
  const lightNamed = buttons.filter(b => LIGHT.test(name(b.el)) && !ZOOM.test(name(b.el)));
  const audit = route => ({route, mode: MODE, candidates: buttons.length, zoom_named: zoomNamed.length, light_named: lightNamed.length});
  const out = (b, route) => ({x: Math.round(b.p.x * 10) / 10, y: Math.round(b.p.y * 10) / 10,
    audit: Object.assign(audit(route), {tag: b.el.tagName, w: Math.round(b.r.width), h: Math.round(b.r.height)})});
  const want = MODE === 'light' ? lightNamed : zoomNamed;
  if (want.length === 1) return out(want[0], 'accessible_name');
  if (MODE === 'zoom_back') {
    if (buttons.length === 1) return out(buttons[0], 'single_corner_button');
  } else if (buttons.length < 2) {
    return null;   // both buttons must show in the default view; one button cannot tell light from zoom
  }
  // Positional (input F2: light below, zoom above). Side-by-side buttons are ambiguous: evaluator gap.
  if (Math.abs(centre(buttons[0].r).y - centre(buttons[1].r).y) < 4) return null;
  return out(MODE === 'light' ? buttons[0] : buttons[1], 'position_lower_light_upper_zoom');
}
