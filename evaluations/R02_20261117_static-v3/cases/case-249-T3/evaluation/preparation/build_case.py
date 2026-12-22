"""Case-249 manual_v1: explicit preparation from source rules; never reads model HTML.

Copied from case-246 (whole-page document_surface target, one full-document image per static state, program
proofs before the Judge, SwiftShader flags on every Chromium launch) with case-237's click action sequence.
Case-249 differences: two static capture states from render_baseline (desktop 1280x800 for most conditions,
narrow 500x800 only for SR-01.C3/SR-03.C2/C3) and one action_sequence scenario at 1280x800 for the dynamic
conditions: load, 2 s idle, click the play key, pointer outside, 1 s, 2 s idle, click again, pointer outside, 1 s.
The click point comes from the case-frozen locator (locators/locate_play.js, built from locators/template.js.txt;
the play key has no text, so the locator reads a play-key name, the pointer cursor, or a button, never a fixed
model class name); no point is an evaluator gap (UNRESOLVED). Drag, sound, switching speed and the repeated
toggle are measured by the program probe. The 2x detail image of the walkman (rules measure_policy.detail_crops,
render_baseline.detail_crop_device_scale_factor 2) is rendered separately at device scale 2 by detail_render.py
and attached by light_content_zoom.py. Rules frozen 2026-12-22 by the user's words (09:07Z) before generation.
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
# set CASE249_POLICY=round to use ROUND_POLICY unchanged, then rebuild every stage and the release.
POLICY = ROUND_POLICY if os.environ.get('CASE249_POLICY') == 'round' else OUT / 'evaluation_policy_cloud.json'
MANUAL = CASE / 'rules_drafts/manual_v1/eval_rules.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
manual = read_json(MANUAL)
CASE_ID = 'case-249'

LOCATORS = OUT / 'locators'


def write_locators():
    """locate_play.js is the template with MODE filled in; refuse to drift."""
    text = (LOCATORS / 'template.js.txt').read_text(encoding='utf-8').replace('__MODE__', 'play')
    path = LOCATORS / 'locate_play.js'
    if path.exists() and path.read_text(encoding='utf-8') != text:
        raise ValueError('Locator differs from its template: locate_play.js')
    path.write_text(text, encoding='utf-8')


def rel(path):
    return path.relative_to(ROOT).as_posix()


T = {'page': {'description': 'Entire page painting surface: one blue cassette walkman standing in the middle of a light sky-blue page, seen from above at an angle, with its shadow on the ground', 'cardinality': 'single'}}
B = {'page': {'kind': 'single', 'selector': 'body', 'semantic_parent': None,
              'role_projection': 'semantic_object', 'scope': 'Entire page painting surface'}}
RC = {'page': {'mode': 'document_surface'}}

VIEWPORTS = {'desktop': (1280, 800), 'narrow': (500, 800)}
DR_STATES = ['dr_default', 'dr_default_2s', 'dr_playing', 'dr_playing_2s', 'dr_back']
states = {key: {'scenario': 'initial_' + key, 'phase': 'initial', 'iterate': 'none',
                'allow_supplemental_views': False} for key in VIEWPORTS}
scenarios = {'initial_' + key: {'driver': 'capture_initial', 'phases': ['initial'],
             'viewport': {'width': w, 'height': h}, 'targets': 'all_logical_targets',
             'capture_targets': ['page'],
             'restore': 'isolated page; scroll top, pointer outside, blur before capture; dispose afterwards'}
             for key, (w, h) in VIEWPORTS.items()}
for st in DR_STATES:
    states[st] = {'scenario': 'dr_play', 'phase': st, 'iterate': 'none', 'allow_supplemental_views': False}


def click_play():
    return [{'action': 'click', 'target': 'page', 'member_index': 0,
             'position': {'locator_script': rel(LOCATORS / 'locate_play.js')}},
            {'action': 'pointer_outside'}, {'action': 'wait', 'ms': 1000}]


def cap(state, label):
    return {'action': 'capture', 'capture_states': [state], 'observation_label': label}


scenarios['dr_play'] = {
    'driver': 'action_sequence', 'phases': DR_STATES, 'viewport': {'width': 1280, 'height': 800},
    'targets': 'all_logical_targets', 'capture_targets': ['page'],
    'steps': [cap('dr_default', 'loaded, pointer outside'), {'action': 'wait', 'ms': 2000},
              cap('dr_default_2s', 'default state after 2 s idle'),
              *click_play(), cap('dr_playing', '1 s after clicking the play key'),
              {'action': 'wait', 'ms': 2000}, cap('dr_playing_2s', 'playing state after 2 s more idle'),
              *click_play(), cap('dr_back', '1 s after clicking the play key again')],
    'restore': 'isolated page; pointer moved outside after every click; disposed afterwards',
    'locator_note': 'Click point from the case-frozen play-key locator (play-key name, pointer cursor or button).'}
DOCUMENT_CONTEXT = {'enabled': True, 'scenarios': ['initial_' + key for key in VIEWPORTS],
                    'max_width_css_px': 4096, 'max_height_css_px': 16384,
                    'max_pixels': 16777216, 'max_png_bytes': 33554432}
STATE_TEXT = {'desktop': 'the default desktop (1280x800) state', 'narrow': 'the narrow (500x800) state',
              'dr_default': 'on load', 'dr_default_2s': 'after 2 s idle in the default state',
              'dr_playing': '1 s after clicking the play key', 'dr_playing_2s': 'after 2 s more idle in the playing state',
              'dr_back': '1 s after clicking the play key again'}
# Which action-sequence screenshots each dynamic condition reads (program-first rows keep a Judge fallback).
PLAY_VS_DEFAULT = {'DR-02.C2', 'DR-02.C3', 'DR-03.C2'}
DR_MAP = {'DR-01.C1': ['dr_default', 'dr_default_2s', 'dr_playing', 'dr_playing_2s'],
          'DR-01.C2': ['dr_default'], 'DR-01.C3': ['dr_default'],
          'DR-01.C4': ['dr_default', 'dr_playing'],
          'DR-02.C1': ['dr_default', 'dr_playing', 'dr_back'],
          'DR-02.C18': ['dr_default', 'dr_back']}
PROBE_NOTE = {'DR-01.C2': 'the press-and-drag is measured by the program probe; the Judge sees no drag',
              'DR-01.C3': 'sound is recorded by the program probe; a screenshot cannot show sound',
              'DR-01.C4': 'the switching speed is measured by the program probe; these screenshots are 1 s after the click',
              'DR-02.C1': 'the repeated toggle is measured by the program probe'}


def state_list(rid, condition):
    eid = rid + '.' + condition['id']
    if eid in DR_MAP:
        return list(DR_MAP[eid])
    if eid in PLAY_VS_DEFAULT:
        return ['dr_default', 'dr_playing']
    if condition.get('state') == 'playing':
        return ['dr_playing']
    if condition.get('state') == 'default':
        return [s for s in condition['sample_viewports']]
    raise ValueError('Unmapped condition state: ' + eid)


def scope_text(eid, condition, st):
    if st == ['desktop']:
        where = 'the full-page screenshot of the default desktop (1280x800) state and its 2x detail image of the walkman'
    elif st == ['desktop', 'narrow']:
        where = 'the full-page screenshots of the desktop (1280x800) and narrow (500x800) states'
    else:
        where = ('the desktop (1280x800) screenshots taken, in this order, ' + '; '.join(STATE_TEXT[s] for s in st)
                 + (', with the 2x detail image of the walkman where attached' if 'dr_playing' in st or 'dr_back' in st else ''))
    if eid in PROBE_NOTE:
        where += ' (' + PROBE_NOTE[eid] + '; if it was uncertain, judge only what these screenshots show, else UNRESOLVED)'
    return (condition['check'] + ' Judge only this condition, on ' + where + '.'
            ' Do not infer exact styles or thresholds from GT. Missing capture or ambiguous evidence => UNRESOLVED.')


declarations = []
for r in manual['static_requirements'] + manual['dynamic_requirements']:
    for c in r['mandatory_evidence']:
        st = state_list(r['id'], c)
        declarations.append({'requirement_id': r['id'], 'condition_id': c['id'],
            'targets': ['page'], 'assertions': [],
            'judge': {'predicate': 'api_judge', 'property': 'source_condition_visual', 'expected': c['check'],
                      'states': st, 'quantifier': 'single', 'scope': scope_text(r['id'] + '.' + c['id'], c, st), 'mode': 'mandatory', 'targets': ['page']},
            'evidence_requirements': ['computed_styles', 'geometry', 'viewport_screenshot', 'target_crops', 'target_resolution_audit'],
            'coverage_note': 'Source user condition unchanged. Program proofs decide only certain pixel/geometry facts; otherwise the Judge route remains.'})

design = {'case_id': CASE_ID, 'manual_rules_path': 'rules_drafts/manual_v1/eval_rules.json',
    'input_sha256': sha(CASE / 'input.json'), 'manual_sha256': sha(MANUAL), 'gt_sha256': sha(CASE / 'ground_truth.html'),
    'logical_targets': T, 'bindings': B, 'declarations': declarations,
    'auxiliary_targets': [], 'reference_crop_targets': ['page'],
    'state_templates': states, 'scenarios': scenarios,
    'sampling': {'layout_stability': {'consecutive_equal_samples': 3, 'sample_spacing_ms': 50, 'timeout_ms': 5000},
        'context_margin_px': 16, 'auxiliary_context_targets_by_evidence': {},
        'sampling_gaps': ['Static states 1280x800 and 500x800 (rules render_baseline); narrow only feeds SR-01.C3, SR-03.C2 and SR-03.C3.',
                          'Each static state adds one full-document image; supplemental scroll views disabled to avoid duplicate images.',
                          'Dynamic: one action sequence (load, 2 s idle, play, 2 s idle, play again), 1 s after each click; drag, sound, switching speed and the repeated toggle are measured by the program probe.',
                          'The default and playing states also get one 2x detail image of the walkman, rendered separately at device scale 2 (detail_render.py, light_content_zoom.py).',
                          'Every Chromium launch adds the SwiftShader software-rendering flags (swiftshader_launch.py).']},
    'runtime_adapters': {'collector': 'policy-aware v2; JS and permitted external resources enabled', 'no_model_selectors': True},
    'design_notes': ['184 mandatory (148 static + 36 dynamic; score_modules M1 0.5 / M2 1 / M3 8.5 set by the user 2026-12-22; module scoring is applied at adjudication); whole-page target only.',
                     'The click point comes from the case-frozen play-key locator; a missing point is an evaluator gap (UNRESOLVED).',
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
        'font_source': 'Printed words (SONY, WALKMAN, MIX TAPE, HOT LINE, side labels) are judged visually from screenshots; no font file is prescribed.',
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
                                     'detail_render.py', 'locators/template.js.txt', 'locators/locate_play.js')] +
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
