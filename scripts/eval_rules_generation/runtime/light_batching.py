"""Output-independent request tables for versioned light Judge protocols.

Groups determine adjacency, not request boundaries. Runtime may filter tasks
and split a fixed request consecutively; it may never repack across requests.
"""
from __future__ import annotations

import copy
import math
from pathlib import Path

from .common import ROOT, fingerprint, read

VERSION = 'light-judge-batch-plan/1.0'
PLAN_VERSIONS = {'light-judge/1.0': VERSION, 'light-judge/1.1': 'light-judge-batch-plan/1.1',
                 'light-judge/1.2': 'light-judge-batch-plan/1.2',
                 'light-judge/1.2.1': 'light-judge-batch-plan/1.2.1', 'light-judge/1.2.2': 'light-judge-batch-plan/1.2.2'}
DEFAULT_LIMITS = {
    'batch_max_tasks': 20, 'batch_max_images': 32,
    'batch_max_characters': 65000, 'batch_max_input_tokens': 32000,
    'max_output_tokens': 6000,
}
# A separate candidate policy keeps historical 1.0 defaults stable. The 1.1
# offline replay must measure it before freezing a run's explicit limits.
LIGHT_V1_1_LIMITS = dict(DEFAULT_LIMITS)
LIGHT_V1_2_LIMITS = dict(DEFAULT_LIMITS)


def build_plan(conditions, source_group_plan, limits=None, source_records=None, *, protocol='light-judge/1.0'):
    """Build from frozen condition/capture declarations, never subject pixels.

    Limits are a development choice to be measured and recorded before use;
    this function does not claim prospective freezing of historical subjects.
    """
    if protocol not in PLAN_VERSIONS:
        raise ValueError('Unknown light Judge protocol')
    defaults = {'light-judge/1.1': LIGHT_V1_1_LIMITS,
                'light-judge/1.2': LIGHT_V1_2_LIMITS, 'light-judge/1.2.1': LIGHT_V1_2_LIMITS, 'light-judge/1.2.2': LIGHT_V1_2_LIMITS}.get(protocol, DEFAULT_LIMITS)
    limits = {**defaults, **(limits or {})}
    for key in DEFAULT_LIMITS:
        if type(limits[key]) is not int or limits[key] < 1:
            raise ValueError('Invalid limit: ' + key)
    ids = [c['evidence_id'] for c in conditions]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate Evidence in frozen conditions')
    groups = copy.deepcopy(source_group_plan['groups'])
    flat = [eid for group in groups for eid in group['evidence_ids']]
    if len(flat) != len(set(flat)) or set(flat) != set(ids):
        raise ValueError('Source groups must cover exactly the frozen conditions')
    # Static viewports share a capture location even across logical regions.
    # Distinct declared selection/hover states remain distinct observations.
    family_order = {'same_region_initial_static': 0,
                    'one_declared_closed_choice': 1,
                    'same_target_hover_cycle': 2,
                    'exact_declared_state_set': 3}
    groups.sort(key=lambda g: family_order.get(g['basis']['capture_family'], 4))
    target = max(1, math.floor(limits['batch_max_tasks'] * .8))
    batches = []; current = []; group_ids = []
    for group in groups:
        for eid in group['evidence_ids']:
            if len(current) >= target:
                batches.append({'batch_id': f'B{len(batches)+1:03d}',
                                'evidence_ids': current, 'group_ids': group_ids})
                current = []; group_ids = []
            current.append(eid)
            if group['group_id'] not in group_ids:
                group_ids.append(group['group_id'])
    if current:
        batches.append({'batch_id': f'B{len(batches)+1:03d}',
                        'evidence_ids': current, 'group_ids': group_ids})
    plan = {
        'version': PLAN_VERSIONS[protocol], 'protocol': protocol,
        'case_id': source_group_plan.get('case_id'),
        'prospective_freeze': False,
        'status': 'RETROSPECTIVE_DEVELOPMENT_REQUIRES_FUTURE_PREGENERATION_FREEZE',
        'design_basis': 'Frozen condition order and capture-location groups only; no output pixels, costs or verdicts select membership.',
        'ordering': 'Stable capture-family order; original group and Evidence order within family.',
        'runtime_operations': ['filter fully program-decided or locally unavailable tasks',
                               'split fixed requests consecutively on hard limits'],
        'limits': limits, 'loading_fraction': .8,
        'evidence_ids': ids, 'groups': groups, 'batches': batches,
        'source_records': copy.deepcopy(source_records or source_group_plan.get('source_records', [])),
    }
    plan['plan_sha256'] = fingerprint(plan)
    return plan


def load_plan(config):
    plan = config.get('light_batch_plan')
    if isinstance(plan, (str, Path)):
        path = Path(plan)
        plan = read(path if path.is_absolute() else ROOT / path)
    if not isinstance(plan, dict) or plan.get('protocol') not in PLAN_VERSIONS or plan.get('version') != PLAN_VERSIONS[plan['protocol']]:
        raise ValueError('light-judge requires a frozen light_batch_plan')
    selected = config.get('judge_protocol', config.get('transport_protocol', plan['protocol']))
    if selected != plan['protocol']:
        raise ValueError('Judge protocol differs from frozen batch plan')
    digest = plan.get('plan_sha256')
    if digest != fingerprint({k: v for k, v in plan.items() if k != 'plan_sha256'}):
        raise ValueError('Light batch plan changed after freezing')
    flat = [eid for batch in plan['batches'] for eid in batch['evidence_ids']]
    if len(flat) != len(set(flat)) or set(flat) != set(plan['evidence_ids']):
        raise ValueError('Invalid frozen batch membership')
    for key, value in plan['limits'].items():
        if key in config and config[key] != value:
            raise ValueError('Runtime limit differs from frozen batch plan: ' + key)
    return plan


def effective_config(config):
    """Use exactly the table's limits at preparation, splitting and dispatch."""
    plan = load_plan(config)
    return {**config, **plan['limits'], 'light_batch_plan': plan, 'judge_protocol': plan['protocol']}


def measure(tasks, config):
    if config.get('judge_protocol', config.get('transport_protocol')) == 'light-judge/1.2.2':
        from .light_judge_v1_2_2 import estimate_batch
    elif config.get('judge_protocol', config.get('transport_protocol')) == 'light-judge/1.2.1':
        from .light_judge_v1_2_1 import estimate_batch
    elif config.get('judge_protocol', config.get('transport_protocol')) == 'light-judge/1.2':
        from .light_judge_v1_2 import estimate_batch
    elif config.get('judge_protocol', config.get('transport_protocol')) == 'light-judge/1.1':
        from .light_judge_v1_1 import estimate_batch
    else:
        from .light_judge import estimate_batch
    return estimate_batch(tasks, config)


def fits(tasks, config):
    limits = {**DEFAULT_LIMITS, **config}
    stats = measure(tasks, config)
    mapping = {'batch_max_tasks': 'tasks', 'batch_max_images': 'images',
               'batch_max_characters': 'characters',
               'batch_max_input_tokens': 'estimated_input_tokens',
               'max_output_tokens': 'output_tokens'}
    return all(stats[field] <= limits[limit] for limit, field in mapping.items())


def make_batches(tasks, config):
    plan = load_plan(config)
    effective = effective_config(config)
    by_eid = {}
    if len({t['task_id'] for t in tasks}) != len(tasks):
        raise ValueError('Duplicate light task ID')
    for task in tasks:
        if task['evidence_id'] not in plan['evidence_ids']:
            raise ValueError('Task outside frozen batch plan')
        by_eid.setdefault(task['evidence_id'], []).append(task)
    result = []
    for fixed in plan['batches']:
        ordered = [task for eid in fixed['evidence_ids']
                   for task in sorted(by_eid.get(eid, []), key=lambda t: t['task_id'])]
        current = []
        for task in ordered:
            if not fits([task], effective):
                raise ValueError('Single task exceeds frozen limits: ' + task['task_id'])
            if current and not fits(current + [task], effective):
                result.append(current); current = []
            current.append(task)
            task['fixed_batch_id'] = fixed['batch_id']
        if current:
            result.append(current)
    return result
