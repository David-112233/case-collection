"""Case-245 manual_v1: explicit preparation from source rules; never reads model HTML.

Adapted from case-244 (whole-page document_surface target, one full-document image per static state plus
one case-local 2x zoom, program proofs before the Judge) with case-243's SwiftShader launch wrapper (the
pattern is drawn with CSS 3D transforms). Case-245 differences: five static states from render_baseline
(wide 1280x900 for most conditions; large 1920x1080, short 1280x800, tablet 768x1024 and phone 375x667 only
for the page-size, scaling, centring and scrollbar conditions); a fixed 2x zoom of one whole repeat group
(light_content_zoom.py region_fraction); DR-01 load and 2 s idle captures, hover and click measured by the
program probe only (as case-244). Prepared 2026-12-22 after the user froze the rules (registry frozen,
user's words 08:53Z "可以，请你继续进行完整的自动化评测流程……"), after generation, without reading outputs.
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

OUT = Path(__file__).resolve().parent
CASE = OUT.parents[1]
ROUND = CASE.parents[1]
RT = CASE / 'evaluation/runtime'
ROUND_POLICY = ROUND / 'config/evaluation_policy_runtime.json'
# Cloud run (2026-12-22): the round policy with only policy_id, host platform and browser version set to the
# real cloud environment (evaluation_policy_cloud.json, cloud_environment_record). On the round's own machine
# set CASE245_POLICY=round to use ROUND_POLICY unchanged, then rebuild every stage and the release.
POLICY = ROUND_POLICY if os.environ.get('CASE245_POLICY') == 'round' else OUT / 'evaluation_policy_cloud.json'
MANUAL = CASE / 'rules_drafts/manual_v1/eval_rules.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
manual = read_json(MANUAL)
CASE_ID = 'case-245'

T = {'page': {'description': 'Entire page painting surface: one Escher-style rectangle of isometric room-corner cells on a dark page', 'cardinality': 'single'}}
B = {'page': {'kind': 'single', 'selector': 'body', 'semantic_parent': None,
              'role_projection': 'semantic_object', 'scope': 'Entire page painting surface'}}
RC = {'page': {'mode': 'document_surface'}}

VIEWPORTS = {'wide': (1280, 900), 'large': (1920, 1080), 'short': (1280, 800), 'tablet': (768, 1024), 'phone': (375, 667)}
STATES_BY_VIEWPORT = {k: [k] for k in VIEWPORTS}
DR_STATES = ['dr_still_0', 'dr_still_2s']
states = {key: {'scenario': 'initial_' + key, 'phase': 'initial', 'iterate': 'none',
                'allow_supplemental_views': False} for key in VIEWPORTS}
scenarios = {'initial_' + key: {'driver': 'capture_initial', 'phases': ['initial'],
             'viewport': {'width': w, 'height': h}, 'targets': 'all_logical_targets',
             'capture_targets': ['page'],
             'restore': 'isolated page; scroll top, pointer outside, blur before capture; dispose afterwards'}
             for key, (w, h) in VIEWPORTS.items()}
for st in DR_STATES:
    states[st] = {'scenario': 'dr_still_and_pointer', 'phase': st, 'iterate': 'none', 'allow_supplemental_views': False}
# As case-244: hover and click over the pattern are measured only by the program probe (case_page_facts.py);
# the collector records load and 2 s idle.
scenarios['dr_still_and_pointer'] = {
    'driver': 'action_sequence', 'phases': DR_STATES, 'viewport': {'width': 1280, 'height': 900},
    'targets': 'all_logical_targets', 'capture_targets': ['page'],
    'steps': [
        {'action': 'capture', 'capture_states': ['dr_still_0'], 'observation_label': 'loaded, pointer outside'},
        {'action': 'wait', 'ms': 2000},
        {'action': 'capture', 'capture_states': ['dr_still_2s'], 'observation_label': 'after 2 s idle'}],
    'restore': 'isolated page; pointer outside; disposed afterwards',
    'pointer_note': 'Hover and click over the pattern are performed by the program probe only.'}
DOCUMENT_CONTEXT = {'enabled': True, 'scenarios': ['initial_' + key for key in VIEWPORTS],
                    'max_width_css_px': 4096, 'max_height_css_px': 16384,
                    'max_pixels': 16777216, 'max_png_bytes': 33554432}
STATE_TEXT = {k: f'{k} ({w}x{h})' for k, (w, h) in VIEWPORTS.items()}
CELL_NOTE = (' Cell labels a-b name row a, cell b of the 4-row x 6-cell repeating group, counted from the'
             ' rectangle\'s top-left: the top row is row 1 and the leftmost cell of every row (the half cell cut by'
             ' the left edge included) is cell 1; rows 1 and 3 sit half a cell left of rows 2 and 4. Left/right walls'
             ' are page left/right. The 2x zoom shows one whole group (rows 5-8 of the rectangle, i.e. rows 1-4 of'
             ' the second group, cells 1-6 from the left edge) in the wide state.')


def state_list(condition):
    if condition.get('state') in ('idle', 'hover_click'):
        return list(DR_STATES)
    return [s for v in condition['sample_viewports'] for s in STATES_BY_VIEWPORT[v]]


def scope_text(condition, st):
    if st == DR_STATES:
        where = ('the two 1280x900 screenshots taken on load and after 2 s idle'
                 ' (hover and click over the pattern are measured by the program probe only)')
    else:
        where = ('the full-page screenshot of the ' + ', '.join(STATE_TEXT[s] for s in st)
                 + (' states' if len(st) > 1 else ' state') + ' and its 2x zoom of one repeat group')
    return (condition['check'] + ' Judge only this condition, on ' + where + '.' + CELL_NOTE +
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
        'sampling_gaps': ['Static states 1280x900, 1920x1080, 1280x800, 768x1024, 375x667 (rules render_baseline); the last four only feed the page-size, scaling, centring and scrollbar conditions.',
                          'Each static state adds one full-document image plus one fixed 2x zoom of one repeat group; supplemental scroll views disabled to avoid duplicate images.',
                          'DR-01: collector captures load and 2 s idle; hover and click over the pattern only in the program probe.',
                          'Every Chromium launch adds the SwiftShader software-rendering flags (swiftshader_launch.py).']},
    'runtime_adapters': {'collector': 'policy-aware v2; JS and permitted external resources enabled', 'no_model_selectors': True},
    'design_notes': ['75 mandatory (73 static + DR-01.C1/C2; score_modules M1 1.0 / M2 9.0 set by the user 2026-12-22; module scoring is applied at adjudication); whole-page target only.',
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
        'font_source': 'input has no text requirement; fonts are irrelevant to this case',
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
                                    ('run_paid_evaluation.py', 'case_page_facts.py', 'light_content_zoom.py', 'swiftshader_launch.py')] +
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
