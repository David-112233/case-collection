"""Case-272 manual_v1: explicit preparation from source rules; never reads model HTML.

Same build steps as the other R02 cases (whole-page document_surface target, one full-document image per static
state). Case-272 only: three static states that follow the rules' render_baseline (wide 1280x900 for everything; xwide 1920x1080 and
narrow 500x800 only for centring, scaling and scrolling), one action sequence of two screenshots 2 s apart for DR-01, enlarged views of the
small parts (detail_views.py) and the program checks in case_program_proofs.py.
Rules frozen 2026-12-28 by the user's words ("冻结，做到 GT 自检停") before generation; the GT self-check may still
correct them before generation.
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
sys.path.insert(0, str(ROOT / 'scripts/case_tools/evaluation_common'))
import swiftshader_launch  # noqa: E402
swiftshader_launch.install()

OUT = Path(__file__).resolve().parent
CASE = OUT.parents[1]
ROUND = CASE.parents[1]
RT = CASE / 'evaluation/runtime'
ROUND_POLICY = ROUND / 'config/evaluation_policy_runtime.json'
# Cloud run (2026-12-28): the round policy with only policy_id, host platform and browser version set to the
# real cloud environment (evaluation_policy_cloud.json, cloud_environment_record). On the round's own machine
# set CASE272_POLICY=round to use ROUND_POLICY unchanged, then rebuild every stage and the release.
POLICY = ROUND_POLICY if os.environ.get('CASE272_POLICY') == 'round' else OUT / 'evaluation_policy_cloud.json'
MANUAL = CASE / 'rules_drafts/manual_v1/eval_rules.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
manual = read_json(MANUAL)
CASE_ID = 'case-272'

T = {'page': {'description': 'Entire page painting surface: a night drawing: a black haunted house on a low hill with post, fences and tomb, moon and clouds above', 'cardinality': 'single'}}
B = {'page': {'kind': 'single', 'selector': 'body', 'semantic_parent': None,
              'role_projection': 'semantic_object', 'scope': 'Entire page painting surface'}}
RC = {'page': {'mode': 'document_surface'}}

VIEWPORTS = {k: (v['width'], v['height']) for k, v in manual['render_baseline']['viewports'].items() if isinstance(v, dict)}
assert VIEWPORTS == {'wide': (1280, 900), 'xwide': (1920, 1080), 'narrow': (500, 800)}
DR_STATES = ['dr_still_0', 'dr_still_2s']
states = {key: {'scenario': 'initial_' + key, 'phase': 'initial', 'iterate': 'none',
                'allow_supplemental_views': False} for key in VIEWPORTS}
scenarios = {'initial_' + key: {'driver': 'capture_initial', 'phases': ['initial'],
             'viewport': {'width': w, 'height': h}, 'targets': 'all_logical_targets',
             'capture_targets': ['page'],
             'restore': 'isolated page; scroll top, pointer outside, blur before capture; dispose afterwards'}
             for key, (w, h) in VIEWPORTS.items()}
for st in DR_STATES:
    states[st] = {'scenario': 'dr_still', 'phase': st, 'iterate': 'none', 'allow_supplemental_views': False}
scenarios['dr_still'] = {
    'driver': 'action_sequence', 'phases': DR_STATES, 'viewport': {'width': 1280, 'height': 900},
    'targets': 'all_logical_targets', 'capture_targets': ['page'],
    'steps': [
        {'action': 'capture', 'capture_states': ['dr_still_0'], 'observation_label': 'loaded, pointer outside'},
        {'action': 'wait', 'ms': 2000},
        {'action': 'capture', 'capture_states': ['dr_still_2s'], 'observation_label': 'after 2 s idle'}],
    'restore': 'isolated page; pointer outside; disposed afterwards'}
DOCUMENT_CONTEXT = {'enabled': True, 'scenarios': ['initial_' + key for key in VIEWPORTS],
                    'max_width_css_px': 4096, 'max_height_css_px': 16384,
                    'max_pixels': 16777216, 'max_png_bytes': 33554432}
STATE_TEXT = {name: '%s (%dx%d)' % (name, w, h) for name, (w, h) in VIEWPORTS.items()}


def state_list(condition):
    if condition['state'] in ('idle', 'hover_click'):
        return list(DR_STATES)
    if condition['state'] != 'default':
        raise ValueError('Unknown rule state: ' + condition['state'])
    return list(condition['sample_viewports'])


def scope_text(condition, st):
    # For the record only: the runtime sends the condition text (plus its note, judge_notes.py), not the scope.
    if st == DR_STATES:
        where = 'the two 1280x900 screenshots taken on load and after 2 s idle'
    else:
        where = ('the full-page screenshot of the ' + ', '.join(STATE_TEXT[s] for s in st)
                 + (' states' if len(st) > 1 else ' state and its enlarged views'))
    return (condition['check'] + ' Judge only this condition, on ' + where + '.'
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
        'sampling_gaps': ['Static states 1280x900, 1920x1080 and 500x800 (rules render_baseline); each condition uses exactly its sample_viewports.',
                          'Each static state adds one full-document image; the wide conditions of SR-02 to SR-16 also get the native enlarged views their requirement needs (detail_views.py, rules render_baseline.detail_crops).',
                          'Positions, sizes, colours, counts and scrolling are measured by the program probe; DR-01: collector captures on load and after 2 s, hovering and clicking are measured by the program probe.',
                          'Every Chromium launch adds the SwiftShader software-rendering flags (swiftshader_launch.py).']},
    'runtime_adapters': {'collector': 'policy-aware v2; JS and permitted external resources enabled', 'no_model_selectors': True},
    'design_notes': ['217 mandatory static and 2 dynamic conditions; score_modules M1 0.5 / M2 3 / M3 6.5 approved by the user 2026-12-27; module scoring is applied at adjudication; whole-page target only.',
                     'Resource/environment gaps remain UNRESOLVED.']}


def ab(offline=False):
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
        'font_source': 'only the three letters RIP on the tomb; serif and bold are judged visually',
        'state_requirements': design['design_notes'], 'dependency_policy_version': 'model-dependency-fail/1.0',
        'formal_final_score': None}
    save_json(OUT / 'evaluation_config.json', config)
    bundle = compile_bundle(CASE, OUT / 'evidence_spec.json', OUT / 'evaluation_config.json', POLICY)
    save_json(OUT / 'compiled_eval_rules.json', bundle)
    if not offline:          # preflight opens the browser
        save_json(OUT / 'environment_check.json', preflight(policy, config))
    save_json(RT / 'runtime_config.json', {'contract_version': 'runtime-case-config/1.0', 'case_id': CASE_ID,
        'gate_runtime': {'allowed_resource_urls': [], 'allowed_local_resources': [], 'forbidden_rules': [],
                         'css_in_head_required': True}, 'max_collection_attempts': 1, 'dependency_bindings': [],
        'enable_api_identity_fallback': False, 'gt_reference_diagnostic': True,
        'document_context': DOCUMENT_CONTEXT,
        'condition_transform_path': (OUT / 'case_program_proofs.py').relative_to(ROOT).as_posix(),
        'execution_support_paths': [(OUT / name).relative_to(ROOT).as_posix() for name in
                                    ('run_paid_evaluation.py', 'case_page_facts.py', 'haunted_picture.py', 'detail_views.py', 'judge_images.py')] +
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
    if stage in ('ab', 'offline'):          # offline: everything of this stage that needs no browser
        ab(stage == 'offline')
    elif stage == 'c':
        print(build_binding(OUT))
    elif stage == 'd':
        print('conditions', len(build_acquisition(OUT)['conditions']))
