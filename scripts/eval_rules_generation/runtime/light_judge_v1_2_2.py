"""Light Judge 1.2.2: one bounded member-omission recheck.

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

PROTOCOL = 'light-judge/1.2.2'
ANSWER_FORMAT = base.ANSWER_FORMAT
FORMAT_RETRY = base.FORMAT_RETRY
PROMPT = base.PROMPT.replace('Do not infer that other members fail. ', '')
PROMPT_SHA256 = hashlib.sha256(PROMPT.encode('utf-8')).hexdigest()
MEMBER_RETRY = 'Recheck all failing members; suspected omissions: '
READY = base.READY
dumps = base.dumps
_source_path = base._source_path
_image_sources = base._image_sources
select_shared_images = base.select_shared_images
_member_roster = base._member_roster
_validated_fields = base._validated_fields
_output_estimate = base._output_estimate

# --- Opt-in inline severity (DEC-052, user 2026-11-30) --------------------------------
# With judge_config light_inline_severity = 'continuous-band/1.0' the same Judge call that
# decides a condition also grades a FAIL, seeing the screenshots, measurements and the
# frozen condition. Program-decided FAIL rows become severity-only tasks (verdict fixed).
# Without the key the prompt, schema and hashes are byte-identical to 1.2.2.
INLINE_SCALE = 'continuous-band/1.0'
SEVERITY_BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}
SUB_BANDS = {level: {'low': (lo, round(lo + 0.15, 2)), 'mid': (round(lo + 0.15, 2), round(lo + 0.35, 2)),
                     'high': (round(lo + 0.35, 2), hi)} for level, (lo, hi) in SEVERITY_BANDS.items()}
SEVERITY_TEXT = """SEVERITY（仅 verdict=FAIL 时判档，否则 level 与 position 填 none）：先只按冻结条件判 verdict；判档不得反过来改变 verdict。FAIL 时把条件原文要求与截图、测量中被测页面的实际做法逐项对照，按偏差程度分两步判档。
第一步 定档（同一任务只定一档，多个失败成员综合考虑）：
light 扣 0.25–0.75：局部偏差，主要内容可识别、操作可完成。
medium 扣 0.75–1.25：明显影响部分呈现、布局或使用。
severe 扣 1.25–1.75：整体缺失、关键内容不可辨认或交互无法完成。
文字截断类：只缺个别字符仍可确定原文为 light；只剩片段、需借助上下文为 medium；借助上下文仍无法确定或不可见为 severe。
第二步 档内再选：对照本档定义判断这次偏差在档内偏轻还是偏重，先选 position，再在该段内取两位小数 deduction：
low 下段——刚够本档、接近更轻一档：light 0.25–0.40，medium 0.75–0.90，severe 1.25–1.40；
mid 中段——本档的典型程度：light 0.40–0.60，medium 0.90–1.10，severe 1.40–1.60；
high 上段——本档中较重、接近更重一档：light 0.60–0.75，medium 1.10–1.25，severe 1.60–1.75。
不要默认取 0.5、1、1.5；先考虑偏差的范围（几个成员、多大面积）和程度（与条件原文差多远），再取值。
severity.reason 一句话：条件要求什么、实际怎样、为何是此档此段。
示例（另一页面，仅示范两步，数字不要照抄）：条件“顶部导航 5 个链接的文字完整可读”。
输出甲：1 个链接末尾少 2 个字，仍能认出原文 → light；只涉及 1 个且只缺个别字 → low，0.30。
输出乙：5 个中 4 个末尾都少几个字，仍能认出 → 仍是 light（未到只剩片段）；但涉及大多数链接、接近 medium → high，0.70。
A task with fixed_verdict FAIL was already failed by a program measurement (program_failure). Keep verdict FAIL, list identifiable failing members, and grade its severity the same way; do not re-decide it.
"""
ANSWER_FORMAT_INLINE = ANSWER_FORMAT.replace('all four fields', 'all five fields').replace(
    '"unresolved_members":[]}}}',
    '"unresolved_members":[],"severity":{"level":"none|light|medium|severe","position":"none|low|mid|high","deduction":0.30,"reason":"一句话或空"}}}}')
if ANSWER_FORMAT_INLINE.count('all five fields') != 1 or '"severity"' not in ANSWER_FORMAT_INLINE or PROMPT.count('\n' + ANSWER_FORMAT) != 1:
    raise RuntimeError('Light 1.2.2 answer format changed; inline severity cannot be derived.')
PROMPT_INLINE = PROMPT.replace('\n' + ANSWER_FORMAT, '\n' + SEVERITY_TEXT.rstrip('\n'))
PROMPT_INLINE_SHA256 = hashlib.sha256(PROMPT_INLINE.encode('utf-8')).hexdigest()
FORMAT_RETRY_INLINE = FORMAT_RETRY.replace('all four fields', 'all five fields') + (
    ' severity uses level/position none unless verdict is FAIL; for FAIL give level, position, a two-decimal deduction inside that position, and reason.')


def inline_scale(config):
    value = (config or {}).get('light_inline_severity')
    if value not in (None, INLINE_SCALE):
        raise ValueError('Unsupported light_inline_severity scale')
    return value


def active_prompt(config):
    return (PROMPT_INLINE, PROMPT_INLINE_SHA256) if inline_scale(config) else (PROMPT, PROMPT_SHA256)


def severity_problem(raw, verdict, request):
    """Return None for a valid inline grade, else a short code. Never changes the verdict."""
    value = raw.get('severity') if isinstance(raw, dict) else None
    if request.get('fixed_verdict') == 'FAIL' and verdict != 'FAIL':
        return 'FIXED_FAIL_CHANGED'
    if verdict != 'FAIL':
        empty = value is None or (isinstance(value, dict) and value.get('level') == 'none' and value.get('position') == 'none')
        return None if empty else 'SEVERITY_WITHOUT_FAIL'
    if not isinstance(value, dict) or set(value) != {'level', 'position', 'deduction', 'reason'}:
        return 'SEVERITY_FIELDS'
    level, position, deduction = value['level'], value['position'], value['deduction']
    if level not in SUB_BANDS or position not in ('low', 'mid', 'high'):
        return 'SEVERITY_LEVEL'
    if isinstance(deduction, bool) or not isinstance(deduction, (int, float)) or not math.isfinite(deduction) \
            or round(float(deduction), 2) != float(deduction):
        return 'SEVERITY_VALUE'
    low, high = SUB_BANDS[level][position]
    if not low - 1e-9 <= float(deduction) <= high + 1e-9:
        return 'SEVERITY_OUTSIDE_POSITION'
    if not isinstance(value['reason'], str) or not value['reason'].strip() or reason_units(value['reason']) > 100:
        return 'SEVERITY_REASON'
    return None


def inline_grade(raw):
    value = raw['severity']
    return {'status': 'SCORED', 'level': value['level'], 'band_position': value['position'],
            'deduction': round(float(value['deduction']), 2), 'reason': value['reason'],
            'deduction_scale': INLINE_SCALE, 'severity_source': 'inline_judge'}


def merge_inline(answers):
    """One grade per Evidence: the most severe valid part; an ungraded FAIL part leaves it ungraded."""
    failed = [a for a in answers if a.get('raw_verdict', a.get('verdict')) == 'FAIL']
    if not failed or any(not a.get('inline_severity') for a in failed):
        return None
    grade = copy.deepcopy(max((a['inline_severity'] for a in failed), key=lambda g: g['deduction']))
    if len(answers) > 1:
        grade['part_deductions'] = [a.get('inline_severity', {}).get('deduction') for a in answers]
    return grade


def output_estimate(tasks, config):
    """Optional response headroom; default preserves the original wire limit."""
    multiplier = config.get('light_output_token_multiplier', 1)
    if (isinstance(multiplier, bool) or not isinstance(multiplier, (int, float))
            or not math.isfinite(multiplier) or multiplier < 1):
        raise ValueError('light_output_token_multiplier must be finite and at least1')
    extra = 90 * len(tasks) if inline_scale(config) else 0
    return math.ceil((_output_estimate(tasks) + extra) * multiplier)


def output_limit(tasks, config):
    return min(config.get('max_output_tokens', 4096), output_estimate(tasks, config))

def selection_text(text):
    # Selection only: the exact frozen source_condition still goes to the Judge.
    clauses = re.split(r'([。；;，,\n])', text)
    return ''.join(c for c in clauses if not re.search(
        r'由.{0,80}(?:检查|检验|负责)|不(?:要求|规定|限制)|无需|不作.*(?:要求|检查)', c))


def _measurement_fields(request):
    if request.get('light_measurement_fields') is not None:
        return _validated_fields(request['light_measurement_fields'])
    request = copy.deepcopy(request)
    request.setdefault('criterion', {})['source_condition'] = selection_text(
        request.get('criterion', {}).get('source_condition', ''))
    return base._measurement_fields(request)


def _numeric_tokens(text):
    return base._numeric_tokens(selection_text(text))


def reason_units(reason):
    # Chinese characters and Latin words, not a language-dependent byte/character cap.
    units = re.findall(r'[\u4e00-\u9fff]|[A-Za-z0-9]+', reason)
    return sum(len(token) if len(token)>50 else 1 for token in units)


def reason_problem(answer):
    reason = answer.get('reason', '')
    if reason_units(reason) > 150:
        return 'REASON_OVER_150_LANGUAGE_UNITS'
    verdict = answer.get('verdict')
    for other in {'PASS', 'FAIL', 'UNRESOLVED'} - {verdict}:
        # Only explicit verdict assertions, not mentions of a criterion or negation.
        if re.search(r'(?:应(?:该)?(?:判(?:为)?|为)|结论(?:应)?(?:是|为)|故.{0,18}(?:是|为)|'
                     r'(?<!not )should (?:be |return |judge )|verdict\s*(?:is|:)\s*)'
                     + other + r'\b', reason, flags=re.I):
            return 'REASON_CONTRADICTS_VERDICT'
    return None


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
    result = {'version': 'light-measurement-plan/1.2.2', 'protocol': PROTOCOL,
              'conditions': entries, 'prospective_freeze': False,
              'boundary': 'Revised after observing Stage B outputs; source conditions unchanged; excludes nonrequirements only.'}
    result['plan_sha256'] = fingerprint(result)
    return result


def load_measurement_plan(config, acquisition):
    from .common import ROOT, read
    value = config.get('light_measurement_plan')
    if isinstance(value, (str, Path)):
        path = Path(value)
        value = read(path if path.is_absolute() else ROOT / path)
    if not isinstance(value, dict) or value.get('version') != 'light-measurement-plan/1.2.2' or value.get('protocol') != PROTOCOL:
        raise ValueError('Light 1.2.2 requires a frozen light_measurement_plan')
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


def project_request(request, *, include_capture_pseudo=False, **kwargs):
    from .light_capture_projection import enabled, enrich_projection
    include = enabled({'include_capture_pseudo': include_capture_pseudo})
    if include and kwargs.get('member_ids', 'page') != 'page':
        raise ValueError('Raw capture facts require page-global candidate identities')
    value = base.project_request(request, **kwargs)
    return enrich_projection(value, request) if include else value


def bundle(tasks, config=None, common_images=None):
    from .light_capture_projection import CONTRACT, enabled, enrich_projection
    from .light_judge_codec import decode_tasks, encode_tasks
    config = config or {}
    include = enabled(config)
    if include and any(not isinstance(task['request'].get('subject', {}).get('output_sha256'), str)
                       or not task['request']['subject']['output_sha256'] for task in tasks):
        raise ValueError('Raw capture fact sharing requires an explicit page subject identity')
    data, images = base.bundle(tasks, config, common_images)
    fixed = {t['task_id']: t['request'] for t in tasks if t['request'].get('fixed_verdict')}
    if fixed:
        if not inline_scale(config):
            raise ValueError('Severity-only tasks require light_inline_severity')
        projected = decode_tasks(data)
        for tid, request in fixed.items():
            projected[tid]['fixed_verdict'] = request['fixed_verdict']
            projected[tid]['program_failure'] = request['program_failure']
        data = encode_tasks(projected)
        if decode_tasks(data) != projected:
            raise ValueError('Severity-only encoding is not lossless')
    if include:
        projected = decode_tasks(data)
        for task in tasks:
            tid = task['task_id']
            projected[tid] = enrich_projection(projected[tid], task['request'])
        data = encode_tasks(projected)
        if decode_tasks(data) != projected:
            raise ValueError('Opt-in raw capture encoding is not lossless')
        data['capture_facts_contract'] = copy.deepcopy(CONTRACT)
    return {**data, 'protocol': PROTOCOL}, images


def prefix_text(config):
    original = '\nINPUT_DATA\n' + dumps(config['light_input_fields']) if 'light_input_fields' in config else ''
    code = config.get('source_code')
    return active_prompt(config)[0] + original + ('\nPAGE_SOURCE_DATA\n' + code if code else '')


def answer_tail(format_retry=False, config=None):
    if inline_scale(config):
        return '\nANSWER_FORMAT\n' + ANSWER_FORMAT_INLINE + ('\n' + FORMAT_RETRY_INLINE if format_retry else '')
    return '\nANSWER_FORMAT\n' + ANSWER_FORMAT + ('\n' + FORMAT_RETRY if format_retry else '')


def request_text(data, config, format_retry=False):
    # Match CostClient's textual reservation exactly, including block separators.
    return '\n'.join((prefix_text(config), '\nEVIDENCE_DATA\n' + dumps(data), answer_tail(format_retry, config)))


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
        if inline_scale(config):
            entry = properties[task['task_id']]
            entry['required'].append('severity')
            entry['properties']['severity'] = {
                'type': 'object', 'additionalProperties': False,
                'required': ['level', 'position', 'deduction', 'reason'],
                'properties': {'level': {'type': 'string', 'enum': ['none'] + list(SUB_BANDS)},
                               'position': {'type': 'string', 'enum': ['none', 'low', 'mid', 'high']},
                               'deduction': {'type': 'number'}, 'reason': {'type': 'string'}}}
    return {'type': 'json_schema', 'json_schema': {'name': 'light_judge_1_2_1', 'strict': True,
        'schema': {'type': 'object', 'additionalProperties': False, 'required': ['answers'],
                   'properties': {'answers': {'type': 'object', 'additionalProperties': False,
                                  'required': list(properties), 'properties': properties}}}}}


def estimate_batch(tasks, config):
    data, images = bundle(tasks, config=config)
    schema = response_format_for(tasks, config)
    schema_characters = len('\nRESPONSE_FORMAT\n' + dumps(schema)) if schema['type'] == 'json_schema' else 0
    request_characters = len(request_text(data, config)) + schema_characters
    retry_reserve = max(len('\n' + (FORMAT_RETRY_INLINE if inline_scale(config) else FORMAT_RETRY)), len('\n' + MEMBER_RETRY) + max((len(','.join(m['member_id'] for m in t['request'].get('members', []))) for t in tasks), default=0))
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
            'output_tokens': output_estimate(tasks, config)}


def _split_task(task, config):
    # Context and subject IDs remain page-global even when an oversized Evidence
    # is split in complete per-subject cycles. The legacy helper uses 1.2 fits.
    return legacy._split_task(task, config)


def prepare(plan, packet, rows, packet_dir, config, max_evidence=None):
    from .light_batching import effective_config
    config.update(effective_config(config))
    if config['judge_protocol'] != PROTOCOL:
        raise ValueError('Light 1.2.2 requires its own frozen batch plan')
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
    inline = inline_scale(config)
    for index, row in enumerate(rows):
        severity_only = bool(inline and not row.get('judge_required') and row.get('verdict') == 'FAIL')
        if not row.get('judge_required') and not severity_only:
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
        _apply_target_labels(request, config)
        request['light_measurement_fields'] = fields_by_eid[eid]
        if severity_only:
            facts = [a.get('reason') for a in row.get('atoms', []) if a.get('verdict') == 'FAIL' and a.get('reason')]
            request['fixed_verdict'] = 'FAIL'
            request['program_failure'] = ' / '.join(dict.fromkeys(facts)) or row.get('reason') or 'program FAIL'
        # Preserve the local acquisition gate exactly, before cropping/splitting.
        if request['invoke_status'] == READY:
            _image_sources(request, packet_dir, config)
        task = {'task_id': eid, 'evidence_id': eid, 'request': request, 'sources': request['assets']}
        parts = _split_task(task, config) if request['invoke_status'] == READY else [task]
        groups.append({'index': index, 'severity_only': severity_only, 'envelope': {**request, 'judge_protocol': PROTOCOL},
                       'parts': [t['request'] for t in parts], 'tasks': parts})
        tasks.extend(parts)
    return tasks, groups


def _apply_target_labels(request, config):
    """Opt-in (case-222, 2026-11-24): replace the text-derived label of named targets.

    The default label is the first 80 characters of the target's text. For a page target
    that text is just the first screen, which a Judge can mistake for the whole subject.
    Default (no light_target_labels) leaves labels unchanged.
    """
    labels = config.get('light_target_labels') or {}
    if not isinstance(labels, dict) or any(not isinstance(v, str) or not v for v in labels.values()):
        raise ValueError('light_target_labels must map target names to non-empty strings')
    for member in request.get('members', []) + request.get('context_members', []):
        if member.get('target') in labels:
            member['label'] = labels[member['target']]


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
    content += [{'type': 'text', 'text': answer_tail(format_retry, config)}]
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
    if len(signatures) != len(roster) or len(set(signatures.values())) < 2:
        return {}
    listed = failed | set(answer.get('unresolved_members', []))
    return {mid: [fid for fid in roster if fid in failed and signatures.get(fid) == signature]
            for mid, signature in signatures.items() if mid not in listed
            and any(signatures.get(fid) == signature for fid in failed)}


def repair_omissions(tasks, results, packet_dir, out, config, client):
    """At most one extra request per flagged task, never a whole-batch resend."""
    for task in tasks:
        tid = task['task_id']
        original = results.get(tid, {})
        if task['request']['invoke_status'] != READY or task['request'].get('fixed_verdict'):
            continue
        projected = project_request(task['request'])
        fields = _measurement_fields(task['request'])
        suspects = omitted_members(projected, original, fields)
        if not suspects:
            continue
        reminder = MEMBER_RETRY + ','.join(suspects)
        directory = new_directory(Path(out) / 'member_retry' / tid)
        record = {'protocol': PROTOCOL, 'task_id': tid, 'suspected_omissions': suspects,
                  'fixed_reminder': reminder, 'original_answer': original,
                  'prompt_sha256': active_prompt(config)[1], 'member_retry_count': 1}
        answer = original
        remaining = suspects
        try:
            if getattr(client, 'halted', False):
                raise ValueError('Client halted before member recheck')
            content, data, assets, prompt, urls = build_content([task], packet_dir, config)
            content[-1]['text'] += '\n' + reminder
            prompt += '\n' + reminder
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
            candidate, severity_error = validate_answer(parsed['answers'][tid], task['request'], config)
            if reason_problem(candidate) or severity_error:
                raise ValueError(reason_problem(candidate) or severity_error)
            # A contradicting recheck needs independent review, not silently
            # erasing the previously identified FAIL or fabricating new ones.
            if candidate['verdict'] != 'FAIL' or not set(original['failed_members']) <= set(candidate['failed_members']):
                raise ValueError('Member recheck contradicted an identified failure')
            answer = candidate
            answer.update(judge_protocol=PROTOCOL, judge_model=config['model'],
                          prompt_sha256=active_prompt(config)[1], batch=original.get('batch'))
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


def validate_answer(raw, request, config):
    """Validate one task answer; with inline severity also return a grade problem code."""
    from .api_judge import validate_light_answer_v1_2_2
    answer = validate_light_answer_v1_2_2(raw, request)
    if inline_scale(config):
        problem = severity_problem(raw, answer['raw_verdict'], request)
        if problem:
            return answer, problem
        if answer['raw_verdict'] == 'FAIL':
            answer['inline_severity'] = inline_grade(raw)
    return answer, None


def run_batches(tasks, packet_dir, out, config, client):
    from .light_batching import effective_config, make_batches
    config = effective_config(config)
    if config['judge_protocol'] != PROTOCOL:
        raise ValueError('Light 1.2.2 requires its own frozen batch plan')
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
    prompt_sha256 = active_prompt(config)[1]
    write(out / 'batch_plan.json', {'protocol': PROTOCOL, 'judge_model': config['model'],
          'prompt_sha256': prompt_sha256, 'inline_severity': inline_scale(config),
          'batches': [[t['task_id'] for t in b] for b in batches]})
    for bi, batch in enumerate(batches, 1):
        pending = batch
        retry_counts = {t['task_id']: {'format': 0, 'reason': 0, 'severity': 0} for t in batch}
        def queue_retry(task, kind, queue, keep=None):
            count = retry_counts[task['task_id']]
            if count[kind] < 1:
                count[kind] += 1; queue.append(task)
            elif keep is not None:
                # Severity only: keep the validated verdict; the separate stage grades it.
                results[task['task_id']] = keep
            else:
                results[task['task_id']] = _unknown(task, 'Light '+kind+' unresolved after one dedicated retry', config['model'])
        directory = new_directory(out / 'batches' / f'{bi:03d}')
        for attempt in range(3 if config.get('max_attempts',2)>1 else 1):
            if not pending or getattr(client, 'halted', False):
                break
            record = {'at': now(), 'task_ids': [t['task_id'] for t in pending],
                      'judge_protocol': PROTOCOL, 'judge_model': config['model'],
                      'prompt_sha256': prompt_sha256, 'format_reminder': bool(attempt), 'retry_counts': copy.deepcopy(retry_counts)}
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
                    for task in pending:queue_retry(task, 'format', next_pending)
                else:
                    answers = parsed.get('answers', {}) if isinstance(parsed, dict) else {}
                    if not isinstance(answers, dict):
                        answers = {}
                    invalid, missing, validated, reason_errors, severity_errors = {}, [], [], {}, {}
                    for task in pending:
                        tid = task['task_id']
                        if tid not in answers:
                            missing.append(tid)
                            queue_retry(task, 'format', next_pending)
                            continue
                        try:
                            answer, severity_error = validate_answer(answers[tid], task['request'], config)
                            problem = reason_problem(answer)
                            if problem:
                                reason_errors[tid] = problem
                                queue_retry(task, 'reason', next_pending)
                                continue
                            answer.update(judge_protocol=PROTOCOL, judge_model=config['model'],
                                          prompt_sha256=prompt_sha256, batch=bi)
                            if severity_error:
                                severity_errors[tid] = severity_error
                                keep = None if severity_error == 'FIXED_FAIL_CHANGED' else {
                                    **answer, 'inline_severity_error': severity_error}
                                queue_retry(task, 'severity', next_pending, keep)
                                continue
                            results[tid] = answer
                            validated.append(tid)
                        except (ValueError, TypeError, KeyError) as exc:
                            invalid[tid] = type(exc).__name__
                            queue_retry(task, 'format', next_pending)
                    record.update(invalid_structure=invalid, missing_task_ids=missing, validated=validated, reason_errors=reason_errors)
                    if severity_errors:
                        record['severity_errors'] = severity_errors
                    if next_pending:
                        record['retry_reason'] = ('REASON_INVALID' if reason_errors else 'INVALID_ANSWER_STRUCTURE' if invalid
                                                  else 'SEVERITY_INVALID' if severity_errors else 'MISSING_TASK_IDS')
            except Exception as exc:
                record['error'] = error_record(exc, local=isinstance(exc, ValueError))
                for task in pending:
                    if task['task_id'] not in results:
                        results[task['task_id']] = _unknown(task, 'Light transport/model/budget unavailable', config['model'])
                next_pending = []
            write(directory / f'attempt-{attempt + 1:02d}.json', record)
            pending = next_pending
        for task in pending:
            results[task['task_id']] = _unknown(task, 'Light JSON/answer structure/reason unresolved after one retry', config['model'])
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
        prompt_sha256 = active_prompt(config)[1]
        for group in groups:
            answers = [results[t['task_id']] for t in group['tasks']]
            grade = merge_inline(answers) if inline_scale(config) else None
            if group.get('severity_only'):
                # The program verdict stands; only the screenshot-based grade is attached.
                row = copy.deepcopy(rows[group['index']])
                if grade:
                    row['inline_severity'] = {**grade, 'severity_source': 'inline_judge_program_fail',
                                              'judge_model': config['model'], 'prompt_sha256': prompt_sha256}
                write(out / group['envelope']['evidence_id'] / 'result.json',
                      {'severity_only': True, 'answers': answers, 'inline_severity': row.get('inline_severity')})
                final[group['index']] = row
                continue
            result = merge_answers(group['envelope'], group['parts'], answers)
            result.update(judge_model=config['model'], judge_protocol=PROTOCOL, prompt_sha256=prompt_sha256)
            if grade:
                result['inline_severity'] = grade
            write(out / group['envelope']['evidence_id'] / 'result.json', result)
            final[group['index']] = apply_judge(rows[group['index']], result)
        return final, {'protocol': PROTOCOL, 'judge_model': config['model'], 'prompt_sha256': prompt_sha256,
                       'inline_severity': inline_scale(config),
                       'evidence_requests': len(groups), 'parts': len(tasks), 'api_calls': getattr(client, 'calls', None)}
    finally:
        if owned_client:
            client.close()
