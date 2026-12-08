"""Explicit semantic-first generation, with immutable artifacts and reserved budgets.

No credentials are loaded by freeze/check/bind or by importing this module.
Only ``generate --execute`` constructs the configured API client.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from generation_common import build_prompt, infer_case_id, load_input_json

MODE = 'semantic-first-generation/1.0'
PROFILES = {'kimi-k3': 'generate_kimi_k3_output', 'glm-5.3': 'generate_glm_5_3_output',
            'deepseek-v4-pro-0813': 'generate_deepseek_output'}
DEFAULT_PLAN = {'kimi-k3': {'cap_cny': '3', 'max_tokens': 24576},
                'glm-5.3': {'cap_cny': '2', 'max_tokens': 49152},
                'deepseek-v4-pro-0813': {'cap_cny': '2', 'max_tokens': 49152}}


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode('utf-8')).hexdigest()


def ref(path):
    path = Path(path).resolve()
    return {'path': path.relative_to(ROOT).as_posix(),
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def checked(record):
    path = (ROOT / record['path']).resolve()
    path.relative_to(ROOT)
    if ref(path) != record:
        raise ValueError('source hash mismatch: ' + record['path'])
    return path


def write(path, value, *, replace=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    if replace:
        temp = path.with_suffix(path.suffix + '.tmp')
        with temp.open('wb') as stream:
            stream.write(data); stream.flush(); os.fsync(stream.fileno())
        os.replace(temp, path)
    else:
        with path.open('xb') as stream:
            stream.write(data); stream.flush(); os.fsync(stream.fileno())


def profile(model):
    return importlib.import_module(PROFILES[model]).PROFILE


def price_ceiling(p, input_bound):
    # Existing profiles are fixed or daily peak/off-peak; enumerate all hours.
    units = [p.price_rule(datetime(2026, 11, 17, hour, tzinfo=timezone.utc), input_bound)[1]
             for hour in range(24)]
    return {key: max(unit[key] for unit in units) for key in ('input', 'cached_input', 'output')}


def estimate(prompt, p, max_tokens):
    # UTF-8 byte count upper-bounds text BPE tokens, plus conservative chat framing.
    bound = len(prompt.encode('utf-8')) + 1024
    unit = price_ceiling(p, bound)
    reservation = (Decimal(bound) * unit['input'] + Decimal(max_tokens) * unit['output']) / 1000000
    return {'input_token_upper_bound': bound, 'max_tokens': max_tokens,
            'reservation_cny': str(reservation),
            'prices_cny_per_million_tokens_ceiling': {k: str(v) for k, v in unit.items()},
            'pricing_version': p.pricing_version, 'pricing_source': p.pricing_source,
            'basis': 'UTF-8 bytes + 1024 input framing; uncached input; daily maximum profile rates; historical local tariff'}


def judge_prompts():
    from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as judge
    from scripts.eval_rules_generation.runtime.experiment import light_severity_v1_2_2 as severity
    return {'protocol': judge.PROTOCOL, 'judge_prompt': judge.PROMPT,
            'judge_prompt_sha256': judge.PROMPT_SHA256,
            'severity_prompt': severity.PROMPT, 'severity_prompt_sha256': severity.PROMPT_SHA256,
            'judge_format_retry': judge.FORMAT_RETRY, 'judge_member_retry': judge.MEMBER_RETRY,
            'severity_format_retry': severity.FORMAT_RETRY}


def freeze(round_dir, case, manual, template, output_contract, evaluation_policy,
           out, *, plan=None, authority='User authorized latest input/rules and full evaluation 2026-11-17'):
    round_dir, case, out = map(lambda p: Path(p).resolve(), (round_dir, case, out))
    case.relative_to(round_dir); out.relative_to(round_dir)
    if out.exists():
        raise ValueError('freeze is immutable; choose a new path')
    sources = {'input': case / 'input.json', 'manual': Path(manual).resolve(),
               'ground_truth': case / 'ground_truth.html', 'prompt_template': Path(template).resolve(),
               'output_contract': Path(output_contract).resolve(), 'evaluation_policy': Path(evaluation_policy).resolve()}
    for source in sources.values():
        source.relative_to(round_dir)
    snapshots = {key: ref(path) for key, path in sources.items()}
    prompt = build_prompt(sources['prompt_template'].read_text(encoding='utf-8'),
                          load_input_json(case, infer_case_id(case)))
    prompt_path = out.with_suffix('.prompt.txt')
    prompt_path.parent.mkdir(parents=True, exist_ok=True)
    with prompt_path.open('xb') as stream:
        stream.write(prompt.encode('utf-8'))
    snapshots['expanded_prompt'] = ref(prompt_path)
    judge_path = out.with_suffix('.judge_prompts.json')
    write(judge_path, judge_prompts())
    snapshots['judge_prompts'] = ref(judge_path)
    allocations = {}
    for model, options in (plan or DEFAULT_PLAN).items():
        p = profile(model)
        preview = estimate(prompt, p, options['max_tokens'])
        if Decimal(preview['reservation_cny']) > Decimal(options['cap_cny']):
            raise ValueError('reservation exceeds fixed allocation for ' + model)
        allocations[model] = {**options, **preview, 'profile_source': ref(HERE / (PROFILES[model] + '.py')),
                              'extra_body': p.extra_body}
    for record in snapshots.values():
        checked(record)
    frozen = {'contract_version': 'semantic-generation-freeze/1.0', 'mode': MODE,
              'status': 'FROZEN_FOR_AUTHORIZED_RUN', 'authority': authority, 'frozen_at': now(),
              'round': round_dir.relative_to(ROOT).as_posix(), 'case': case.relative_to(ROOT).as_posix(),
              'case_id': infer_case_id(case), 'sources': snapshots, 'generation_plan': allocations,
              'generation_cap_cny': str(sum(Decimal(v['cap_cny']) for v in allocations.values())),
              'generator_sources': {p.name: ref(p) for p in [Path(__file__), HERE / 'bailian_generation.py',
                                                           HERE / 'generation_common.py']},
              'execution_boundary': 'Semantic sources frozen before generation. Executable release is bound later; no pre-generation executable freeze claim.'}
    frozen['semantic_bundle_id'] = digest(frozen)
    write(out, frozen)
    return frozen


def validate_freeze(path):
    frozen = read(path)
    expected = frozen.copy(); bundle = expected.pop('semantic_bundle_id')
    if digest(expected) != bundle or frozen.get('mode') != MODE:
        raise ValueError('invalid semantic freeze identity')
    if datetime.fromisoformat(frozen['frozen_at']).tzinfo is None:
        raise ValueError('freeze timestamp requires timezone')
    for record in [*frozen['sources'].values(), *frozen['generator_sources'].values()]:
        checked(record)
    for allocation in frozen['generation_plan'].values():
        checked(allocation['profile_source'])
    if read(checked(frozen['sources']['judge_prompts'])) != judge_prompts():
        raise ValueError('Judge/severity prompt changed after semantic freeze')
    if sum(Decimal(a['cap_cny']) for a in frozen['generation_plan'].values()) != Decimal(frozen['generation_cap_cny']):
        raise ValueError('generation budget allocation mismatch')
    return frozen


def configured_client(p, timeout):
    # Live entry only: configuration is consumed, never printed or serialized.
    from bailian_generation import required
    from generation_common import read_model_env
    from common.llm_client import LLMSettings, OpenAICompatibleChatClient
    config = read_model_env(p.env_path)
    model = required(config, 'LLM_MODEL_NAME', p.env_path)
    if model != p.label:
        raise ValueError('configured model differs from frozen profile')
    return OpenAICompatibleChatClient(LLMSettings(
        model_name=model, base_url=required(config, 'LLM_BASE_URL', p.env_path).rstrip('/'),
        api_key=required(config, 'LLM_API_KEY', p.env_path), timeout_seconds=timeout,
        max_retries=0, json_mode=False))


def generate(freeze_path, model, *, client=None, execute=False, timeout=600):
    frozen = validate_freeze(freeze_path)
    allocation = frozen['generation_plan'][model]
    prompt_path = checked(frozen['sources']['expanded_prompt'])
    prompt = prompt_path.read_bytes().decode('utf-8')
    p = profile(model)
    preview = estimate(prompt, p, allocation['max_tokens'])
    if preview['reservation_cny'] != allocation['reservation_cny']:
        raise ValueError('pricing/reservation differs from freeze')
    if not execute:
        return {'status': 'DRY_RUN', 'model': model, **preview, 'cap_cny': allocation['cap_cny']}
    directory = ROOT / frozen['round'] / 'generation' / 'semantic' / frozen['case_id'] / model
    directory.mkdir(parents=True, exist_ok=True)
    lock = directory / '.lock'
    with lock.open('x'):
        pass
    try:
        ledger_path = directory / 'budget.json'
        ledger = read(ledger_path) if ledger_path.exists() else {
            'semantic_bundle_id': frozen['semantic_bundle_id'], 'model': model,
            'cap_cny': allocation['cap_cny'], 'attempts': []}
        if ledger['semantic_bundle_id'] != frozen['semantic_bundle_id'] or ledger['cap_cny'] != allocation['cap_cny']:
            raise ValueError('ledger belongs to another freeze or allocation')
        if any(a['status'] == 'COMPLETE' for a in ledger['attempts']):
            raise ValueError('completed original output exists; no implicit regeneration')
        committed = sum(Decimal(a.get('cost_cny', a['reservation_cny'])) for a in ledger['attempts'])
        reserve = Decimal(preview['reservation_cny'])
        if committed + reserve > Decimal(allocation['cap_cny']):
            raise ValueError('fixed generation budget exhausted (includes unknown reservations)')
        if client is None:
            client = configured_client(p, timeout)
        if client.settings.model_name != model or client.settings.max_retries != 0:
            raise ValueError('client model/retry policy mismatch')
        validate_freeze(freeze_path)
        attempt_dir = directory / f'attempt_{len(ledger["attempts"]) + 1:03d}'
        attempt_dir.mkdir()
        (attempt_dir / 'prompt.txt').write_bytes(prompt.encode('utf-8'))
        overrides = {'max_tokens': allocation['max_tokens']}
        if allocation['extra_body']:
            overrides['extra_body'] = allocation['extra_body']
        started = now()
        if datetime.fromisoformat(started) <= datetime.fromisoformat(frozen['frozen_at']):
            raise ValueError('request must follow semantic freeze')
        attempt = {'attempt': len(ledger['attempts']) + 1, 'status': 'RESERVED',
                   'started_at': started, 'reservation_cny': str(reserve),
                   'artifacts': attempt_dir.relative_to(ROOT).as_posix()}
        ledger['attempts'].append(attempt)
        write(ledger_path, ledger, replace=True)
        write(attempt_dir / 'request.json', {'model': model, 'request_overrides': overrides,
              'sdk_max_retries': 0, 'started_at': started, 'prompt': ref(attempt_dir / 'prompt.txt'),
              'freeze': ref(freeze_path), 'reservation_cny': str(reserve)})
        try:
            result = client.complete_with_usage(prompt, request_overrides=overrides)
        except Exception as exc:
            attempt['status'] = 'FAILED_USAGE_UNKNOWN'
            attempt['error_type'] = type(exc).__name__
            attempt['finished_at'] = now()
            write(attempt_dir / 'failure.json', attempt)
            write(ledger_path, ledger, replace=True)
            return dict(attempt)
        # Persist the response before interpreting usage, finish reason or HTML.
        raw = {'content': result.content, 'response_model': result.model, 'created': result.created,
               'response_id': result.response_id, 'finish_reason': result.finish_reason,
               'usage': result.usage, 'raw_response': result.raw_response,
               'request_id': result.request_id, 'request_parameters': result.request_parameters,
               'requested_model': model, 'received_at': now(), 'prompt_sha256': ref(prompt_path)['sha256']}
        write(attempt_dir / 'response.json', raw)
        (attempt_dir / 'original.html').write_bytes(result.content.encode('utf-8'))
        from bailian_generation import build_usage_record, is_complete_html
        usage_valid = (all(isinstance(result.usage.get(k), int) and result.usage[k] >= 0
                           for k in ('prompt_tokens', 'completion_tokens'))
                       and result.usage.get('prompt_tokens', 0) > 0)
        try:
            if not usage_valid:
                raise ValueError('usage missing/incomplete')
            usage = build_usage_record(p, frozen['case_id'], result, model)
            write(attempt_dir / 'usage.json', usage)
            attempt['cost_cny'] = usage['cost_cny']
            attempt['status'] = 'RESPONSE_RECORDED'
        except Exception as exc:
            attempt['status'] = 'RESPONSE_USAGE_UNKNOWN'
            attempt['usage_error_type'] = type(exc).__name__
        attempt['finished_at'] = now()
        write(ledger_path, ledger, replace=True)
        selectable = usage_valid and 'cost_cny' in attempt and is_complete_html(result.finish_reason, result.content)
        if selectable:
            try:
                wire = json.loads(result.raw_response) if isinstance(result.raw_response, str) else result.raw_response
                if (not result.response_id or wire['id'] != result.response_id or
                    wire['model'] != result.model or wire['choices'][0]['message']['content'] != result.content):
                    raise ValueError('wire response identity mismatch')
            except (TypeError, KeyError, ValueError, IndexError):
                selectable = False
                attempt['status'] = 'RAW_RESPONSE_UNVERIFIED'
        if selectable:
            try:
                validate_freeze(freeze_path)
            except ValueError:
                selectable = False
                attempt['status'] = 'SOURCE_DRIFT'
        if selectable and Decimal(attempt['cost_cny']) > reserve:
            selectable = False
            attempt['status'] = 'RESERVATION_EXCEEDED'
        if selectable:
            attempt['status'] = 'COMPLETE'
        elif attempt['status'] == 'RESPONSE_RECORDED':
            attempt['status'] = 'INCOMPLETE_OUTPUT'
        receipt = {'contract_version': 'semantic-generation-receipt/1.0', 'mode': MODE,
                   'semantic_bundle_id': frozen['semantic_bundle_id'], 'case_id': frozen['case_id'],
                   'model_id': model, 'response_model': result.model, 'generation_response_id': result.response_id,
                   'generated_at': started, 'finished_at': attempt['finished_at'], 'status': attempt['status'],
                   'sources': {'freeze': ref(freeze_path), 'response': ref(attempt_dir / 'response.json'),
                               'output': ref(attempt_dir / 'original.html'), 'prompt': ref(attempt_dir / 'prompt.txt'),
                               'request': ref(attempt_dir / 'request.json')},
                   'reservation_cny': str(reserve), 'cost_cny': attempt.get('cost_cny')}
        write(attempt_dir / 'receipt.json', receipt)
        attempt['receipt'] = ref(attempt_dir / 'receipt.json')
        write(ledger_path, ledger, replace=True)
        return {**attempt, 'receipt_path': str(attempt_dir / 'receipt.json')}
    finally:
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    f = commands.add_parser('freeze')
    for name in ('round', 'case', 'manual', 'template', 'output-contract', 'evaluation-policy', 'out'):
        f.add_argument('--' + name, required=True, type=Path)
    g = commands.add_parser('generate')
    g.add_argument('--freeze', type=Path, required=True)
    g.add_argument('--model', choices=PROFILES, required=True)
    g.add_argument('--execute', action='store_true')
    g.add_argument('--timeout', type=float, default=600)
    b = commands.add_parser('bind')
    for name in ('release', 'receipt', 'out'):
        b.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args()
    if args.command == 'freeze':
        result = freeze(args.round, args.case, args.manual, args.template, args.output_contract,
                        args.evaluation_policy, args.out)
        print(json.dumps({'semantic_bundle_id': result['semantic_bundle_id'],
                          'generation_plan': result['generation_plan']}, ensure_ascii=False))
    elif args.command == 'generate':
        print(json.dumps(generate(args.freeze, args.model, execute=args.execute, timeout=args.timeout), ensure_ascii=False))
    else:
        from scripts.eval_rules_generation.runtime.provenance import bind_semantic
        bind_semantic(args.release, args.receipt, args.out)
        print('Verified subject manifest:', args.out)


if __name__ == '__main__':
    main()
