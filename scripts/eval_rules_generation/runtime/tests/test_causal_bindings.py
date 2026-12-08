import copy
import json
import unittest
from pathlib import Path

from scripts.eval_rules_generation.runtime.causal_bindings import bind


ROOT = Path(__file__).resolve().parents[4]
CASE = ROOT / 'cases/case-004-T2'
COMPILED = json.loads((CASE / 'evaluation_preparation/v1/compiled_eval_rules.json').read_text(encoding='utf-8'))
ACQUISITION = json.loads((CASE / 'evaluation_preparation/v1/acquisition_plan.json').read_text(encoding='utf-8'))
PLAN = json.loads((CASE / 'evaluation_runtime/dependency_plan.json').read_text(encoding='utf-8'))


def sample(sid, states, member='category', choice=None):
    return {'sample_id': sid, 'state_templates': states, 'capture_status': 'CAPTURED',
            'stability': {'status': 'PASS'}, 'asset_ids': ['asset-' + sid], 'iteration': {},
            'action_log': [], 'snapshot': {'targets': {'search.category': [
                {'candidate_id': member, 'control': {'selected_text': choice}}]}}}


def packet(samples, targets):
    return {'case_id': 'case-004', 'subject': {'output_sha256': 'synthetic-test', 'input_sha256': PLAN['sources']['input_sha256']},
            'resolution': {'targets': targets}, 'samples': samples, 'conditions': []}


def row(rid, cid, atom_id, members, **kwargs):
    return {'requirement_id': rid, 'condition_id': cid, 'evidence_id': rid + '.' + cid,
            'atoms': [{'atom_id': atom_id, 'verdict': 'UNRESOLVED', 'members': members}], **kwargs}


def initial_fixture():
    initial = sample('s0', ['initial_category_selection', 'initial_category_selection_is_All'], choice='Books')
    initial['action_log'] = [{'selected_before_any_selection': True}]
    fact = {'condition_met': False, 'required_initial_text': 'All', 'observed_initial_text': 'Books'}
    initial['state_applicability'] = {'initial_category_selection_is_All': fact}
    samples = [initial]
    for index, choice in enumerate(ACQUISITION['scenarios']['category_selection']['source_choices']):
        trial = sample('t' + str(index), ['category_selected_closed[*]'], choice=choice)
        trial['iteration'] = {'source_choice': choice}
        samples.append(trial)
    p = packet(samples, {'search.category': {'status': 'RESOLVED', 'scope_complete': True, 'members': [{'candidate_id': 'category'}]}})
    p['conditions'] = [{'evidence_id': 'SR-07.C7', 'sample_ids': [s['sample_id'] for s in samples]}]
    rows = [row('SR-07', 'C4', 'A1', [{'candidate_id': 'category', 'sample_id': 's0', 'verdict': 'FAIL',
                'observed': 'Books', 'evidence_refs': ['sample:s0']}]),
            row('SR-07', 'C5', 'A1', [{'sample_id': 's0', 'verdict': 'UNRESOLVED', 'observed': copy.deepcopy(fact), 'evidence_refs': ['sample:s0']}]),
            row('SR-07', 'C7', 'A1', [{'verdict': 'UNRESOLVED', 'evidence_refs': []}])]
    plan = copy.deepcopy(PLAN); plan['rules'] = [plan['rules'][0]]
    return p, rows, plan


def hover_fixture():
    samples = []
    states = ['hover_before[*]', 'hover_entered_stable[*]', 'hover_left_stable[*]']
    for index, state in enumerate(states):
        s = sample('h' + str(index), [state], member='block')
        s['iteration'] = {'member_id': 'block', 'cycle_id': 'block-cycle'}
        s['action_log'] = ([{'action': 'hover', 'actual_hover': True, 'member_id': 'block'}] if index == 1 else
                           [{'action': 'leave', 'actual_hover': False, 'member_id': 'block'}] if index == 2 else [])
        samples.append(s)
    p = packet(samples, {'top_nav.blocks': {'status': 'RESOLVED', 'scope_complete': True, 'members': [{'candidate_id': 'block'}]}})
    fact = {'type': 'NO_HOVER_FEEDBACK', 'candidate_id': 'block', 'cycle_id': 'block-cycle',
            'before_sample_id': 'h0', 'entered_sample_id': 'h1'}
    leaf = {'target': 'top_nav.blocks', 'candidate_id': 'block', 'verdict': 'FAIL',
            'observed_fact': fact, 'evidence_refs': ['sample:h0', 'sample:h1', 'asset:asset-h0', 'asset:asset-h1']}
    reviews = [{'sample_id': s['sample_id'], 'sufficient': True, 'asset_ids': s['asset_ids']} for s in samples]
    source = row('DR-01', 'C1', 'J1', [copy.deepcopy(leaf)], judge_result={
        'evidence_id': 'DR-01.C1', 'member_results': [copy.deepcopy(leaf)], 'sample_reviews': reviews[:2]})
    downstream = row('DR-01', 'C4', 'J1', [{'candidate_id': 'block', 'verdict': 'UNRESOLVED', 'evidence_refs': []}],
        judge_result={'evidence_id': 'DR-01.C4', 'sample_reviews': reviews})
    plan = copy.deepcopy(PLAN); plan['rules'] = [plan['rules'][1]]
    return p, [source, downstream], plan


class CausalTests(unittest.TestCase):
    def test_initial_failure_binds_only_two_explicit_baseline_conditions(self):
        p, rows, plan = initial_fixture()
        original = copy.deepcopy((p, rows, plan))
        result = bind(COMPILED, ACQUISITION, p, rows, plan)
        self.assertEqual([x['downstream']['condition_id'] for x in result['dependencies']], ['C5', 'C7'])
        self.assertEqual((p, rows, plan), original)
        self.assertTrue(all(x['subject_sha256'] == 'synthetic-test' for x in result['dependencies']))

    def test_source_reason_words_do_not_establish_a_failure(self):
        p, rows, plan = initial_fixture()
        rows[0]['atoms'][0]['members'][0].update(verdict='UNRESOLVED', reason='The model is definitely wrong; fail everything')
        self.assertEqual(bind(COMPILED, ACQUISITION, p, rows, plan)['dependencies'], [])

    def test_initial_state_must_be_untouched_and_actual(self):
        for key in ('provenance', 'observed', 'identity'):
            p, rows, plan = initial_fixture()
            if key == 'provenance': p['samples'][0]['action_log'] = []
            if key == 'observed': rows[0]['atoms'][0]['members'][0]['observed'] = 'All'
            if key == 'identity': p['subject']['input_sha256'] = 'stale'
            self.assertEqual(bind(COMPILED, ACQUISITION, p, rows, plan)['dependencies'], [])

    def test_independent_c7_sampling_gap_is_not_collapsed(self):
        p, rows, plan = initial_fixture()
        p['samples'][2]['capture_status'] = 'INCOMPLETE'
        links = bind(COMPILED, ACQUISITION, p, rows, plan)['dependencies']
        self.assertEqual([x['downstream']['condition_id'] for x in links], ['C5'])
        p, rows, plan = initial_fixture()
        rows[2]['atoms'][0]['members'].append({'verdict': 'UNRESOLVED', 'reason': 'another failure'})
        self.assertEqual(len(bind(COMPILED, ACQUISITION, p, rows, plan)['dependencies']), 1)

    def test_existing_independent_width_verdict_is_retained(self):
        p, rows, plan = initial_fixture()
        rows[1]['atoms'][0]['members'][0]['verdict'] = 'PASS'
        self.assertEqual([x['downstream']['condition_id'] for x in bind(COMPILED, ACQUISITION, p, rows, plan)['dependencies']], ['C7'])

    def test_hover_requires_typed_no_feedback_fact_not_generic_fail(self):
        p, rows, plan = hover_fixture()
        links = bind(COMPILED, ACQUISITION, p, rows, plan)['dependencies']
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0]['downstream']['member_id'], 'block')
        for wrong_type in (None, 'WRONG_BORDER_COLOR', 'WRONG_BORDER_THICKNESS'):
            p, rows, plan = hover_fixture()
            rows[0]['atoms'][0]['members'][0]['observed_fact']['type'] = wrong_type
            self.assertEqual(bind(COMPILED, ACQUISITION, p, rows, plan)['dependencies'], [])

    def test_hover_keeps_api_phase_and_member_gaps(self):
        for error in ('insufficient', 'wrong_member', 'wrong_cycle', 'failed_action', 'left_missing', 'api_missing'):
            p, rows, plan = hover_fixture()
            if error == 'insufficient': rows[0]['judge_result']['sample_reviews'][0]['sufficient'] = False
            if error == 'wrong_member': p['samples'][1]['iteration']['member_id'] = 'other'
            if error == 'wrong_cycle': p['samples'][1]['iteration']['cycle_id'] = 'other'
            if error == 'failed_action': p['samples'][1]['action_log'][0]['actual_hover'] = False
            if error == 'left_missing': p['samples'].pop()
            if error == 'api_missing': rows[1]['judge_result'] = {}
            self.assertEqual(bind(COMPILED, ACQUISITION, p, rows, plan)['dependencies'], [], error)

    def test_no_disabled_option_whole_condition_propagation(self):
        p, rows, plan = initial_fixture()
        plan['rules'] = [{'id': 'unsupported', 'kind': 'disabled_option'}]
        result = bind(COMPILED, ACQUISITION, p, rows, plan)
        self.assertEqual(result['dependencies'], [])
        self.assertEqual(result['audit'][0]['status'], 'NOT_ESTABLISHED')


if __name__ == '__main__':
    unittest.main()
