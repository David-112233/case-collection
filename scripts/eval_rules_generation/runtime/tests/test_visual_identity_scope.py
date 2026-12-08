import unittest

from scripts.eval_rules_generation.runtime.supplemental_facts import visual_identity_gaps
from scripts.eval_rules_generation.preparation.evidence_packet import link_conditions


class VisualIdentityScopeTests(unittest.TestCase):
    def data(self):
        targets = {
            'page': {'members': [{'candidate_id': 'page'}], 'identity_dependencies': []},
            'heading': {'members': [{'candidate_id': 'heading'}], 'identity_dependencies': ['page']},
            'items': {'members': [{'candidate_id': 'item1'}, {'candidate_id': 'item2'}], 'identity_dependencies': ['page']},
            'item.1': {'members': [{'candidate_id': 'item1'}], 'identity_dependencies': ['items']},
            'item.1.number': {'members': [{'candidate_id': 'num1'}], 'identity_dependencies': ['item.1']},
            'item.1.number.text': {'members': [{'candidate_id': 'text1'}], 'identity_dependencies': ['item.1.number']},
            'item.2': {'members': [{'candidate_id': 'item2'}], 'identity_dependencies': ['items']},
            'item.2.number': {'members': [{'candidate_id': 'num2', 'parent_member_id': 'item2'}],
                              'identity_dependencies': ['item.2']},
            'junction': {'members': [{'candidate_id': 'item1'}, {'candidate_id': 'item2'}],
                         'identity_dependencies': ['item.1', 'item.2']},
        }
        for target in targets.values():
            target.update(status='RESOLVED', scope_complete=True)
        certificate = {'targets': targets}
        positional = {'item.1': {'status': 'UNRESOLVED', 'reason': 'STATE_VISUAL_ORDER_CHANGED'},
                      'item.2': {'status': 'PASS', 'reason': 'STATE_VISUAL_IDENTITY_CONFIRMED'}}
        return certificate, positional

    def test_gap_is_limited_to_identity_dependent_targets(self):
        certificate, positional = self.data()
        gaps = visual_identity_gaps(certificate, positional)
        self.assertEqual(set(gaps), {'item.1', 'item.1.number', 'item.1.number.text', 'junction'})
        self.assertEqual(gaps['item.1.number.text']['origin_targets'], ['item.1'])
        for unrelated in ['page', 'heading', 'items', 'item.2', 'item.2.number']:
            self.assertNotIn(unrelated, gaps)
        legacy = {'targets': {'item.1': {'members': [{'candidate_id': 'item1'}]}}}
        self.assertIn('item.1', visual_identity_gaps(legacy, {'item.1': positional['item.1']}))

    def test_link_conditions_blocks_targets_and_context_only_when_affected(self):
        certificate, positional = self.data()
        gaps = visual_identity_gaps(certificate, positional)
        def condition(eid, target, contexts):
            return {'evidence_id': eid, 'targets': [target], 'context_targets': contexts,
                    'required_states': ['initial'], 'applicability': {}, 'judge_request_plan': {}}
        plan = {'conditions': [condition('heading', 'heading', ['page']),
                               condition('number', 'item.1.number', ['item.1']),
                               condition('context_only', 'heading', ['item.1.number.text']),
                               condition('junction_context', 'heading', ['junction']),
                               condition('other_item', 'item.2', ['items'])],
                'state_templates': {'initial': {'iterate': 'once'}}}
        sample = {'sample_id': 's1', 'state_templates': ['initial'], 'capture_status': 'CAPTURED',
                  'snapshot': {'targets': {key: value['members'] for key, value in certificate['targets'].items()}},
                  'target_capture_gaps': gaps}
        rows = {row['evidence_id']: row for row in link_conditions(plan, [sample], certificate)}
        self.assertEqual(rows['heading']['capture_status'], 'CAPTURED')
        self.assertEqual(rows['other_item']['capture_status'], 'CAPTURED')
        self.assertEqual(rows['number']['capture_status'], 'INCOMPLETE')
        self.assertEqual(rows['context_only']['capture_status'], 'INCOMPLETE')
        self.assertEqual(rows['junction_context']['capture_status'], 'INCOMPLETE')
        self.assertIn('item.1.number.text', rows['context_only']['capture_gaps'][0]['targets'])
        # A scroll supplement can change layout identity even when baseline is
        # valid. Its gap must block only conditions which would consume it.
        base = {**sample, 'target_capture_gaps': {}}
        supplemental = {**sample, 'sample_id': 'scroll1', 'supplemental_view': True}
        rows = {row['evidence_id']: row for row in link_conditions(plan, [base, supplemental], certificate)}
        self.assertEqual(rows['heading']['capture_status'], 'CAPTURED')
        self.assertEqual(rows['number']['capture_status'], 'INCOMPLETE')
        self.assertTrue(rows['number']['capture_gaps'][0]['supplemental_view'])


if __name__ == '__main__':
    unittest.main()
