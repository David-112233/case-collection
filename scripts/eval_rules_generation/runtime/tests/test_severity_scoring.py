"""DEC-038 wiring: confirmed FAIL Evidence -> severity grading -> Evidence-level scoring.

Synthetic rows and a fake API caller only; no browser, no network, no model output.
"""
import json
import tempfile
import unittest
from pathlib import Path

from scripts.eval_rules_generation.runtime.aggregate_scores import aggregate
from scripts.eval_rules_generation.runtime.severity import grade, source_contexts

POLICY = json.loads((Path(__file__).resolve().parents[2] / 'preparation/evaluation_policy.json').read_text(encoding='utf-8'))['scoring_policy']
PUBLICATION = {'enabled': True, 'release_ready': True, 'identity_valid': True,
               'environment_valid': True, 'subject_kind': 'model_output', 'subject_sha256': 'synthetic-test'}
COMPILED = {'case_id': 'synthetic', 'quality_gate': [],
            'requirements': [{'id': 'R1', 'dimension': 'static', 'description': 'A titled card.',
                              'conditions': [{'id': 'C1', 'mandatory': True, 'source_check': 'The card shows the exact title.',
                                              'assertions': [{'id': 'A1'}], 'judge': None},
                                             {'id': 'C2', 'mandatory': True, 'source_check': 'The card has rounded corners.',
                                              'assertions': [{'id': 'A1'}], 'judge': None}]},
                             {'id': 'R2', 'dimension': 'dynamic', 'description': 'Hover feedback.',
                              'conditions': [{'id': 'C1', 'mandatory': True, 'source_check': 'Hovering raises the card.',
                                              'assertions': [{'id': 'A1'}], 'judge': None}]}]}


def row(rid, cid, verdict, reason='observed'):
    return {'evidence_id': rid + '.' + cid, 'requirement_id': rid, 'condition_id': cid, 'mandatory': True,
            'verdict': verdict, 'atoms': [{'atom_id': 'A1', 'verdict': verdict, 'reason': reason,
                                           'evidence_refs': ['sample:s0']}]}


def fake_api(levels):
    def call(prompt, images):
        request = json.loads(prompt.split('FAILURE_DATA\n', 1)[1])
        level = levels[request['evidence_id']]
        deduction = {'light': 0.5, 'medium': 1.0, 'severe': 1.5}.get(level)
        answer = {'evidence_id': request['evidence_id'], 'status': 'SCORED' if deduction else 'UNRESOLVED',
                  'deduction': deduction, 'level': level if deduction else None,
                  'reason': 'Synthetic impact explanation.', 'evidence_refs': request['allowed_evidence_refs']}
        return {'content': json.dumps(answer), 'model': 'synthetic-model', 'finish_reason': 'stop'}
    return call


CONFIG = {'enabled': True, 'model': 'synthetic-model', 'accepted_response_models': ['synthetic-model'], 'max_attempts': 1}


class SeverityScoringTests(unittest.TestCase):
    def run_case(self, levels, config=CONFIG, use_fake_api=True):
        rows = [row('R1', 'C1', 'FAIL', 'Title text differs.'), row('R1', 'C2', 'FAIL', 'Corners are square.'),
                row('R2', 'C1', 'PASS')]
        first = aggregate(COMPILED, rows, [], PUBLICATION, scoring_policy=POLICY)
        failed = [c for r in first['requirements'] for c in r['conditions'] if c['verdict'] == 'FAIL']
        with tempfile.TemporaryDirectory() as tmp:
            bundle = grade(COMPILED, failed, None, None, config, Path(tmp) / 'severity',
                           call=fake_api(levels) if use_fake_api else None)
        severities = {r['evidence_id']: r for r in bundle['results']}
        return bundle, aggregate(COMPILED, rows, [], PUBLICATION, severities=severities, scoring_policy=POLICY)

    def test_contexts_keep_exact_condition_text(self):
        self.assertEqual(source_contexts(COMPILED)['R1.C2']['source_condition'], 'The card has rounded corners.')

    def test_graded_failures_accumulate_within_requirement(self):
        bundle, result = self.run_case({'R1.C1': 'severe', 'R1.C2': 'light'})
        self.assertEqual(bundle['status'], 'COMPLETE')
        self.assertEqual(bundle['severity_source']['kind'], 'api')
        self.assertEqual(result['diagnostics']['dimensions']['static']['deduction'], 2.0)
        self.assertEqual(result['formal_score'], 0.5 * 8 + 0.5 * 10)
        self.assertEqual(result['scoring_version'], 'evidence-severity/1.0')
        self.assertNotIn('failed_requirements', result['diagnostics']['dimensions']['static'])

    def test_unresolved_severity_is_not_imputed(self):
        bundle, result = self.run_case({'R1.C1': 'severe', 'R1.C2': 'unknown'})
        self.assertEqual(bundle['status'], 'PARTIAL')
        self.assertIsNone(result['formal_score'])
        self.assertEqual(result['diagnostics']['dimensions']['static']['deduction'], 1.5)
        self.assertEqual(result['diagnostics']['ungraded_failed_evidence'], 1)

    def test_disabled_severity_api_blocks_formal_score(self):
        bundle, result = self.run_case({}, {**CONFIG, 'enabled': False}, use_fake_api=False)
        self.assertTrue(all(r['status'] == 'UNRESOLVED' for r in bundle['results']))
        self.assertIsNone(result['formal_score'])
        self.assertEqual(result['publication_status'], 'PARTIAL')


if __name__ == '__main__':
    unittest.main()
