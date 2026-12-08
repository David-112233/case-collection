"""Real Chromium native-select counterexamples and finite branch attribution."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

from scripts.eval_rules_generation.runtime.native_actions import run_selection
from scripts.eval_rules_generation.runtime.evidence_collector import RuntimeRecorder
from scripts.eval_rules_generation.runtime.dependency_branches import adapt
from scripts.eval_rules_generation.runtime.aggregate_scores import aggregate


ROOT = Path(__file__).resolve().parents[4]
CASE = ROOT / 'cases/case-004-T2'
COMPILED = json.loads((CASE / 'evaluation_preparation/v1/compiled_eval_rules.json').read_text(encoding='utf-8'))
PLAN = json.loads((CASE / 'evaluation_preparation/v1/acquisition_plan.json').read_text(encoding='utf-8'))
DEPENDENCIES = json.loads((CASE / 'evaluation_runtime/dependency_plan.json').read_text(encoding='utf-8'))
CHOICES = PLAN['scenarios']['category_selection']['source_choices']


def fixture(disabled_control=False):
    options = []
    for index, text in enumerate(CHOICES):
        option = f'<option id="o{index}"' + (' disabled' if index == 1 else '') + '>' + text + '</option>'
        options.append('<optgroup disabled label="Unavailable">' + option + '</optgroup>' if index == 2 else option)
    return '<!DOCTYPE html><html><head><style>body{margin:20px;font:16px Arial}select,input,button{height:40px}#search{display:flex;width:900px}</style></head><body><div id="search"><select id="category"' + (' disabled' if disabled_control else '') + '>' + ''.join(options) + '</select><input id="input"><button id="button">Search</button></div></body></html>'


def certificate():
    targets = {}
    for key, selector, ident in [('search', '#search', 'search'), ('search.category', '#category', 'category'),
                                 ('search.input', '#input', 'input'), ('search.button', '#button', 'button')]:
        targets[key] = {'status': 'RESOLVED', 'scope_complete': True,
                        'members': [{'candidate_id': ident, 'selector': selector, 'kind': 'element'}]}
    targets['search.category.options'] = {'status': 'RESOLVED', 'scope_complete': True,
        'members': [{'candidate_id': 'option-' + str(i), 'selector': '#o' + str(i), 'kind': 'element'} for i in range(len(CHOICES))]}
    return {'targets': targets}


def make_rows():
    return [{'requirement_id': 'SR-07', 'condition_id': cid, 'evidence_id': 'SR-07.' + cid,
             'verdict': 'UNRESOLVED', 'atoms': [{'atom_id': aid, 'verdict': 'UNRESOLVED', 'members': [], 'evidence_refs': []}]}
            for cid, aid in [('C1', 'A1'), ('C8', 'J1')]]


class NativeDependenciesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)
        cls.packets = {}
        for whole_disabled in (False, True):
            page = cls.browser.new_page(viewport={'width': 1280, 'height': 900}, java_script_enabled=False)
            source = fixture(whole_disabled)
            page.set_content(source)
            out = Path(cls.temp.name) / ('control-disabled' if whole_disabled else 'options-disabled')
            rec = RuntimeRecorder(page, PLAN, certificate(), out)
            outcome = run_selection(rec, 'category_selection')
            cls.packets[whole_disabled] = {'case_id': 'case-004', 'subject': {
                'output_sha256': hashlib.sha256(source.encode()).hexdigest(), 'input_sha256': COMPILED['sources']['input_sha256']},
                'resolution': certificate(), 'samples': rec.samples, 'assets': rec.assets, 'scenario_outcomes': [outcome]}
            page.close()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.temp.cleanup()

    def test_real_native_disabled_and_optgroup_disabled_are_separate_branches(self):
        outcome = self.packets[False]['scenario_outcomes'][0]
        self.assertEqual([b['source_choice'] for b in outcome['selection_branches']], CHOICES)
        blocked = [b['source_choice'] for b in outcome['selection_branches'] if b['status'] == 'MODEL_ACTION_BLOCKED']
        self.assertEqual(blocked, ['Books', 'Electronics'])
        gaps = [g for g in outcome['action_gaps'] if g['blocks_requested_state']]
        self.assertTrue(all(g['type'] == 'NATIVE_OPTION_EFFECTIVELY_DISABLED' and g['identity_complete'] for g in gaps))
        self.assertEqual(outcome['restore'], 'PASS')

    def test_disabled_control_keeps_its_already_selected_state_observable(self):
        outcome = self.packets[True]['scenario_outcomes'][0]
        self.assertEqual(outcome['selection_branches'][0]['status'], 'OBSERVED_EXISTING_STATE')
        self.assertEqual(sum(b['status'] == 'MODEL_ACTION_BLOCKED' for b in outcome['selection_branches']), 7)
        adapted = adapt(COMPILED, PLAN, self.packets[True], make_rows(), DEPENDENCIES)
        self.assertEqual(len(adapted['dependencies']), 7)
        self.assertEqual([b['source_choice'] for b in adapted['judge_branches']], ['All'])

    def test_adapter_only_binds_blocked_choices_and_leaves_others_unjudged(self):
        rows = make_rows()
        original = copy.deepcopy(rows)
        result = adapt(COMPILED, PLAN, self.packets[False], rows, DEPENDENCIES)
        self.assertEqual(rows, original)
        self.assertEqual([l['downstream']['branch_id'] for l in result['dependencies']], ['Books', 'Electronics'])
        branches = result['condition_rows'][1]['atoms'][0]['members']
        self.assertEqual([b['branch_id'] for b in branches], CHOICES)
        self.assertTrue(all(b['verdict'] == 'UNRESOLVED' for b in branches))
        self.assertEqual(len(result['judge_branches']), 6)
        self.assertEqual(result['condition_rows'][0]['verdict'], 'FAIL')
        self.assertTrue(any(m.get('preserved_prior_evaluation') for m in result['condition_rows'][0]['atoms'][0]['members']))

    def test_action_timeout_or_missing_screenshot_is_not_disabled_proof(self):
        packet = copy.deepcopy(self.packets[False])
        packet['scenario_outcomes'][0]['action_gaps'][0]['type'] = 'EVALUATOR_ACTION_OR_CAPTURE_FAILED'
        result = adapt(COMPILED, PLAN, packet, make_rows(), DEPENDENCIES)
        self.assertEqual([l['downstream']['branch_id'] for l in result['dependencies']], ['Electronics'])
        packet = copy.deepcopy(self.packets[False])
        sid = packet['scenario_outcomes'][0]['action_gaps'][0]['before_sample_id']
        next(s for s in packet['samples'] if s['sample_id'] == sid)['capture_status'] = 'INCOMPLETE'
        self.assertEqual(len(adapt(COMPILED, PLAN, packet, make_rows(), DEPENDENCIES)['dependencies']), 1)

    def test_existing_unpartitioned_judge_result_is_never_overwritten(self):
        rows = make_rows()
        rows[1]['atoms'][0]['members'] = [{'target': 'search.category', 'candidate_id': 'category', 'verdict': 'FAIL',
                                         'evidence_refs': ['asset:original-visual-fail']}]
        original = copy.deepcopy(rows)
        result = adapt(COMPILED, PLAN, self.packets[False], rows, DEPENDENCIES)
        self.assertEqual(result['condition_rows'], original)
        self.assertEqual(result['dependencies'], [])

    def test_visual_uncertainty_survives_and_missing_state_mirror_is_precise(self):
        rows = make_rows()
        members, mirrors = [], []
        for choice in CHOICES:
            blocked = choice in {'Books', 'Electronics'}
            gap = {'type': 'MISSING_SOURCE_CHOICE_STATE', 'target': 'search.category', 'candidate_id': 'category', 'branch_id': choice}
            member = {'target': 'search.category', 'candidate_id': 'category', 'branch_id': choice,
                      'verdict': 'UNRESOLVED' if blocked else 'PASS', 'evidence_refs': [] if blocked else ['asset:synthetic-label'],
                      'independent_unresolved': [gap] if blocked else []}
            if blocked: mirrors.append(copy.deepcopy(gap))
            members.append(member)
        rows[1]['atoms'][0]['members'] = members
        rows[1]['judge_result'] = {'independent_unresolved': mirrors}
        # Books has an additional real visual/API gap; it is not converted.
        members[1]['independent_unresolved'].append({'type': 'UNREADABLE_IMAGE', 'branch_id': 'Books'})
        result = adapt(COMPILED, PLAN, self.packets[False], rows, DEPENDENCIES)
        self.assertEqual([l['downstream']['branch_id'] for l in result['dependencies']], ['Electronics'])
        scoring = copy.deepcopy(COMPILED)
        scoring['requirements'] = [copy.deepcopy(next(r for r in COMPILED['requirements'] if r['id'] == 'SR-07'))]
        scoring['requirements'][0]['conditions'] = [c for c in scoring['requirements'][0]['conditions'] if c['id'] in {'C1', 'C8'}]
        gates = [{'gate_id': 'G' + str(i), 'verdict': 'PASS', 'fatal': i == 1, 'facts': [], 'unresolved': []} for i in range(1, 5)]
        scored = aggregate(scoring, result['condition_rows'], gates,
                           {'subject_sha256': self.packets[False]['subject']['output_sha256']}, result['dependencies'])
        c8 = scored['requirements'][0]['conditions'][1]
        self.assertEqual(next(m for m in c8['atoms'][0]['members'] if m['branch_id'] == 'Electronics')['verdict'], 'FAIL')
        self.assertEqual(next(m for m in c8['atoms'][0]['members'] if m['branch_id'] == 'Books')['verdict'], 'UNRESOLVED')
        self.assertEqual(c8['resolved_judge_mirrors'], [mirrors[1]])
        self.assertTrue(any('UNREADABLE_IMAGE' in str(g) for g in scored['unresolved']))
        self.assertIsNone(scored['formal_score'])


if __name__ == '__main__':
    unittest.main()
