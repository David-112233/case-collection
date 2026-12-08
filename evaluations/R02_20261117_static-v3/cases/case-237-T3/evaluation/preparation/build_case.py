"""Case-237 manual_v1: explicit preparation from source rules; never reads model HTML.

Adapted from case-236 (whole-page document_surface target, one full-document image
for the static state plus a case-local 2x content zoom, program proofs before the
Judge). Case-237 differences: one static capture state (desktop 1280x800, the only
render_baseline viewport) and one action_sequence scenario for DR-01..DR-03:
load, 2 s idle, click the power key, 1 s, 2 s idle, click it again, 1 s, click tick 5,
1 s, click tick 9, 1 s; the pointer leaves the page after every click. The click
points come from case-frozen point locators (locators/locate_*.js, built from
locators/template.js.txt): they read only visible text ("POWER", "CLICK ME", the
tick numbers, "VOL") and the pointer cursor, never model class names or ids. A
locator that finds no point is an evaluator gap (UNRESOLVED), not a model failure.
Rules frozen by the user 2026-12-08 ("冻结，开始GT自测和评分").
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

OUT = Path(__file__).resolve().parent
CASE = OUT.parents[1]
ROUND = CASE.parents[1]
RT = CASE / 'evaluation/runtime'
ROUND_POLICY = ROUND / 'config/evaluation_policy_runtime.json'
# Cloud run (2026-12-08): the round policy with only policy_id, host platform and browser version set to the
# real cloud environment (evaluation_policy_cloud.json, same copy as case-236). On the round's own machine
# set CASE237_POLICY=round to use ROUND_POLICY unchanged, then rebuild every stage and the release.
POLICY = ROUND_POLICY if os.environ.get('CASE237_POLICY') == 'round' else OUT / 'evaluation_policy_cloud.json'
MANUAL = CASE / 'rules_drafts/manual_v1/eval_rules.json'
LOCATORS = OUT / 'locators'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
manual = read_json(MANUAL)
CASE_ID = 'case-237'


def write_locators():
    """The three .js locators are the template with MODE filled in; refuse to drift."""
    template = (LOCATORS / 'template.js.txt').read_text(encoding='utf-8')
    for mode, name in (('power', 'locate_power.js'), ('5', 'locate_tick5.js'), ('9', 'locate_tick9.js')):
        text = template.replace('__MODE__', mode)
        path = LOCATORS / name
        if path.exists() and path.read_text(encoding='utf-8') != text:
            raise ValueError('Locator differs from its template: ' + name)
        path.write_text(text, encoding='utf-8')


def rel(path):
    return path.relative_to(ROOT).as_posix()


T = {'page': {'description': 'Entire page painting surface: one square record player seen from above on a dark purple-grey ground, with a CLICK ME hint below it', 'cardinality': 'single'}}
B = {'page': {'kind': 'single', 'selector': 'body', 'semantic_parent': None,
              'role_projection': 'semantic_object', 'scope': 'Entire page painting surface'}}
RC = {'page': {'mode': 'document_surface'}}

DR_STATES = ['dr_default', 'dr_default_2s', 'dr_power_on', 'dr_power_on_2s', 'dr_power_off', 'dr_tick5', 'dr_tick9']
states = {'desktop': {'scenario': 'initial_desktop', 'phase': 'initial', 'iterate': 'none',
                      'allow_supplemental_views': False}}
scenarios = {'initial_desktop': {'driver': 'capture_initial', 'phases': ['initial'],
             'viewport': {'width': 1280, 'height': 800}, 'targets': 'all_logical_targets',
             'capture_targets': ['page'],
             'restore': 'isolated page; scroll top, pointer outside, blur before capture; dispose afterwards'}}
for st in DR_STATES:
    states[st] = {'scenario': 'dr_power_and_ticks', 'phase': st, 'iterate': 'none', 'allow_supplemental_views': False}


def click(name):
    return [{'action': 'click', 'target': 'page', 'member_index': 0,
             'position': {'locator_script': rel(LOCATORS / ('locate_' + name + '.js'))}},
            {'action': 'pointer_outside'}, {'action': 'wait', 'ms': 1000}]


def cap(state, label):
    return {'action': 'capture', 'capture_states': [state], 'observation_label': label}


scenarios['dr_power_and_ticks'] = {
    'driver': 'action_sequence', 'phases': DR_STATES, 'viewport': {'width': 1280, 'height': 800},
    'targets': 'all_logical_targets', 'capture_targets': ['page'],
    'steps': [cap('dr_default', 'loaded, pointer outside'), {'action': 'wait', 'ms': 2000},
              cap('dr_default_2s', 'default state after 2 s idle'),
              *click('power'), cap('dr_power_on', '1 s after clicking the power key'),
              {'action': 'wait', 'ms': 2000}, cap('dr_power_on_2s', 'playing state after 2 s more idle'),
              *click('power'), cap('dr_power_off', '1 s after clicking the power key again'),
              *click('tick5'), cap('dr_tick5', '1 s after clicking tick 5'),
              *click('tick9'), cap('dr_tick9', '1 s after clicking tick 9')],
    'restore': 'isolated page; pointer moved outside after every click; disposed afterwards',
    'locator_note': 'Click points from case-frozen locators that read visible text and the pointer cursor only.'}
DOCUMENT_CONTEXT = {'enabled': True, 'scenarios': ['initial_desktop'],
                    'max_width_css_px': 4096, 'max_height_css_px': 16384,
                    'max_pixels': 16777216, 'max_png_bytes': 33554432}
STATE_TEXT = {'dr_default': 'on load', 'dr_default_2s': 'after 2 s idle in the default state',
              'dr_power_on': '1 s after clicking the power key', 'dr_power_on_2s': 'after 2 s more idle in the playing state',
              'dr_power_off': '1 s after clicking the power key again', 'dr_tick5': '1 s after then clicking tick 5',
              'dr_tick9': '1 s after then clicking tick 9'}
# Which action-sequence screenshots each dynamic condition reads.
DR_MAP = {'DR-01.C1': ['dr_default', 'dr_power_on'], 'DR-01.C2': ['dr_default', 'dr_power_on'],
          'DR-01.C3': ['dr_default', 'dr_power_on'], 'DR-01.C4': ['dr_power_on', 'dr_power_off'],
          'DR-02.C1': ['dr_power_off', 'dr_tick5', 'dr_tick9'],
          'DR-03.C1': ['dr_default', 'dr_default_2s', 'dr_power_on', 'dr_power_on_2s']}


def state_list(rid, condition):
    eid = rid + '.' + condition['id']
    if eid in DR_MAP:
        return list(DR_MAP[eid])
    if condition.get('state') != 'default' or condition.get('viewport') != 'desktop':
        raise ValueError('Unmapped condition state: ' + eid)
    return ['desktop']


def scope_text(condition, st):
    if st == ['desktop']:
        where = 'the full-page screenshot of the default desktop (1280x800) state and its zoom of the content area'
    else:
        where = ('the desktop (1280x800) screenshots taken, in this order, '
                 + '; '.join(STATE_TEXT[s] for s in st))
    return (condition['check'] + ' Judge only this condition, on ' + where + '.'
            ' Do not infer exact styles or thresholds from GT. Missing capture or ambiguous evidence => UNRESOLVED.')


declarations = []
for r in manual['static_requirements'] + manual['dynamic_requirements']:
    for c in r['mandatory_evidence']:
        st = state_list(r['id'], c)
        declarations.append({'requirement_id': r['id'], 'condition_id': c['id'],
            'targets': ['page'], 'assertions': [],
            'judge': {'predicate': 'api_judge', 'property': 'source_condition_visual', 'expected': c['check'],
                      'states': st, 'quantifier': 'single', 'scope': scope_text(c, st), 'mode': 'mandatory', 'targets': ['page']},
            'evidence_requirements': ['computed_styles', 'geometry', 'viewport_screenshot', 'target_crops', 'target_resolution_audit'],
            'coverage_note': 'Source user condition unchanged. Program proofs decide only certain document/pixel facts; otherwise the Judge route remains.'})

design = {'case_id': CASE_ID, 'manual_rules_path': 'rules_drafts/manual_v1/eval_rules.json',
    'input_sha256': sha(CASE / 'input.json'), 'manual_sha256': sha(MANUAL), 'gt_sha256': sha(CASE / 'ground_truth.html'),
    'logical_targets': T, 'bindings': B, 'declarations': declarations,
    'auxiliary_targets': [], 'reference_crop_targets': ['page'],
    'state_templates': states, 'scenarios': scenarios,
    'sampling': {'layout_stability': {'consecutive_equal_samples': 3, 'sample_spacing_ms': 50, 'timeout_ms': 5000},
        'context_margin_px': 16, 'auxiliary_context_targets_by_evidence': {},
        'sampling_gaps': ['Static state 1280x800 only (rules render_baseline).',
                          'The static state adds one full-document image plus one 2x zoom of its content area; supplemental scroll views disabled.',
                          'DR-01..DR-03: one action sequence (load, idle, power on, idle, power off, tick 5, tick 9), 1 s after each click.']},
    'runtime_adapters': {'collector': 'policy-aware v2; JS and permitted external resources enabled', 'no_model_selectors': True},
    'design_notes': ['39 mandatory (33 static + 6 dynamic; score_modules M1 1 / M2 7 / M3 2 set by the user 2026-12-08; module scoring is applied at adjudication); whole-page target only.',
                     'Click points come from case-frozen visible-text locators; a missing point is an evaluator gap (UNRESOLVED).',
                     'Resource/environment gaps remain UNRESOLVED.']}


def ab():
    write_locators()
    save_json(OUT / 'case_declarations.json', design)
    spec = {k: design[k] for k in ['case_id', 'input_sha256', 'manual_sha256', 'logical_targets', 'declarations']}
    spec['contract_version'] = 'evidence-declaration/1.0'
    save_json(OUT / 'evidence_spec.json', spec)
    policy = read_json(POLICY)
    config = {'contract_version': 'case-preparation-config/1.0', 'case_id': CASE_ID,
        'policy_id': policy['policy_id'], 'policy_path': rel(POLICY),
        'output_contract_path': rel(ROUND / 'config/output_contract.json'),
        'manual_rules_path': design['manual_rules_path'], 'auxiliary_targets': [],
        'baseline_font_files': [], 'individual_tolerances': {},
        'font_source': 'Fonts are judged visually from screenshots (SR-09); a font that fails to load leaves the condition UNRESOLVED per render_baseline.resources.',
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
        'condition_transform_path': rel(OUT / 'case_program_proofs.py'),
        'execution_support_paths': [rel(OUT / name) for name in
                                    ('run_paid_evaluation.py', 'case_page_facts.py', 'light_content_zoom.py',
                                     'locators/template.js.txt', 'locators/locate_power.js',
                                     'locators/locate_tick5.js', 'locators/locate_tick9.js')] +
                                   [rel(ROUND / 'config/evaluation_policy.json'),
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
