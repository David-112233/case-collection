"""Case-253 manual_v1: explicit preparation from source rules; never reads model HTML.

Copied from case-243 (itself from case-236/230): whole-page document_surface target, one full-document
image per static state plus a case-local 2x zoom of the keypad region, program proofs before the Judge.
Case-253 differences: three static capture states from render_baseline (desktop 1280x800 for every static
condition; xwide 1920x1080 and narrow 375x667 only for SR-01.C4/C6/C7/C8); one action_sequence for the key
feedback (DR-01): default, each listed key held, release, two keys held together, a letter key held; one
action_sequence for DR-02 (load, idle 2 s, hover, click). Key holds use the case-local key_actions.py
(keyboard.down/up; keypad 5 with NumLock on). Every Chromium launch adds the SwiftShader flags
(swiftshader_launch.py). Rules frozen 2026-12-22 by the user's words before generation.
"""
import os
import sys
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT))
from scripts.eval_rules_generation.preparation.policy import read_json, save_json, preflight
from scripts.eval_rules_generation.preparation.multi_case.compat import compile_bundle
from scripts.eval_rules_generation.preparation.multi_case.run import build_binding, build_acquisition
sys.path.insert(0, str(Path(__file__).resolve().parent))
import swiftshader_launch  # noqa: E402
swiftshader_launch.install()
import key_actions  # noqa: E402
key_actions.install()

OUT = Path(__file__).resolve().parent
CASE = OUT.parents[1]
ROUND = CASE.parents[1]
RT = CASE / 'evaluation/runtime'
ROUND_POLICY = ROUND / 'config/evaluation_policy_runtime.json'
# Cloud run (2026-12-22): the round policy with only policy_id, host platform and browser version set to the
# real cloud environment (evaluation_policy_cloud.json, cloud_environment_record). On the round's own machine
# set CASE253_POLICY=round to use ROUND_POLICY unchanged, then rebuild every stage and the release.
POLICY = ROUND_POLICY if os.environ.get('CASE253_POLICY') == 'round' else OUT / 'evaluation_policy_cloud.json'
MANUAL = CASE / 'rules_drafts/manual_v1/eval_rules.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
manual = read_json(MANUAL)
CASE_ID = 'case-253'

T = {'page': {'description': 'Entire page painting surface: one isometric 3D numeric keypad (tray with 13 keycaps) on a pale grey-blue background', 'cardinality': 'single'}}
B = {'page': {'kind': 'single', 'selector': 'body', 'semantic_parent': None,
              'role_projection': 'semantic_object', 'scope': 'Entire page painting surface'}}
RC = {'page': {'mode': 'document_surface'}}

VIEWPORTS = {'desktop': (1280, 800), 'xwide': (1920, 1080), 'narrow': (375, 667)}
RULE_VIEWPORT = {'wide': 'desktop', 'xwide': 'xwide', 'narrow': 'narrow'}
STATES_BY_VIEWPORT = {'desktop': ['desktop'], 'xwide': ['xwide'], 'narrow': ['narrow']}
states = {key: {'scenario': 'initial_' + key, 'phase': 'initial', 'iterate': 'none',
                'allow_supplemental_views': False} for key in VIEWPORTS}
scenarios = {'initial_' + key: {'driver': 'capture_initial', 'phases': ['initial'],
             'viewport': {'width': w, 'height': h}, 'targets': 'all_logical_targets',
             'capture_targets': ['page'],
             'restore': 'isolated page; scroll top, pointer outside, blur before capture; dispose afterwards'}
             for key, (w, h) in VIEWPORTS.items()}

# DR-01 key feedback: one action sequence at 1280x800; held states are captured while the key is still down.
HOLDS = [('5', 'key_hold_5', 'main-row 5 held'), ('0', 'key_hold_0', 'main-row 0 held'),
         ('.', 'key_hold_dot', 'main-row . held'), ('+', 'key_hold_plus', 'main-row + held'),
         ('-', 'key_hold_minus', 'main-row - held'), ('NumLock5', 'key_hold_np5', 'keypad 5 held (NumLock on)')]
KEY_STATES = ['key_default'] + [s for _, s, _ in HOLDS] + ['key_released', 'key_hold_5_plus', 'key_hold_a']
steps = [{'action': 'pointer_outside'}, {'action': 'capture', 'capture_states': ['key_default'], 'observation_label': 'loaded, no key held'}]
for key_name, state, label in HOLDS:
    steps += [{'action': 'press', 'value': 'keydown:' + key_name}, {'action': 'wait', 'ms': 300},
              {'action': 'capture', 'capture_states': [state], 'observation_label': label},
              {'action': 'press', 'value': 'keyup:' + key_name}, {'action': 'wait', 'ms': 300}]
steps += [{'action': 'capture', 'capture_states': ['key_released'], 'observation_label': 'all keys released'},
          {'action': 'press', 'value': 'keydown:5'}, {'action': 'press', 'value': 'keydown:+'}, {'action': 'wait', 'ms': 300},
          {'action': 'capture', 'capture_states': ['key_hold_5_plus'], 'observation_label': '5 and + held together'},
          {'action': 'press', 'value': 'keyup:+'}, {'action': 'press', 'value': 'keyup:5'}, {'action': 'wait', 'ms': 300},
          {'action': 'press', 'value': 'keydown:a'}, {'action': 'wait', 'ms': 300},
          {'action': 'capture', 'capture_states': ['key_hold_a'], 'observation_label': 'letter A held'},
          {'action': 'press', 'value': 'keyup:a'}]
for st in KEY_STATES:
    states[st] = {'scenario': 'dr_keys', 'phase': st, 'iterate': 'none', 'allow_supplemental_views': False}
scenarios['dr_keys'] = {'driver': 'action_sequence', 'phases': KEY_STATES, 'viewport': {'width': 1280, 'height': 800},
    'targets': 'all_logical_targets', 'capture_targets': ['page'], 'steps': steps,
    'restore': 'isolated page; every held key released; pointer outside; disposed afterwards'}

# DR-02 still page: load, idle 2 s, hover on the keypad centre, click it, pointer outside.
DR_STATES = ['dr_still_0', 'dr_still_2s', 'dr_hover', 'dr_after_click']
for st in DR_STATES:
    states[st] = {'scenario': 'dr_still', 'phase': st, 'iterate': 'none', 'allow_supplemental_views': False}
CENTRE = {'x_fraction': 0.5, 'y_fraction': 0.5}
scenarios['dr_still'] = {
    'driver': 'action_sequence', 'phases': DR_STATES, 'viewport': {'width': 1280, 'height': 800},
    'targets': 'all_logical_targets', 'capture_targets': ['page'],
    'steps': [
        {'action': 'pointer_outside'},
        {'action': 'capture', 'capture_states': ['dr_still_0'], 'observation_label': 'loaded, pointer outside'},
        {'action': 'wait', 'ms': 2000},
        {'action': 'capture', 'capture_states': ['dr_still_2s'], 'observation_label': 'after 2 s idle'},
        {'action': 'hover', 'target': 'page', 'member_index': 0, 'position': CENTRE},
        {'action': 'wait', 'ms': 300},
        {'action': 'capture', 'capture_states': ['dr_hover'], 'observation_label': 'pointer on the page centre (keypad)'},
        {'action': 'click', 'target': 'page', 'member_index': 0, 'position': CENTRE},
        {'action': 'pointer_outside'}, {'action': 'wait', 'ms': 300},
        {'action': 'capture', 'capture_states': ['dr_after_click'], 'observation_label': 'after a click on the page centre, pointer outside'}],
    'restore': 'isolated page; pointer outside; disposed afterwards'}
DOCUMENT_CONTEXT = {'enabled': True, 'scenarios': ['initial_' + key for key in VIEWPORTS],
                    'max_width_css_px': 4096, 'max_height_css_px': 16384,
                    'max_pixels': 16777216, 'max_png_bytes': 33554432}
STATE_TEXT = {'desktop': 'desktop (1280x800)', 'xwide': 'wide (1920x1080)', 'narrow': 'narrow (375x667)'}
RULE_STATES = {
    'key_hold': ['key_default'] + [s for _, s, _ in HOLDS] + ['key_released'],
    'key_hold_long': ['key_default', 'key_hold_5', 'key_hold_5_plus'],
    'key_hold_fast': ['key_default', 'key_hold_5', 'key_released'],
    'key_other': ['key_default', 'key_hold_a'],
    'idle': ['dr_still_0', 'dr_still_2s'],
    'hover_click': ['dr_still_2s', 'dr_hover', 'dr_after_click'],
}
KEY_TEXT = ('desktop (1280x800) screenshots of the key sequence: no key held; then, each taken while the key is still held down, '
            'main-row 5, 0, ., +, -, and keypad 5 (NumLock on); after every key is released; 5 and + held together; letter A held')


def state_list(condition):
    if condition['state'] in RULE_STATES:
        return list(RULE_STATES[condition['state']])
    if condition['state'] != 'default':
        raise ValueError('Unknown rule state: ' + condition['state'])
    return [s for v in condition['sample_viewports'] for s in STATES_BY_VIEWPORT[RULE_VIEWPORT[v]]]


def scope_text(condition, st):
    if st[0].startswith('key_'):
        where = 'the ' + KEY_TEXT + ' (only the states attached to this request)'
    elif st[0].startswith('dr_'):
        where = 'the desktop screenshots taken on load, after 2 s idle, with the pointer on the keypad and after a click (only the states attached)'
    else:
        where = ('the full-page screenshot of the ' + ', '.join(STATE_TEXT[s] for s in st)
                 + (' states' if len(st) > 1 else ' state') + ' and its 2x zoom of the keypad region')
    return (condition['check'] + ' Judge only this condition, on ' + where + '.'
            ' Front/back/left/right of the keypad are the keypad own directions (the 0 row is the front); page directions are said as page directions.'
            ' Do not infer exact styles or thresholds from GT. Missing capture or ambiguous evidence => UNRESOLVED.')


declarations = []
for r in manual['static_requirements'] + manual['dynamic_requirements']:
    for c in r['mandatory_evidence']:
        st = state_list(c)
        declarations.append({'requirement_id': r['id'], 'condition_id': c['id'],
            'targets': ['page'], 'assertions': [],
            'judge': {'predicate': 'api_judge', 'property': 'source_condition_visual', 'expected': c['check'],
                      'states': st, 'quantifier': 'single', 'scope': scope_text(c, st), 'mode': 'mandatory', 'targets': ['page']},
            'evidence_requirements': ['computed_styles', 'geometry', 'viewport_screenshot', 'target_crops', 'target_resolution_audit'],
            'coverage_note': 'Source user condition unchanged. Program proofs decide only certain pixel/geometry facts; otherwise the Judge route remains.'})

design = {'case_id': CASE_ID, 'manual_rules_path': 'rules_drafts/manual_v1/eval_rules.json',
    'input_sha256': sha(CASE / 'input.json'), 'manual_sha256': sha(MANUAL), 'gt_sha256': sha(CASE / 'ground_truth.html'),
    'logical_targets': T, 'bindings': B, 'declarations': declarations,
    'auxiliary_targets': [], 'reference_crop_targets': ['page'],
    'state_templates': states, 'scenarios': scenarios,
    'sampling': {'layout_stability': {'consecutive_equal_samples': 3, 'sample_spacing_ms': 50, 'timeout_ms': 5000},
        'context_margin_px': 16, 'auxiliary_context_targets_by_evidence': {},
        'sampling_gaps': ['Static states 1280x800, 1920x1080 and 375x667 (rules render_baseline); 1920x1080 and 375x667 only feed SR-01.C4/C6/C7/C8.',
                          'Each static state adds one full-document image plus one 2x zoom of the keypad region; supplemental scroll views disabled to avoid duplicate images.',
                          'DR-01: one key sequence at 1280x800, held states captured while the key is down (key_actions.py); timing (no transition, hold persistence) is measured by the program probe.',
                          'DR-02: load, 2 s idle, hover and click on the page centre.',
                          'Every Chromium launch adds the SwiftShader software-rendering flags (swiftshader_launch.py).']},
    'runtime_adapters': {'collector': 'policy-aware v2; JS and permitted external resources enabled', 'no_model_selectors': True},
    'design_notes': ['80 mandatory (70 static + 10 dynamic; score_modules M1 0.5 / M2 0.5 / M3 9 set by the user 2026-12-22; module scoring is applied at adjudication); whole-page target only.',
                     'Resource/environment gaps remain UNRESOLVED.']}


def ab():
    save_json(OUT / 'case_declarations.json', design)
    spec = {k: design[k] for k in ['case_id', 'input_sha256', 'manual_sha256', 'logical_targets', 'declarations']}
    spec['contract_version'] = 'evidence-declaration/1.0'
    save_json(OUT / 'evidence_spec.json', spec)
    policy = read_json(POLICY)
    config = {'contract_version': 'case-preparation-config/1.0', 'case_id': CASE_ID,
        'policy_id': policy['policy_id'], 'policy_path': POLICY.relative_to(ROOT).as_posix(),
        'output_contract_path': (ROUND / 'config/output_contract.json').relative_to(ROOT).as_posix(),
        'manual_rules_path': design['manual_rules_path'], 'auxiliary_targets': [],
        'baseline_font_files': [], 'individual_tolerances': {},
        'font_source': 'input names BioRhyme bold for the keycap characters (Google Fonts stylesheet, allowed by output contract v2); loading failure is an environment gap (UNRESOLVED)',
        'state_requirements': design['design_notes'], 'dependency_policy_version': 'model-dependency-fail/1.0',
        'formal_final_score': None}
    save_json(OUT / 'evaluation_config.json', config)
    bundle = compile_bundle(CASE, OUT / 'evidence_spec.json', OUT / 'evaluation_config.json', POLICY)
    save_json(OUT / 'compiled_eval_rules.json', bundle)
    save_json(OUT / 'environment_check.json', preflight(policy, config))
    save_json(RT / 'runtime_config.json', {'contract_version': 'runtime-case-config/1.0', 'case_id': CASE_ID,
        'gate_runtime': {'allowed_resource_urls': [], 'allowed_local_resources': [], 'forbidden_rules': [],
                         'css_in_head_required': True}, 'max_collection_attempts': 1, 'dependency_bindings': [],
        'enable_api_identity_fallback': False, 'gt_reference_diagnostic': True,
        'document_context': DOCUMENT_CONTEXT,
        'condition_transform_path': (OUT / 'case_program_proofs.py').relative_to(ROOT).as_posix(),
        'execution_support_paths': [(OUT / name).relative_to(ROOT).as_posix() for name in
                                    ('run_paid_evaluation.py', 'case_page_facts.py', 'light_content_zoom.py', 'swiftshader_launch.py', 'key_actions.py')] +
                                   [(ROUND / 'config/evaluation_policy.json').relative_to(ROOT).as_posix(),
                                    'scripts/eval_rules_generation/runtime/semantic_policy_compatibility.py'],
        'supplemental_facts': {'enabled': False}})
    save_json(RT / 'resolver_config.json', {'contract_version': 'runtime-resolver-config/1.0', 'case_id': CASE_ID,
        'targets': RC, 'maximum_cost': .5, 'ambiguity_epsilon': 1e-6})
    save_json(RT / 'dependency_plan.json', {'contract_version': 'runtime-dependency-plan/1.0', 'case_id': CASE_ID,
        'bindings': [], 'boundary': 'Whole-page target only; member-existence dependencies (manual_v1 dependency_policy) are applied by the Judge per Evidence, never as automatic propagation from missing locators.'})
    print(bundle['coverage'])


if __name__ == '__main__':
    stage = sys.argv[1] if len(sys.argv) > 1 else 'ab'
    if stage == 'ab':
        ab()
    elif stage == 'c':
        print(build_binding(OUT))
    elif stage == 'd':
        print('conditions', len(build_acquisition(OUT)['conditions']))
