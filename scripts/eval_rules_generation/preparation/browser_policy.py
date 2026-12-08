"""Shared, policy-bound browser permissions and finite resource evidence.

Remote loads are observed, not repaired: a forbidden dependency is a gate fact.
Unknown stylesheet content is never certified as a font-only stylesheet.
"""
from __future__ import annotations
import hashlib
from pathlib import Path
import tinycss2


def is_v2(policy):
    return policy.get('output_contract', {}).get('contract_version') == 'frontend-output/2.0'


def javascript_enabled(policy):
    return is_v2(policy) and policy['output_contract']['javascript'].get('allowed') is True


def classify_stylesheet(text):
    """Inspect the complete stylesheet, including nested blocks, without URL heuristics."""
    found = False
    def inspect(items):
        nonlocal found
        states = []
        for item in items:
            if item.type == 'error':
                states.append('unknown')
            elif item.type == 'qualified-rule':
                states.append('page_stylesheet')
            elif item.type == 'at-rule':
                name = item.lower_at_keyword
                if name == 'font-face' and item.content is not None:
                    declarations = tinycss2.parse_declaration_list(item.content, skip_comments=True, skip_whitespace=True)
                    if not declarations or any(d.type != 'declaration' for d in declarations):
                        states.append('unknown')
                    else:
                        found = True
                elif name in {'media', 'supports', 'layer'} and item.content is not None:
                    states.append(inspect(tinycss2.parse_rule_list(item.content, skip_comments=True, skip_whitespace=True)))
                elif name == 'charset' and item.content is None:
                    pass
                else:
                    # @import and unfamiliar at-rules require further evidence.
                    states.append('unknown')
        return 'page_stylesheet' if 'page_stylesheet' in states else 'unknown' if 'unknown' in states else 'font_stylesheet'
    result = inspect(tinycss2.parse_stylesheet(text, skip_comments=True, skip_whitespace=True))
    return result if result != 'font_stylesheet' or found else 'unknown'


def install_resource_observer(context, html_path, policy, records):
    """Use the identical network policy for gate, GT, rehearsal and collection."""
    original = Path(html_path).resolve().as_uri()
    def route_request(route):
        request = route.request
        url = request.url
        if url == original or url.startswith(('data:', 'about:', 'blob:')):
            route.continue_()
            return
        remote = url.startswith(('http://', 'https://'))
        allowed = is_v2(policy) and remote
        row = {'url': url, 'resource_type': request.resource_type, 'blocked': not allowed}
        records.append(row)
        if not allowed:
            route.abort()
            return
        if request.resource_type == 'stylesheet':
            try:
                response = route.fetch(timeout=15000)
                body = response.body()
                row.update(status=response.status, response_sha256=hashlib.sha256(body).hexdigest(),
                           stylesheet_classification='unknown')
                if response.ok:
                    row['stylesheet_classification'] = classify_stylesheet(response.text())
                route.fulfill(response=response)
                return
            except Exception as exc:
                row.update(stylesheet_classification='unknown', inspection_error=type(exc).__name__)
        route.continue_()
    def failed(request):
        for row in reversed(records):
            if row['url'] == request.url:
                row['request_failed'] = True
                break
    def responded(response):
        for row in reversed(records):
            if row['url'] == response.url:
                row['status'] = response.status
                row['content_type'] = response.headers.get('content-type','').split(';',1)[0].strip().lower()
                if response.status >= 400:
                    row['request_failed'] = True
                break
    context.route('**/*', route_request)
    context.on('requestfailed', failed)
    context.on('response', responded)
