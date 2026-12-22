"""Case-247 manual_v1: explicit preparation from source rules; never reads model HTML.

Copied from case-243 (whole-page document_surface target, one full-document image per static state plus a
case-local 2x zoom of a fixed region, SwiftShader flags on every Chromium launch, program proofs before the
Judge), with case-237's click action sequence (case-frozen point locators, a dynamic zoom per action state).
Case-247 states: static desktop 1280x800 for every static condition, narrow 500x800 only where the rule's
sample_viewports name it (SR-01.C3, SR-02.C6, SR-04.C6, SR-04.C7); one action_sequence at 1280x800 for the
dynamic requirements: load, 2 s idle, click the light button (captures 100 ms and 2 s after, then 2 s idle),
click zoom (night zoom), click zoom again, click the light button (back to day), click zoom (captures 100 ms
and 2 s after, then 2 s idle), click zoom again (back). The pointer leaves the page after every click. Click
points come from locators/locate_*.js (template.js.txt): accessibility names, the pointer cursor and the
input's bottom-right / lower-light / upper-zoom placement only. A locator that finds no point is an evaluator
gap (UNRESOLVED). Rules frozen 2026-12-22 09:17Z by the user's words, before generation.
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
# set CASE247_POLICY=round to use ROUND_POLICY unchanged, then rebuild every stage and the release.
POLICY = ROUND_POLICY if os.environ.get('CASE247_POLICY') == 'round' else OUT / 'evaluation_policy_cloud.json'
MANUAL = CASE / 'rules_drafts/manual_v1/eval_rules.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
manual = read_json(MANUAL)
CASE_ID = 'case-247'
LOCATORS = OUT / 'locators'
LOCATOR_MODES = ('light', 'zoom', 'zoom_back')

T = {'page': {'description': 'Entire page painting surface: one 3D studio room seen from above at an angle on a plain light-blue page, with two small icon buttons in the bottom-right corner', 'cardinality': 'single'}}
B = {'page': {'kind': 'single', 'selector': 'body', 'semantic_parent': None,
              'role_projection': 'semantic_object', 'scope': 'Entire page painting surface'}}
RC = {'page': {'mode': 'document_surface'}}

VIEWPORTS = {'desktop': (1280, 800), 'narrow': (500, 800)}
STATES_BY_VIEWPORT = {'desktop': ['desktop'], 'narrow': ['narrow']}
DR_STATES = ['dr_default', 'dr_default_2s', 'dr_night_100ms', 'dr_night', 'dr_night_2s', 'dr_night_zoom',
             'dr_back_day', 'dr_zoom_100ms', 'dr_zoom', 'dr_zoom_2s', 'dr_back_zoom']
states = {key: {'scenario': 'initial_' + key, 'phase': 'initial', 'iterate': 'none',
                'allow_supplemental_views': False} for key in VIEWPORTS}
scenarios = {'initial_' + key: {'driver': 'capture_initial', 'phases': ['initial'],
             'viewport': {'width': w, 'height': h}, 'targets': 'all_logical_targets',
             'capture_targets': ['page'],
             'restore': 'isolated page; scroll top, pointer outside, blur before capture; dispose afterwards'}
             for key, (w, h) in VIEWPORTS.items()}
for st in DR_STATES:
    states[st] = {'scenario': 'dr_light_and_zoom', 'phase': st, 'iterate': 'none', 'allow_supplemental_views': False}


def rel(path):
    return path.relative_to(ROOT).as_posix()


def write_locators():
    """The .js locators are the template with MODE filled in; refuse to drift."""
    template = (LOCATORS / 'template.js.txt').read_text(encoding='utf-8')
    for mode in LOCATOR_MODES:
        text = template.replace('__MODE__', mode)
        path = LOCATORS / ('locate_' + mode + '.js')
        if path.exists() and path.read_text(encoding='utf-8') != text:
            raise ValueError('Locator differs from its template: ' + path.name)
        path.write_text(text, encoding='utf-8')


def click(mode, wait_ms):
    return [{'action': 'click', 'target': 'page', 'member_index': 0,
             'position': {'locator_script': rel(LOCATORS / ('locate_' + mode + '.js'))}},
            {'action': 'pointer_outside'}, {'action': 'wait', 'ms': wait_ms}]


def cap(state, label):
    return {'action': 'capture', 'capture_states': [state], 'observation_label': label}


scenarios['dr_light_and_zoom'] = {
    'driver': 'action_sequence', 'phases': DR_STATES, 'viewport': {'width': 1280, 'height': 800},
    'targets': 'all_logical_targets', 'capture_targets': ['page'],
    'steps': [cap('dr_default', 'loaded, pointer outside'), {'action': 'wait', 'ms': 2000},
              cap('dr_default_2s', 'default state after 2 s idle'),
              *click('light', 100), cap('dr_night_100ms', '100 ms after clicking the light button'),
              {'action': 'wait', 'ms': 1900}, cap('dr_night', '2 s after clicking the light button (night)'),
              {'action': 'wait', 'ms': 2000}, cap('dr_night_2s', 'night after 2 s more idle'),
              *click('zoom', 2000), cap('dr_night_zoom', '2 s after then clicking the zoom button (night, zoomed)'),
              *click('zoom_back', 2000),
              *click('light', 2000), cap('dr_back_day', '2 s after clicking zoom again and then the light button again (back to day)'),
              *click('zoom', 100), cap('dr_zoom_100ms', '100 ms after clicking the zoom button in day'),
              {'action': 'wait', 'ms': 1900}, cap('dr_zoom', '2 s after clicking the zoom button (zoomed)'),
              {'action': 'wait', 'ms': 2000}, cap('dr_zoom_2s', 'zoomed after 2 s more idle'),
              *click('zoom_back', 2000), cap('dr_back_zoom', '2 s after clicking the zoom button again (back from zoom)')],
    'restore': 'isolated page; pointer moved outside after every click; disposed afterwards',
    'locator_note': 'Click points from case-frozen locators (accessibility names, pointer cursor, bottom-right placement only).'}
DOCUMENT_CONTEXT = {'enabled': True, 'scenarios': ['initial_' + key for key in VIEWPORTS],
                    'max_width_css_px': 4096, 'max_height_css_px': 16384,
                    'max_pixels': 16777216, 'max_png_bytes': 33554432}
STATE_TEXT = {'desktop': 'desktop (1280x800)', 'narrow': 'narrow (500x800)',
              'dr_default': 'on load', 'dr_default_2s': 'after 2 s idle in the default state',
              'dr_night_100ms': '100 ms after clicking the light button', 'dr_night': '2 s after clicking the light button (night)',
              'dr_night_2s': 'night after 2 s more idle', 'dr_night_zoom': 'night, 2 s after then clicking the zoom button',
              'dr_back_day': 'after clicking zoom again and then the light button again (back to day)',
              'dr_zoom_100ms': '100 ms after clicking the zoom button in day', 'dr_zoom': '2 s after clicking the zoom button in day (zoomed)',
              'dr_zoom_2s': 'zoomed after 2 s more idle', 'dr_back_zoom': '2 s after clicking the zoom button again (back from zoom)'}
# Which action-sequence screenshots each dynamic rule state reads (one fixed set per state, so conditions batch together).
DR_MAP = {'idle': ['dr_default', 'dr_default_2s', 'dr_night', 'dr_night_2s', 'dr_zoom', 'dr_zoom_2s'],
          'switching': ['dr_night_100ms', 'dr_night', 'dr_zoom_100ms', 'dr_zoom'],
          'night': ['dr_default', 'dr_night'],
          'back_from_night': ['dr_default', 'dr_night', 'dr_back_day'],
          'toggle_light': ['dr_default', 'dr_night', 'dr_back_day'],
          'zoom': ['dr_default', 'dr_zoom'],
          'back_from_zoom': ['dr_default', 'dr_zoom', 'dr_back_zoom'],
          'toggle_zoom': ['dr_default', 'dr_zoom', 'dr_back_zoom'],
          'night_zoom': ['dr_night', 'dr_night_zoom']}


def state_list(condition):
    if condition.get('state') in DR_MAP:
        return list(DR_MAP[condition['state']])
    if condition.get('state') != 'default':
        raise ValueError('Unmapped condition state: ' + str(condition.get('state')))
    return [s for v in condition['sample_viewports'] for s in STATES_BY_VIEWPORT[v]]


def scope_text(condition, st):
    if st[0].startswith('dr_'):
        where = 'the desktop (1280x800) screenshots taken, in this order, ' + '; '.join(STATE_TEXT[s] for s in st)
    else:
        where = ('the full-page screenshot of the ' + ', '.join(STATE_TEXT[s] for s in st)
                 + (' states' if len(st) > 1 else ' state') + ' and its 2x zoom of the room region')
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
        'sampling_gaps': ['Static states 1280x800 and 500x800 (rules render_baseline); narrow only feeds SR-01.C3, SR-02.C6, SR-04.C6 and SR-04.C7.',
                          'Each static state adds one full-document image plus one 2x zoom of the room region; supplemental scroll views disabled to avoid duplicate images.',
                          'DR-01..DR-05: one action sequence (load, idle, light on, night zoom, unzoom, light off, zoom, unzoom); each rule state reads one fixed set of its screenshots.',
                          'Click points come from case-frozen locators; a missing point is an evaluator gap (UNRESOLVED).',
                          'Every Chromium launch adds the SwiftShader software-rendering flags (swiftshader_launch.py).']},
    'runtime_adapters': {'collector': 'policy-aware v2; JS and permitted external resources enabled', 'no_model_selectors': True},
    'design_notes': ['242 mandatory (197 static + 45 dynamic; score_modules M1 0.5 / M2 1 / M3 0.5 / M4 8 set by the user 2026-12-22; module scoring is applied at adjudication); whole-page target only.',
                     'Click points come from case-frozen locators (accessibility names, pointer cursor, bottom-right placement); a missing point is an evaluator gap (UNRESOLVED).',
                     'Resource/environment gaps remain UNRESOLVED.']}


def ab():
    write_locators()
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
        'font_source': 'The only text is the JFDI sign (bold sans-serif judged visually); a font that fails to load leaves the condition UNRESOLVED per render_baseline.resources.',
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
                                    ('run_paid_evaluation.py', 'case_page_facts.py', 'light_content_zoom.py', 'swiftshader_launch.py',
                                     'locators/template.js.txt', 'locators/locate_light.js', 'locators/locate_zoom.js',
                                     'locators/locate_zoom_back.js')] +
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
