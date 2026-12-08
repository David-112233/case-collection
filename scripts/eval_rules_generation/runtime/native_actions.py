"""Native select sampling with typed, per-choice action gaps.

The driver reads every actual option and every frozen source-choice branch.
An action timeout never becomes a model failure. A disabled fact is obtained
from browser :disabled on an independently resolved SELECT/OPTION. Existing
selected states remain observable even when further interaction is disabled.
"""
from __future__ import annotations

from typing import Any

from ..preparation.acquisition_rehearsal import popup_pixel_signal


OBSERVE = r"""(el, probes) => {
 const all=[...el.options];
 const identity=o=>{
   const matches=probes.filter(p=>{const found=document.querySelectorAll(p.selector);return found.length===1&&found[0]===o;});
   return matches.length===1?matches[0].candidate_id:null;
 };
 return {tag:el.tagName.toLowerCase(),effective_disabled:el.matches(':disabled'),
   selected_index:el.selectedIndex,selected_text:el.selectedOptions[0]?.textContent ?? null,
   options:all.map((o,index)=>({index,candidate_id:identity(o),text:o.textContent,
      value:o.value,effective_disabled:o.matches(':disabled'),own_disabled:o.disabled,
      optgroup_disabled:!!o.closest('optgroup')?.disabled,hidden:o.hidden,
      display:getComputedStyle(o).display,visibility:getComputedStyle(o).visibility}))};
}"""


def run_selection(rec: Any, name: str) -> dict:
    """Recorder-compatible replacement for select_each_source_choice_and_close."""
    scenario = rec.plan['scenarios'][name]
    if scenario.get('driver') != 'select_each_source_choice_and_close':
        raise ValueError('native selection driver requires its explicit scenario')
    templates = [key for key, state in rec.plan['state_templates'].items() if state['scenario'] == name]
    control_key = scenario['control']
    target = rec.certificate['targets'][control_key]
    if target.get('status') != 'RESOLVED' or target.get('scope_complete') is not True or len(target.get('members', [])) != 1:
        raise ValueError('native select control identity is unresolved')
    control_id = target['members'][0]['candidate_id']
    option_key = scenario.get('options', control_key + '.options')
    option_scope = rec.certificate['targets'].get(option_key, {})
    probes = option_scope.get('members', [])
    control = rec.unique_control(control_key)
    keys = list(dict.fromkeys(scenario['targets'] + ([option_key] if option_key in rec.certificate['targets'] else [])))
    rec.clean()
    initial = control.evaluate(OBSERVE, probes)
    branches, action_gaps = [], []
    outcome = {'scenario': name, 'restore': 'UNRESOLVED', 'selection_branches': branches,
               'action_gaps': action_gaps, 'choice_action_gaps': action_gaps,
               'driver_contract': 'native-source-choice-actions/1.0'}
    try:
        for index, choice in enumerate(scenario['source_choices']):
            attempt_id = f'{name}:choice:{index}'
            rec.clean()
            before = control.evaluate(OBSERVE, probes)
            rec.action('native_selection_precondition', source_choice=choice, attempt_id=attempt_id)
            # This is an observation of a precondition, not a successfully
            # reached category-selected state. Empty template list is explicit.
            captured, _ = rec.record([], keys, {'source_choice': choice, 'attempt_id': attempt_id, 'phase': 'precondition'})
            captured['native_action_observation'] = before
            base = {'source_choice': choice, 'branch_id': choice, 'attempt_id': attempt_id,
                    'control_target': control_key, 'control_candidate_id': control_id,
                    'before_sample_id': captured['sample_id'], 'state_sample_ids': [],
                    'status': 'UNRESOLVED', 'gap_ids': []}
            branches.append(base)
            matches = [o for o in before['options'] if o['text'] == choice]
            actual_ids = [o['candidate_id'] for o in before['options']]
            identity_complete = (option_scope.get('status') == 'RESOLVED' and option_scope.get('scope_complete') is True
                and len(actual_ids) == len(probes) and all(actual_ids) and len(set(actual_ids)) == len(actual_ids)
                and set(actual_ids) == {p['candidate_id'] for p in probes})

            def gap(kind: str, reason: str, option: dict | None = None) -> dict:
                item = {'gap_id': attempt_id + ':gap:' + str(len(base['gap_ids'])),
                        'type': kind, 'reason': reason, 'source_choice': choice, 'branch_id': choice,
                        'attempt_id': attempt_id, 'control_candidate_id': control_id,
                        'control_target': control_key, 'before_sample_id': captured['sample_id'],
                        'identity_complete': identity_complete,
                        'evidence_refs': ['sample:' + captured['sample_id']],
                        'observed_control_disabled': before['effective_disabled']}
                if option:
                    item.update(option_candidate_id=option['candidate_id'], option_index=option['index'],
                                observed_option_disabled=option['effective_disabled'], option_text=option['text'])
                base['gap_ids'].append(item['gap_id'])
                action_gaps.append(item)
                return item

            if not identity_complete or len(matches) != 1:
                gap('OPTION_IDENTITY_UNRESOLVED', 'Actual option identity/choice is missing or ambiguous; no absence inference.')
                continue
            option = matches[0]
            base.update(option_candidate_id=option['candidate_id'], option_index=option['index'])
            disabled = before['effective_disabled'] is True or option['effective_disabled'] is True
            if disabled:
                kind = 'NATIVE_CONTROL_EFFECTIVELY_DISABLED' if before['effective_disabled'] is True else 'NATIVE_OPTION_EFFECTIVELY_DISABLED'
                record = gap(kind, 'Browser native disabled semantics prevent changing selection to this option.', option)
                record['blocks_requested_state'] = before['selected_index'] != option['index']
                if record['blocks_requested_state']:
                    base['status'] = 'MODEL_ACTION_BLOCKED'
                    continue
                # A disabled control cannot be interacted with, but a state
                # already present can still supply independent visual evidence.
                rec.action('observe_existing_closed_selection', source_choice=choice, actual_index=option['index'],
                           attempt_id=attempt_id, selection_action_performed=False)
                selected, _ = rec.record(templates, scenario['targets'], {'source_choice': choice,
                    'actual_option_index': option['index'], 'attempt_id': attempt_id})
                base.update(status='OBSERVED_EXISTING_STATE', state_sample_ids=[selected['sample_id']])
                selected['native_selection'] = {'source_choice': choice, 'confirmed': True,
                    'selection_action_performed': False, 'existing_state_retained': True, 'attempt_id': attempt_id}
                continue
            if option['hidden'] or option['display'] == 'none' or option['visibility'] in {'hidden', 'collapse'}:
                gap('OPTION_PRESENTATION_UNSUPPORTED', 'Hidden native option requires a separate presentation/action policy.', option)
                continue
            try:
                control.select_option(index=option['index'], timeout=2000)
                rec.clean()
                after = control.evaluate(OBSERVE, probes)
                if after['selected_index'] != option['index'] or after['selected_text'] != choice:
                    gap('SELECTION_RESULT_UNCONFIRMED', 'Requested selected state was not confirmed; no model-cause assumption.', option)
                    continue
                rec.action('native_select_and_close', source_choice=choice, actual_index=option['index'],
                           attempt_id=attempt_id, selection_action_performed=True)
                selected, _ = rec.record(templates, scenario['targets'], {'source_choice': choice,
                    'actual_option_index': option['index'], 'attempt_id': attempt_id})
                selected['native_selection'] = {'source_choice': choice, 'confirmed': True,
                    'selection_action_performed': True, 'attempt_id': attempt_id}
                base.update(status='CAPTURED', state_sample_ids=[selected['sample_id']])
            except Exception as exc:
                gap('EVALUATOR_ACTION_OR_CAPTURE_FAILED', 'Action/capture failed: ' + type(exc).__name__ + '; cause not assigned to model.', option)
    finally:
        try:
            now = control.evaluate(OBSERVE, probes)
            if now['selected_index'] != initial['selected_index']:
                original = next((o for o in now['options'] if o['index'] == initial['selected_index']), None)
                if original is not None and not now['effective_disabled'] and not original['effective_disabled']:
                    control.select_option(index=initial['selected_index'], timeout=2000)
            rec.clean()
            outcome['restore'] = 'PASS' if control.evaluate('el=>el.selectedIndex') == initial['selected_index'] else 'UNRESOLVED'
        except Exception as exc:
            outcome['restore_error'] = type(exc).__name__
    return outcome


def run_popup(rec: Any, name: str) -> dict:
    """Capture each actual option's popup attempt without aborting its peers.

    A disabled option cannot be selected, but its enabled parent SELECT can
    still open a real menu. Such a capture records the actual committed index,
    the disabled requested option, and NOT_JUDGED visual coverage separately.
    A disabled SELECT gets a factual precondition sample, never a fake expanded
    state. Errors are isolated to the current actual option.
    """
    scenario = rec.plan['scenarios'][name]
    if scenario.get('driver') != 'open_dropdown_and_walk_actual_options':
        raise ValueError('native popup driver requires its explicit scenario')
    control_key, option_key = scenario['control'], scenario['options']
    control_scope = rec.certificate['targets'][control_key]
    option_scope = rec.certificate['targets'][option_key]
    if (control_scope.get('status') != 'RESOLVED' or control_scope.get('scope_complete') is not True
            or len(control_scope.get('members', [])) != 1):
        raise ValueError('native popup control identity is unresolved')
    control_id = control_scope['members'][0]['candidate_id']
    probes = option_scope.get('members', [])
    control = rec.unique_control(control_key)
    templates = [key for key, state in rec.plan['state_templates'].items() if state['scenario'] == name]
    keys = scenario['capture_targets']
    rec.clean()
    initial = control.evaluate(OBSERVE, probes)
    branches, gaps, probe_failures = [], [], []
    outcome = {'scenario': name, 'driver_contract': 'native-actual-option-popup/1.0', 'restore': 'UNRESOLVED',
               'actual_options': len(initial['options']), 'popup_branches': branches,
               'action_gaps': gaps, 'popup_probe_failures': probe_failures}
    try:
        for initial_option in initial['options']:
            index = initial_option['index']
            attempt_id = f'{name}:actual-option:{index}'
            branch = {'actual_option_index': index, 'attempt_id': attempt_id,
                      'option_candidate_id': initial_option['candidate_id'], 'control_candidate_id': control_id,
                      'status': 'UNRESOLVED', 'before_sample_id': None, 'popup_sample_id': None, 'gap_ids': []}
            branches.append(branch)

            def gap(kind, reason, observed=None):
                entry = {'gap_id': attempt_id + ':gap:' + str(len(branch['gap_ids'])), 'type': kind,
                         'reason': reason, 'attempt_id': attempt_id, 'actual_option_index': index,
                         'control_candidate_id': control_id, 'option_candidate_id': initial_option['candidate_id'],
                         'before_sample_id': branch['before_sample_id'],
                         'evidence_refs': ['sample:' + branch['before_sample_id']] if branch['before_sample_id'] else []}
                if observed is not None:
                    entry['observed'] = observed
                branch['gap_ids'].append(entry['gap_id'])
                gaps.append(entry)
                return entry

            try:
                rec.clean()
                before = control.evaluate(OBSERVE, probes)
                rec.action('native_popup_precondition', requested_actual_index=index, attempt_id=attempt_id)
                precondition, _ = rec.record([], keys, {'actual_option_index': index, 'attempt_id': attempt_id, 'phase': 'precondition'})
                precondition['native_action_observation'] = before
                branch['before_sample_id'] = precondition['sample_id']
                matches = [o for o in before['options'] if o['index'] == index and o['candidate_id'] == initial_option['candidate_id']]
                ids = [o.get('candidate_id') for o in before['options']]
                identity_complete = (option_scope.get('status') == 'RESOLVED' and option_scope.get('scope_complete') is True
                    and len(ids) == len(probes) and all(ids) and len(set(ids)) == len(ids)
                    and set(ids) == {p['candidate_id'] for p in probes})
                if not identity_complete or len(matches) != 1:
                    gap('OPTION_IDENTITY_UNRESOLVED', 'Actual option identity changed or was not uniquely certified.')
                    continue
                option = matches[0]
                if before['effective_disabled']:
                    gap('NATIVE_CONTROL_EFFECTIVELY_DISABLED', 'Browser confirms the parent SELECT cannot open.',
                        {'control_effective_disabled': True, 'committed_index': before['selected_index']})
                    branch['status'] = 'MODEL_ACTION_BLOCKED'
                    continue
                selection_performed = False
                if option['effective_disabled']:
                    gap('NATIVE_OPTION_EFFECTIVELY_DISABLED', 'Requested option cannot be committed; its parent menu will still be observed.',
                        {'option_effective_disabled': True, 'committed_index': before['selected_index']})
                elif option['hidden'] or option['display'] == 'none' or option['visibility'] in {'hidden', 'collapse'}:
                    gap('OPTION_PRESENTATION_UNSUPPORTED', 'Hidden option presentation requires independent judgment; no forced selection.')
                else:
                    control.select_option(index=index, timeout=2000)
                    selection_performed = True
                control.click(timeout=2000)
                committed = control.evaluate('el=>el.selectedIndex')
                rec.action('native_popup_open', requested_actual_index=index, observed_selected_index=committed,
                           requested_option_disabled=option['effective_disabled'], selection_action_performed=selection_performed,
                           attempt_id=attempt_id)
                captured, opened = rec.record(templates, keys, {'actual_option_index': index,
                    'observed_selected_index': committed, 'attempt_id': attempt_id})
                branch['popup_sample_id'] = captured['sample_id']
                rec.page.keyboard.press('Escape')
                closed = rec.page.screenshot(scale='css')
                asset_id = rec.asset(closed, captured['sample_id'] + '-popup-closed.png',
                                     'popup_closed_comparator', sample_id=captured['sample_id'])
                captured['asset_ids'].append(asset_id)
                box = captured['snapshot']['targets'][control_key][0]['owner_box_viewport']
                signal = popup_pixel_signal(opened, closed, box['y'] + box['height'])
                captured['native_popup'] = {'pixel_signal': signal, 'coverage_status': 'NOT_JUDGED',
                    'selected_index_confirmed': committed == index, 'observed_selected_index': committed,
                    'requested_actual_index': index, 'requested_option_disabled': option['effective_disabled'],
                    'selection_action_performed': selection_performed, 'before_sample_id': precondition['sample_id'],
                    'observation_boundary': 'A real popup screenshot does not prove every option is visible; committed selection and disabled state remain separate facts.'}
                if not signal['detected'] or (selection_performed and committed != index):
                    captured['capture_status'] = 'INCOMPLETE'
                    detail = {'index': index, 'pixel_signal': signal, 'actual_index': committed}
                    probe_failures.append(detail)
                    gap('POPUP_OR_COMMITTED_STATE_UNCONFIRMED', 'Popup pixels/committed state were not confirmed; evaluator cause unresolved.', detail)
                else:
                    branch['status'] = 'POPUP_CAPTURED_SELECTION_BLOCKED' if option['effective_disabled'] else 'CAPTURED'
            except Exception as exc:
                gap('EVALUATOR_ACTION_OR_CAPTURE_FAILED', 'Isolated popup attempt failed: ' + type(exc).__name__ + '; later actual options continue.')
            finally:
                try:
                    rec.clean()
                except Exception as exc:
                    gap('EVALUATOR_POPUP_CLOSE_FAILED', 'Popup cleanup failed: ' + type(exc).__name__ + '; no model failure assigned.')
    finally:
        try:
            now = control.evaluate(OBSERVE, probes)
            if now['selected_index'] != initial['selected_index']:
                original = next((o for o in now['options'] if o['index'] == initial['selected_index']), None)
                if original is not None and not now['effective_disabled'] and not original['effective_disabled']:
                    control.select_option(index=initial['selected_index'], timeout=2000)
            rec.clean()
            outcome['restore'] = 'PASS' if control.evaluate('el=>el.selectedIndex') == initial['selected_index'] else 'UNRESOLVED'
        except Exception as exc:
            outcome['restore_error'] = type(exc).__name__
    return outcome
