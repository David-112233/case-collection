"""Gate and publication counterexamples; only synthetic documents plus fixed GT."""
import copy
import unittest
from pathlib import Path

from scripts.eval_rules_generation.runtime.quality_gates import evaluate
from scripts.eval_rules_generation.runtime.aggregate_scores import aggregate


ROOT = Path(__file__).resolve().parents[4]
BROWSER = {'navigation_ok': True, 'dom_complete': True, 'evaluable_content': True}
PUBLICATION = {'enabled': True, 'release_ready': True, 'identity_valid': True,
               'environment_valid': True, 'subject_kind': 'model_output', 'subject_sha256': 'synthetic-test'}


def html(body='<p>Example</p>', css='body {color: black}', head=''):
    return '<!DOCTYPE html><html><head><style>' + css + '</style>' + head + '</head><body>' + body + '</body></html>'


def gates(source=None, config=None, forbidden=None, browser=None):
    return evaluate(source or html(), config or {}, {'forbidden': forbidden or []}, BROWSER if browser is None else browser)


def gate_map(*args, **kwargs):
    return {g['gate_id']: g for g in gates(*args, **kwargs)}


def compiled(dimensions=('static', 'dynamic')):
    return {'case_id': 'synthetic', 'requirements': [
        {'id': 'R' + str(i + 1), 'dimension': dim, 'conditions': [
            {'id': 'C1', 'mandatory': True, 'assertions': [{'id': 'A1'}], 'judge': None}]} for i, dim in enumerate(dimensions)],
        'quality_gate': [{'id': 'G1'}, {'id': 'G2'}, {'id': 'G3'}, {'id': 'G4'}],
        'scoring': {'mode': 'evidence_severity', 'version': 'evidence-severity/1.0', 'dimension_base': 10,
                    'severity_deductions': {'light': 0.5, 'medium': 1.0, 'severe': 1.5},
                    'dimension_floor': 0, 'final_floor': 0, 'static_weight': .5, 'dynamic_weight': .5,
                    'gates': {'ordinary': {'penalty_per_independent_violation': 2}}}}


LEVEL_DEDUCTIONS = {'light': 0.5, 'medium': 1.0, 'severe': 1.5}


def graded(*evidence_ids, level='medium'):
    """Validated severity results for the given failed Evidence (DEC-038)."""
    return {eid: {'evidence_id': eid, 'status': 'SCORED', 'level': level,
                  'deduction': LEVEL_DEDUCTIONS[level], 'reason': 'synthetic severity'} for eid in evidence_ids}


def row(rid, state='PASS', atom_id='A1', **atom_fields):
    return {'evidence_id': rid + '.C1', 'requirement_id': rid, 'condition_id': 'C1',
            'mandatory': True, 'verdict': state, 'atoms': [{'atom_id': atom_id, 'verdict': state,
                                                          'evidence_refs': ['sample:synthetic'], **atom_fields}]}


def endpoint(rid, member_id=None):
    result = {'requirement_id': rid, 'condition_id': 'C1', 'atom_id': 'A1'}
    if member_id:
        result['member_id'] = member_id
    return result


def dependency(upstream, downstream):
    return {'subject_sha256': 'synthetic-test', 'confirmed': True,
            'reason': 'The confirmed absent control prevents this specific interaction.',
            'evidence_refs': ['resolution:declared-causal-link'], 'upstream': upstream, 'downstream': downstream}


class GatesTests(unittest.TestCase):
    def test_declared_empty_v2_g5_aggregates_without_missing_gate(self):
        rules=compiled(('static',))
        rules['quality_gate'].append({'id':'G5'})
        policy={'output_contract':{'contract_version':'frontend-output/2.0'},
                'gate_runtime':{'declared_gate_ids':[g['id'] for g in rules['quality_gate']]}}
        result=aggregate(rules,[row('R1')],gates(config=policy,forbidden=[]))
        self.assertEqual(result['validation_errors'],[])
        g5=next(g for g in result['gates'] if g['gate_id']=='G5')
        self.assertEqual(g5['verdict'],'PASS')

    def test_fixed_gt_supported_gates_pass(self):
        source = (ROOT / 'cases/case-004-T2/ground_truth.html').read_text(encoding='utf-8')
        self.assertEqual([g['verdict'] for g in gates(source)], ['PASS'] * 4)

    def test_comments_are_not_tags_and_navigation_is_not_resource(self):
        source = html('<!-- <script>bad()</script> --><a href="https://example.com">link</a>', '/* url(https://example.com/a) */ body {color: red}')
        self.assertEqual([g['verdict'] for g in gates(source)], ['PASS'] * 4)

    def test_project_forbids_even_inert_script_tag(self):
        self.assertEqual(gate_map(html('<script type="application/json">{}</script>'))['G2']['verdict'], 'FAIL')

    def test_handlers_and_entity_obfuscated_script_urls(self):
        source = html('<a href="j&#97;va&#10;script:alert(1)" onpointerdown="run()">x</a>')
        self.assertEqual(len(gate_map(source)['G2']['facts']), 2)

    def test_unknown_on_attribute_not_automatic_failure(self):
        self.assertEqual(gate_map(html('<div once="1">x</div>'))['G2']['verdict'], 'UNRESOLVED')

    def test_css_escapes_and_nested_url_are_parsed(self):
        source = html(css=r'@media (min-width:1px) { div { background: u\72l("https://example.com/a.png") } }')
        self.assertEqual(gate_map(source)['G3']['verdict'], 'FAIL')

    def test_import_has_shared_g3_g4_fact(self):
        result = gate_map(html(css='@import "https://example.com/style.css";'))
        self.assertEqual(result['G3']['verdict'], 'FAIL')
        self.assertEqual(result['G3']['facts'][0]['fact_id'], result['G4']['facts'][0]['fact_id'])

    def test_external_script_is_same_direct_fact_across_gates(self):
        result = gate_map(html('<script src="https://example.com/script.js"></script>'))
        self.assertEqual(result['G2']['facts'][0]['fact_id'], result['G3']['facts'][0]['fact_id'])

    def test_srcset_does_not_use_unsound_comma_split(self):
        result = gate_map(html('<img srcset="data:image/png;base64,AAAA 1x, x.png 2x">'))
        self.assertEqual(result['G3']['verdict'], 'UNRESOLVED')
        self.assertEqual(result['G4']['verdict'], 'UNRESOLVED')

    def test_nested_svg_script_is_not_hidden_by_data_url(self):
        source = html('<img src="data:image/svg+xml,%3Csvg%3E%3Cscript%3Ex()%3C/script%3E%3C/svg%3E">')
        self.assertEqual(gate_map(source)['G2']['verdict'], 'FAIL')

    def test_local_assets_require_explicit_permission(self):
        source = html('<img src="assets/photo.png">')
        self.assertEqual(gate_map(source)['G4']['verdict'], 'FAIL')
        self.assertEqual(gate_map(source, {'gate_runtime': {'allowed_local_resources': ['assets/photo.png']}})['G4']['verdict'], 'PASS')

    def test_case_forbidden_requires_exact_declaration(self):
        self.assertEqual(gate_map(html('<video></video>'), forbidden=['No video'])['G5.1']['verdict'], 'UNRESOLVED')
        policy = {'gate_runtime': {'forbidden_rules': [{'source_index': 0, 'source_text': 'No video', 'predicate': 'forbid_tag', 'value': 'video'}]}}
        self.assertEqual(gate_map(html('<video></video>'), policy, ['No video'])['G5.1']['verdict'], 'FAIL')
        self.assertEqual(gate_map(html(), policy, ['No video'])['G5.1']['verdict'], 'PASS')

    def test_browser_failure_is_not_fatal_model_failure(self):
        browser = {'navigation_ok': False, 'dom_complete': False, 'failure_origin': 'evaluator', 'reason': 'browser crashed'}
        self.assertEqual(gate_map(browser=browser)['G1']['verdict'], 'UNRESOLVED')
        browser = {**BROWSER, 'evaluable_content': False}
        self.assertEqual(gate_map(browser=browser)['G1']['verdict'], 'UNRESOLVED')
        browser['failure_origin'] = 'model'
        self.assertEqual(gate_map(browser=browser)['G1']['verdict'], 'FAIL')

    def test_html_recovery_and_format_have_separate_roles(self):
        result = gate_map('<p>Browser can render this fragment')
        self.assertEqual(result['G1']['verdict'], 'PASS')
        self.assertEqual(result['G4']['verdict'], 'FAIL')


class ScoreTests(unittest.TestCase):
    def test_absent_dimension_accepts_normalized_policy(self):
        for present, absent in [('static', 'dynamic'), ('dynamic', 'static')]:
            source = compiled((present,))
            source['scoring'].update({present + '_weight': 1, absent + '_weight': 0,
                                      absent + '_max': None})
            result = aggregate(source, [row('R1', 'FAIL')], gates(), PUBLICATION, severities=graded('R1.C1'))
            self.assertEqual(result['validation_errors'], [])
            self.assertEqual(result['formal_score'], 9)

    def test_existing_unresolved_dimension_is_not_absent(self):
        source = compiled()
        source['scoring'].update(static_weight=1, dynamic_weight=0, dynamic_max=None)
        result = aggregate(source, [row('R1'), row('R2', 'UNRESOLVED')], gates(), PUBLICATION)
        self.assertIsNone(result['formal_score'])
        self.assertIn('Dimension weights differ from the approved 0.5 / 0.5.', result['validation_errors'])

    def test_single_dimension_ignores_supplied_weights(self):
        # A missing dimension always gives the other one 100%; stray weights cannot rescale it.
        source = compiled(('static',))
        source['scoring'].update(static_weight=.8, dynamic_weight=.2)
        result = aggregate(source, [row('R1', 'FAIL')], gates(), PUBLICATION, severities=graded('R1.C1', level='severe'))
        self.assertEqual(result['validation_errors'], [])
        self.assertEqual(result['formal_score'], 8.5)

    def test_default_never_publishes_and_explicit_ready_does(self):
        source, rows = compiled(), [row('R1'), row('R2')]
        self.assertIsNone(aggregate(source, rows, gates())['formal_score'])
        result = aggregate(source, rows, gates(), PUBLICATION)
        self.assertEqual(result['formal_score'], 10)
        self.assertEqual(result['publication_status'], 'COMPLETE')

    def test_single_dimension_uses_full_weight(self):
        result = aggregate(compiled(('static',)), [row('R1', 'FAIL')], gates(), PUBLICATION, severities=graded('R1.C1'))
        self.assertEqual(result['formal_score'], 9)
        self.assertIsNone(result['diagnostics']['dimensions']['dynamic']['diagnostic_score'])

    def test_no_dimensions_is_invalid(self):
        result = aggregate(compiled(()), [], gates(), PUBLICATION)
        self.assertIsNone(result['formal_score'])
        self.assertEqual(result['publication_status'], 'BLOCKED')

    def test_failed_evidence_in_same_requirement_accumulate(self):
        source = compiled(('static',))
        source['requirements'][0]['conditions'].append({'id': 'C2', 'mandatory': True, 'assertions': [{'id': 'A1'}], 'judge': None})
        second = row('R1', 'FAIL'); second.update(condition_id='C2', evidence_id='R1.C2')
        severities = {**graded('R1.C1', level='light'), **graded('R1.C2', level='severe')}
        result = aggregate(source, [row('R1', 'FAIL'), second], gates(), PUBLICATION, severities=severities)
        self.assertEqual(result['formal_score'], 8)
        self.assertEqual(result['requirements'][0]['deduction_subtotal'], 2)

    def test_same_direct_fact_in_two_evidence_deducts_once(self):
        source = compiled(('static',))
        source['requirements'][0]['conditions'].append({'id': 'C2', 'mandatory': True, 'assertions': [{'id': 'A1'}], 'judge': None})
        first = row('R1', 'FAIL', fact_ids=['fact:same'])
        second = row('R1', 'FAIL', fact_ids=['fact:same']); second.update(condition_id='C2', evidence_id='R1.C2')
        result = aggregate(source, [first, second], gates(), PUBLICATION, severities=graded('R1.C1', 'R1.C2'))
        self.assertEqual(result['formal_score'], 9)
        duplicate = next(e for e in result['evidence_scores'] if e['evidence_id'] == 'R1.C2')
        self.assertEqual((duplicate['deduction'], duplicate['duplicate_of']), (0.0, 'R1.C1'))

    def test_ungraded_fail_blocks_formal_score_without_imputation(self):
        result = aggregate(compiled(('static',)), [row('R1', 'FAIL')], gates(), PUBLICATION)
        self.assertIsNone(result['formal_score'])
        self.assertEqual(result['publication_status'], 'PARTIAL')
        self.assertEqual(result['diagnostics']['final_score'], 10)
        self.assertTrue(any(g.get('evidence_id') == 'R1.C1' for g in result['unresolved']))
        unresolved_grade = {'R1.C1': {'status': 'UNRESOLVED', 'level': None, 'deduction': None, 'reason': 'insufficient'}}
        self.assertIsNone(aggregate(compiled(('static',)), [row('R1', 'FAIL')], gates(), PUBLICATION,
                                    severities=unresolved_grade)['formal_score'])

    def test_invalid_severity_value_is_not_accepted(self):
        bad = {'R1.C1': {'status': 'SCORED', 'level': 'medium', 'deduction': 2, 'reason': 'legacy-sized penalty'}}
        result = aggregate(compiled(('static',)), [row('R1', 'FAIL')], gates(), PUBLICATION, severities=bad)
        self.assertIsNone(result['formal_score'])
        self.assertEqual(result['diagnostics']['dimensions']['static']['ungraded_failed_evidence'], 1)

    def test_dimension_floor_is_zero(self):
        source = compiled(('static',))
        rows, eids = [row('R1', 'FAIL')], ['R1.C1']
        for index in range(2, 9):
            cid = 'C' + str(index)
            source['requirements'][0]['conditions'].append({'id': cid, 'mandatory': True, 'assertions': [{'id': 'A1'}], 'judge': None})
            extra = row('R1', 'FAIL'); extra.update(condition_id=cid, evidence_id='R1.' + cid)
            rows.append(extra); eids.append('R1.' + cid)
        result = aggregate(source, rows, gates(), PUBLICATION, severities=graded(*eids, level='severe'))
        self.assertEqual(result['diagnostics']['dimensions']['static']['deduction'], 12)
        self.assertEqual(result['formal_score'], 0)

    def test_legacy_requirement_scoring_config_is_blocked(self):
        source = compiled(('static',))
        source['scoring'] = {'static_max': 10, 'failure_penalty_per_requirement': 2, 'static_weight': 1, 'dynamic_weight': 0,
                             'gates': {'ordinary': {'penalty_per_independent_violation': 2}}}
        result = aggregate(source, [row('R1')], gates(), PUBLICATION)
        self.assertEqual(result['publication_status'], 'BLOCKED')
        self.assertTrue(any('legacy Requirement formula is retired' in p for p in result['validation_errors']))
        policy = {**compiled(('static',))['scoring'], 'ordinary_independent_gate_penalty': 2}
        self.assertEqual(aggregate(source, [row('R1')], gates(), PUBLICATION, scoring_policy=policy)['formal_score'], 10)

    def test_fail_and_independent_unresolved_remain_partial(self):
        members = [{'candidate_id': 'first', 'verdict': 'FAIL', 'evidence_refs': ['sample:first']},
                   {'candidate_id': 'second', 'verdict': 'UNRESOLVED', 'evidence_refs': []}]
        result = aggregate(compiled(('static',)), [row('R1', 'FAIL', members=members)], gates(), PUBLICATION,
                           severities=graded('R1.C1'))
        self.assertEqual(result['requirements'][0]['verdict'], 'FAIL')
        self.assertEqual(result['diagnostics']['final_score'], 9)
        self.assertIsNone(result['formal_score'])
        self.assertEqual(result['publication_status'], 'PARTIAL')

    def test_missing_and_extra_evidence_cannot_publish(self):
        for rows in ([], [row('R1'), row('R1')], [row('R1'), row('Other')]):
            result = aggregate(compiled(('static',)), rows, gates(), PUBLICATION)
            self.assertEqual(result['publication_status'], 'BLOCKED')
            self.assertIsNone(result['formal_score'])

    def test_empty_atoms_and_wholly_na_never_pass(self):
        no_atoms = row('R1'); no_atoms['atoms'] = []
        na = row('R1', 'NOT_APPLICABLE', applicability={'established': True, 'evidence_refs': ['sample:not-applicable']})
        for item in (no_atoms, na):
            result = aggregate(compiled(('static',)), [item], gates(), PUBLICATION)
            self.assertEqual(result['requirements'][0]['verdict'], 'UNRESOLVED')
            self.assertIsNone(result['formal_score'])

    def test_unsupported_verdict_and_evidenceless_claim_not_failure(self):
        for item in (row('R1', 'ERROR'), row('R1', 'FAIL', evidence_refs=[])):
            result = aggregate(compiled(('static',)), [item], gates(), PUBLICATION)
            self.assertEqual(result['requirements'][0]['verdict'], 'UNRESOLVED')
            self.assertEqual(result['diagnostics']['final_score'], 10)

    def test_gate_requirement_direct_fact_dedup_only(self):
        gs = gates(html('<script>bad()</script>'))
        fact = next(g for g in gs if g['gate_id'] == 'G2')['facts'][0]['fact_id']
        result = aggregate(compiled(('static',)), [row('R1', 'FAIL', fact_ids=[fact])], gs, PUBLICATION,
                           severities=graded('R1.C1'))
        self.assertEqual(result['formal_score'], 9)
        self.assertEqual(result['diagnostics']['gate_penalty'], 0)
        self.assertTrue(result['gates'][1]['duplicate_attribution'])

    def test_same_script_reference_only_one_gate_fee(self):
        gs = gates(html('<script src="https://example.com/a.js"></script>'))
        result = aggregate(compiled(('static',)), [row('R1')], gs, PUBLICATION)
        self.assertEqual(result['formal_score'], 8)
        self.assertEqual(result['attribution']['independent_gate_ids'], ['G2'])

    def test_partial_gate_duplicate_preserves_independent_violation(self):
        gs = gates(html('<script>bad()</script><button onclick="bad()">X</button>'))
        fact = gs[1]['facts'][0]['fact_id']
        result = aggregate(compiled(('static',)), [row('R1', 'FAIL', fact_ids=[fact])], gs, PUBLICATION,
                           severities=graded('R1.C1'))
        self.assertEqual(result['formal_score'], 7)

    def test_gate_fail_does_not_hide_independent_gate_gap(self):
        gs = gates(html('<script>bad()</script><img srcset="a.png 1x, b.png 2x">'))
        result = aggregate(compiled(('static',)), [row('R1')], gs, PUBLICATION)
        self.assertEqual(result['publication_status'], 'PARTIAL')
        self.assertIsNone(result['formal_score'])

    def test_dependency_requires_current_identity_and_exact_fact(self):
        source = compiled(('static', 'static'))
        rows = [row('R1', 'FAIL'), row('R2', 'UNRESOLVED')]
        link = dependency(endpoint('R1'), endpoint('R2'))
        original = copy.deepcopy(rows)
        result = aggregate(source, rows, gates(), PUBLICATION, [link], severities=graded('R1.C1', 'R2.C1'))
        self.assertEqual(result['formal_score'], 8)
        self.assertEqual(rows, original)
        link['subject_sha256'] = 'different-output'
        result = aggregate(source, rows, gates(), PUBLICATION, [link])
        self.assertIsNone(result['formal_score'])
        self.assertEqual(result['requirements'][1]['verdict'], 'UNRESOLVED')

    def test_member_dependency_does_not_swallow_other_member_gap(self):
        source = compiled(('static', 'static'))
        upstream = row('R1', 'FAIL', members=[{'candidate_id': 'absent', 'verdict': 'FAIL', 'evidence_refs': ['sample:absence']}])
        downstream = row('R2', 'UNRESOLVED', members=[
            {'candidate_id': 'blocked', 'verdict': 'UNRESOLVED', 'evidence_refs': []},
            {'candidate_id': 'unrelated', 'verdict': 'UNRESOLVED', 'evidence_refs': []}])
        result = aggregate(source, [upstream, downstream], gates(), PUBLICATION,
                           [dependency(endpoint('R1', 'absent'), endpoint('R2', 'blocked'))],
                           severities=graded('R1.C1', 'R2.C1'))
        self.assertEqual(result['requirements'][1]['verdict'], 'FAIL')
        self.assertEqual(result['diagnostics']['final_score'], 8)
        self.assertIsNone(result['formal_score'])
        self.assertEqual(result['requirements'][1]['conditions'][0]['atoms'][0]['members'][1]['verdict'], 'UNRESOLVED')

    def test_ambiguous_member_scope_and_cycles_do_not_seed_fail(self):
        source = compiled(('static', 'static'))
        rows = [row('R1', 'UNRESOLVED'), row('R2', 'UNRESOLVED')]
        result = aggregate(source, rows, gates(), PUBLICATION, [dependency(endpoint('R1'), endpoint('R2')), dependency(endpoint('R2'), endpoint('R1'))])
        self.assertEqual([r['verdict'] for r in result['requirements']], ['UNRESOLVED', 'UNRESOLVED'])

    def test_fatal_requires_release_identity_and_environment(self):
        gs = gates(browser={**BROWSER, 'evaluable_content': False, 'failure_origin': 'model'})
        self.assertIsNone(aggregate(compiled(), [], gs)['formal_score'])
        self.assertEqual(aggregate(compiled(), [], gs, PUBLICATION)['formal_score'], 0)
        self.assertIsNone(aggregate(compiled(), [], gs, {**PUBLICATION, 'environment_valid': False})['formal_score'])

    def test_gt_diagnostic_never_formal_even_when_other_flags_true(self):
        result = aggregate(compiled(('static',)), [row('R1')], gates(), {**PUBLICATION, 'subject_kind': 'ground_truth'})
        self.assertIsNone(result['formal_score'])

    def test_authorized_fallback_preserves_only_original_measurement_gap(self):
        source = compiled(('static',))
        source['requirements'][0]['conditions'][0]['judge'] = {'mode': 'fallback'}
        item = row('R1', 'UNRESOLVED', superseded_by='J1')
        item['judge_mode'] = 'fallback'
        item['atoms'].append({'atom_id': 'J1', 'verdict': 'PASS', 'evidence_refs': ['asset:visual']})
        result = aggregate(source, [item], gates(), PUBLICATION)
        self.assertEqual(result['formal_score'], 10)
        item['judge_result'] = {'independent_unresolved': [{'reason': 'One required view unreadable.'}]}
        self.assertIsNone(aggregate(source, [item], gates(), PUBLICATION)['formal_score'])
        item['atoms'][0]['verdict'] = 'FAIL'
        self.assertEqual(aggregate(source, [item], gates(), PUBLICATION)['requirements'][0]['verdict'], 'FAIL')

    def test_typed_member_dependency_resolves_only_its_judge_mirror(self):
        source = compiled(('static', 'static'))
        for requirement in source['requirements']:
            requirement['conditions'][0].update(assertions=[], judge={'mode': 'mandatory'})
        failed = {'target': 'blocks', 'candidate_id': 'member-a', 'verdict': 'FAIL',
                  'evidence_refs': ['sample:before', 'sample:entered'],
                  'observed_fact': {'type': 'NO_HOVER_FEEDBACK', 'candidate_id': 'member-a'}}
        blocked = {'target': 'blocks', 'candidate_id': 'member-a', 'verdict': 'UNRESOLVED', 'evidence_refs': []}
        rows = [row('R1', 'FAIL', atom_id='J1', members=[failed]),
                row('R2', 'UNRESOLVED', atom_id='J1', members=[copy.deepcopy(blocked)])]
        rows[1]['judge_result'] = {'independent_unresolved': [copy.deepcopy(blocked)]}
        upstream, downstream = endpoint('R1', 'member-a'), endpoint('R2', 'member-a')
        upstream['atom_id'] = downstream['atom_id'] = 'J1'
        link = dependency(upstream, downstream)
        result = aggregate(source, rows, gates(), PUBLICATION, [link], severities=graded('R1.C1', 'R2.C1'))
        self.assertEqual(result['formal_score'], 8)
        condition = result['requirements'][1]['conditions'][0]
        self.assertEqual(condition['resolved_judge_mirrors'], [blocked])
        self.assertEqual(condition['judge_result']['independent_unresolved'], [blocked])
        # The original response and supplied rows remain immutable.
        self.assertEqual(rows[1]['atoms'][0]['members'][0]['verdict'], 'UNRESOLVED')
        phase_gap = {'sample_id': 'leave-b', 'sufficient': False, 'reason': 'missing screenshot'}
        other = {'target': 'blocks', 'candidate_id': 'member-b', 'verdict': 'UNRESOLVED', 'evidence_refs': []}
        rows[1]['atoms'][0]['members'].append(copy.deepcopy(other))
        rows[1]['judge_result']['independent_unresolved'] += [copy.deepcopy(other), phase_gap]
        result = aggregate(source, rows, gates(), PUBLICATION, [link])
        self.assertIsNone(result['formal_score'])
        remaining = result['requirements'][1]['conditions'][0]['unresolved_details']
        self.assertTrue(any(g['reason'] == phase_gap for g in remaining))
        self.assertTrue(any(g['reason'] == other for g in remaining))

    def test_untyped_or_different_branch_does_not_clear_judge_mirror(self):
        source = compiled(('static', 'static'))
        for requirement in source['requirements']:
            requirement['conditions'][0].update(assertions=[], judge={'mode': 'mandatory'})
        failed = {'target': 'blocks', 'candidate_id': 'member-a', 'verdict': 'FAIL', 'evidence_refs': ['sample:confirmed']}
        blocked = {'target': 'blocks', 'candidate_id': 'member-a', 'verdict': 'UNRESOLVED', 'evidence_refs': []}
        rows = [row('R1', 'FAIL', atom_id='J1', members=[failed]),
                row('R2', 'UNRESOLVED', atom_id='J1', members=[copy.deepcopy(blocked)])]
        rows[1]['judge_result'] = {'independent_unresolved': [copy.deepcopy(blocked)]}
        upstream, downstream = endpoint('R1', 'member-a'), endpoint('R2', 'member-a')
        upstream['atom_id'] = downstream['atom_id'] = 'J1'
        link = dependency(upstream, downstream)
        self.assertIsNone(aggregate(source, rows, gates(), PUBLICATION, [link])['formal_score'])
        failed['observed_fact'] = {'type': 'WRONG_BORDER_COLOR', 'candidate_id': 'member-a'}
        self.assertIsNone(aggregate(source, rows, gates(), PUBLICATION, [link])['formal_score'])
        failed['observed_fact'] = {'type': 'NO_HOVER_FEEDBACK', 'candidate_id': 'member-a'}
        rows[1]['judge_result']['independent_unresolved'][0]['branch_id'] = 'independent-branch'
        result = aggregate(source, rows, gates(), PUBLICATION, [link])
        self.assertIsNone(result['formal_score'])
        self.assertEqual(result['requirements'][1]['conditions'][0]['resolved_judge_mirrors'], [])


if __name__ == '__main__':
    unittest.main()
