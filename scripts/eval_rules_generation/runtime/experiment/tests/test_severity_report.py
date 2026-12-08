"""Small synthetic-only checks for the separately authorized experiment."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.eval_rules_generation.runtime.experiment.severity import grade_failed_evidence,build_request,validate_answer,ValidationError
from scripts.eval_rules_generation.runtime.experiment.report import build_run_report,write_run_report,write_experiment_summary


def row(eid='S.C1',req='S',verdict='FAIL',**extras):
    result={'evidence_id':eid,'requirement_id':req,'condition_id':eid.split('.')[-1],
        'mandatory':True,'verdict':verdict,'reason':'Synthetic confirmed observation.',
        'evidence_refs':['sample:s0'],'unresolved_details':[],
        'atoms':[{'atom_id':'A1','verdict':verdict,'predicate':'synthetic_fact','reason':'Confirmed local displacement.',
                  'observed':{'offset':10},'evidence_refs':['sample:s0'],'members':[]}]}
    result.update(extras);return result


def grade(eid='S.C1',req='S',value=.5):
    return {'evidence_id':eid,'requirement_id':req,'condition_verdict':'FAIL','status':'SCORED','deduction':value,
            'level':{.5:'light',1:'medium',1.5:'severe'}[value],'reason':'Synthetic impact explanation.',
            'evidence_refs':['sample:s0']}


def response(eid='S.C1',value=.5,**extras):
    answer=grade(eid,value=value)
    answer.pop('requirement_id');answer.pop('condition_verdict');answer.update(extras)
    return {'content':json.dumps(answer),'model':'synthetic-api','usage':{'total_tokens':10},
            'request_id':'synthetic-request','finish_reason':'stop'}


GATES=[{'gate_id':'G1','verdict':'PASS','fatal':True,'facts':[],'unresolved':[]},
       {'gate_id':'G2','verdict':'PASS','fatal':False,'facts':[],'unresolved':[]}]
SUBJECT={'case_id':'synthetic','model_id':'synthetic-model','output_sha256':'1'*64}


class SeverityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.config={'enabled':True,'model':'synthetic-api','max_attempts':4,'retry_delay_seconds':0}
        self.context={'S.C1':{'requirement_id':'S','dimension':'static','source_condition':'Synthetic source criterion.'}}


    def run_grade(self,rows,call,config=None,contexts=None):
        return grade_failed_evidence(rows,contexts or self.context,None,None,config or self.config,
                                     Path(self.temp.name)/'severity',call=call)

    def test_fact_only_request_does_not_attach_entire_packet_or_grade_unknown(self):
        calls=[]
        def call(prompt,images):calls.append((prompt,images));return response()
        result=self.run_grade([row(),row('S.C2',verdict='UNRESOLVED')],call)
        self.assertEqual(result['api_calls'],1);self.assertEqual(len(result['results']),1)
        self.assertEqual(result['results'][0]['deduction'],.5)
        self.assertEqual(calls[0][1],[])
        self.assertIn('condition_verdict',calls[0][0]);self.assertIn('failure_facts',calls[0][0])

    def test_four_total_attempts_with_specific_feedback_and_preserved_records(self):
        calls=[]
        def call(prompt,images):
            calls.append(prompt)
            return response(value=1,deduction=2) if len(calls)<4 else response(value=1)
        result=self.run_grade([row()],call)
        self.assertEqual(result['api_calls'],4);self.assertEqual(result['results'][0]['deduction'],1)
        self.assertIn('Deduction must be exactly',calls[1])
        self.assertEqual(len(list(Path(self.temp.name).rglob('attempt-*.json'))),4)
        last=json.loads(next(Path(self.temp.name).rglob('attempt-04.json')).read_text(encoding='utf-8'))
        self.assertEqual(last['request_id'],'synthetic-request');self.assertEqual(last['usage']['total_tokens'],10)

    def test_honest_insufficient_impact_does_not_retry_until_it_guesses(self):
        def call(prompt,images):return response(status='UNRESOLVED',deduction=None,level=None,reason='Impact cannot be determined.')
        result=self.run_grade([row()],call)
        self.assertEqual(result['api_calls'],1);self.assertIsNone(result['results'][0]['deduction'])

    def test_empty_or_partially_uncited_failure_facts_never_get_default_medium(self):
        bad=row();bad['atoms'].append({'atom_id':'A2','verdict':'FAIL','evidence_refs':['sample:s0']})
        result=self.run_grade([bad],lambda *_:self.fail('API must not receive incomplete failure facts'))
        self.assertEqual(result['api_calls'],0);self.assertIsNone(result['results'][0]['deduction'])

    def test_invented_api_reference_is_rejected_without_imputation(self):
        result=self.run_grade([row()],lambda *_:response(evidence_refs=['sample:invented']),dict(self.config,max_attempts=2))
        self.assertEqual(result['api_calls'],2);self.assertEqual(result['results'][0]['status'],'UNRESOLVED')

    def test_capacity_limit_keeps_unknown_instead_of_truncating_facts(self):
        result=self.run_grade([row()],lambda *_:self.fail('No request allowed'),dict(self.config,max_request_characters=20))
        self.assertEqual(result['api_calls'],0);self.assertIsNone(result['results'][0]['deduction'])

    def test_permanent_transport_failure_is_not_repeated_or_logged_with_secret_text(self):
        class Failure(Exception):status_code=401
        def call(*_):raise Failure('SYNTHETIC_SECRET_MUST_NOT_BE_LOGGED')
        result=self.run_grade([row()],call)
        self.assertEqual(result['api_calls'],1)
        logs=''.join(p.read_text(encoding='utf-8') for p in Path(self.temp.name).rglob('*.json'))
        self.assertNotIn('SYNTHETIC_SECRET_MUST_NOT_BE_LOGGED',logs)

    def test_credit_pressure_and_rate_limit_wait_before_bounded_retry(self):
        for code,delay in ((402,60),(429,30)):
            with self.subTest(code=code):
                class Pressure(Exception):
                    status_code=code
                    safe_detail={'cause_types':['APIConnectionError','ReadTimeout'],
                                 'message':'SYNTHETIC_SECRET_MUST_NOT_BE_LOGGED'}
                calls=[]
                def call(*_):
                    calls.append(True)
                    if len(calls)==1:raise Pressure('SYNTHETIC_PROVIDER_DETAIL')
                    return response()
                with patch('scripts.eval_rules_generation.runtime.experiment.severity.time.sleep') as sleep:
                    result=grade_failed_evidence([row()],self.context,None,None,self.config,
                        Path(self.temp.name)/str(code),call=call)
                sleep.assert_called_once_with(delay)
                self.assertEqual(result['api_calls'],2)
                self.assertEqual(result['results'][0]['status'],'SCORED')
                attempt=json.loads(next((Path(self.temp.name)/str(code)).rglob('attempt-01.json')).read_text(encoding='utf-8'))
                self.assertEqual(attempt['error']['status_code'],code)
                self.assertEqual(attempt['error']['cause_types'],['APIConnectionError','ReadTimeout'])
                self.assertNotIn('SYNTHETIC_SECRET_MUST_NOT_BE_LOGGED',json.dumps(attempt))

    def test_direct_client_error_chain_keeps_only_type_names(self):
        from scripts.eval_rules_generation.runtime.experiment.severity import _error
        class ReadTimeout(Exception):pass
        class APIConnectionError(Exception):pass
        inner=ReadTimeout('SYNTHETIC_SECRET')
        outer=APIConnectionError('SYNTHETIC_SECRET');outer.__cause__=inner
        record=_error(outer)
        self.assertEqual(record['cause_types'],['APIConnectionError','ReadTimeout'])
        self.assertNotIn('SYNTHETIC_SECRET',json.dumps(record))

    def test_scope_review_rejects_wrong_object_quotes_and_changed_geometry(self):
        node={'candidate_id':'m1','text_normalized':'Navigation','box_viewport':{'x':1},'box_document':{'x':1}}
        context_node={**node,'candidate_id':'parent'}
        packet={'samples':[{'sample_id':'s0','snapshot':{'targets':{'parts':[node],'panel':[context_node]}}}],'assets':[]}
        scope={'sample_id':'s0','target':'parts','context_target':'panel','members':[node],
               'context_members':[context_node],'evidence_refs':['sample:s0']}
        context={**self.context['S.C1'],'visual_scope':scope}
        request=build_request(row(),context,packet)
        answer=json.loads(response()['content'])
        answer['scope_check']={'target':'parts','context_target':'panel','members':[{'candidate_id':'m1','text_quote':'Navigation'}],'evidence_refs':['sample:s0']}
        self.assertEqual(validate_answer(answer,request)['status'],'SCORED')
        wrong=copy.deepcopy(answer);wrong['scope_check']['members'][0]['text_quote']='see more'
        with self.assertRaises(ValidationError):validate_answer(wrong,request)
        wrong=copy.deepcopy(answer);wrong['scope_check']['members'][0]['candidate_id']='other'
        with self.assertRaises(ValidationError):validate_answer(wrong,request)
        context=copy.deepcopy(context);context['visual_scope']['members'][0]['box_document']['x']=42
        with self.assertRaises(ValidationError):build_request(row(),context,packet)

    def test_failed_partition_details_replace_generic_summary_and_limit_transport_retries(self):
        value=row();value['atoms'][0]['members']=[{'candidate_id':'m1','verdict':'FAIL','reason':'Aggregated; see partition_results.',
            'partition_results':[{'partition_id':'p1','candidate_id':'m1','verdict':'FAIL','reason':'Concrete left spacing differs from right spacing.',
                                  'sample_ids':['s0'],'asset_ids':[]}]}]
        request=build_request(value,self.context['S.C1'])
        self.assertEqual(request['failure_facts'][0]['reason'],'Concrete left spacing differs from right spacing.')
        self.assertEqual(request['failure_facts'][0]['evidence_refs'],['sample:s0'])
        self.assertEqual(request['fact_extraction_revision'],'failed-partition-leaves/1.0')
        calls=[]
        def call(*args):calls.append(1);raise TimeoutError()
        result=self.run_grade([value],call)
        self.assertEqual(len(calls),3);self.assertEqual(result['results'][0]['status'],'UNRESOLVED')

    def test_more_than_four_attempts_is_rejected(self):
        with self.assertRaises(ValueError):self.run_grade([row()],lambda *_:response(),dict(self.config,max_attempts=5))


class ReportTests(unittest.TestCase):
    def basic(self,rows=None,grades=None,gates=None,legacy=None):
        rows=rows if rows is not None else [row(),row('D.C1','D','PASS')]
        dimensions={r['evidence_id']:'dynamic' if r['requirement_id']=='D' else 'static' for r in rows}
        return build_run_report(rows,grades if grades is not None else [grade()],gates if gates is not None else GATES,
                                SUBJECT,dimensions,10,legacy_result=legacy)

    def test_same_requirement_failures_sum_once_per_evidence(self):
        rows=[row(),row('S.C2'),row('D.C1','D','PASS')]
        result=self.basic(rows,[grade(value=.5),grade('S.C2',value=1.5)])
        self.assertEqual(result['scores']['static']['score'],8)
        self.assertEqual(result['requirements'][0]['confirmed_deduction_sum'],2)
        self.assertEqual(result['scores']['combined']['score'],9.6)

    def test_negative_dimension_scores_are_not_clipped(self):
        rows=[row('S.C'+str(i)) for i in range(8)]+[row('D.C1','D','PASS')]
        result=self.basic(rows,[grade('S.C'+str(i),value=1.5) for i in range(8)])
        self.assertEqual(result['scores']['static']['score'],-2)
        self.assertEqual(result['scores']['combined']['score'],7.6)

    def test_mandatory_unknown_is_not_pass_even_if_gap_array_is_empty(self):
        result=self.basic([row(verdict='UNRESOLVED'),row('D.C1','D','PASS')],[])
        self.assertIsNone(result['scores']['static']['score'])
        self.assertEqual(result['scores']['static']['diagnostic_score'],10)
        self.assertIsNone(result['scores']['combined']['score'])
        self.assertEqual(result['evidence'][0]['verdict'],'UNRESOLVED')

    def test_unresolved_evidence_count_is_separate_from_original_gap_records(self):
        legacy={'validation_errors':[],'unresolved':[
            {'evidence_id':'S.C1','reason':'Path A.'},
            {'evidence_id':'S.C1','reason':'Path B.'},
            {'reason':'Unattributed environment uncertainty.'}]}
        report=self.basic([row(verdict='UNRESOLVED'),row('D.C1','D','PASS')],[],legacy=legacy)
        self.assertEqual(report['mandatory_unresolved_counts'],{
            'evidence_ids':['S.C1'],'evidence_count':1,'gap_record_count':4,
            'unattributed_gap_record_count':1})
        self.assertIsNone(report['scores']['combined']['score'])
        with tempfile.TemporaryDirectory() as directory:
            files=write_run_report(report,Path(directory)/'run')
            text=Path(files['markdown']).read_text(encoding='utf-8')
            self.assertIn('未决 Evidence（去重）：1',text)
            self.assertIn('原始未决记录：4',text)
            summary=write_experiment_summary([report],Path(directory)/'summary')['summary']
            self.assertEqual(summary['runs'][0]['mandatory_unresolved_evidence_count'],1)
            self.assertEqual(summary['runs'][0]['mandatory_unresolved_gap_record_count'],4)

    def test_fail_deduction_and_independent_unknown_are_both_retained(self):
        result=self.basic([row(unresolved_details=[{'reason':'Unobserved independent member.'}]),row('D.C1','D','PASS')],[grade(value=1.5)])
        self.assertEqual(result['scores']['static']['diagnostic_score'],8.5)
        self.assertIsNone(result['scores']['combined']['score'])

    def test_ungraded_fail_has_no_default_deduction(self):
        result=self.basic(grades=[])
        self.assertEqual(result['scores']['static']['confirmed_deduction_sum'],0)
        self.assertIsNone(result['scores']['static']['score'])
        self.assertEqual(len(result['severity_unresolved']),1)

    def test_direct_gate_fact_dedup_does_not_suppress_cross_requirement_failures(self):
        first=row();first['atoms'][0]['fact_ids']=['same-fact']
        downstream=row('S2.C1','S2');downstream['atoms'][0].update(fact_ids=['same-fact'],model_dependency_failure=True)
        gates=copy.deepcopy(GATES);gates[1].update(verdict='FAIL',facts=[{'fact_id':'same-fact','evidence_refs':['browser:x']}])
        result=self.basic([first,downstream,row('D.C1','D','PASS')],[grade(value=1),grade('S2.C1','S2',1)],gates)
        self.assertEqual(result['gates']['penalty'],0)
        self.assertEqual(result['scores']['static']['score'],8)
        self.assertEqual(len([r for r in result['requirements'] if r['failed_evidence_ids']]),2)

    def test_duplicate_evidence_or_severity_cannot_double_count(self):
        with self.assertRaises(ValueError):self.basic([row(),row()])
        with self.assertRaises(ValueError):self.basic(grades=[grade(),grade()])

    def test_unknown_gate_is_not_a_penalty_or_a_complete_score(self):
        gates=copy.deepcopy(GATES);gates[1]['verdict']='UNRESOLVED'
        result=self.basic(gates=gates)
        self.assertEqual(result['gates']['penalty'],0)
        self.assertIsNone(result['scores']['combined']['score'])

    def test_legacy_baseline_is_retained_without_formula_reimplementation(self):
        legacy={'formal_score':None,'diagnostics':{'final_score':8},'unresolved':[],'validation_errors':[]}
        original=copy.deepcopy(legacy);result=self.basic(legacy=legacy)
        self.assertEqual(result['legacy_baseline'],legacy);self.assertEqual(legacy,original)

    def test_report_and_summary_artifacts_keep_negative_values_and_exclude_unknowns(self):
        rows=[row('S.C'+str(i)) for i in range(8)]+[row('D.C1','D','PASS')]
        complete=self.basic(rows,[grade('S.C'+str(i),value=1.5) for i in range(8)])
        incomplete=self.basic(grades=[])
        with tempfile.TemporaryDirectory() as directory:
            paths=write_run_report(complete,Path(directory)/'run')
            self.assertTrue(Path(paths['markdown']).is_file())
            result=write_experiment_summary([complete,incomplete],Path(directory)/'summary')
            self.assertEqual(result['summary']['plot_values']['static']['synthetic-model'],[-2])
            self.assertEqual(result['summary']['run_count'],2)
            for path in result['files'].values():self.assertGreater(Path(path).stat().st_size,0)
            with self.assertRaises(ValueError):write_run_report(complete,Path(directory)/'run')


class AbsentDimensionTests(unittest.TestCase):
    def test_pure_static_renormalizes_but_unknown_dynamic_is_not_absent(self):
        rows=[row(verdict='PASS')]
        report=build_run_report(rows,[],GATES,SUBJECT,{'S.C1':'static'},6)
        self.assertAlmostEqual(report['scores']['combined']['score'],6*2/3+10/3)
        self.assertEqual(set(report['scores']['combined']['weights']),{'visual','static'})
        rows.append(row('D.C1','D','UNRESOLVED'))
        partial=build_run_report(rows,[],GATES,SUBJECT,{'S.C1':'static','D.C1':'dynamic'},6)
        self.assertIsNone(partial['scores']['combined']['score'])
        self.assertEqual(partial['scores']['combined']['weights'],{'visual':.4,'dynamic':.4,'static':.2})

    def test_pure_dynamic_uses_equal_visual_dynamic_weights(self):
        report=build_run_report([row('D.C1','D','PASS')],[],GATES,SUBJECT,{'D.C1':'dynamic'},8)
        self.assertEqual(report['scores']['combined']['weights'],{'visual':.5,'dynamic':.5})
        self.assertEqual(report['scores']['combined']['score'],9)


if __name__=='__main__':unittest.main()
