"""Credential-safe diagnostics. ``network`` performs DNS/TCP only, never an API request.

This is deliberately separate from frozen generators. Error text, raw response
bodies, headers, endpoint paths, proxy credentials and key values are not emitted.
"""
from __future__ import annotations
import argparse
import json
import re
import socket
from urllib.parse import urlparse


def safe_error(exc):
    result = {'exception_type': type(exc).__name__, 'causes': []}
    status = getattr(exc, 'status_code', None)
    if isinstance(status, int):
        result['http_status'] = status
    for key in ('errno', 'winerror'):
        value = getattr(exc, key, None)
        if isinstance(value, int):
            result[key] = value
    # Only a bounded machine-readable API code, never error.message or body text.
    raw = getattr(exc, 'raw_body', None)
    if isinstance(raw, str):
        try:
            body = json.loads(raw)
            error = body.get('error', body)
            code = error.get('code') if isinstance(error, dict) else None
            allowed = {'InvalidApiKey', 'InvalidParameter', 'InvalidParameterValue', 'Arrearage',
                       'AccessDenied.Unpurchased', 'AccessDenied', 'Throttling', 'RateLimitExceeded',
                       'insufficient_quota', 'rate_limit_exceeded', 'invalid_api_key', 'model_not_found',
                       'InvalidParameter.UnsupportedParameter', 'BadRequest'}
            if code in allowed:
                result['api_error_code'] = code
            elif code is not None:
                result['api_error_code'] = 'UNRECOGNIZED_CODE_REDACTED'
        except (ValueError, TypeError):
            pass
    seen = {id(exc)}
    cause = exc.__cause__ or exc.__context__
    while cause is not None and id(cause) not in seen and len(result['causes']) < 8:
        seen.add(id(cause))
        entry = {'exception_type': type(cause).__name__}
        for key in ('errno', 'winerror', 'status_code'):
            value = getattr(cause, key, None)
            if isinstance(value, int):
                entry[key] = value
        result['causes'].append(entry)
        cause = cause.__cause__ or cause.__context__
    return result


def network(model, timeout=5):
    from .semantic_generation import profile
    from .generation_common import read_model_env
    config = read_model_env(profile(model).env_path)
    parsed = urlparse(config.get('LLM_BASE_URL', ''))
    hostname = parsed.hostname
    port = parsed.port or (443 if parsed.scheme == 'https' else 80)
    if not hostname or not re.fullmatch(r'[A-Za-z0-9.-]+', hostname):
        return {'model': model, 'status': 'INVALID_ENDPOINT_HOST'}
    result = {'model': model, 'hostname': hostname, 'port': port,
              'boundary': 'DNS and TCP only; no HTTP/API request, no inference billing claim.'}
    try:
        addresses = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
        result['dns'] = {'status': 'RESOLVED', 'address_count': len(addresses)}
    except Exception as exc:
        result['dns'] = {'status': 'FAILED', **safe_error(exc)}
        return result
    try:
        with socket.create_connection((hostname, port), timeout=timeout):
            pass
        result['tcp'] = {'status': 'CONNECTED'}
    except Exception as exc:
        result['tcp'] = {'status': 'FAILED', **safe_error(exc)}
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', required=True)
    args = parser.parse_args()
    print(json.dumps(network(args.model), ensure_ascii=False))
