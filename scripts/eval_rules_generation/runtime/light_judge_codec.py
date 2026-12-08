"""Reversible 1.2 wire encoding for the measured repetition in case-004.

Only observations of the same page element and actual collection sample may
share a fact. CSS values may share a table independently of observation scope.
No field is discarded merely because it does not paint visible pixels.
"""
from __future__ import annotations

import copy
import json
from collections import Counter


STAGES = ('border_defaults', 'style_sharing', 'state_repeat', 'fact_sharing')
CODEC_INSTRUCTION = ('styles[$style] expands CSS; $d bits 1=backgroundImage:none, '
    "2=four borders 0px/none/that style's text color. border=[width,style,color] applies to all sides. "
    'facts[$ref] retains its member. same_as is a prior state index in this task (0-based) for that member.')
SIDES = ('Top', 'Right', 'Bottom', 'Left')
BORDER_FIELDS = tuple('border' + side + kind for side in SIDES for kind in ('Width', 'Style', 'Color'))


def _dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), sort_keys=True)


def _equal(left, right):
    # JSON identities keep e.g. 0, false and 0.0 distinct.
    return _dump(left) == _dump(right)


def encode_style(style):
    """Defaults apply only when those exact properties were actually present.

    $d is a presence mask as well as a default marker: absent CSS properties
    remain absent. Hidden/none borders with non-default widths or colors are
    never normalized to zero, and incomplete side observations stay explicit.
    """
    if not isinstance(style, dict) or '$d' in style or '$style' in style:
        raise ValueError('Invalid or already encoded CSS')
    value = copy.deepcopy(style)
    mask = 0
    if value.get('backgroundImage') == 'none':
        del value['backgroundImage']
        mask |= 1
    if 'border' not in value and all(key in value for key in BORDER_FIELDS):
        triples = [[value['border' + side + kind] for kind in ('Width', 'Style', 'Color')]
                   for side in SIDES]
        if all(_equal(triple, triples[0]) for triple in triples[1:]):
            for key in BORDER_FIELDS:
                del value[key]
            width, line, color = triples[0]
            if width == '0px' and line == 'none' and 'color' in value and _equal(color, value['color']):
                mask |= 2
            else:
                value['border'] = [width, line, color]
    if mask:
        value['$d'] = mask
    return value


def decode_style(style):
    value = copy.deepcopy(style)
    if not isinstance(value, dict):
        raise ValueError('Invalid encoded CSS')
    mask = value.pop('$d', 0)
    if type(mask) is not int or mask not in (0, 1, 2, 3):
        raise ValueError('Invalid CSS presence/default mask')
    if mask & 1:
        if 'backgroundImage' in value:
            raise ValueError('Conflicting background default')
        value['backgroundImage'] = 'none'
    if mask & 2:
        if 'color' not in value or 'border' in value or any(k in value for k in BORDER_FIELDS):
            raise ValueError('Conflicting border default')
        triple = ['0px', 'none', copy.deepcopy(value['color'])]
    elif isinstance(value.get('border'), list):
        triple = value.pop('border')
        if len(triple) != 3 or any(k in value for k in BORDER_FIELDS):
            raise ValueError('Invalid four-side border shorthand')
    else:
        triple = None
    if triple is not None:
        for side in SIDES:
            for kind, item in zip(('Width', 'Style', 'Color'), triple):
                value['border' + side + kind] = copy.deepcopy(item)
    return value


def _measurements(tasks):
    for tid, task in tasks.items():
        for index, state in enumerate(task.get('states', [])):
            for position, value in enumerate(state.get('measurements', [])):
                yield tid, index, state, position, value


def _overlap_consistent(left, right):
    if isinstance(left, dict) and isinstance(right, dict):
        return all(_overlap_consistent(left[key], right[key]) for key in left.keys() & right.keys())
    return _equal(left, right)


def _validate_observations(tasks):
    """Same sample+element can have different selected fields, never contrary values."""
    seen = {}
    for tid, _, state, _, observation in _measurements(tasks):
        member = observation.get('member')
        if not isinstance(member, str) or not member:
            raise ValueError('Observation needs a page element ID')
        declared = {m['member_id'] for m in tasks[tid].get('members', []) + tasks[tid].get('context', [])}
        if member not in declared:
            raise ValueError('Observation refers to an element outside the task roster')
        sample = state.get('sample_id')
        if sample is None:
            continue  # Missing identity disables cross-task fact sharing.
        identity = (sample, member)
        for previous in seen.get(identity, []):
            if not _overlap_consistent(previous, observation):
                raise ValueError('Conflicting facts for one sample and page element')
        seen.setdefault(identity, []).append(observation)


def encode_tasks(projected, *, stages=None):
    """Encode selected fields; stage switches are for offline attribution only.

    The runtime calls the default complete encoding. The decoder restores the
    exact projected JSON values, including absent fields and observation order.
    """
    stages = STAGES if stages is None else tuple(stages)
    if len(stages) != len(set(stages)) or any(stage not in STAGES for stage in stages):
        raise ValueError('Unknown or duplicate codec stage')
    _validate_observations(projected)
    tasks = copy.deepcopy(projected)
    output = {'tasks': tasks}
    if 'border_defaults' in stages:
        for _, _, _, _, observation in _measurements(tasks):
            if 'style' in observation:
                observation['style'] = encode_style(observation['style'])
    if 'style_sharing' in stages:
        styles = [o['style'] for _, _, _, _, o in _measurements(tasks) if 'style' in o]
        counts = Counter(_dump(style) for style in styles)
        pool, lookup = {}, {}
        for _, _, _, _, observation in _measurements(tasks):
            if 'style' not in observation:
                continue
            style = observation['style']; identity = _dump(style)
            if identity in lookup:
                observation['style'] = {'$style': lookup[identity]}
                continue
            sid = 's' + str(len(pool))
            reference = {'$style': sid}
            # Do not enlarge singleton/tiny styles just to populate a table.
            if counts[identity] * (len(identity) - len(_dump(reference))) <= len(identity) + len(sid) + 4:
                continue
            lookup[identity] = sid; pool[sid] = copy.deepcopy(style)
            observation['style'] = reference
        if pool:
            output['styles'] = pool
    if 'state_repeat' in stages:
        for task in tasks.values():
            previous = {}
            for index, state in enumerate(task.get('states', [])):
                counts = Counter(o['member'] for o in state.get('measurements', []))
                for position, observation in enumerate(state.get('measurements', [])):
                    member = observation['member']
                    prior = previous.get(member)
                    if counts[member] != 1:
                        previous.pop(member, None)
                        continue
                    if prior and _equal(prior[1], observation):
                        reference = {'member': member, 'same_as': prior[0]}
                        if len(_dump(reference)) < len(_dump(observation)):
                            state['measurements'][position] = reference
                    # Store the value, not the reference, and only compare with
                    # this member's immediately preceding observation.
                    previous[member] = (index, copy.deepcopy(observation))
    if 'fact_sharing' in stages:
        items = []
        for _, _, state, position, observation in _measurements(tasks):
            if state.get('sample_id') is None or 'same_as' in observation:
                continue
            identity = (state['sample_id'], observation['member'], _dump(observation))
            items.append((state, position, observation, identity))
        counts = Counter(item[3] for item in items)
        pool, lookup = {}, {}
        for state, position, observation, identity in items:
            if identity in lookup:
                state['measurements'][position] = {'$ref': lookup[identity]}
                continue
            fid = 'f' + str(len(pool)); reference = {'$ref': fid}; size = len(identity[2])
            if counts[identity] * (size - len(_dump(reference))) <= size + len(fid) + 4:
                continue
            lookup[identity] = fid; pool[fid] = copy.deepcopy(observation)
            state['measurements'][position] = reference
        if pool:
            output['facts'] = pool
    return output


def decode_tasks(bundle):
    tasks = copy.deepcopy(bundle['tasks'])
    styles, facts = bundle.get('styles', {}), bundle.get('facts', {})
    for task in tasks.values():
        states = task.get('states', [])
        for index, state in enumerate(states):
            observations = state.get('measurements', [])
            for position, original in enumerate(observations):
                observation = copy.deepcopy(original)
                if set(observation) == {'$ref'}:
                    observation = copy.deepcopy(facts[observation['$ref']])
                if 'same_as' in observation:
                    prior = observation['same_as']
                    if set(observation) != {'member', 'same_as'} or type(prior) is not int or not 0 <= prior < index:
                        raise ValueError('Invalid previous-state reference')
                    candidates = [m for m in states[prior].get('measurements', []) if m.get('member') == observation['member']]
                    if len(candidates) != 1:
                        raise ValueError('Previous state has no unique matching member')
                    observation = copy.deepcopy(candidates[0])
                elif 'style' in observation:
                    style = observation['style']
                    if isinstance(style, dict) and set(style) == {'$style'}:
                        style = styles[style['$style']]
                    observation['style'] = decode_style(style)
                observations[position] = observation
    return tasks


def stage_sizes(projected):
    """Exact wire-data character attribution; prompt/schema are counted by caller."""
    result = []
    for count in range(len(STAGES) + 1):
        encoded = encode_tasks(projected, stages=STAGES[:count])
        if not _equal(decode_tasks(encoded), projected):
            raise ValueError('Codec stage failed exact JSON roundtrip')
        size = len(_dump(encoded))
        result.append({'stage': 'projected' if count == 0 else STAGES[count - 1],
                       'characters': size, 'delta_characters': size - result[-1]['characters'] if result else 0})
    return result
