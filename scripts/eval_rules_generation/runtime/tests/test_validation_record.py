"""GT readiness cannot be asserted by a hand-written PASS summary."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts.eval_rules_generation.runtime import validation_record as v
from scripts.eval_rules_generation.runtime.common import write,read,sha

class GTValidation(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve();patcher=patch.object(v,'ROOT',self.root);patcher.start();self.addCleanup(patcher.stop)
        self.case=self.root/'case';self.prep=self.case/'prep';self.run=self.case/'run';self.prep.mkdir(parents=True);self.run.mkdir()
        (self.case/'ground_truth.html').write_text('<html>GT</html>');write(self.case/'input.json',{'case_id':'test'})
        write(self.prep/'compiled_eval_rules.json',{'case_id':'test','requirements':[{'id':'SR-01','conditions':[{'id':'C1','mandatory':True},{'id':'C2','mandatory':True}]}]})
        self.release=self.case/'release.json'
        write(self.release,{'bundle_id':'BUNDLE','paths':{'case':'case','preparation':'case/prep'},'files':{p.relative_to(self.root).as_posix():sha(p) for p in [self.case/'ground_truth.html',self.case/'input.json',self.prep/'compiled_eval_rules.json']}})
        run={'state':'COMPLETED','bundle_id':'BUNDLE','release_path':str(self.release),'release_sha256':sha(self.release),'subject':{'subject_kind':'gt_diagnostic','diagnostic_source':'ground_truth','output_path':str(self.case/'ground_truth.html'),'output_sha256':sha(self.case/'ground_truth.html'),'input_sha256':sha(self.case/'input.json')},'stages':[{'stage':stage,'status':'PASS'} for stage in ['release_preflight','environment_preflight','quality_gate','source_postflight']]}
        rows=[{'evidence_id':'SR-01.'+c,'verdict':'PASS','unresolved_atoms':[]} for c in ['C1','C2']]
        score={'case_id':'test','requirements':[{'requirement_id':'SR-01','conditions':[{'condition_id':c,'verdict':'PASS'} for c in ['C1','C2']]}],'gates':[{'gate_id':'G1','verdict':'PASS'}],'unresolved':[],'validation_errors':[],'diagnostics':{'failed_evidence':0,'ungraded_failed_evidence':0,'condition_coverage':1,'final_score':10}}
        for key,data in [('gt_run_manifest',run),('evidence_verdicts',rows),('score_result',score)]:write(self.run/v.FILES[key],data)
        self.record={'bundle_id':'BUNDLE','technical_status':'PASS','gt_status':'PASS','mandatory_unresolved':0,'gt_evidence':{k:v.reference(self.run/f) for k,f in v.FILES.items()}}

    def edit(self,key,fn,rehash=True):
        path=self.run/v.FILES[key];data=read(path);fn(data);write(path,data)
        if rehash:self.record['gt_evidence'][key]=v.reference(path)

    def validate(self):return v.verified_gt('BUNDLE',self.record)

    def test_complete_gt_passes(self):self.assertTrue(self.validate())
    def test_plain_pass_summary_does_not_pass(self):
        del self.record['gt_evidence']
        with self.assertRaisesRegex(ValueError,'requires run'):self.validate()
    def test_incomplete_summary_is_false(self):
        self.record['gt_status']='NOT_PASSED';self.assertFalse(self.validate())
    def test_record_hash_tampering_rejected(self):
        self.edit('score_result',lambda s:s.update(formal_score=10),False)
        with self.assertRaisesRegex(ValueError,'evidence changed'):self.validate()
    def test_postflight_failure_rejected(self):
        self.edit('gt_run_manifest',lambda r:r['stages'][-1].update(status='FAIL'))
        with self.assertRaisesRegex(ValueError,'stage not passed'):self.validate()
    def test_wrong_bundle_rejected(self):
        self.edit('gt_run_manifest',lambda r:r.update(bundle_id='OTHER'))
        with self.assertRaisesRegex(ValueError,'another bundle'):self.validate()
    def test_noncompleted_run_rejected(self):
        self.edit('gt_run_manifest',lambda r:r.update(state='UNRESOLVED'))
        with self.assertRaisesRegex(ValueError,'incomplete'):self.validate()
    def test_synthetic_fixture_not_full_gt(self):
        self.edit('gt_run_manifest',lambda r:r['subject'].update(diagnostic_source='synthetic_fixture'))
        with self.assertRaisesRegex(ValueError,'synthetic fixture'):self.validate()
    def test_missing_evidence_rejected(self):
        self.edit('evidence_verdicts',lambda r:r.pop())
        with self.assertRaisesRegex(ValueError,'coverage incomplete'):self.validate()
    def test_duplicate_evidence_rejected(self):
        self.edit('evidence_verdicts',lambda r:r.append(copy.deepcopy(r[0])))
        with self.assertRaisesRegex(ValueError,'duplicated'):self.validate()
    def test_unresolved_evidence_rejected(self):
        self.edit('evidence_verdicts',lambda r:r[0].update(verdict='UNRESOLVED'))
        with self.assertRaisesRegex(ValueError,'failed or unresolved'):self.validate()
    def test_failed_evidence_rejected(self):
        self.edit('evidence_verdicts',lambda r:r[0].update(verdict='FAIL'))
        with self.assertRaisesRegex(ValueError,'failed or unresolved'):self.validate()
    def test_pass_with_independent_gap_rejected(self):
        self.edit('evidence_verdicts',lambda r:r[0].update(unresolved_atoms=['gap']))
        with self.assertRaisesRegex(ValueError,'failed or unresolved'):self.validate()
    def test_score_disagreement_rejected(self):
        self.edit('score_result',lambda s:s['requirements'][0]['conditions'][0].update(verdict='FAIL'))
        with self.assertRaisesRegex(ValueError,'score Evidence'):self.validate()
    def test_gate_failure_rejected(self):
        self.edit('score_result',lambda s:s['gates'][0].update(verdict='FAIL'))
        with self.assertRaisesRegex(ValueError,'gates did not pass'):self.validate()
    def test_changed_compiled_rules_rejected(self):
        write(self.prep/'compiled_eval_rules.json',{})
        with self.assertRaisesRegex(ValueError,'compiled rules changed'):self.validate()
    def test_create_records_true_artifacts(self):
        tech=self.case/'technical.json';write(tech,{'technical_status':'PASS','tests_passed':3})
        out=self.case/'validation.json';result=v.create(self.run,tech,out)
        self.assertTrue(v.verified_gt('BUNDLE',result));self.assertEqual(result['technical_evidence'],v.reference(tech))
        with self.assertRaisesRegex(ValueError,'immutable'):v.create(self.run,tech,out)

if __name__=='__main__':unittest.main()
