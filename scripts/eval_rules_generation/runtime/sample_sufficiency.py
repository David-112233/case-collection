"""Evidence timing admission; never a correctness or visual-sufficiency verdict.

Stable captures retain the existing route. Moving observations are admissible
only with a complete, explicit frozen-window protocol and measured intervals.
Merely calling an observation 'actual time' never certifies its temporal scope.
"""
from __future__ import annotations
import math


def _interval(value):
    if (not isinstance(value, (list, tuple)) or len(value) != 2
            or any(not isinstance(x, (int, float)) or isinstance(x, bool)
                   or not math.isfinite(x) for x in value)
            or value[0] < 0 or value[1] < value[0]):
        return None
    return tuple(value)


def sample_capture_review(sample):
    """Return an auditable timing admission result, independent of the Judge.

    timed_observation.declaration is copied by the collector from the frozen
    acquisition plan's state template. The packet already binds that plan hash.
    Both DOM and screenshot intervals must fit the declared window for *every*
    possible trigger instant in the measured input-action interval.
    """
    def gap(reason):
        return {'status': 'UNRESOLVED', 'reason': reason,
                'boundary': 'No inference of model failure or visual sufficiency.'}
    if sample.get('capture_status') != 'CAPTURED':
        return gap('Sample was not captured completely.')
    status = sample.get('stability', {}).get('status')
    if status == 'PASS':
        return {'status': 'STABILITY_VERIFIED', 'reason': 'Existing stable-snapshot contract.',
                'boundary': 'Judge must still validate every member/state and image.'}
    if status != 'OBSERVED_AT_ACTUAL_TIME':
        return gap('Neither a stable snapshot nor an explicit timed observation.')
    proof = sample.get('timed_observation')
    if not isinstance(proof, dict) or proof.get('contract_version') != 'timed-observation/1.0':
        return gap('Missing explicit timed-observation protocol.')
    if proof.get('clock') != 'driver_monotonic_ms':
        return gap('Unverified or mixed timing clocks.')
    state = proof.get('state')
    if not isinstance(state, str) or sample.get('state_templates') != [state]:
        return gap('Timed observation must certify exactly its declared state.')
    declaration = proof.get('declaration')
    if not isinstance(declaration, dict):
        return gap('Missing frozen timing declaration.')
    window = _interval(declaration.get('window_ms'))
    if not window or window[0] == window[1]:
        return gap('Invalid or empty declared sampling window.')
    origin = declaration.get('origin_action')
    if not isinstance(origin, str) or not origin:
        return gap('Missing declared input-action origin.')
    actions = sample.get('action_log', [])
    index = proof.get('trigger_action_index')
    if type(index) is not int or not isinstance(actions, list) or not 0 <= index < len(actions):
        return gap('Missing actual trigger action.')
    action = actions[index]
    if not isinstance(action, dict) or action.get('action') != origin:
        return gap('Trigger action differs from the declared action.')
    trigger = _interval(proof.get('trigger_interval_ms'))
    observed_trigger = _interval(action.get('observed_interval_ms'))
    dom = _interval(proof.get('dom_interval_ms'))
    image = _interval(proof.get('image_interval_ms'))
    if not trigger or trigger != observed_trigger or not dom or not image:
        return gap('Missing, malformed or inconsistent measured capture intervals.')
    # A second action of the same type after the referenced trigger cannot be
    # silently ignored; replay must carry the correct actual action identity.
    if any(a.get('action') == origin for a in actions[index+1:] if isinstance(a, dict)):
        return gap('A later input action supersedes the referenced trigger.')
    if dom[0] < trigger[1] or image[0] < dom[1]:
        return gap('DOM/image ordering relative to input is unverified.')
    lower = trigger[1] + window[0]
    upper = trigger[0] + window[1]
    if lower > upper or dom[0] < lower or dom[1] > upper or image[0] < lower or image[1] > upper:
        return gap('Actual DOM or screenshot acquisition exceeds the frozen time window.')
    maximum_delay = declaration.get('max_dom_image_delay_ms')
    if (not isinstance(maximum_delay, (int, float)) or isinstance(maximum_delay, bool)
            or not math.isfinite(maximum_delay) or maximum_delay < 0
            or image[1] - dom[0] > maximum_delay):
        return gap('DOM-to-image latency exceeds its explicit declaration.')
    return {'status': 'TIMING_VERIFIED', 'state': state,
            'dom_after_trigger_ms': [dom[0]-trigger[1], dom[1]-trigger[0]],
            'image_after_trigger_ms': [image[0]-trigger[1], image[1]-trigger[0]],
            'reason': 'Actual input, DOM and screenshot intervals fit the frozen timing window.',
            'boundary': 'Timing coverage only; no stable-state claim and no automatic PASS verdict.'}


def sample_capture_sufficient(sample):
    """Admission to Judge coverage checks; not the Judge's sufficiency verdict."""
    return sample_capture_review(sample)['status'] in {'STABILITY_VERIFIED', 'TIMING_VERIFIED'}
