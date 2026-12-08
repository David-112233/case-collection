"""Protocol safeguards, using fabricated TEST labels only (never human gold)."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.eval_rules_generation.runtime.api_judge import validate_answer, apply_judge,wire_request
from scripts.eval_rules_generation.runtime.agreement import compare, analyze
from scripts.eval_rules_generation.runtime.evaluate import subject_identity
from scripts.eval_rules_generation.runtime.common import sha,ROOT,read,write
from scripts.eval_rules_generation.runtime.release import freeze,validate

def request():
    return {'evidence_id':'R.C1','required_states':['static'],'resolution':{'target':{'members':[{'candidate_id':'n1'}]}},
      'samples':[{'sample_id':'s1','asset_ids':['a1'],'state_templates':['static'],'capture_status':'CAPTURED','stability':{'status':'PASS'},'snapshot':{'targets':{'target':[{'candidate_id':'n1','status':'CAPTURED'}]}}}],
      'assets':[{'asset_id':'a1','sample_id':'s1','kind':'target_context','candidate_id':'n1','target_fully_in_viewport':True}]}

def response(verdict='PASS'):
    return {'evidence_id':'R.C1','verdict':verdict,'reason':'synthetic contract test',
      'member_results':[{'target':'target','candidate_id':'n1','verdict':verdict,'reason':'TEST ONLY',
                         'sample_ids':['s1'],'asset_ids':['a1']}],
      'sample_reviews':[{'sample_id':'s1','sufficient':True,'reason':'TEST ONLY','asset_ids':['a1']}]}

class JudgeContract(unittest.TestCase):
    def test_fact_interning_preserves_exact_strings_and_numbers(self):
        q=request();node=q['samples'][0]['snapshot']['targets']['target'][0]
        node['computed_style']={'fontFamily':'Arial, Helvetica, sans-serif','color':'rgb(1, 2, 3)'}
        node['text_raw']='Hello. 第二句\nnot split...'
        wire=wire_request(q);packed=wire['samples'][0]['snapshot']['targets']['target'][0]
        self.assertEqual(wire['shared_facts'][packed['computed_style']['fact_ref']],node['computed_style'])
        self.assertEqual(packed['text_raw'],node['text_raw'])
    def test_exact_members_and_citations(self):
        validate_answer(response(),request())
        for mutation in ('member','asset','state'):
            a=response()
            if mutation=='member':a['member_results'][0]['candidate_id']='invented'
            if mutation=='asset':a['member_results'][0]['asset_ids']=['foreign']
            if mutation=='state':a['sample_reviews']=[]
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):validate_answer(a,request())

    def test_fail_does_not_hide_insufficient_state(self):
        a=response('FAIL');a['sample_reviews'][0]['sufficient']=False
        result=validate_answer(a,request())
        self.assertTrue(result['independent_unresolved'])

    def test_other_member_crop_rejected(self):
        q=request();q['assets'][0]['candidate_id']='foreign'
        with self.assertRaises(ValueError):validate_answer(response(),q)

    def test_hover_requires_same_member_before_and_entered_images(self):
        q=request();q['required_states']=['hover_before[*]','hover_entered_stable[*]']
        q['samples'][0].update(state_templates=['hover_before[*]'],iteration={'member_id':'n1','cycle_id':'n1'})
        second=copy.deepcopy(q['samples'][0]);second.update(sample_id='s2',state_templates=['hover_entered_stable[*]'],asset_ids=['a2'])
        q['samples'].append(second);q['assets'].append({**q['assets'][0],'asset_id':'a2','sample_id':'s2'})
        a=response();a['sample_reviews'].append({'sample_id':'s2','sufficient':True,'reason':'TEST','asset_ids':['a2']})
        with self.assertRaises(ValueError):validate_answer(a,q)

    def test_judge_replaces_placeholder_without_duplicate_or_leftover(self):
        row={'judge_required':True,'judge_mode':'mandatory','atoms':[{'atom_id':'J1','verdict':'UNRESOLVED'}],
             'unresolved_atoms':['J1']}
        result=apply_judge(row,validate_answer(response(),request()))
        self.assertEqual(result['verdict'],'PASS');self.assertEqual(len(result['atoms']),1)
        self.assertEqual(result['unresolved_atoms'],[])

    def test_direct_fail_cannot_be_overwritten(self):
        row={'judge_required':True,'judge_mode':'fallback','atoms':[{'atom_id':'A1','verdict':'FAIL'}]}
        with self.assertRaises(ValueError):apply_judge(row,validate_answer(response(),request()))

    def test_fallback_retains_raw_unavailable_fact_with_explicit_supersession(self):
        row={'judge_required':True,'judge_mode':'fallback','atoms':[{'atom_id':'A1','verdict':'UNRESOLVED'}],
             'unresolved_atoms':['A1']}
        result=apply_judge(row,validate_answer(response(),request()))
        self.assertEqual(result['atoms'][0]['verdict'],'UNRESOLVED')
        self.assertEqual(result['atoms'][0]['superseded_by'],'J1')
        self.assertEqual(result['verdict'],'PASS')

class HumanAgreement(unittest.TestCase):
    def test_metrics_keep_unresolved(self):
        r=compare(['PASS','FAIL','UNRESOLVED'],['PASS','PASS','UNRESOLVED'])
        self.assertAlmostEqual(r['agreement'],2/3)
        self.assertEqual(r['decisive_agreement'],.5)
        self.assertAlmostEqual(r['left_unresolved_rate'],1/3)

    def test_no_invented_human_or_dropped_items(self):
        manifest={'bundle_id':'b','judge_config_sha256':'j','items':[{'item_id':'one','evidence_sha256':'e','split':'development','case_id':'c'}]}
        with self.assertRaises(ValueError):analyze(manifest,[],[])
        human=[{'rater_id':r,'item_id':'one','bundle_id':'b','evidence_sha256':'e','label_source':'human','verdict':'PASS'} for r in ('TEST_R1','TEST_R2')]
        with self.assertRaises(ValueError):analyze(manifest,human,[])
        api=[{'item_id':'one','bundle_id':'b','judge_config_sha256':'j','evidence_sha256':'e','verdict':'PASS'}]
        summary=analyze(manifest,human,api)
        self.assertEqual(summary['status'],'MEASURED_NOT_ACCEPTED')
        self.assertEqual(summary['generalization_status'],'NOT_VALIDATED')

class SubjectIdentity(unittest.TestCase):
    def test_older_generation_cannot_use_new_rules(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder);(p/'input.json').write_text('{}');(p/'out.html').write_text('<html></html>');(p/'prompt.txt').write_text('input')
            m={'case_id':'c','subject_kind':'model_output','output_path':str(p/'out.html'),'output_sha256':sha(p/'out.html'),
               'input_sha256':sha(p/'input.json'),'model_id':'TEST','generation_prompt_sha256':sha(p/'prompt.txt'),
               'generation_prompt_path':str(p/'prompt.txt'),'rules_bundle_id':'b','generated_at':'2020-01-01T00:00:00+00:00'}
            (p/'manifest.json').write_text(json.dumps(m))
            release={'case_id':'c','bundle_id':'b','frozen_at':'2021-01-01T00:00:00+00:00'}
            with self.assertRaises(Exception):subject_identity(release,p,p/'manifest.json')

class ReleaseIntegrity(unittest.TestCase):
    def test_empty_inventory_and_forged_readiness_are_rejected(self):
        # R01 preserves matching input/preparation after the case root moved to v2.
        case=ROOT/'evaluations/R01_20261020_48x8/cases/case-004-T2'
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'release.json'
            write(p,{'contract_version':'evaluation-release/1.0','checks':{},'files':{},'dependencies':{},'publication_ready':True})
            with self.assertRaises(ValueError):validate(p)
            p.unlink()  # only this exact temporary fixture; never a repository artifact
            original=freeze(case,case/'evaluation/preparation',case/'evaluation/runtime',p)
            self.assertFalse(validate(p)['publication_ready'])
            forged=copy.deepcopy(original);forged['checks']={k:True for k in forged['checks']};forged['publication_ready']=True
            write(p,forged)
            with self.assertRaises(ValueError):validate(p)
            forged=copy.deepcopy(original);forged['paths']['runtime']='../outside'
            write(p,forged)
            with self.assertRaises(ValueError):validate(p)

if __name__=='__main__':unittest.main()
