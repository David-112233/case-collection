"""Case-256 manual_v1: explicit preparation from source rules; never reads model HTML.

Adapted from case-254: whole-page document_surface target, one full-document image per static state plus
case-local 2x zooms of fixed regions, program proofs before the Judge. Case-256 differences: two static
states from render_baseline (wide 1280x900 for every condition; narrow 768x1024 only for the four
conditions whose sample_viewports list it: fills the width, height ratio, proportional scaling, no
horizontal scrolling); no dynamic requirement (motion_constraints is empty), so no action sequence.
Every Chromium launch adds the SwiftShader flags (swiftshader_launch.py). Rules frozen 2026-12-27 by the
user's words ("好的，可以冻结") before generation; the GT self-check may still correct them before generation.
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
# set CASE256_POLICY=round to use ROUND_POLICY unchanged, then rebuild every stage and the release.
POLICY = ROUND_POLICY if os.environ.get('CASE256_POLICY') == 'round' else OUT / 'evaluation_policy_cloud.json'
MANUAL = CASE / 'rules_drafts/manual_v1/eval_rules.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
manual = read_json(MANUAL)
CASE_ID = 'case-256'

T = {'page': {'description': 'Entire page painting surface: a portrait poster with a border and four overlapping thick 3D capital letters O, K, A, Y', 'cardinality': 'single'}}
B = {'page': {'kind': 'single', 'selector': 'body', 'semantic_parent': None,
              'role_projection': 'semantic_object', 'scope': 'Entire page painting surface'}}
RC = {'page': {'mode': 'document_surface'}}

VIEWPORTS = {'wide': (1280, 900), 'narrow': (768, 1024)}
STATES_BY_VIEWPORT = {'wide': ['wide'], 'narrow': ['narrow']}
states = {key: {'scenario': 'initial_' + key, 'phase': 'initial', 'iterate': 'none',
                'allow_supplemental_views': False} for key in VIEWPORTS}
scenarios = {'initial_' + key: {'driver': 'capture_initial', 'phases': ['initial'],
             'viewport': {'width': w, 'height': h}, 'targets': 'all_logical_targets',
             'capture_targets': ['page'],
             'restore': 'isolated page; scroll top, pointer outside, blur before capture; dispose afterwards'}
             for key, (w, h) in VIEWPORTS.items()}
DOCUMENT_CONTEXT = {'enabled': True, 'scenarios': ['initial_' + key for key in VIEWPORTS],
                    'max_width_css_px': 4096, 'max_height_css_px': 16384,
                    'max_pixels': 16777216, 'max_png_bytes': 33554432}
STATE_TEXT = {'wide': 'wide (1280x900)', 'narrow': 'narrow (768x1024)'}


def state_list(condition):
    viewports = condition['sample_viewports']
    return [s for v in viewports for s in STATES_BY_VIEWPORT[v]]


# The compiler drops a rule's `note`, so it never reached the Judge. Notes go in the scope text word for word. The notes
# of SR-03.C9 and SR-09.C4 also say that an upright letter is charged there only, not again by the angle conditions;
# the angle conditions get that same waiver, because the Judge reads each condition by itself.
UPRIGHT = {eid: '字母摆正、没有倾斜时，由 %s 判，本条不判。' % by for by, eids in
           {'SR-03.C9': ('SR-06.C8', 'SR-07.C5', 'SR-08.C5'), 'SR-09.C4': ('SR-09.C5',)}.items() for eid in eids}
NOT_JUDGED = '（“不判”“不看”的情形不算不满足，不因此给 FAIL；看得见的其余内容照常判，没有其他问题就是 PASS。）'


def note_text(eid, condition):
    note = condition.get('note', '') + UPRIGHT.get(eid, '')
    if not note:
        return ''
    return ' 备注：' + note + (NOT_JUDGED if '不判' in note or '不看' in note else '')


def scope_text(eid, condition, st):
    where = ('the full-page screenshot of the ' + ', '.join(STATE_TEXT[s] for s in st)
             + (' states' if len(st) > 1 else ' state') + ' and its 2x zooms of fixed regions')
    return (condition['check'] + note_text(eid, condition) + ' Judge only this condition, on ' + where + '.'
            ' Do not infer exact styles or thresholds from GT. Missing capture or ambiguous evidence => UNRESOLVED.')


declarations = []
for r in manual['static_requirements'] + manual['dynamic_requirements']:
    for c in r['mandatory_evidence']:
        st = state_list(c)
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
        'sampling_gaps': ['Static states 1280x900 and 768x1024 (rules render_baseline); narrow only feeds the conditions whose sample_viewports list it.',
                          'Each static state adds one full-document image plus 2x zooms of four fixed regions (light_content_zoom.py): the hole of O, the top of K, the band where the two letter rows meet, and the lower left with the hole of A. The rules mention 3x detail crops; the 2x zooms replace them to keep the prompt lean.',
                          'Vertical scrolling and overflow are measured by the program probe.',
                          'Every Chromium launch adds the SwiftShader software-rendering flags (swiftshader_launch.py).']},
    'runtime_adapters': {'collector': 'policy-aware v2; JS and permitted external resources enabled', 'no_model_selectors': True},
    'design_notes': ['79 mandatory static conditions, no dynamic requirement; score_modules M1 1.0 / M2 0.5 / M3 8.5 set by the user 2026-12-27; module scoring is applied at adjudication; whole-page target only.',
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
        'font_source': 'input asks for extra-heavy sans-serif capitals and names no font; any font or drawn shape is allowed, font stylesheets are allowed by output contract v2',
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
                                    ('run_paid_evaluation.py', 'case_page_facts.py', 'light_content_zoom.py', 'visible_page.py', 'swiftshader_launch.py')] +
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
