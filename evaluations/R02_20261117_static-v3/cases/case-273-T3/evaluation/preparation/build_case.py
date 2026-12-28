"""Case-273 manual_v1: explicit preparation from source rules; never reads model HTML.

Same interface as the other R02 cases (whole-page document_surface target, one full-page image per static state,
program proofs before the Judge; the writing of the preparation files follows case-261). The capture plan is written
for case-273, a grid of nine chests that open when clicked:
- static states from render_baseline: 1280x900 for every static condition; 1920x1080, 375x667 and 1280x640 only for
  the conditions that name them (no scrolling, centring, size);
- interaction sequences at 1280x900 on isolated pages (case_actions.py finds the ground grid and the nine places in a
  screenshot): the nearest chest opened and closed; the nearest chest of the left column opened; the nine opened one
  by one from far to near; one click each on body, raised lid, lid and body; the moments right after a click;
  stillness; pointing; clicks on blank ground and background;
- 3x images of the nearest chest and of the nearest chest of the left column, closed and open, and an enlarged image
  of the whole scene with all nine open (detail_render.py).
Code that is the same for every case comes from scripts/case_tools/evaluation_common. Rules frozen 2026-12-28 by the
user's words; no model output exists yet.
"""
import hashlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT))
from scripts.eval_rules_generation.preparation.policy import read_json, save_json, preflight
from scripts.eval_rules_generation.preparation.multi_case.compat import compile_bundle
from scripts.eval_rules_generation.preparation.multi_case.run import build_binding, build_acquisition
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / 'scripts/case_tools/evaluation_common')]
import swiftshader_launch  # noqa: E402
swiftshader_launch.install()
import case_actions  # noqa: E402
case_actions.install()

OUT = Path(__file__).resolve().parent
CASE = OUT.parents[1]
ROUND = CASE.parents[1]
RT = CASE / 'evaluation/runtime'
ROUND_POLICY = ROUND / 'config/evaluation_policy_runtime.json'
# Cloud run (2026-12-28): the round policy with only policy_id, host platform and browser version set to the
# real cloud environment. On the round's own machine set CASE273_POLICY=round, then rebuild every stage and the release.
POLICY = ROUND_POLICY if os.environ.get('CASE273_POLICY') == 'round' else OUT / 'evaluation_policy_cloud.json'
MANUAL = CASE / 'rules_drafts/manual_v1/eval_rules.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
manual = read_json(MANUAL)
CASE_ID = 'case-273'

T = {'page': {'description': 'Entire page painting surface: a black page with a green three by three ground grid and nine treasure chests', 'cardinality': 'single'}}
B = {'page': {'kind': 'single', 'selector': 'body', 'semantic_parent': None,
              'role_projection': 'semantic_object', 'scope': 'Entire page painting surface'}}
RC = {'page': {'mode': 'document_surface'}}

VIEWPORTS = {k: (v['width'], v['height']) for k, v in manual['render_baseline']['viewports'].items() if isinstance(v, dict)}
assert VIEWPORTS == {'wide': (1280, 900), 'xwide': (1920, 1080), 'narrow': (375, 667), 'short': (1280, 640)}
states = {key: {'scenario': 'initial_' + key, 'phase': 'initial', 'iterate': 'none',
                'allow_supplemental_views': False} for key in VIEWPORTS}
scenarios = {'initial_' + key: {'driver': 'capture_initial', 'phases': ['initial'],
             'viewport': {'width': w, 'height': h}, 'targets': 'all_logical_targets',
             'capture_targets': ['page'],
             'restore': 'isolated page; scroll top, pointer outside, blur before capture; dispose afterwards'}
             for key, (w, h) in VIEWPORTS.items()}


def op(name):
    return {'action': 'press', 'value': 'case:' + name}


def shot(state, text):
    return {'action': 'capture', 'capture_states': [state], 'observation_label': text}


def wait(ms):
    return {'action': 'wait', 'ms': ms}


START = [op('leave')]
PLACES = ['farthest chest of the left column', 'farthest chest of the middle column', 'middle chest of the left column',
          'farthest chest of the right column', 'middle chest of the middle column', 'nearest chest of the left column',
          'middle chest of the right column', 'nearest chest of the middle column', 'nearest chest of the right column']   # case_scene.ORDER
NINE = START + [shot('dr_all_0', 'loaded, nothing clicked')]
for n, place in enumerate(PLACES, 1):
    NINE += [op('open_%d' % n), shot('dr_all_%d' % n, 'then one click on the ' + place)]
SEQUENCES = {
    'dr_near': START + [shot('dr_default', 'loaded, nothing clicked'), op('open_near'), shot('dr_near_open', '2 s after one click on the nearest chest, pointer moved away'),
                        op('close_near'), shot('dr_near_closed', '2 s after a second click on the same chest, pointer moved away')],
    'dr_left': START + [op('open_left'), shot('dr_left_open', 'page loaded again; 2 s after one click on the nearest chest of the left column, pointer moved away')],
    'dr_all': NINE,
    'dr_spots': START + [shot('dr_spot_0', 'loaded, nothing clicked'), op('spot_body'), shot('dr_spot_1', 'after a click on the body of the nearest chest'),
                         op('spot_raised'), shot('dr_spot_2', 'after a click on its raised lid'), op('spot_lid'), shot('dr_spot_3', 'after a click on its closed lid'),
                         op('spot_body'), shot('dr_spot_4', 'after a click on the body of the opened chest')],
    'dr_time': START + [shot('dr_t_default', 'loaded, nothing clicked'), op('find_near'), op('click_near_100ms'), shot('dr_t_open_0', 'about 0.1 s after the click that opens the nearest chest'),
                        wait(1400), shot('dr_t_open_1', 'about 1.5 s after that click'), op('click_near_100ms'), shot('dr_t_close_0', 'about 0.1 s after the click that closes it'),
                        wait(1400), shot('dr_t_close_1', 'about 1.5 s after that click')],
    'dr_still': START + [shot('dr_s_0', 'loaded, pointer away'), wait(2000), shot('dr_s_2', '2 s later'), op('open_near'), shot('dr_s_open_0', 'nearest chest opened, pointer away'),
                         wait(2000), shot('dr_s_open_2', '2 s later')],
    'dr_hover': START + [shot('dr_h_default', 'loaded, pointer in the page corner'), op('hover_body'), shot('dr_h_body', 'pointer on the body of the nearest chest, no click'),
                         op('hover_lid'), shot('dr_h_lid', 'pointer on its lid, no click')],
    'dr_blank': START + [shot('dr_b_default', 'loaded, nothing clicked'), op('click_ground'), shot('dr_b_ground', 'after a click on a blank spot of the ground'),
                         op('click_background'), shot('dr_b_background', 'after a click on the black background')],
}
SHOT_LABELS = {}
for scenario, steps in SEQUENCES.items():
    phases = [st for step in steps for st in step.get('capture_states', [])]
    SHOT_LABELS.update({step['capture_states'][0]: step['observation_label'] for step in steps if 'capture_states' in step})
    for st in phases:
        states[st] = {'scenario': scenario, 'phase': st, 'iterate': 'none', 'allow_supplemental_views': False}
    scenarios[scenario] = {'driver': 'action_sequence', 'phases': phases, 'viewport': {'width': 1280, 'height': 900},
                           'targets': 'all_logical_targets', 'capture_targets': ['page'], 'steps': steps,
                           'restore': 'isolated page; pointer outside; disposed afterwards'}
DOCUMENT_CONTEXT = {'enabled': True, 'scenarios': ['initial_' + key for key in VIEWPORTS],
                    'max_width_css_px': 4096, 'max_height_css_px': 16384,
                    'max_pixels': 16777216, 'max_png_bytes': 33554432}
STATE_TEXT = {k: '%dx%d' % v for k, v in VIEWPORTS.items()}
OPENED = ['dr_default', 'dr_near_open', 'dr_left_open']
RULE_STATES = {'clicked': OPENED, 'click_twice': ['dr_default', 'dr_near_open', 'dr_near_closed'],
               'click_sequence': ['dr_t_default', 'dr_t_open_0', 'dr_t_open_1', 'dr_t_close_0', 'dr_t_close_1'],
               'idle': ['dr_s_0', 'dr_s_2', 'dr_s_open_0', 'dr_s_open_2'], 'hover': ['dr_h_default', 'dr_h_body', 'dr_h_lid']}
ONE_BY_ONE = ['dr_all_%d' % n for n in range(10)]
# The rule states "click" and "click_all" stand for different clicks in different conditions.
CONDITION_STATES = {'DR-01.C1': ONE_BY_ONE, 'DR-01.C6': ONE_BY_ONE, 'DR-01.C2': ['dr_spot_%d' % n for n in range(5)],
                    'DR-03.C4': ['dr_all_0', 'dr_all_9'], 'DR-05.C3': ['dr_b_default', 'dr_b_ground', 'dr_b_background']}


def state_list(eid, condition):
    if eid in CONDITION_STATES:
        return list(CONDITION_STATES[eid])
    if condition['state'] in RULE_STATES:
        return list(RULE_STATES[condition['state']])
    if condition['state'] != 'default':
        raise ValueError('Unknown rule state: ' + condition['state'])
    return list(condition['sample_viewports'])


# Kept for the record only: the runtime sends the condition text and the state names, not the scope.
def scope_text(condition, st):
    if st[0].startswith('dr_'):
        where = 'the 1280x900 screenshots of real clicks, in this order: ' + '; '.join(SHOT_LABELS[s] for s in st)
    else:
        where = 'the page screenshot at ' + ', '.join(STATE_TEXT[s] for s in st)
    return (condition['check'] + ' Judge only this condition, on ' + where + ', and the enlarged images where attached.'
            ' Do not infer exact styles or thresholds from GT. Missing capture or ambiguous evidence => UNRESOLVED.')


declarations = []
for r in manual['static_requirements'] + manual['dynamic_requirements']:
    for c in r['mandatory_evidence']:
        st = state_list(r['id'] + '.' + c['id'], c)
        declarations.append({'requirement_id': r['id'], 'condition_id': c['id'],
            'targets': ['page'], 'assertions': [],
            'judge': {'predicate': 'api_judge', 'property': 'source_condition_visual', 'expected': c['check'],
                      'states': st, 'quantifier': 'single', 'scope': scope_text(c, st), 'mode': 'mandatory', 'targets': ['page']},
            'evidence_requirements': ['computed_styles', 'geometry', 'viewport_screenshot', 'target_crops', 'target_resolution_audit'],
            'coverage_note': 'Source user condition unchanged. Program proofs decide only certain pixel facts; otherwise the Judge route remains.'})

design = {'case_id': CASE_ID, 'manual_rules_path': 'rules_drafts/manual_v1/eval_rules.json',
    'input_sha256': sha(CASE / 'input.json'), 'manual_sha256': sha(MANUAL), 'gt_sha256': sha(CASE / 'ground_truth.html'),
    'logical_targets': T, 'bindings': B, 'declarations': declarations,
    'auxiliary_targets': [], 'reference_crop_targets': ['page'],
    'state_templates': states, 'scenarios': scenarios,
    'sampling': {'layout_stability': {'consecutive_equal_samples': 3, 'sample_spacing_ms': 50, 'timeout_ms': 5000},
        'context_margin_px': 16, 'auxiliary_context_targets_by_evidence': {},
        'sampling_gaps': ['Static states 1280x900, 1920x1080, 375x667 and 1280x640 (rules render_baseline); the last three only feed SR-01.C3 and SR-03.C2, C4, C5.',
                          'Each static state adds one full-page image; supplemental scroll views disabled to avoid duplicate images.',
                          'Enlarged images: nearest chest and nearest chest of the left column at 3x, closed and open; the whole scene with all nine open (detail_render.py).',
                          'Interactions: eight sequences on isolated pages (case_actions.py); a page without a ground grid is clicked where its drawn bodies are, so every state is captured.',
                          'Every Chromium launch adds the SwiftShader software-rendering flags (evaluation_common/swiftshader_launch.py).']},
    'runtime_adapters': {'collector': 'policy-aware v2; JS and permitted external resources enabled', 'no_model_selectors': True},
    'design_notes': ['70 mandatory (48 static + 22 dynamic; score_modules M1 0.5 / M2 2.0 / M3 7.5 set by the user 2026-12-28; module scoring is applied at adjudication); whole-page target only.',
                     'Resource/environment gaps remain UNRESOLVED.']}
assert len(declarations) == 70


def ab(browser=True):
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
        'font_source': 'the page has no text; no font is required',
        'state_requirements': design['design_notes'], 'dependency_policy_version': 'model-dependency-fail/1.0',
        'formal_final_score': None}
    save_json(OUT / 'evaluation_config.json', config)
    bundle = compile_bundle(CASE, OUT / 'evidence_spec.json', OUT / 'evaluation_config.json', POLICY)
    save_json(OUT / 'compiled_eval_rules.json', bundle)
    if browser:
        save_json(OUT / 'environment_check.json', preflight(policy, config))
    save_json(RT / 'runtime_config.json', {'contract_version': 'runtime-case-config/1.0', 'case_id': CASE_ID,
        'gate_runtime': {'allowed_resource_urls': [], 'allowed_local_resources': [], 'forbidden_rules': [],
                         'css_in_head_required': True}, 'max_collection_attempts': 1, 'dependency_bindings': [],
        'enable_api_identity_fallback': False, 'gt_reference_diagnostic': True,
        'document_context': DOCUMENT_CONTEXT,
        'condition_transform_path': (OUT / 'case_program_proofs.py').relative_to(ROOT).as_posix(),
        'execution_support_paths': [(OUT / name).relative_to(ROOT).as_posix() for name in
                                    ('run_paid_evaluation.py', 'case_page_facts.py', 'light_content_zoom.py', 'detail_render.py',
                                     'case_actions.py', 'case_scene.py')] +
                                   ['scripts/case_tools/evaluation_common/' + name for name in
                                    ('swiftshader_launch.py', 'judge_notes.py', 'visible_page.py')] +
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
    elif stage == 'offline':        # everything of stage ab except the environment check, which starts a browser
        ab(browser=False)
    elif stage == 'c':
        print(build_binding(OUT))
    elif stage == 'd':
        print('conditions', len(build_acquisition(OUT)['conditions']))
