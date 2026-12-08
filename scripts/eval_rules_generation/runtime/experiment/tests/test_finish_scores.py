"""Synthetic facts only: batch identity, resumability and incomplete scores."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from scripts.eval_rules_generation.runtime.common import write, read, sha, fingerprint
from scripts.eval_rules_generation.runtime.experiment.finish_scores import finish_ready, load_tasks, _load_inputs, _legacy_cache_key
from scripts.eval_rules_generation.runtime.experiment.tests.test_severity_report import row, response, GATES


class FinishTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name); case = self.root/'case-synthetic'; self.case = case
        self.run = case/'evaluation_runtime/experiment_v1/synthetic-model_judged'
        self.capture = case/'capture'; self.compiled_path = case/'compiled.json'; self.plan_path = case/'plan.json'
        self.subject = {'case_id':'synthetic','model_id':'synthetic-model','output_sha256':'1'*64,'subject_kind':'model_output'}
        self.manifest = self.root/'manifest.json'; self.config = self.root/'config.json'; self.visual = self.root/'visual.json'
        write(self.manifest,{'items':[{**self.subject,'case_directory':str(case),'run_directory':str(self.run)}]})
        write(self.config,{'enabled':True,'model':'synthetic-api','max_attempts':4})
        write(self.visual,{'items':[{**self.subject,'score':7.5,'status':'SCORED','source':'Synthetic rater'}]})
        write(self.compiled_path,{'requirements':[
            {'id':'S','dimension':'static','conditions':[{'id':'C1','source_check':'Synthetic displacement criterion.'}]},
            {'id':'D','dimension':'dynamic','conditions':[{'id':'C1','source_check':'Synthetic interaction criterion.'}]}]})
        write(self.plan_path,{'conditions':[
            {'evidence_id':'S.C1','requirement_id':'S','dimension':'static','source_check':'Synthetic displacement criterion.'},
            {'evidence_id':'D.C1','requirement_id':'D','dimension':'dynamic','source_check':'Synthetic interaction criterion.'}]})
        write(self.capture/'evidence_packet.json',{'subject':self.subject,'samples':[{'sample_id':'s0'}],'assets':[]})
        write(self.run/'run_manifest.json',{'capture_directory':str(self.capture),
            'compiled_eval_rules':str(self.compiled_path),'compiled_eval_rules_sha256':sha(self.compiled_path),
            'acquisition_plan':str(self.plan_path),'acquisition_plan_sha256':sha(self.plan_path)})
        self.legacy = {'requirements':[
            {'requirement_id':'S','dimension':'static','conditions':[row()]},
            {'requirement_id':'D','dimension':'dynamic','conditions':[row('D.C1','D','UNRESOLVED')]}],
            'gates':copy.deepcopy(GATES),'attribution':{},'unresolved':[],'validation_errors':[],
            'formal_score':None,'diagnostics':{'final_score':9}}
        write(self.run/'score_result.json',self.legacy)
        self.calls = []

    def call(self,prompt,images):
        self.calls.append(prompt); self.assertEqual(images,[]); return response()

    def finish(self):
        return finish_ready(self.manifest,self.config,self.visual,self.root/'out',call=self.call,plots=False)

    def test_partial_functional_run_grades_fail_and_preserves_unknown(self):
        result = self.finish(); self.assertEqual(len(self.calls),1)
        self.assertEqual(result['processed_count'],1); self.assertEqual(result['complete_score_count'],0)
        report = read(result['results'][0]['report_path'])
        self.assertEqual(report['scores']['static']['score'],9.5)
        self.assertIsNone(report['scores']['dynamic']['score']); self.assertIsNone(report['scores']['combined']['score'])
        self.assertEqual(report['legacy_baseline'],self.legacy)

    def test_resume_reuses_severity_and_same_report(self):
        first = self.finish(); second = self.finish()
        self.assertEqual(len(self.calls),1); self.assertEqual(second['api_calls_this_invocation'],0)
        self.assertEqual(first['results'][0]['report_path'],second['results'][0]['report_path'])

    def test_later_visual_rating_creates_new_report_without_regrading(self):
        self.visual.unlink(); first = self.finish()
        write(self.visual,{'items':[{**self.subject,'score':8,'status':'SCORED'}]})
        second = self.finish()
        self.assertEqual(len(self.calls),1)
        self.assertNotEqual(first['results'][0]['report_path'],second['results'][0]['report_path'])
        self.assertTrue(Path(first['results'][0]['report_path']).exists())

    def test_authorized_one_call_json_format_recovery_preserves_original_facts(self):
        prompts=[]
        def malformed(prompt,images):
            prompts.append(prompt)
            answer=response();answer['content']=answer['content'].replace('Synthetic impact explanation.', 'A "quoted" label.')
            return answer
        first=finish_ready(self.manifest,self.config,self.visual,self.root/'out',call=malformed,plots=False)
        self.assertEqual(first['api_calls_this_invocation'],4)
        self.assertIn('JSON STRING SAFETY',prompts[1])
        cache=self.case/'evaluation_runtime/experiment_v1/experimental_severity_cache'
        prior=next(cache.glob('*/severity_results.json'));prior_sha=sha(prior)
        task=load_tasks(self.manifest)[0];rows,contexts,*_= _load_inputs(task)
        write(self.case/'evaluation_runtime/experiment_v1/severity_context_overrides.json',{'subjects':{self.subject['output_sha256']:{'S.C1':{
            'source_condition_sha256':fingerprint(contexts['S.C1']['source_condition']),
            'prior_result':str(prior),'prior_result_sha256':prior_sha,'severity_asset_refs':[],
            'max_new_attempts':1,'format_recovery':'json-string-escaping/1.0',
            'authorization':'Synthetic explicit format-only recovery.', 'reason':'JSON string escaping only; facts unchanged.'}}}})
        second=self.finish();third=self.finish()
        self.assertEqual(second['api_calls_this_invocation'],1)
        self.assertEqual(third['api_calls_this_invocation'],0)
        self.assertEqual(sha(prior),prior_sha)
        report=read(second['results'][0]['report_path'])
        self.assertEqual(report['scores']['static']['score'],9.5)

    def test_source_change_blocks_api_instead_of_reinterpreting_results(self):
        source = read(self.compiled_path); source['requirements'][0]['conditions'][0]['source_check'] = 'Changed requirement.'
        write(self.compiled_path,source)
        result = self.finish(); self.assertFalse(self.calls)
        self.assertEqual(result['results'][0]['status'],'INPUT_OR_REPORT_ERROR')

    def test_case004_source_hash_map_rejects_changed_packet(self):
        manifest = read(self.run/'run_manifest.json')
        packet = self.capture/'evidence_packet.json'
        manifest['capture_directory'] = str(self.capture)
        manifest['source_hashes'] = {str(packet.resolve()):sha(packet)}
        write(self.run/'run_manifest.json',manifest)
        value = read(packet); value['samples'].append({'sample_id':'tampered'})
        write(packet,value)
        result = self.finish(); self.assertFalse(self.calls)
        self.assertEqual(result['results'][0]['status'],'INPUT_OR_REPORT_ERROR')

    def test_missing_functional_result_is_waiting_and_not_imputed(self):
        (self.run/'score_result.json').unlink(); result = self.finish()
        self.assertEqual(result['expected_count'],1); self.assertEqual(result['processed_count'],0)
        self.assertFalse(self.calls); self.assertEqual(result['results'][0]['status'],'WAITING_FUNCTIONAL_RESULT')

    def test_duplicate_identity_and_missing_expected_condition_rejected(self):
        self.legacy['requirements'].pop(); write(self.run/'score_result.json',self.legacy)
        result = self.finish(); self.assertFalse(self.calls)
        self.assertEqual(result['results'][0]['status'],'INPUT_OR_REPORT_ERROR')
        manifest = read(self.manifest); manifest['items'] *= 2; write(self.manifest,manifest)
        with self.assertRaises(ValueError): load_tasks(self.manifest)

    def test_visual_identity_mismatch_cannot_inherit_other_output_rating(self):
        write(self.visual,{'items':[{**self.subject,'output_sha256':'2'*64,'score':10}]})
        result = self.finish()
        self.assertEqual(result['processed_count'],0)
        self.assertEqual(result['results'][0]['status'],'INPUT_OR_REPORT_ERROR')

    def test_interrupted_cache_does_not_restart_four_more_attempts(self):
        first = self.finish()
        cache = next((self.case/'evaluation_runtime/experiment_v1/experimental_severity_cache').iterdir())
        (cache/'severity_results.json').unlink()
        for p in cache.glob('*/result.json'): p.unlink()
        second = self.finish()
        self.assertEqual(len(self.calls),1)
        report = read(second['results'][0]['report_path'])
        self.assertEqual(len(report['severity_unresolved']),1)
        self.assertIsNone(report['scores']['static']['score'])

    def test_completed_explicit_successor_reuses_same_confirmed_failure(self):
        first = self.finish()
        successor = self.run.with_name(self.run.name+'_02')
        manifest = read(self.run/'run_manifest.json'); manifest['parent_run'] = str(self.run)
        write(successor/'run_manifest.json',manifest)
        # A still-running successor does not supersede completed results.
        self.assertEqual(load_tasks(self.manifest)[0]['run_directory'],str(self.run))
        revised = copy.deepcopy(self.legacy)
        revised['requirements'][0]['conditions'][0]['atoms'][0]['fact_ids']=['confirmed_same_gate_fact']
        write(successor/'score_result.json',revised)
        second = self.finish()
        self.assertEqual(len(self.calls),1); self.assertEqual(second['results'][0]['run_directory'],str(successor))
        self.assertNotEqual(first['results'][0]['report_path'],second['results'][0]['report_path'])

    def test_added_unrelated_observation_reuses_but_changed_cited_sample_regrades(self):
        self.finish()
        successor=self.run.with_name(self.run.name+'_02');capture2=self.case/'capture2'
        packet=read(self.capture/'evidence_packet.json');packet['samples'].append({'sample_id':'new','observed':'additional state'})
        write(capture2/'evidence_packet.json',packet)
        manifest=read(self.run/'run_manifest.json');manifest.update(parent_run=str(self.run),capture_directory=str(capture2))
        write(successor/'run_manifest.json',manifest);write(successor/'score_result.json',self.legacy)
        self.finish();self.assertEqual(len(self.calls),1)
        packet['samples'][0]['observed']='changed cited sample'
        write(capture2/'evidence_packet.json',packet)
        self.finish();self.assertEqual(len(self.calls),2)

    def test_prior_cache_format_migrates_without_api_or_broken_artifact_path(self):
        self.finish()
        task=load_tasks(self.manifest)[0];loaded=_load_inputs(task)
        cache=self.case/'evaluation_runtime/experiment_v1/experimental_severity_cache'
        current=next(cache.iterdir())
        config={'enabled':True,'model':'synthetic-api','max_attempts':4,'max_output_tokens':1600,'max_images':3,'max_request_characters':60000}
        old=cache/_legacy_cache_key(loaded[0][0],loaded[1]['S.C1'],loaded[4],config)
        current.rename(old)
        final=self.finish();self.assertEqual(len(self.calls),1)
        report=read(final['results'][0]['report_path'])
        grade=next(e for e in report['evidence'] if e['evidence_id']=='S.C1')['severity']
        self.assertEqual(Path(grade['cache_directory']),old)
        self.assertTrue((old/grade['artifact_directory']/'request.json').exists())

    def test_explicit_image_supplement_only_retries_unknown_with_total_attempt_bound(self):
        import base64
        image=self.capture/'pixel.png'
        image.write_bytes(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jB3sAAAAASUVORK5CYII='))
        packet=read(self.capture/'evidence_packet.json')
        packet['assets']=[{'asset_id':'a0','sample_id':'s0','path':'pixel.png','sha256':sha(image)}]
        write(self.capture/'evidence_packet.json',packet)
        self.legacy['requirements'][0]['conditions'][0]['atoms'][0]['evidence_refs'].append('asset:a0')
        write(self.run/'score_result.json',self.legacy)
        def unknown(prompt,images):
            self.calls.append(prompt);return response(status='UNRESOLVED',deduction=None,level=None,reason='Synthetic missing visual impact.')
        self.call=unknown;first=self.finish();report=read(first['results'][0]['report_path'])
        old=Path(report['evidence'][0]['severity']['cache_directory'])/'severity_results.json'
        supplement={'subjects':{self.subject['output_sha256']:{'S.C1':{'source_condition_sha256':fingerprint('Synthetic displacement criterion.'),
            'prior_result':str(old),'prior_result_sha256':sha(old),'max_new_attempts':1,'severity_asset_refs':['asset:a0'],'reason':'Add the original cited pixels.'}}}}
        path=self.case/'evaluation_runtime/experiment_v1/severity_context_overrides.json';write(path,supplement)
        def pictured(prompt,images):
            self.calls.append(prompt);self.assertEqual(len(images),1);return response()
        self.call=pictured;second=self.finish();self.finish()
        self.assertEqual(len(self.calls),2);self.assertEqual(second['results'][0]['severity_scored_count'],1)
        self.assertEqual(read(old)['results'][0]['status'],'UNRESOLVED')
        supplement['subjects'][self.subject['output_sha256']]['S.C1']['max_new_attempts']=4;write(path,supplement)
        rejected=self.finish();self.assertEqual(rejected['results'][0]['status'],'INPUT_OR_REPORT_ERROR')

    def test_supplement_bound_cannot_reset_after_cited_sample_changes(self):
        from scripts.eval_rules_generation.runtime.experiment.finish_scores import _cached_severity
        packet={'subject':self.subject,'samples':[{'sample_id':'s0'}],'assets':[]}
        contexts={'S.C1':{'requirement_id':'S','source_condition':'Synthetic criterion.',
            'supplement_revision_sha256':'fixed-review','supplemental_attempt_limit':1,'prior_attempt_count':3}}
        cache=self.case/'cache'
        first=_cached_severity([row()],contexts,packet,self.capture,read(self.config),cache,call=self.call)
        self.assertEqual(first['api_calls_this_invocation'],1)
        packet['samples'][0]['changed']='new independent capture'
        second=_cached_severity([row()],contexts,packet,self.capture,read(self.config),cache,call=self.call)
        self.assertEqual(len(self.calls),1)
        self.assertEqual(second['results'][0]['status'],'UNRESOLVED')

    def test_watch_reuses_completed_inputs_and_rechecks_changed_packet(self):
        from unittest.mock import patch
        cache={}
        def finish():return finish_ready(self.manifest,self.config,self.visual,self.root/'out',call=self.call,plots=False,completed_cache=cache)
        first=finish()
        with patch('scripts.eval_rules_generation.runtime.experiment.finish_scores.finish_one',side_effect=AssertionError('Unchanged completed packet must not reload')):
            second=finish()
        self.assertEqual(first['results'][0]['report_path'],second['results'][0]['report_path'])
        packet=self.capture/'evidence_packet.json';value=read(packet);value['samples'][0]['changed']=True;write(packet,value)
        finish();self.assertEqual(len(self.calls),2)

    def test_legacy_cache_generic_summary_cannot_replace_repaired_partition_facts(self):
        first=self.finish()
        result=read(first['results'][0]['report_path'])
        cached=Path(result['evidence'][0]['severity']['cache_directory'])
        request=next(cached.glob('*/request.json'));old=read(request)
        old['failure_facts'][0]['reason']='Generic summary omitted original failure detail.'
        write(request,old)
        # Simulate the old migration defect while preserving its actual log.
        second=self.finish()
        self.assertEqual(len(self.calls),2)
        revised=read(second['results'][0]['report_path'])
        self.assertNotEqual(revised['evidence'][0]['severity']['cache_directory'],str(cached))
        self.assertEqual(read(request)['failure_facts'][0]['reason'],'Generic summary omitted original failure detail.')

    def test_known_invalidated_parent_not_counted_while_identity_child_is_running(self):
        first=self.finish();self.assertEqual(first['processed_count'],1)
        child=self.run.with_name(self.run.name+'_identity02')
        manifest=read(self.run/'run_manifest.json');manifest.update(parent_run=str(self.run),state='RUNNING',invalidated_evidence_ids=['S.C1'])
        write(child/'run_manifest.json',manifest)
        waiting=self.finish();self.assertEqual(waiting['processed_count'],0)
        self.assertEqual(waiting['results'][0]['status'],'WAITING_IDENTITY_CORRECTION')
        self.assertTrue(Path(first['results'][0]['report_path']).exists())
        write(child/'score_result.json',self.legacy);manifest['state']='COMPLETED';write(child/'run_manifest.json',manifest)
        final=self.finish();self.assertEqual(final['processed_count'],1);self.assertEqual(len(self.calls),1)


if __name__ == '__main__': unittest.main()
