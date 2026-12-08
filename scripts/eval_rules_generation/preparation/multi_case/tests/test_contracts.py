"""Regression tests for source preservation and fair preparation boundaries."""
import copy
import unittest
from pathlib import Path

from scripts.eval_rules_generation.preparation.multi_case.compat import checked_path, check_expected, normalize_manual
from scripts.eval_rules_generation.preparation.multi_case.profiles import recipe
from scripts.eval_rules_generation.preparation.policy import read_json, POLICY_PATH
from scripts.eval_rules_generation.preparation.evidence_packet import link_conditions

ROOT=Path(__file__).resolve().parents[5]


class SourceContracts(unittest.TestCase):
    def setUp(self):
        self.case=ROOT/'cases/case-116-T3'
        self.manual=read_json(self.case/'rules_drafts/manual_v1/eval_rules.json')
        self.inp={**read_json(self.case/'input.json'),'_path':self.case/'input.json'}

    def test_structural_inheritance_does_not_rewrite_checks(self):
        old=copy.deepcopy(self.manual)
        normalized,_=normalize_manual(old,self.inp,read_json(POLICY_PATH))
        self.assertEqual(old,self.manual)
        for key in ['static_requirements','dynamic_requirements']:
            for before,after in zip(old[key],normalized[key]):
                self.assertEqual(before['id'],after['id'])
                self.assertEqual(before['description'],after['description'])
                for a,b in zip(before['mandatory_evidence'],after['mandatory_evidence']):
                    self.assertEqual(a['check'],b['check'])
                    self.assertEqual(a.get('target',before['target']),b['target'])

    def test_gate_facts_and_numbered_prohibitions_are_preserved(self):
        normalized,_=normalize_manual(self.manual,self.inp,read_json(POLICY_PATH))
        self.assertEqual([g['id'] for g in normalized['quality_gate']],[g['id'] for g in self.manual['quality_gate']])
        for a,b in zip(normalized['quality_gate'],self.manual['quality_gate']):
            self.assertTrue(all(a[k]==v for k,v in b.items()))

    def test_legacy_source_score_fields_do_not_drive_scoring(self):
        # DEC-038: a manual's legacy penalty is a historical record, not the scoring policy.
        changed=copy.deepcopy(self.manual)
        changed['scoring']['failure_penalty_per_requirement']=1
        _,policy=normalize_manual(changed,self.inp,read_json(POLICY_PATH))
        self.assertEqual(policy['scoring_policy']['mode'],'evidence_severity')
        self.assertEqual(policy['scoring_policy']['severity_deductions'],{'light':0.5,'medium':1.0,'severe':1.5})

    def test_source_input_change_is_rejected(self):
        changed=copy.deepcopy(self.manual);changed['input_sha256']='0'*64
        with self.assertRaises(ValueError):normalize_manual(changed,self.inp,read_json(POLICY_PATH))

    def test_static_only_weight_requires_one_hundred_percent(self):
        changed=copy.deepcopy(self.manual);changed['dynamic_requirements']=[]
        _,policy=normalize_manual(changed,self.inp,read_json(POLICY_PATH))
        self.assertEqual((policy['scoring_policy']['static_weight'],policy['scoring_policy']['dynamic_weight']),(1,0))

    def test_manual_path_cannot_escape_case(self):
        with self.assertRaises(ValueError):checked_path(self.case,'../../AGENTS.md')

    def test_explicit_chinese_count_has_literal_provenance(self):
        atom={'id':'A1','predicate':'count_equal','expected':3,'provenance':{'numeric_literal':{'text':'三根塔柱','value':3}}}
        check_expected(atom,'页面有三根塔柱')
        atom['expected']=4
        with self.assertRaises(ValueError):check_expected(atom,'页面有三根塔柱')
        atom['expected']=3
        with self.assertRaises(ValueError):check_expected(atom,'页面有三个圆点')

    def test_unknown_capture_property_is_not_guessed(self):
        with self.assertRaises(ValueError):recipe('sentence.looks_close_enough')
        self.assertIn('Judge only the frozen source condition',recipe('source_condition_visual')['limits'])

    def test_missing_state_is_not_fail_or_captured(self):
        plan={'conditions':[{'evidence_id':'DR-01.C1','required_states':['held'],'targets':['button'],
             'applicability':{},'judge_request_plan':{}}], 'state_templates':{'held':{'iterate':'none','scenario':'press'}}}
        certificate={'targets':{'button':{'status':'RESOLVED'}}}
        result=link_conditions(plan,[],certificate)[0]
        self.assertEqual(result['capture_status'],'INCOMPLETE')
        self.assertIsNone(result['verdict'])
        self.assertEqual(result['capture_gaps'][0]['reason'],'MISSING_REQUIRED_STATE')


if __name__=='__main__':unittest.main()
