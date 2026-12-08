"""One 1-token diagnostic under an existing model allocation; never a scored output.

Authorization is supplied by --execute. Every dispatched attempt reserves first,
and missing usage keeps its reservation in the existing generation cost ledger.
"""
from __future__ import annotations
import argparse
import json
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

from .semantic_generation import ROOT, profile, configured_client, estimate, now, read, write
from .transport_diagnostics import safe_error


def run(model, directory, *, execute=False):
    if model not in {'glm-5.3', 'deepseek-v4-pro-0813'}:
        raise ValueError('diagnostic authorization only covers selected GLM/DS models')
    directory = Path(directory).resolve()
    directory.relative_to(ROOT)
    p = profile(model)
    preview = estimate('OK', p, 1)
    reserve = Decimal(preview['reservation_cny'])
    if reserve > Decimal('0.01'):
        raise ValueError('diagnostic hard cap exceeded')
    if not execute:
        return {'model': model, 'status': 'DRY_RUN', **preview}
    lock = directory / '.lock'
    with lock.open('x'):
        pass
    try:
        ledger_path = directory / 'budget.json'
        ledger = read(ledger_path)
        if ledger['model'] != model:
            raise ValueError('ledger model mismatch')
        if any(a.get('service_diagnostic') for a in ledger['attempts']):
            raise ValueError('one diagnostic per model is authorized; existing diagnostic preserved')
        occupied = sum(Decimal(a.get('cost_cny', a['reservation_cny'])) for a in ledger['attempts'])
        if occupied + reserve > Decimal(ledger['cap_cny']):
            raise ValueError('model cumulative allocation exhausted')
        client = configured_client(p, 30)
        attempt = {'attempt': len(ledger['attempts']) + 1, 'service_diagnostic': True,
                   'status': 'RESERVED', 'started_at': now(), 'reservation_cny': str(reserve),
                   'max_tokens': 1, 'prompt': 'OK', 'sdk_max_retries': 0,
                   'boundary': 'Service diagnostic only; never a scored output or regeneration.'}
        ledger['attempts'].append(attempt)
        write(ledger_path, ledger, replace=True)
        try:
            raw = client.client.chat.completions.with_raw_response.create(
                model=model, messages=[{'role': 'user', 'content': 'OK'}], temperature=0,
                max_tokens=1, **({'extra_body': dict(p.extra_body)} if p.extra_body else {}))
            response = raw.parse()
            usage = response.usage.model_dump() if response.usage is not None else {}
            attempt.update(http_status=raw.status_code, response_model=response.model,
                           usage=usage, response_id=response.id)
            if not all(type(usage.get(k)) is int and usage[k] >= 0 for k in ('prompt_tokens', 'completion_tokens')):
                raise ValueError('missing complete usage')
            from bailian_generation import build_usage_record
            result = SimpleNamespace(usage=usage, model=response.model, created=response.created,
                                     response_id=response.id, finish_reason=response.choices[0].finish_reason)
            cost = build_usage_record(p, 'service-diagnostic', result, model)
            attempt.update(status='DIAGNOSTIC_RESPONSE_RECORDED', cost_cny=cost['cost_cny'], pricing=cost)
        except Exception as exc:
            attempt.update(status='FAILED_USAGE_UNKNOWN', diagnostic=safe_error(exc))
        attempt['finished_at'] = now()
        write(directory / 'service_diagnostic_001.json', attempt)
        write(ledger_path, ledger, replace=True)
        return attempt
    finally:
        lock.unlink()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', required=True)
    parser.add_argument('--directory', required=True, type=Path)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    print(json.dumps(run(args.model, args.directory, execute=args.execute), ensure_ascii=False))
