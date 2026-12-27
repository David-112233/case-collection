"""Case-255 manual_v1: explicit preparation from source rules; never reads model HTML.

Copied from case-253 (whole-page document_surface target, one full-document image per static state, program proofs
before the Judge). Case-255 differences: static states from render_baseline (1280x900 for every static condition;
1920x1080, 1280x640 and 500x800 only for SR-01.C11-C15); interaction sequences for DR-01..DR-03 with the case-local
operations of case_actions.py (targets located by the texts and native controls the input names); one enlarged image
of the region a condition is about (detail_render.py) instead of the upscaled zoom. Every Chromium launch adds the
SwiftShader flags. Rules frozen 2026-12-27 by the user's words; no model output exists yet.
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
import case_actions  # noqa: E402
case_actions.install()

OUT = Path(__file__).resolve().parent
CASE = OUT.parents[1]
ROUND = CASE.parents[1]
RT = CASE / 'evaluation/runtime'
ROUND_POLICY = ROUND / 'config/evaluation_policy_runtime.json'
# Cloud run (2026-12-27): the round policy with only policy_id, host platform and browser version set to the
# real cloud environment (evaluation_policy_cloud.json, cloud_environment_record). On the round's own machine
# set CASE255_POLICY=round to use ROUND_POLICY unchanged, then rebuild every stage and the release.
POLICY = ROUND_POLICY if os.environ.get('CASE255_POLICY') == 'round' else OUT / 'evaluation_policy_cloud.json'
MANUAL = CASE / 'rules_drafts/manual_v1/eval_rules.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
manual = read_json(MANUAL)
CASE_ID = 'case-255'

T = {'page': {'description': 'Entire page painting surface: a settings panel on the left and a social feed with a folded comment area on the right', 'cardinality': 'single'}}
B = {'page': {'kind': 'single', 'selector': 'body', 'semantic_parent': None,
              'role_projection': 'semantic_object', 'scope': 'Entire page painting surface'}}
RC = {'page': {'mode': 'document_surface'}}

VIEWPORTS = {'wide': (1280, 900), 'xwide': (1920, 1080), 'short': (1280, 640), 'narrow': (500, 800)}
states = {key: {'scenario': 'initial_' + key, 'phase': 'initial', 'iterate': 'none',
                'allow_supplemental_views': False} for key in VIEWPORTS}
scenarios = {'initial_' + key: {'driver': 'capture_initial', 'phases': ['initial'],
             'viewport': {'width': w, 'height': h}, 'targets': 'all_logical_targets',
             'capture_targets': ['page'],
             'restore': 'isolated page; scroll top, pointer outside, blur before capture; dispose afterwards'}
             for key, (w, h) in VIEWPORTS.items()}

# Interactions at 1280x900: one isolated page per sequence; operations are case_actions.py (press value "case:<name>").
def op(name):
    return {'action': 'press', 'value': 'case:' + name}


def shot(state, label):
    return {'action': 'capture', 'capture_states': [state], 'observation_label': label}


OUTSIDE = {'action': 'pointer_outside'}
SEQUENCES = {
    'dr_still': [OUTSIDE, shot('dr_idle_0', 'loaded, pointer outside'), {'action': 'wait', 'ms': 2000}, shot('dr_idle_2s', 'after 2 s idle'),
                 op('drag_page_hold'), shot('dr_drag_hold', 'dragging about 300 px on the blank right side, button still held'),
                 op('drag_page_release'), shot('dr_drag_released', 'drag released')],
    'dr_open': [OUTSIDE, shot('dr_open_default', 'loaded, pointer outside'), op('hover_open'), shot('dr_hover', 'pointer on Open'),
                op('leave'), shot('dr_left', 'pointer moved away'), op('press_open'), shot('dr_pressed', 'mouse button held on Open for 0.3 s'),
                op('release_away'), shot('dr_released', 'released, pointer moved away')],
    'dr_click': [OUTSIDE, shot('dr_click_default', 'loaded, pointer outside'), op('click_open'), shot('dr_clicked', '1.5 s after clicking Open, pointer away')],
    'dr_controls': [OUTSIDE, shot('dr_controls_default', 'loaded, pointer outside'), op('drag_sliders'),
                    shot('dr_sliders_moved', 'each slider dragged by a quarter of its track (Time left, the others right)'),
                    op('click_checkbox'), shot('dr_checked', 'checkbox clicked once'), op('click_checkbox'), shot('dr_unchecked', 'checkbox clicked again')],
    'dr_typing': [OUTSIDE, shot('dr_typing_default', 'loaded'), op('type_fields'), shot('dr_typed', 'hello typed into both fields')],
    'dr_more': [OUTSIDE, shot('dr_more_default', 'loaded, pointer outside'), op('click_more'), shot('dr_more_clicked', '1.5 s after clicking See 5 More Posts')],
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
# 1280x640 is left out: a full-document image shows the part the input wants cut off at the window's bottom edge
# (body overflow hidden), so SR-01.C15 is judged on the 1280x640 viewport image itself.
DOCUMENT_CONTEXT = {'enabled': True, 'scenarios': ['initial_' + key for key in VIEWPORTS if key != 'short'],
                    'max_width_css_px': 4096, 'max_height_css_px': 16384,
                    'max_pixels': 16777216, 'max_png_bytes': 33554432}
STATE_TEXT = {'wide': '1280x900', 'xwide': '1920x1080', 'short': '1280x640', 'narrow': '500x800'}
RULE_STATES = {
    'idle': ['dr_idle_0', 'dr_idle_2s'],
    'drag_page': ['dr_idle_2s', 'dr_drag_hold', 'dr_drag_released'],
    'hover_then_leave': ['dr_open_default', 'dr_hover', 'dr_left'],
    'mouse_down_up': ['dr_open_default', 'dr_pressed', 'dr_released'],
    'click_open': ['dr_click_default', 'dr_clicked'],
    'operate_controls': ['dr_controls_default', 'dr_sliders_moved', 'dr_checked', 'dr_unchecked'],
    'type_text': ['dr_typing_default', 'dr_typed'],
    'click_more': ['dr_more_default', 'dr_more_clicked'],
}


def state_list(condition):
    if condition['state'] in RULE_STATES:
        return list(RULE_STATES[condition['state']])
    if condition['state'] != 'default':
        raise ValueError('Unknown rule state: ' + condition['state'])
    return list(condition['sample_viewports'])


# The compiler drops a rule's `note`, so the two notes of these rules go into the Judge's scope text. The first one says
# how the unfolded height is found; it named the program, which does not measure it, so only the method is passed on.
JUDGE_NOTES = {
    '摊平高度由程序按同样文字在平铺评论里的行高估算。': '摊平高度按同样文字在平铺评论里的行高估算。',
    '哪一行落在哪一段取决于字体的行高，差一行不判不满足。': '哪一行落在哪一段取决于字体的行高，差一行不判不满足。',
}
_notes = {c['note'] for r in manual['static_requirements'] + manual['dynamic_requirements'] for c in r['mandatory_evidence'] if c.get('note')}
if _notes != set(JUDGE_NOTES):
    raise ValueError('A rule note is not carried to the Judge: ' + str(_notes ^ set(JUDGE_NOTES)))


def scope_text(condition, st):
    if st[0].startswith('dr_'):
        where = 'the 1280x900 screenshots of one interaction, in this order: ' + '; '.join(SHOT_LABELS[s] for s in st)
    else:
        where = 'the page screenshot at ' + ', '.join(STATE_TEXT[s] for s in st) + ' (what a person sees; the whole document when the page scrolls) and the enlarged image of the region it is about where attached'
    return (condition['check'] + JUDGE_NOTES.get(condition.get('note'), '') + ' Judge only this condition, on ' + where + '.'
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
        'sampling_gaps': ['Static states 1280x900, 1920x1080, 1280x640 and 500x800 (rules render_baseline); the last three only feed SR-01.C11-C15.',
                          'Each static state adds one full-document image; supplemental scroll views disabled to avoid duplicate images.',
                          'Conditions about the panel, the feed, the fold or the Open button also get one enlarged image of that region (detail_render.py).',
                          'Interactions: six sequences on isolated pages (case_actions.py); a target that cannot be located is an evaluator gap (UNRESOLVED).',
                          'Every Chromium launch adds the SwiftShader software-rendering flags (swiftshader_launch.py).']},
    'runtime_adapters': {'collector': 'policy-aware v2; JS and permitted external resources enabled', 'no_model_selectors': True},
    'design_notes': ['202 mandatory (186 static + 16 dynamic; score_modules M1 1.0 / M2 1.5 / M3 2.0 / M4 5.5 set by the user 2026-12-27; module scoring is applied at adjudication); whole-page target only.',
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
        'font_source': 'input asks only for a sans-serif family; no font file is required',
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
                                    ('run_paid_evaluation.py', 'case_page_facts.py', 'light_content_zoom.py', 'detail_render.py', 'page_scroll.py', 'swiftshader_launch.py',
                                     'case_actions.py', 'page_inventory.js')] +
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
