"""Case-267 manual_v1: explicit preparation from the frozen rules; never reads model HTML.

Same interface as the other R02 cases (whole-page document_surface target, one full-page image per static state, program
proofs before the Judge). The capture plan is written for case-267:
- static pictures: 1280x900 for every static condition; 1920x1080 for SR-05.C4 and 375x667 for SR-05.C5, both for SR-01.C3;
- four pointer sequences at 1280x900 on fresh pages (case_actions.py finds the sandwich in a screenshot): point and leave
  three times; about 0.1 s and 1.5 s after pointing and after leaving; staying on the spread sandwich, first in its
  middle, then on the raised slice; 2 s of stillness in both states;
- conditions about both states compare the closed and the spread picture of the first sequence;
- enlarged views of the sandwich and the bubble (detail_views.py, judge_images.py).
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
# Cloud run: the round policy with only policy_id, host platform and browser version set to the
# real cloud environment. On the round's own machine set CASE267_POLICY=round, then rebuild every stage and the release.
POLICY = ROUND_POLICY if os.environ.get('CASE267_POLICY') == 'round' else OUT / 'evaluation_policy_cloud.json'
MANUAL = CASE / 'rules_drafts/manual_v1/eval_rules.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
manual = read_json(MANUAL)
CASE_ID = 'case-267'

T = {'page': {'description': 'Entire page painting surface: a white page with one sandwich, its shadow and a speech bubble', 'cardinality': 'single'}}
B = {'page': {'kind': 'single', 'selector': 'body', 'semantic_parent': None,
              'role_projection': 'semantic_object', 'scope': 'Entire page painting surface'}}
RC = {'page': {'mode': 'document_surface'}}

VIEWPORTS = {k: (v['width'], v['height']) for k, v in manual['render_baseline']['viewports'].items() if isinstance(v, dict)}
assert VIEWPORTS == {'wide': (1280, 900), 'xwide': (1920, 1080), 'narrow': (375, 667)}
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
SEQUENCES = {
    'dr_round': START + [shot('dr_closed', 'loaded, pointer in the page corner'), op('hover'), shot('dr_spread', 'pointer on the sandwich'),
                         op('leave'), shot('dr_left', 'pointer moved away'), op('hover'), shot('dr_spread_2', 'pointer on the sandwich again'),
                         op('leave'), shot('dr_left_2', 'pointer moved away again'), op('hover'), shot('dr_spread_3', 'pointer on the sandwich a third time'),
                         op('leave'), shot('dr_left_3', 'pointer moved away a third time')],
    'dr_time': START + [shot('dr_t_closed', 'loaded, pointer in the page corner'), op('hover_100ms'), shot('dr_t_on_0', 'about 0.1 s after the pointer reached the sandwich'),
                        wait(1400), shot('dr_t_on_1', 'about 1.5 s after it'), op('leave_100ms'), shot('dr_t_off_0', 'about 0.1 s after the pointer left'),
                        wait(1400), shot('dr_t_off_1', 'about 1.5 s after it')],
    'dr_stay': START + [op('hover'), shot('dr_stay_0', 'pointer on the middle of the sandwich'), wait(2000), shot('dr_stay_1', '2 s later, pointer still there'),
                        op('hover_top'), shot('dr_stay_top_0', 'pointer moved straight up to the raised top slice'), wait(2000), shot('dr_stay_top_1', '2 s later, pointer still there')],
    'dr_still': START + [shot('dr_s_0', 'loaded, pointer away'), wait(2000), shot('dr_s_1', '2 s later'), op('hover'), shot('dr_s_spread_0', 'pointer resting on the sandwich'),
                         wait(2000), shot('dr_s_spread_1', '2 s later')],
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
BOTH = ['dr_closed', 'dr_spread']
RULE_STATES = {'compare_states': BOTH, 'hover_sequence': ['dr_t_closed', 'dr_t_on_0', 'dr_t_on_1', 'dr_t_off_0', 'dr_t_off_1'],
               'after_leave': ['dr_closed', 'dr_spread', 'dr_left', 'dr_spread_2', 'dr_left_2', 'dr_spread_3', 'dr_left_3'],
               'idle': ['dr_s_0', 'dr_s_1', 'dr_s_spread_0', 'dr_s_spread_1']}
# `hover` conditions about what changed need the closed picture as well; those about the spread picture alone do not.
AGAINST_CLOSED = ('DR-01.C1', 'DR-02.C1', 'DR-03.C1', 'DR-03.C2', 'DR-03.C3', 'DR-04.C3')
STAY = ['dr_stay_0', 'dr_stay_1', 'dr_stay_top_0', 'dr_stay_top_1']


def state_list(eid, condition):
    if condition['state'] in RULE_STATES:
        return list(RULE_STATES[condition['state']])
    if condition['state'] == 'hover':
        return list(STAY if eid == 'DR-01.C3' else BOTH if eid in AGAINST_CLOSED else ['dr_spread'])
    if condition['state'] != 'default':
        raise ValueError('Unknown rule state: ' + condition['state'])
    return list(condition['sample_viewports'])


# Kept for the record only: the runtime sends the condition text and the state names, not the scope.
def scope_text(condition, st):
    if st[0].startswith('dr_'):
        where = 'the 1280x900 screenshots of one interaction, in this order: ' + '; '.join(SHOT_LABELS[s] for s in st)
    else:
        where = 'the page screenshot at ' + ', '.join(STATE_TEXT[s] for s in st)
    return (condition['check'] + ' Judge only this condition, on ' + where + ', and the enlarged views where attached.'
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
        'sampling_gaps': ['Static states 1280x900, 1920x1080 and 375x667 (rules render_baseline); the last two only feed SR-01.C3, SR-05.C4 and SR-05.C5.',
                          'Each static state adds one full-page image; supplemental scroll views disabled to avoid duplicate images.',
                          'Conditions about parts also get enlarged views of the closed sandwich, the spread sandwich or the bubble (detail_views.py, judge_images.py).',
                          'Interactions: four sequences on isolated pages (case_actions.py); a page without a sandwich is pointed at in its middle, so every state is captured.',
                          'Every Chromium launch adds the SwiftShader software-rendering flags (evaluation_common/swiftshader_launch.py).']},
    'runtime_adapters': {'collector': 'policy-aware v2; JS and permitted external resources enabled', 'no_model_selectors': True},
    'design_notes': ['114 mandatory (72 static + 42 dynamic; score_modules M1 0.5 / M2 4.5 / M3 5 set by the user 2026-12-28; module scoring is applied at adjudication); whole-page target only.',
                     'Resource/environment gaps remain UNRESOLVED.']}
assert len(declarations) == 114


def compile_only():
    """Checks declarations and rules against the schemas without starting a browser; writes nothing but the three spec files."""
    write_spec()
    print(compile_bundle(CASE, OUT / 'evidence_spec.json', OUT / 'evaluation_config.json', POLICY)['coverage'])


def write_spec():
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
        'font_source': 'one word in a handwriting web font (Kalam in the GT); a font that the network failed to deliver is an environment gap (rules render_baseline.resources)',
        'state_requirements': design['design_notes'], 'dependency_policy_version': 'model-dependency-fail/1.0',
        'formal_final_score': None}
    save_json(OUT / 'evaluation_config.json', config)
    return policy, config


def ab():
    policy, config = write_spec()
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
                                    ('run_paid_evaluation.py', 'case_page_facts.py', 'judge_images.py', 'detail_views.py',
                                     'case_actions.py', 'sandwich_picture.py')] +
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
    if stage == 'check':
        compile_only()
    elif stage == 'ab':
        ab()
    elif stage == 'c':
        print(build_binding(OUT))
    elif stage == 'd':
        print('conditions', len(build_acquisition(OUT)['conditions']))
