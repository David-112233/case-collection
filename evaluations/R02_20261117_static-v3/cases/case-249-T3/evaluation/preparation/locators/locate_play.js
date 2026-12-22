() => {
  // case-249 frozen point locator (generated from template.js.txt by build_case.py; do not edit the .js copy).
  // The play key on the walkman's left side face carries no text, so the case-237 visible-text locator cannot be
  // used. Frozen 2026-12-22 from the input and the GT only, before any case-249 model output was read.
  // Routes, in order; each returns the hit point nearest the median of the candidate's visible hit points:
  //  1) visible elements whose id, class, aria-label, title, name or data-* value names a play key
  //     ("play", "play-btn", "playButton", "btn_play"; not "player" or "playing");
  //  2) the click affordance: elements that declare cursor:pointer (on themselves or ::before/::after);
  //  3) other click affordances: <button>, [onclick], [role=button].
  // Within a route one candidate is used directly. With several, the input says the play key is the side key that
  // is a long vertical bar (more than twice the small keys), so the candidate whose visible area is tallest relative
  // to its width is used only when that ratio is at least 1.5 times every other candidate's; otherwise the route is
  // ambiguous and the next route is tried. No route => null, an evaluator-side gap (UNRESOLVED), never a model FAIL.
  // Fix 2026-12-22 (release_candidate_02): the first version dropped every SVG element except <svg> itself, so a play
  // key drawn as an SVG shape (<g>, <polygon>, ...) could never be found. That was an evaluator bug, seen when the
  // first model run (kimi-k3, release_candidate_01) stopped at the click; no verdict had been read. The routes, names
  // and the 1.5x rule are unchanged; GT (HTML elements) gets the same point as before.
  const MODE = 'play';
  if (MODE !== 'play') return null;
  const W = innerWidth, H = innerHeight;
  const isRoot = el => !el || el === document.body || el === document.documentElement;
  const skip = el => ['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'HEAD', 'META', 'LINK', 'TITLE'].includes(el.tagName);
  const visible = el => { const cs = getComputedStyle(el); return cs.display !== 'none' && cs.visibility !== 'hidden'; };
  const at = (x, y) => (x >= 0 && y >= 0 && x < W && y < H) ? document.elementFromPoint(x, y) : null;
  const round = v => Math.round(v * 10) / 10;
  function box(el) {
    let l = Infinity, t = Infinity, r = -Infinity, b = -Infinity;
    for (const e of [el, ...el.querySelectorAll('*')]) {
      const q = e.getBoundingClientRect();
      if (q.width <= 0 || q.height <= 0) continue;
      l = Math.min(l, q.left); t = Math.min(t, q.top); r = Math.max(r, q.right); b = Math.max(b, q.bottom);
    }
    if (!(r > l && b > t)) return null;
    return {left: Math.max(0, l), top: Math.max(0, t), right: Math.min(W, r), bottom: Math.min(H, b)};
  }
  // Visible hit points of a candidate (the topmost element at the point is the candidate or inside it).
  function hits(el) {
    const q = box(el);
    if (!q || q.right <= q.left || q.bottom <= q.top) return [];
    const step = Math.max(1, Math.min(4, Math.floor(Math.min(q.right - q.left, q.bottom - q.top) / 12)));
    const pts = [];
    for (let y = q.top + step / 2; y < q.bottom; y += step) for (let x = q.left + step / 2; x < q.right; x += step) {
      const h = at(x, y);
      if (h && (h === el || el.contains(h))) pts.push({x, y});
    }
    return pts;
  }
  function describe(el, pts) {
    let l = Infinity, t = Infinity, r = -Infinity, b = -Infinity;
    for (const p of pts) { l = Math.min(l, p.x); t = Math.min(t, p.y); r = Math.max(r, p.x); b = Math.max(b, p.y); }
    const xs = pts.map(p => p.x).sort((a, c) => a - c), ys = pts.map(p => p.y).sort((a, c) => a - c);
    const med = {x: xs[xs.length >> 1], y: ys[ys.length >> 1]};
    const pick = pts.slice().sort((a, c) => Math.hypot(a.x - med.x, a.y - med.y) - Math.hypot(c.x - med.x, c.y - med.y))[0];
    return {el, pts: pts.length, point: pick, ratio: (b - t + 1) / (r - l + 1), visible_box: [round(l), round(t), round(r), round(b)]};
  }
  // Keep outermost candidates only (a key's faces inside a matched key wrapper are the same key).
  const outermost = list => list.filter(el => !list.some(o => o !== el && o.contains(el)));
  function choose(route, elements) {
    const cands = outermost(elements).map(el => describe(el, hits(el))).filter(c => c.pts >= 4);
    if (!cands.length) return {route, result: null, count: 0};
    cands.sort((a, b) => b.ratio - a.ratio);
    const best = cands[0];
    if (cands.length > 1 && best.ratio < 1.5 * cands[1].ratio) return {route, result: null, count: cands.length, ambiguous: true};
    return {route, count: cands.length, result: {x: best.point.x, y: best.point.y, audit: {
      route, candidate_count: cands.length, tag: best.el.tagName, hit_points: best.pts,
      visible_box: best.visible_box, height_to_width: round(best.ratio),
      second_ratio: cands.length > 1 ? round(cands[1].ratio) : null}}};
  }
  // SVG shapes count as candidates too (fix 2026-12-22, see the note at the top).
  const all = [...document.querySelectorAll('body *')].filter(el => !skip(el) && visible(el));
  const NAME = /(^|[^a-z])play([-_ ]?(btn|button|key|toggle))?($|[^a-z])/;
  const names = el => {
    const parts = [el.id, typeof el.className === 'string' ? el.className : (el.className && el.className.baseVal) || '',
                   el.getAttribute('aria-label'), el.getAttribute('title'), el.getAttribute('name')];
    for (const a of el.attributes) if (a.name.startsWith('data-')) parts.push(a.value);
    // split camelCase so "playBtn" reads "play btn"; lower-case afterwards
    return parts.filter(Boolean).map(s => String(s).replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase()).join(' ');
  };
  const pointer = el => ['', '::before', '::after'].some(p => getComputedStyle(el, p || null).cursor === 'pointer');
  const tried = [];
  for (const [route, test] of [
      ['named_play_key', el => NAME.test(names(el))],
      ['pointer_cursor', el => !isRoot(el) && pointer(el) && !(el.parentElement && !isRoot(el.parentElement) && pointer(el.parentElement))],
      ['button_or_onclick', el => el.tagName === 'BUTTON' || el.hasAttribute('onclick') || el.getAttribute('role') === 'button']]) {
    const r = choose(route, all.filter(test));
    tried.push({route: r.route, candidates: r.count, ambiguous: !!r.ambiguous});
    if (r.result) { r.result.audit.tried = tried; return r.result; }
  }
  return null;
}
