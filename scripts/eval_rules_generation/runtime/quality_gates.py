"""Finite, source-preserving G1--G5 checks, before Requirement sampling.

The API consumes raw HTML, a compiled/config policy, input.json, and an optional
browser preflight. It never cleans or repairs the subject. CSS URLs use tinycss2
tokens (including escapes); markup uses HTMLParser. Unsupported nested/opaque
resources remain UNRESOLVED. HTML recovery is decided by the browser, not by
counting source tags. This is deliberately not a general security scanner.

policy['gate_runtime'] supports allowed_resource_urls, allowed_local_resources,
and forbidden_rules [{source_index, source_text, predicate, ...}]. Supported G5
predicates are forbid_tag, forbid_attribute, forbid_css_property,
forbid_css_at_rule and forbid_rendered_media (browser census of rendered
img/svg/canvas/video/object/embed/iframe and CSS url() images/filters, with
optional exempt_link_hrefs; html/body url() layers stay UNRESOLVED). A source
string is not interpreted as executable policy.

browser_facts: navigation_ok, dom_complete, evaluable_content, failure_origin
('model' or 'evaluator'), reason, evidence_refs, observed_resource_urls.
"""
from __future__ import annotations

import base64
import hashlib
from html.parser import HTMLParser
from typing import Any
from urllib.parse import unquote, urlsplit

import tinycss2
from ..preparation.browser_policy import is_v2

EVENT_ATTRIBUTES = {'on' + name for name in (
    'abort afterprint animationcancel animationend animationiteration animationstart auxclick '
    'beforeinput beforematch beforeprint beforetoggle beforeunload blur cancel canplay canplaythrough '
    'change click close compositionend compositionstart compositionupdate contextlost contextmenu '
    'contextrestored copy cuechange cut dblclick drag dragend dragenter dragleave dragover dragstart '
    'drop durationchange emptied ended error focus focusin focusout formdata fullscreenchange '
    'fullscreenerror gotpointercapture hashchange input invalid keydown keypress keyup languagechange '
    'load loadeddata loadedmetadata loadstart lostpointercapture message messageerror mousedown '
    'mouseenter mouseleave mousemove mouseout mouseover mouseup offline online pagehide pageshow '
    'paste pause play playing pointercancel pointerdown pointerenter pointerleave pointermove '
    'pointerout pointerover pointerrawupdate pointerup popstate progress ratechange rejectionhandled '
    'reset resize scroll scrollend securitypolicyviolation seeked seeking select selectionchange '
    'selectstart slotchange stalled storage submit suspend timeupdate toggle touchcancel touchend '
    'touchmove touchstart transitioncancel transitionend transitionrun transitionstart '
    'unhandledrejection unload volumechange waiting webkitanimationend webkitanimationiteration '
    'webkitanimationstart webkittransitionend wheel').split()}


MEDIA_CENSUS_JS = r"""
() => {
  const tags = new Set(['img', 'svg', 'canvas', 'video', 'object', 'embed', 'iframe', 'picture']);
  const props = ['backgroundImage', 'borderImageSource', 'maskImage', 'webkitMaskImage', 'listStyleImage', 'filter'];
  const items = [];
  const path = el => { const out = []; for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
    const p = e.parentElement; out.unshift(e.tagName.toLowerCase() + (p ? ':' + [...p.children].indexOf(e) : '')); }
    return out.join('>'); };
  const linkOf = el => { const a = el.closest('a[href]'); return a ? a.getAttribute('href') : null; };
  const shown = el => { const s = getComputedStyle(el); return s.display !== 'none' && s.visibility !== 'hidden' && parseFloat(s.opacity) > 0; };
  for (const el of document.querySelectorAll('*')) {
    const tag = el.tagName.toLowerCase();
    if (tag === 'head' || el.closest('head')) continue;
    const r = el.getBoundingClientRect();
    const box = [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)];
    if (tags.has(tag) && !(tag === 'svg' && el.parentElement && el.parentElement.closest('svg'))
        && r.width >= 2 && r.height >= 2 && shown(el))
      items.push({kind: 'element', tag, path: path(el), box, link_href: linkOf(el)});
    for (const pseudo of [null, '::before', '::after']) {
      const s = getComputedStyle(el, pseudo);
      if (pseudo && (s.content === 'none' || s.content === 'normal')) continue;
      const hits = props.filter(k => (s[k] || '').includes('url('));
      if (pseudo && (s.content || '').includes('url(')) hits.push('content');
      if (hits.length && shown(el))
        items.push({kind: 'css_url', tag, pseudo, path: path(el), properties: hits, box, link_href: linkOf(el),
                    root_layer: tag === 'html' || tag === 'body'});
    }
  }
  return {status: 'CAPTURED', items};
}
"""


def _href(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    value = _url(value)
    return value[:-1] if value.endswith('/') else value


def _id(value: str) -> str:
    return 'source:' + hashlib.sha256(value.encode('utf-8')).hexdigest()[:24]


def _url(value: str) -> str:
    # URL-parser whitespace normalization, not arbitrary whitespace removal.
    return value.strip(''.join(chr(n) for n in range(33))).replace('\t', '').replace('\r', '').replace('\n', '')


class _Source(HTMLParser):
    def __init__(self, prefix: str = 'html', depth: int = 0) -> None:
        super().__init__(convert_charrefs=True)
        self.prefix, self.depth = prefix, depth
        self.nodes: list[dict[str, Any]] = []
        self.css: list[dict[str, Any]] = []
        self.urls: list[dict[str, Any]] = []
        self.js: list[dict[str, Any]] = []
        self.gaps: list[dict[str, str]] = []
        self.imports: list[dict[str, Any]] = []
        self.css_properties: set[str] = set()
        self.css_at_rules: set[str] = set()
        self.tags: list[str] = []
        self.head_depth = 0
        self.style: dict[str, Any] | None = None
        self.doctype = False

    def fact(self, path: str, kind: str, value: Any) -> dict[str, Any]:
        return {'fact_id': _id(self.prefix + ':' + path), 'kind': kind,
                'value': value, 'evidence_refs': [f'{self.prefix}:{path}']}

    def gap(self, gates: str, reason: str) -> None:
        self.gaps.append({'gates': gates, 'reason': reason})

    def handle_decl(self, decl: str) -> None:
        if decl.strip().lower() == 'doctype html':
            self.doctype = True
        else:
            self.gap('G2,G3', 'Non-HTML5 declaration requires supported browser-source analysis.')

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        path = f'node:{len(self.nodes)}:{tag}'
        ad = dict(attrs)
        self.tags.append(tag)
        self.nodes.append({'tag': tag, 'attrs': attrs, 'path': path})
        if len(ad) != len(attrs):
            # Browser normally keeps the first attribute; never silently use
            # dict's last value as if it were browser semantics.
            self.gap('G2,G3,G4', f'Duplicate HTML attributes at {path}.')
        if tag == 'head':
            self.head_depth += 1
        if tag == 'style':
            self.style = {'path': path, 'text': '', 'in_head': self.head_depth > 0,
                          'attribute': False}
            self.css.append(self.style)
        if 'style' in ad:
            self.css.append({'path': path + '@style', 'text': ad['style'] or '',
                             'attribute': True, 'in_head': False})
        if tag == 'script':
            # Project forbids the tag itself, including non-executable JSON.
            self.js.append(self.fact(path, 'script_tag', {'type': ad.get('type')}))
        for name, value in attrs:
            value = value or ''
            if name in EVENT_ATTRIBUTES:
                self.js.append(self.fact(path + '@' + name, 'event_attribute', name))
            elif name.startswith('on'):
                self.gap('G2', f'Unknown on-prefixed attribute {name}; not assumed to be a JavaScript handler.')
            if name in {'href', 'xlink:href', 'src', 'action', 'formaction', 'data'}:
                if _url(value).lower().startswith(('javascript:', 'vbscript:')):
                    self.js.append(self.fact(path + '@' + name, 'script_url', value))
        if tag == 'base' and ad.get('href'):
            self.gap('G3,G4', 'A base URL changes dependency resolution; not yet supported.')
        if tag in {'animate', 'animatetransform', 'animatemotion', 'set'}:
            self.gap('G2,G3', 'SVG animation may mutate URL/handler attributes; needs dedicated analysis.')
        rel = set((ad.get('rel') or '').lower().split())
        attrs_to_load = []
        if tag in {'img', 'script', 'source', 'video', 'audio', 'iframe', 'embed', 'input', 'track'}:
            attrs_to_load.append('src')
        if tag == 'object':
            attrs_to_load.append('data')
        if tag in {'image', 'use', 'feimage'}:
            attrs_to_load += ['href', 'xlink:href']
        if tag == 'video':
            attrs_to_load.append('poster')
        if tag == 'link' and rel.intersection({'stylesheet', 'icon', 'apple-touch-icon', 'mask-icon', 'preload', 'modulepreload', 'prefetch', 'manifest'}):
            attrs_to_load.append('href')
        if 'background' in ad:
            attrs_to_load.append('background')
        for name in attrs_to_load:
            if ad.get(name):
                urlpath = path if tag == 'script' else path + '@' + name
                item = self.fact(urlpath, 'resource_url', ad[name])
                item.update(url=ad[name], stylesheet=tag == 'link' and 'stylesheet' in rel,
                            resource_tag=tag, resource_attribute=name,
                            image_resource=tag == 'link' and bool(rel.intersection({'icon','apple-touch-icon','mask-icon'})))
                self.urls.append(item)
        if ad.get('srcset') or ad.get('imagesrcset'):
            # Commas may be part of data URLs; splitting on commas is unsound.
            self.gap('G3,G4', f'srcset at {path} needs a complete candidate-list parser.')
        if ad.get('srcdoc'):
            self.nested(ad['srcdoc'], path + '@srcdoc')
        if tag == 'meta' and (ad.get('http-equiv') or '').lower() == 'refresh':
            self.gap('G2,G3', 'Meta refresh target requires explicit navigation analysis.')

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag == 'head':
            self.head_depth = max(0, self.head_depth - 1)
        if tag == 'style':
            self.style = None

    def handle_data(self, data: str) -> None:
        if self.style is not None:
            self.style['text'] += data

    def nested(self, source: str, path: str) -> None:
        if self.depth >= 3 or len(source) > 1_000_000:
            self.gap('G2,G3,G4', 'Nested active resource exceeds supported analysis bound.')
            return
        child = _Source(self.prefix + ':' + path, self.depth + 1)
        child.feed(source)
        child.close()
        child.parse_css()
        child.expand_embedded()
        for name in ('js', 'urls', 'gaps', 'imports'):
            getattr(self, name).extend(getattr(child, name))
        self.css_properties.update(child.css_properties)
        self.css_at_rules.update(child.css_at_rules)

    def parse_css(self) -> None:
        def walk(tokens: list[Any], path: str) -> None:
            for index, token in enumerate(tokens):
                p = f'{path}:{index}'
                if token.type == 'error':
                    self.gap('G2,G3', f'CSS tokenizer error at {p}: {token.message}')
                if token.type == 'url':
                    self.urls.append({**self.fact(p, 'css_resource_url', token.value), 'url': token.value})
                if token.type == 'function':
                    name = token.lower_name
                    args = [t for t in token.arguments if t.type not in {'whitespace', 'comment'}]
                    if name == 'url':
                        if len(args) == 1 and args[0].type == 'string':
                            self.urls.append({**self.fact(p, 'css_resource_url', args[0].value), 'url': args[0].value})
                        else:
                            self.gap('G3', f'Unresolved CSS URL function at {p}.')
                    elif name in {'image-set', '-webkit-image-set'}:
                        for i, arg in enumerate(args):
                            if arg.type == 'string':
                                self.urls.append({**self.fact(p + f':image:{i}', 'css_resource_url', arg.value), 'url': arg.value})
                    elif name == 'expression':
                        self.js.append(self.fact(p, 'css_script_expression', tinycss2.serialize(token.arguments)))
                    walk(token.arguments, p)
                elif hasattr(token, 'content') and token.content is not None:
                    walk(token.content, p)

        def rules(items: list[Any], path: str) -> None:
            for index, item in enumerate(items):
                p = f'{path}:rule:{index}'
                if item.type == 'error':
                    self.gap('G2,G3', f'CSS parse error at {p}: {item.message}')
                if item.type == 'at-rule':
                    self.css_at_rules.add(item.lower_at_keyword)
                    if item.lower_at_keyword == 'import':
                        meaningful = [t for t in item.prelude if t.type not in {'whitespace', 'comment'}]
                        if meaningful and meaningful[0].type == 'string':
                            value = meaningful[0].value
                            fact = {**self.fact(p + ':import', 'css_import', value), 'url': value, 'stylesheet': True}
                            self.urls.append(fact)
                            self.imports.append(fact)
                        elif meaningful and meaningful[0].type in {'url', 'function'}:
                            start = len(self.urls)
                            walk([meaningful[0]], p + ':import')
                            for fact in self.urls[start:]:
                                fact['stylesheet'] = True
                                self.imports.append(fact)
                        else:
                            self.gap('G3,G4', f'Unresolved @import at {p}.')
                    else:
                        walk(item.prelude, p + ':prelude')
                if getattr(item, 'content', None) is not None:
                    walk(item.content, p)
                    parsed = tinycss2.parse_blocks_contents(item.content, skip_comments=True, skip_whitespace=True)
                    for declaration in parsed:
                        if declaration.type == 'declaration':
                            self.css_properties.add(declaration.lower_name)
                            if declaration.lower_name in {'behavior', '-moz-binding'}:
                                self.gap('G2', f'Legacy active CSS property at {p}.')
                        elif declaration.type in {'at-rule', 'qualified-rule'}:
                            # Descend for forbidden properties/at-rules; URL walk
                            # already traversed the lexical tree above.
                            collect_names(declaration)

        def collect_names(rule: Any) -> None:
            if rule.type == 'at-rule':
                self.css_at_rules.add(rule.lower_at_keyword)
            if getattr(rule, 'content', None) is not None:
                for item in tinycss2.parse_blocks_contents(rule.content, skip_comments=True, skip_whitespace=True):
                    if item.type == 'declaration':
                        self.css_properties.add(item.lower_name)
                    elif item.type in {'at-rule', 'qualified-rule'}:
                        collect_names(item)

        for css in self.css:
            if css['attribute']:
                declarations = tinycss2.parse_declaration_list(css['text'], skip_comments=True, skip_whitespace=True)
                for item in declarations:
                    if item.type == 'declaration':
                        self.css_properties.add(item.lower_name)
                        walk(item.value, css['path'] + ':' + item.lower_name)
                    elif item.type == 'error':
                        self.gap('G2,G3', f'CSS declaration parse error: {item.message}')
            else:
                rules(tinycss2.parse_stylesheet(css['text'], skip_comments=True, skip_whitespace=True), css['path'])

    def expand_embedded(self) -> None:
        for fact in list(self.urls):
            value = _url(fact['url'])
            if not value.lower().startswith('data:'):
                continue
            try:
                header, payload = value[5:].split(',', 1)
                mime = header.split(';', 1)[0].lower()
                if mime in {'image/svg+xml', 'text/html', 'application/xhtml+xml'}:
                    data = (base64.b64decode(payload, validate=True).decode('utf-8')
                            if ';base64' in header.lower() else unquote(payload))
                    self.nested(data, fact['fact_id'])
                elif mime not in {'image/png', 'image/jpeg', 'image/gif', 'image/webp', 'image/bmp', 'image/avif',
                                   'image/x-icon', 'font/woff', 'font/woff2', 'font/ttf', 'application/font-woff'}:
                    self.gap('G2,G3', f'Unsupported embedded MIME type {mime!r}.')
            except (ValueError, UnicodeError) as exc:
                self.gap('G2,G3', f'Embedded resource decoding failed: {type(exc).__name__}.')


def evaluate(html: str, policy: dict[str, Any], input_data: dict[str, Any],
             browser_facts: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Return factual gate rows. Penalties are assigned only by aggregation."""
    config = policy.get('gate_runtime', {})
    browser = browser_facts or {}
    source = _Source()
    try:
        source.feed(html)
        source.close()
        source.parse_css()
        source.expand_embedded()
    except Exception as exc:
        source.gap('G2,G3,G4', f'Source inspection failed: {type(exc).__name__}.')
    results = []

    def gate(gid: str, facts: list[dict[str, Any]], gaps: list[str] | None = None,
             fatal: bool = False, verdict: str | None = None, reason: str | None = None) -> None:
        gaps = gaps if gaps is not None else [x['reason'] for x in source.gaps if gid in x['gates'].split(',')]
        facts = list({x['fact_id']: x for x in facts}.values())
        state = verdict or ('FAIL' if facts else 'UNRESOLVED' if gaps else 'PASS')
        results.append({'gate_id': gid, 'verdict': state, 'fatal': fatal,
                        'reason': reason or ('Confirmed source violation.' if facts else 'Supported checks complete.' if not gaps else 'Unsupported or incomplete gate evidence.'),
                        'facts': facts, 'unresolved': gaps, 'inspection_scope': 'finite-html-css-source-and-browser-preflight/1.0'})

    ready = browser.get('navigation_ok') is True and browser.get('dom_complete') is True
    if ready and browser.get('evaluable_content') is True:
        gate('G1', [], [], True, 'PASS', 'Browser formed a complete evaluable DOM.')
    elif ready and browser.get('evaluable_content') is False and (browser.get('failure_origin') == 'model' or not html.strip()):
        fact = {'fact_id': 'browser:no-evaluable-page', 'kind': 'no_evaluable_page',
                'value': browser.get('reason', 'Confirmed absence of an evaluable page.'),
                'evidence_refs': browser.get('evidence_refs', ['browser:preflight'])}
        gate('G1', [fact], [], True, 'FAIL', 'Confirmed model output has no valid scoring object.')
    else:
        gate('G1', [], [browser.get('reason', 'Browser parse/render confirmation unavailable.')], True, 'UNRESOLVED',
             'A parser/tool/navigation failure is not proof of model fatal failure.')
    modern = is_v2(policy)
    gate('G2', [] if modern else source.js, [] if modern else None)
    forbidden_resources, file_facts = [], []
    allowed_urls = set(config.get('allowed_resource_urls', []))
    allowed_local = set(config.get('allowed_local_resources', []))
    requests = browser.get('resource_requests', [])
    if modern:
        # Evidence describes actual resource type and full CSS, not hostnames.
        for request in requests:
            url = request['url']
            kind = request.get('resource_type')
            fact = source.fact('network:' + url, 'network_resource', url)
            if kind == 'stylesheet':
                classification = request.get('stylesheet_classification', 'unknown')
                if classification == 'page_stylesheet':
                    file_facts.append(fact)
                elif classification != 'font_stylesheet':
                    source.gap('G3,G4', 'Unconfirmed external font stylesheet: ' + url)
            elif kind == 'script':
                file_facts.append(fact)
            elif kind not in {'font', 'image', 'document'} and not (
                    request.get('content_type','').startswith('image/') or
                    any(f.get('image_resource') and _url(f['url'])==url for f in source.urls)):
                source.gap('G3', 'Unsupported resource category: ' + str(kind))
    for item in source.urls:
        url = _url(item['url'])
        scheme = urlsplit(url).scheme.lower()
        remote = url.startswith('//') or scheme in {'http', 'https', 'ftp', 'ftps', 'ws', 'wss'}
        if modern and remote:
            if item.get('resource_tag') == 'script':
                # Use the same identity for source and browser observations.
                file_facts.append(source.fact('network:' + url, 'network_resource', url))
            elif item.get('stylesheet'):
                if not any(r['url'] == url and r.get('resource_type') == 'stylesheet' for r in requests):
                    source.gap('G3,G4', 'External stylesheet content was not observed: ' + url)
            elif not item.get('image_resource') and item.get('resource_tag') not in {'img', 'image', 'feimage', 'source', 'input'} and not any(r['url'] == url and (r.get('resource_type') in {'font','image'} or r.get('content_type','').startswith('image/')) for r in requests):
                source.gap('G3', 'External resource type was not established: ' + url)
            continue
        if remote and url not in allowed_urls:
            forbidden_resources.append(item)
        elif scheme in {'blob', 'filesystem'}:
            source.gap('G3,G4', f'Opaque runtime resource scheme {scheme}.')
        elif scheme not in {'', 'data', 'javascript', 'vbscript', 'http', 'https', 'ftp', 'ftps', 'ws', 'wss'}:
            source.gap('G3,G4', f'Unsupported resource URL scheme {scheme}.')
        elif scheme == '' and url and not url.startswith(('#', '//')) and url not in allowed_local:
            file_facts.append(item)
        if item.get('stylesheet'):
            file_facts.append(item)
    # Browser observed URLs supplement static source; match exact source URLs
    # when possible so the same dependency has one fact identity.
    for url in ([] if modern else browser.get('observed_resource_urls', [])):
        if url not in allowed_urls and urlsplit(url).scheme.lower() in {'http', 'https'}:
            matches = [f for f in source.urls if _url(f['url']) == url]
            if not matches:
                forbidden_resources.append({'fact_id': _id('network:' + url), 'kind': 'network_resource',
                                            'value': url, 'evidence_refs': ['browser:network:' + url]})
    gate('G3', forbidden_resources)
    stripped = html.strip()
    skeleton = source.doctype and all(source.tags.count(tag) == 1 for tag in ('html', 'head', 'body'))
    if not skeleton or not stripped.lower().startswith('<!doctype html>') or not stripped.lower().endswith('</html>'):
        file_facts.append(source.fact('output-format', 'single_html_format', 'Expected one complete HTML document, no wrapping/explanatory text.'))
    if not any(not item['attribute'] and item['in_head'] for item in source.css):
        file_facts.append(source.fact('inline-css-head', 'inline_css', 'No embedded style element in head.'))
    if any((item['attribute'] and not modern) or (not item['attribute'] and not item['in_head']) for item in source.css):
        file_facts.append(source.fact('css-outside-head', 'inline_css_location', 'CSS exists outside the required head style element.'))
    gate('G4', file_facts)
    forbidden = input_data.get('forbidden', []) or []
    rules = config.get('forbidden_rules', [])
    if modern and not forbidden and ('G5' in config.get('declared_gate_ids',[]) or config.get('report_empty_forbidden_gate') is True):
        gate('G5', [], [], reason='Current input declares no case-specific prohibitions; no additional prohibition was inferred.')
    for index, text in enumerate(forbidden):
        selected = [x for x in rules if x.get('source_index') == index and x.get('source_text') == text]
        gid = f'G5.{index + 1}'
        facts, gaps = [], []
        if len(selected) != 1:
            gaps.append('The exact input.forbidden entry lacks one explicit executable declaration.')
        else:
            rule = selected[0]
            predicate = rule.get('predicate')
            expected = rule.get('value')
            if predicate == 'forbid_tag':
                facts = [source.fact(n['path'], 'forbidden_tag', expected) for n in source.nodes if n['tag'] == expected]
            elif predicate == 'forbid_attribute':
                facts = [source.fact(n['path'] + '@' + expected, 'forbidden_attribute', expected)
                         for n in source.nodes if any(a == expected for a, _ in n['attrs'])]
            elif predicate in {'forbid_css_property', 'forbid_css_at_rule'}:
                values = source.css_properties if predicate == 'forbid_css_property' else source.css_at_rules
                if expected in values:
                    facts = [source.fact('forbidden-css:' + str(expected), predicate, expected)]
            elif predicate == 'forbid_rendered_media':
                census = browser.get('rendered_media')
                exempt = {_href(h) for h in rule.get('exempt_link_hrefs', [])}
                if not isinstance(census, dict) or census.get('status') != 'CAPTURED':
                    gaps.append('Rendered media census unavailable.')
                else:
                    for item in census.get('items', []):
                        if exempt and _href(item.get('link_href')) in exempt:
                            continue
                        label = item['path'] + (item.get('pseudo') or '') + ':' + ','.join(item.get('properties', [item['tag']]))
                        if item.get('root_layer'):
                            gaps.append('Root html/body url() layer needs visual review: ' + label)
                            continue
                        facts.append({'fact_id': _id('media:' + label), 'kind': 'forbidden_rendered_media',
                                      'value': item, 'evidence_refs': ['browser:media:' + label]})
            else:
                gaps.append('Unsupported explicit forbidden predicate; API/manual route required.')
            if source.gaps:
                gaps.append('Incomplete source analysis may affect this forbidden check.')
        gate(gid, facts, gaps)
    return results
