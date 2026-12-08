"""Light Judge 1.2.1: one bounded member-omission recheck.

Acquisition, crop pixels and the frozen scoring policy are unchanged. Version 1.0
remains available verbatim for historical replay.
"""
from __future__ import annotations

import base64
import copy
import hashlib
import json
import math
import re
from pathlib import Path

from . import light_judge as legacy
from . import light_judge_v1_2 as base
from .api_judge import apply_judge, portable_request, unresolved
from .common import error_record, fingerprint, new_directory, now, sha, write
from .judge_partitions import merge_answers
from .target_roles import prepare_envelope
from .light_judge_codec import CODEC_INSTRUCTION

PROTOCOL = 'light-judge/1.2.1'
ANSWER_FORMAT = base.ANSWER_FORMAT
FORMAT_RETRY = base.FORMAT_RETRY
PROMPT = base.PROMPT.replace('Do not infer that other members fail. ', '')
PROMPT_SHA256 = hashlib.sha256(PROMPT.encode('utf-8')).hexdigest()
MEMBER_RETRY = 'Recheck this task and list all failing members, including any omitted members with identical selected measurements.'
READY = base.READY
dumps = base.dumps
_source_path = base._source_path
_image_sources = base._image_sources
select_shared_images = base.select_shared_images
_member_roster = base._member_roster
_measurement_fields = base._measurement_fields
_validated_fields = base._validated_fields
_numeric_tokens = base._numeric_tokens
project_request = base.project_request
_output_estimate = base._output_estimate
output_limit = base.output_limit

def build_measurement_plan(acquisition, overrides=None, exceptions=None):
    """Before subject generation, inspect numeric conditions with no selected fact.

    Explicit nonmeasurement exceptions (counts, literal text) carry a reason.
    This is a preparation artifact; it neither reads samples nor judges a result.
    """
    overrides, exceptions = overrides or {}, exceptions or {}
    conditions = acquisition['conditions']
    ids = [c['evidence_id'] for c in conditions]
    if len(ids) != len(set(ids)) or set(overrides) - set(ids) or set(exceptions) - set(ids):
        raise ValueError('Duplicate or unknown measurement Evidence identity')
    entries = []
    for condition in conditions:
        eid = condition['evidence_id']
        text = condition['source_check']
        request = {'criterion': {'source_condition': text}}
        if eid in overrides:
            request['light_measurement_fields'] = overrides[eid]
        fields = _measurement_fields(request)
        numbers = _numeric_tokens(text)
        has_fields = bool(fields['style']) or fields['geometry']
        status = 'SELECTED' if has_fields else 'REVIEW_REQUIRED' if numbers else 'VISUAL_ONLY'
        entry = {'evidence_id': eid, 'source_condition': text,
                 'condition_sha256': hashlib.sha256(text.encode('utf8')).hexdigest(),
                 'fields': fields, 'numeric_tokens': numbers,
                 'selection_source': 'explicit_override' if eid in overrides else 'condition_selector',
                 'status': status}
        if eid in exceptions:
            reason = exceptions[eid]
            if status != 'REVIEW_REQUIRED' or not isinstance(reason, str) or not reason.strip():
                raise ValueError('A numeric field exception requires a nonempty reason and an actual gap')
            entry.update(status='EXEMPT', reason=reason)
        entries.append(entry)
    result = {'version': 'light-measurement-plan/1.2.1', 'protocol': PROTOCOL,
              'conditions': entries, 'prospective_freeze': False,
              'boundary': 'Selection uses frozen conditions only; freeze before future subject generation.'}
    result['plan_sha256'] = fingerprint(result)
    return result


def load_measurement_plan(config, acquisition):
    from .common import ROOT, read
    value = config.get('light_measurement_plan')
    if isinstance(value, (str, Path)):
        path = Path(value)
        value = read(path if path.is_absolute() else ROOT / path)
    if not isinstance(value, dict) or value.get('version') != 'light-measurement-plan/1.2.1' or value.get('protocol') != PROTOCOL:
        raise ValueError('Light 1.2.1 requires a frozen light_measurement_plan')
    if value.get('plan_sha256') != fingerprint({k: v for k, v in value.items() if k != 'plan_sha256'}):
        raise ValueError('Measurement plan changed after freezing')
    original = {c['evidence_id']: c['source_check'] for c in acquisition['conditions']}
    entries = value['conditions']
    if len(entries) != len(original) or {e['evidence_id'] for e in entries} != set(original):
        raise ValueError('Measurement plan does not cover frozen conditions exactly')
    for entry in entries:
        text = original[entry['evidence_id']]
        if entry['source_condition'] != text or entry['condition_sha256'] != hashlib.sha256(text.encode('utf8')).hexdigest():
            raise ValueError('Frozen source condition changed')
        fields = _validated_fields(entry['fields'])
        numbers = _numeric_tokens(text)
        if entry.get('numeric_tokens') != numbers:
            raise ValueError('Numeric preparation scan differs from frozen condition')
        has_fields = bool(fields['style']) or fields['geometry']
        if entry['status'] == 'REVIEW_REQUIRED':
            raise ValueError('Unreviewed numeric measurement gap: ' + entry['evidence_id'])
        required_status = 'SELECTED' if has_fields else 'EXEMPT' if numbers else 'VISUAL_ONLY'
        if entry['status'] != required_status or (entry['status'] == 'EXEMPT' and not entry.get('reason', '').strip()):
            raise ValueError('Invalid measurement preparation status')
        if entry.get('selection_source') == 'condition_selector':
            if fields != _measurement_fields({'criterion': {'source_condition': text}}):
                raise ValueError('Implicit field selection drift; record an explicit override')
        elif entry.get('selection_source') != 'explicit_override':
            raise ValueError('Measurement field selection lacks a declared source')
    if config.get('light_measurement_fields_by_evidence'):
        selected = {e['evidence_id']: e['fields'] for e in entries}
        if any(eid not in selected or _validated_fields(fields) != selected[eid]
               for eid, fields in config['light_measurement_fields_by_evidence'].items()):
            raise ValueError('Runtime fields differ from frozen measurement plan')
    return value


def bundle(tasks, config=None, common_images=None):
    data, images = base.bundle(tasks, config, common_images)
    return {**data, 'protocol': PROTOCOL}, images


def prefix_text(config):
    original = '\nINPUT_DATA\n' + dumps(config['light_input_fields']) if 'light_input_fields' in config else ''
    code = config.get('source_code')
    return PROMPT + original + ('\nPAGE_SOURCE_DATA\n' + code if code else '')


def answer_tail(format_retry=False):
    return '\nANSWER_FORMAT\n' + ANSWER_FORMAT + ('\n' + FORMAT_RETRY if format_retry else '')


def request_text(data, config, format_retry=False):
    # Match CostClient's textual reservation exactly, including block separators.
    return '\n'.join((prefix_text(config), '\nEVIDENCE_DATA\n' + dumps(data), answer_tail(format_retry)))


def response_format_for(tasks, config):
    mode = config.get('structured_output', 'json_object')
    if mode == 'json_object':
        return {'type': 'json_object'}
    if mode != 'json_schema' or config.get('supports_json_schema') is not True:
        raise ValueError('JSON Schema requires explicit structured_output and provider support; no fallback')
    properties = {}
    for task in tasks:
        ids = [m['member_id'] for m in task['request'].get('members', [])]
        member_list = {'type': 'array', 'items': {'type': 'string'}}
        if ids:
            member_list['items']['enum'] = ids
        else:
            member_list['maxItems'] = 0
        properties[task['task_id']] = {
            'type': 'object', 'additionalProperties': False,
            'required': ['verdict', 'reason', 'failed_members', 'unresolved_members'],
            'properties': {
                'verdict': {'type': 'string', 'enum': ['PASS', 'FAIL', 'UNRESOLVED']},
                'reason': {'type': 'string', 'minLength': 1},
                'failed_members': copy.deepcopy(member_list),
                'unresolved_members': copy.deepcopy(member_list),
            },
        }
    return {'type': 'json_schema', 'json_schema': {'name': 'light_judge_1_2_1', 'strict': True,
        'schema': {'type': 'object', 'additionalProperties': False, 'required': ['answers'],
                   'properties': {'answers': {'type': 'object', 'additionalProperties': False,
                                  'required': list(properties), 'properties': properties}}}}}


def estimate_batch(tasks, config):
    data, images = bundle(tasks, config=config)
    schema = response_format_for(tasks, config)
    schema_characters = len('\nRESPONSE_FORMAT\n' + dumps(schema)) if schema['type'] == 'json_schema' else 0
    request_characters = len(request_text(data, config)) + schema_characters
    retry_reserve = max(len('\n' + FORMAT_RETRY), len('\n' + MEMBER_RETRY))
    # Limits reserve the fixed format reminder even for the initial request.
    # Offline reports can still distinguish actual first-attempt text from cap usage.
    characters = request_characters + retry_reserve
    image_tokens = sum(math.ceil(a.get('width', 1280) * a.get('height', 900) *
                       config.get('light_image_tokens_per_pixel', 0.001)) for a in images)
    text_tokens = math.ceil(characters * config.get('light_text_tokens_per_character', 0.34))
    return {'tasks': len(tasks), 'images': len(images), 'characters': characters,
            'request_characters': request_characters, 'format_retry_reserve_characters': retry_reserve,
            'schema_characters': schema_characters, 'estimated_input_tokens': text_tokens + image_tokens,
            'estimated_text_tokens': text_tokens, 'estimated_image_tokens': image_tokens,
            'output_tokens': _output_estimate(tasks)}


def _split_task(task, config):
    # Context and subject IDs remain page-global even when an oversized Evidence
    # is split in complete per-subject cycles. The legacy helper uses 1.2 fits.
    return legacy._split_task(task, config)


def prepare(plan, packet, rows, packet_dir, config, max_evidence=None):
    from .light_batching import effective_config
    config.update(effective_config(config))
    if config['judge_protocol'] != PROTOCOL:
        raise ValueError('Light 1.2.1 requires its own frozen batch plan')
    fields_plan = load_measurement_plan(config, plan)
    fields_by_eid = {e['evidence_id']: e['fields'] for e in fields_plan['conditions']}
    config['light_measurement_plan'] = fields_plan
    if 'input_fields' in packet:
        if 'light_input_fields' in config and config['light_input_fields'] != packet['input_fields']:
            raise ValueError('Shared original input differs from the validated evidence packet')
        config['light_input_fields'] = copy.deepcopy(packet['input_fields'])
    if 'light_shared_images' not in config:
        config['light_shared_images'] = select_shared_images(packet, packet_dir, config)
    tasks, groups = [], []
    for index, row in enumerate(rows):
        if not row.get('judge_required'):
            continue
        if max_evidence is not None and len(groups) >= max_evidence:
            break
        eid = row['evidence_id']
        condition = next(c for c in plan['conditions'] if c['evidence_id'] == eid)
        envelope = prepare_envelope(plan, packet, eid, Path(packet_dir), config)
        sources = {a['asset_id']: a for a in envelope['assets']}
        request = portable_request(envelope)
        for asset in request['assets']:
            asset['path'] = sources[asset['asset_id']]['path']
        request['required_states'] = list(condition['required_states'])
        request['judge_protocol'] = PROTOCOL
        request['members'], request['context_members'] = _member_roster(request)
        request['light_measurement_fields'] = fields_by_eid[eid]
        # Preserve the local acquisition gate exactly, before cropping/splitting.
        if request['invoke_status'] == READY:
            _image_sources(request, packet_dir, config)
        task = {'task_id': eid, 'evidence_id': eid, 'request': request, 'sources': request['assets']}
        parts = _split_task(task, config) if request['invoke_status'] == READY else [task]
        groups.append({'index': index, 'envelope': {**request, 'judge_protocol': PROTOCOL},
                       'parts': [t['request'] for t in parts], 'tasks': parts})
        tasks.extend(parts)
    return tasks, groups


def build_content(tasks, packet_dir, config, format_retry=False):
    data, assets = bundle(tasks, config=config)
    urls = []
    for asset in assets:
        path = _source_path(asset, packet_dir)
        if sha(path) != asset['sha256']:
            raise ValueError('Image changed before light API dispatch')
        urls.append('data:image/png;base64,' + base64.b64encode(path.read_bytes()).decode('ascii'))
    common = len({a['sha256'] for a in config.get('light_shared_images', [])})
    image_parts = [{'type': 'image_url', 'image_url': {'url': url, 'detail': 'high'}} for url in urls]
    content = [{'type': 'text', 'text': prefix_text(config)}] + image_parts[:common]
    content += [{'type': 'text', 'text': '\nEVIDENCE_DATA\n' + dumps(data)}] + image_parts[common:]
    content += [{'type': 'text', 'text': answer_tail(format_retry)}]
    return content, data, assets, request_text(data, config, format_retry), urls


def _unknown(task, reason, model):
    result = unresolved(task['evidence_id'], reason)
    result.update(judge_protocol=PROTOCOL, judge_model=model, prompt_sha256=PROMPT_SHA256)
    return result


def omitted_members(projected, answer, fields):
    """Suspicion only: exact selected observations in every declared task state.

    Context, absent fields, duplicate observations and empty visual-only data
    cannot establish equivalence. Equality never generates a FAIL verdict.
    """
    if answer.get('verdict') != 'FAIL':
        return {}
    roster = [m['member_id'] for m in projected.get('members', [])]
    failed = set(answer.get('failed_members', [])) & set(roster)
    if not failed or not projected.get('states') or not (fields['style'] or fields['geometry']):
        return {}
    signatures = {}
    for mid in roster:
        values = []
        for state in projected['states']:
            observations = [v for v in state.get('measurements', []) if v.get('member') == mid]
            if len(observations) != 1:
                break
            value = observations[0]
            style = value.get('style', {})
            if any(k not in style for k in fields['style']) or (fields['geometry'] and not value.get('box')):
                break
            selected = {'style': {k: style[k] for k in fields['style']}}
            if fields['geometry']:
                selected['box'] = value['box']
            values.append(selected)
        else:
            signatures[mid] = json.dumps(values, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    # An explicitly unresolved member has already been listed; do not treat it
    # as an omitted failure or override its independently recorded uncertainty.
    listed = failed | set(answer.get('unresolved_members', []))
    return {mid: [fid for fid in roster if fid in failed and signatures.get(fid) == signature]
            for mid, signature in signatures.items() if mid not in listed
            and any(signatures.get(fid) == signature for fid in failed)}


def repair_omissions(tasks, results, packet_dir, out, config, client):
    """At most one extra request per flagged task, never a whole-batch resend."""
    from .api_judge import validate_light_answer_v1_2_1
    for task in tasks:
        tid = task['task_id']
        original = results.get(tid, {})
        if task['request']['invoke_status'] != READY:
            continue
        projected = project_request(task['request'])
        fields = _measurement_fields(task['request'])
        suspects = omitted_members(projected, original, fields)
        if not suspects:
            continue
        directory = new_directory(Path(out) / 'member_retry' / tid)
        record = {'protocol': PROTOCOL, 'task_id': tid, 'suspected_omissions': suspects,
                  'fixed_reminder': MEMBER_RETRY, 'original_answer': original,
                  'prompt_sha256': PROMPT_SHA256, 'member_retry_count': 1}
        answer = original
        remaining = suspects
        try:
            if getattr(client, 'halted', False):
                raise ValueError('Client halted before member recheck')
            content, data, assets, prompt, urls = build_content([task], packet_dir, config)
            content[-1]['text'] += '\n' + MEMBER_RETRY
            prompt += '\n' + MEMBER_RETRY
            schema = response_format_for([task], config)
            write(directory / 'request.json', data)
            record['request_sha256'] = fingerprint({'content': content, 'response_format': schema})
            limit = output_limit([task], config)
            if hasattr(client, 'request_content'):
                raw = client.request_content(content, limit, response_format=schema)
            elif schema['type'] == 'json_schema':
                raise ValueError('JSON Schema requires request_content')
            elif hasattr(client, 'request'):
                raw = client.request(prompt, urls, limit)
            else:
                raw = client(prompt, urls)
            raw = raw if isinstance(raw, dict) else {k: getattr(raw, k, None) for k in
                ('content', 'model', 'usage', 'request_id', 'finish_reason')}
            record['response'] = raw
            if raw.get('model') != config['model']:
                raise ValueError('Unexpected actual Judge model')
            parsed = json.loads(raw.get('content'))
            candidate = validate_light_answer_v1_2_1(parsed['answers'][tid], task['request'])
            # A contradicting recheck needs independent review, not silently
            # erasing the previously identified FAIL or fabricating new ones.
            if candidate['verdict'] != 'FAIL' or not set(original['failed_members']) <= set(candidate['failed_members']):
                raise ValueError('Member recheck contradicted an identified failure')
            answer = candidate
            answer.update(judge_protocol=PROTOCOL, judge_model=config['model'],
                          prompt_sha256=PROMPT_SHA256, batch=original.get('batch'))
            remaining = omitted_members(projected, answer, fields)
        except Exception as exc:
            record['error'] = error_record(exc, local=isinstance(exc, (ValueError, TypeError, KeyError)))
        answer = copy.deepcopy(answer)
        if remaining:
            # Preserve the known FAIL but prevent an unresolved scope from being
            # mistaken for verified PASS members or a publishable complete score.
            answer['unresolved_members'] = list(dict.fromkeys(answer.get('unresolved_members', []) + list(remaining)))
            for row in answer.get('member_results', []):
                if row.get('member_id') in remaining:
                    row.update(verdict='UNRESOLVED', reason='Identical selected measurements; failure scope unresolved after one recheck')
            answer.setdefault('independent_unresolved', []).extend(
                {'member_id': mid, 'reason': 'Member omission unresolved after one recheck', 'verdict': 'UNRESOLVED'}
                for mid in remaining)
        record['remaining_suspects'] = remaining
        answer['member_omission_check'] = {'suspects': suspects, 'remaining': remaining, 'retry_limit': 1}
        results[tid] = answer
        write(directory / 'attempt.json', record)
    return results


def run_batches(tasks, packet_dir, out, config, client):
    from .api_judge import validate_light_answer_v1_2_1
    from .light_batching import effective_config, make_batches
    config = effective_config(config)
    if config['judge_protocol'] != PROTOCOL:
        raise ValueError('Light 1.2.1 requires its own frozen batch plan')
    # Reject unsupported schema settings before any possible client dispatch.
    response_format_for(tasks, config)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    results, active = {}, []
    for task in tasks:
        write(out / task['task_id'] / 'request.json', task['request'])
        if task.get('split_reason'):
            write(out / task['task_id'] / 'split.json', {'reason': task['split_reason']})
        if task['request']['invoke_status'] != READY:
            results[task['task_id']] = _unknown(task, task['request']['invoke_status'], config['model'])
        else:
            active.append(task)
    batches = make_batches(active, config)
    write(out / 'batch_plan.json', {'protocol': PROTOCOL, 'judge_model': config['model'],
          'prompt_sha256': PROMPT_SHA256, 'batches': [[t['task_id'] for t in b] for b in batches]})
    for bi, batch in enumerate(batches, 1):
        pending = batch
        directory = new_directory(out / 'batches' / f'{bi:03d}')
        for attempt in range(config.get('max_attempts', 2)):
            if not pending or getattr(client, 'halted', False):
                break
            record = {'at': now(), 'task_ids': [t['task_id'] for t in pending],
                      'judge_protocol': PROTOCOL, 'judge_model': config['model'],
                      'prompt_sha256': PROMPT_SHA256, 'format_reminder': bool(attempt)}
            next_pending = []
            try:
                content, data, assets, prompt, urls = build_content(pending, packet_dir, config, format_retry=bool(attempt))
                response_format = response_format_for(pending, config)
                write(directory / f'request-{attempt + 1:02d}.json', data)
                record.update(request_sha256=fingerprint({'content': content, 'response_format': response_format}),
                              response_format=response_format,
                              images=[{'sha256': a['sha256'], 'asset_id': a['asset_id']} for a in assets])
                limit = output_limit(pending, config)
                if hasattr(client, 'request_content'):
                    response = client.request_content(content, limit, response_format=response_format)
                elif response_format['type'] == 'json_schema':
                    raise ValueError('JSON Schema requires a request_content transport; no fallback')
                elif hasattr(client, 'request'):
                    response = client.request(prompt, urls, limit)
                else:
                    response = client(prompt, urls)
                raw = response if isinstance(response, dict) else {k: getattr(response, k, None) for k in
                      ('content', 'model', 'usage', 'request_id', 'finish_reason')}
                record.update(raw)
                if raw.get('model') != config['model']:
                    raise ValueError('Unexpected actual Judge model')
                try:
                    parsed = json.loads(raw.get('content'))
                except (json.JSONDecodeError, TypeError):
                    record['retry_reason'] = 'JSON_PARSE_FAILED'
                    next_pending = pending
                else:
                    answers = parsed.get('answers', {}) if isinstance(parsed, dict) else {}
                    if not isinstance(answers, dict):
                        answers = {}
                    invalid, missing, validated = {}, [], []
                    for task in pending:
                        tid = task['task_id']
                        if tid not in answers:
                            missing.append(tid)
                            next_pending.append(task)
                            continue
                        try:
                            answer = validate_light_answer_v1_2_1(answers[tid], task['request'])
                            answer.update(judge_protocol=PROTOCOL, judge_model=config['model'],
                                          prompt_sha256=PROMPT_SHA256, batch=bi)
                            results[tid] = answer
                            validated.append(tid)
                        except (ValueError, TypeError, KeyError) as exc:
                            invalid[tid] = type(exc).__name__
                            next_pending.append(task)
                    record.update(invalid_structure=invalid, missing_task_ids=missing, validated=validated)
                    if next_pending:
                        record['retry_reason'] = 'INVALID_ANSWER_STRUCTURE' if invalid else 'MISSING_TASK_IDS'
            except Exception as exc:
                record['error'] = error_record(exc, local=isinstance(exc, ValueError))
                for task in pending:
                    if task['task_id'] not in results:
                        results[task['task_id']] = _unknown(task, 'Light transport/model/budget unavailable', config['model'])
                next_pending = []
            write(directory / f'attempt-{attempt + 1:02d}.json', record)
            pending = next_pending
        for task in pending:
            results[task['task_id']] = _unknown(task, 'Light JSON/answer structure unresolved within attempt limit', config['model'])
    results = repair_omissions(tasks, results, packet_dir, out, config, client)
    for task in tasks:
        if task['task_id'] not in results:
            results[task['task_id']] = _unknown(task, 'Light API client halted', config['model'])
        write(out / task['task_id'] / 'result.json', results[task['task_id']])
    return results


def execute(plan, packet, rows, packet_dir, out, config, max_evidence=None, client=None):
    from .cost_control import CostClient
    if len({r['evidence_id'] for r in rows}) != len(rows):
        raise ValueError('Duplicate Evidence execution IDs')
    out = new_directory(out)
    config = {**config, 'light_asset_directory': config.get('light_asset_directory', str(out / 'crops'))}
    tasks, groups = prepare(plan, packet, rows, packet_dir, config, max_evidence)
    owned_client = client is None and config.get('enabled') is True
    if owned_client:
        client = CostClient(config, out.parent / 'api_budget.json')
    elif client is None:
        class DisabledClient:
            halted = True
            calls = 0
        client = DisabledClient()
    try:
        results = run_batches(tasks, packet_dir, out, config, client)
        final = list(rows)
        for group in groups:
            answers = [results[t['task_id']] for t in group['tasks']]
            result = merge_answers(group['envelope'], group['parts'], answers)
            result.update(judge_model=config['model'], judge_protocol=PROTOCOL, prompt_sha256=PROMPT_SHA256)
            write(out / group['envelope']['evidence_id'] / 'result.json', result)
            final[group['index']] = apply_judge(rows[group['index']], result)
        return final, {'protocol': PROTOCOL, 'judge_model': config['model'], 'prompt_sha256': PROMPT_SHA256,
                       'evidence_requests': len(groups), 'parts': len(tasks), 'api_calls': getattr(client, 'calls', None)}
    finally:
        if owned_client:
            client.close()
