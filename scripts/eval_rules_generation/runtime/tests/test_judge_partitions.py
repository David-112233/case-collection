import copy
import json
import unittest
from pathlib import Path

from scripts.eval_rules_generation.runtime.judge_partitions import partition,merge_answers
from scripts.eval_rules_generation.preparation.evidence_packet import judge_handoff

ROOT=Path(__file__).resolve().parents[4]
PREP=ROOT/'cases/case-004-T2/evaluation_preparation/v1'


class PartitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def read(p):return json.loads(p.read_text('utf-8'))
        cls.plan=read(PREP/'acquisition_plan.json')
        cls.packet=read(PREP/'gt_acquisition_diagnostic/evidence_packet.json')
        cls.config=read(PREP.parent.parent/'evaluation_runtime/judge_partition_plan.json')
        cls.conditions={c['evidence_id']:c for c in cls.plan['conditions']}

    def envelope(self,eid):
        return judge_handoff(self.plan,self.packet,eid)

    def run_partition(self,eid,packet=None,config=None,envelope=None):
        return partition(envelope or self.envelope(eid),self.conditions[eid],packet or self.packet,config or self.config)

    @staticmethod
    def answer(part,state='PASS'):
        return {'evidence_id':part['evidence_id'],'verdict':state,'reason':'synthetic response',
            'member_results':[{'target':k,'candidate_id':m['candidate_id'],'verdict':state,'reason':'synthetic response',
                'sample_ids':[s['sample_id'] for s in part['samples']],
                'asset_ids':[a['asset_id'] for a in part['assets']]} for k,t in part['resolution'].items() for m in t['members']],
            'sample_reviews':[{'sample_id':s['sample_id'],'sufficient':True,'reason':'synthetic response','asset_ids':s['asset_ids']} for s in part['samples']],
            'independent_unresolved':[]}

    def test_contrast_three_declared_groups_complete(self):
        envelope=self.envelope('SR-02.C5');parts=self.run_partition('SR-02.C5',envelope=envelope)
        self.assertEqual(len(parts),3)
        self.assertEqual([len(p['resolution']['controls.contrast_text']['members']) for p in parts],[3,8,5])
        self.assertEqual([len(p['samples']) for p in parts],[1,8,5])
        self.assertTrue(all(p['criterion']==envelope['criterion'] for p in parts))
        for p in parts:
            ids={m['candidate_id'] for m in p['resolution']['controls.contrast_text']['members']}
            self.assertTrue(all({n['candidate_id'] for n in s['snapshot']['targets']['controls.contrast_text']}<=ids for s in p['samples']))
        self.assertEqual(len(parts[0]['partition']['coverage']['excluded_context_samples']),1)

    def test_full_hover_cycles_without_new_expectations(self):
        for eid in ['DR-01.C1','DR-01.C2','DR-01.C3','DR-01.C4']:
            envelope=self.envelope(eid);parts=self.run_partition(eid,envelope=envelope)
            self.assertEqual(len(parts),7)
            for p in parts:
                members=p['resolution']['top_nav.blocks']['members'];self.assertEqual(len(members),1)
                self.assertEqual(len(p['samples']),3)
                self.assertEqual({s['iteration']['member_id'] for s in p['samples']},{members[0]['candidate_id']})
                self.assertEqual(p['criterion'],envelope['criterion'])

    def test_source_choice_keeps_every_frozen_choice(self):
        parts=self.run_partition('SR-07.C8')
        self.assertEqual(len(parts),8)
        self.assertEqual([p['partition']['detail']['source_choice'] for p in parts],self.config['source_choices']['category_selection'])
        self.assertTrue(all(len(p['samples'])==1 for p in parts))

    def test_choice_by_evidence_judges_only_owned_choice(self):
        config=copy.deepcopy(self.config);declaration=config['properties']['closed_selected_text_complete_visibility']
        choices=config['source_choices']['category_selection']
        owners=['SR-07.C8']+[f'SIBLING.{i}' for i in range(1,len(choices))]
        order=[choices[1]]+[c for c in choices if c!=choices[1]]
        declaration['evidence_ids']=owners;declaration['choice_by_evidence']=dict(zip(owners,order))
        parts=self.run_partition('SR-07.C8',config=config)
        self.assertEqual([p['partition']['detail']['source_choice'] for p in parts],[choices[1]])
        self.assertEqual(len(parts[0]['samples']),1)
        self.assertEqual(len(parts[0]['partition']['coverage']['excluded_context_samples']),len(choices)-1)

    def test_choice_by_evidence_must_own_every_choice(self):
        config=copy.deepcopy(self.config);declaration=config['properties']['closed_selected_text_complete_visibility']
        declaration['choice_by_evidence']={'SR-07.C8':'Books'}
        with self.assertRaisesRegex(ValueError,'choice_by_evidence'):
            self.run_partition('SR-07.C8',config=config)

    def test_mixed_atoms_unpartitioned_fallback_keeps_whole_condition(self):
        parts=self.run_partition('SR-27.C3')
        self.assertEqual(len(parts),1)
        self.assertEqual(parts[0]['partition']['mode'],'unpartitioned')

    def test_missing_hover_phase_rejected(self):
        packet=copy.deepcopy(self.packet)
        removed=next(s for s in packet['samples'] if 'hover_left_stable[*]' in s['state_templates'])
        packet['samples'].remove(removed)
        with self.assertRaisesRegex(ValueError,'missing before/entered/left'):
            self.run_partition('DR-01.C1',packet=packet)

    def test_missing_source_choice_blocks_only_that_branch(self):
        envelope=self.envelope('SR-07.C8');removed=envelope['samples'].pop()
        choice=removed['iteration']['source_choice']
        envelope['invoke_status']='BLOCKED_INCOMPLETE_EVIDENCE'
        envelope['capture_gaps']=[{'reason':'MISSING_SOURCE_CHOICE','source_choice':choice}]
        parts=self.run_partition('SR-07.C8',envelope=envelope)
        blocked=[p for p in parts if p['invoke_status']=='BLOCKED_INCOMPLETE_EVIDENCE']
        self.assertEqual(len(blocked),1)
        self.assertEqual(blocked[0]['partition']['detail']['branch_id'],choice)
        self.assertEqual(blocked[0]['samples'],[])
        self.assertEqual(len([p for p in parts if p['invoke_status']=='READY_FOR_SUFFICIENCY_VALIDATION']),7)
        answers=[self.answer(p) if p['samples'] else {'evidence_id':'SR-07.C8','verdict':'UNRESOLVED',
            'reason':'BLOCKED_INCOMPLETE_EVIDENCE','member_results':[],'sample_reviews':[],
            'independent_unresolved':[{'reason':'BLOCKED_INCOMPLETE_EVIDENCE'}]} for p in parts]
        merged=merge_answers(envelope,parts,answers)
        self.assertEqual(len(merged['independent_unresolved']),1)
        self.assertEqual(merged['independent_unresolved'][0]['type'],'MISSING_SOURCE_CHOICE_STATE')
        branch=next(r for r in merged['member_results'][0]['branch_results'] if r['branch_id']==choice)
        self.assertEqual(branch['independent_unresolved'][0]['branch_id'],choice)

    def test_unknown_mode_and_missing_group_rejected(self):
        config=copy.deepcopy(self.config);config['properties']['text_background_contrast']['mode']='split_sentences'
        with self.assertRaisesRegex(ValueError,'unsupported mode'):self.run_partition('SR-02.C5',config=config)
        config=copy.deepcopy(self.config);config['properties']['text_background_contrast']['groups'].pop()
        with self.assertRaisesRegex(ValueError,'missing original control member'):self.run_partition('SR-02.C5',config=config)

    def test_merge_choice_failure_retains_independent_unresolved(self):
        envelope=self.envelope('SR-07.C8');parts=self.run_partition('SR-07.C8',envelope=envelope)
        answers=[self.answer(p) for p in parts]
        answers[0]=self.answer(parts[0],'FAIL')
        answers[1]={'evidence_id':envelope['evidence_id'],'verdict':'UNRESOLVED','reason':'transport failed','member_results':[],'sample_reviews':[]}
        result=merge_answers(envelope,parts,answers)
        self.assertEqual(result['verdict'],'FAIL')
        self.assertEqual(len(result['member_results']),1)
        self.assertEqual(len(result['member_results'][0]['branch_results']),8)
        self.assertTrue(result['independent_unresolved'])
        self.assertEqual(len(result['sample_reviews']),8)

    def test_merge_cannot_omit_a_partition_answer(self):
        envelope=self.envelope('SR-02.C5');parts=self.run_partition('SR-02.C5',envelope=envelope)
        with self.assertRaisesRegex(ValueError,'count mismatch'):
            merge_answers(envelope,parts,[self.answer(parts[0])])

    def test_merge_cannot_drop_choice_partitions_along_with_answers(self):
        envelope=self.envelope('SR-07.C8');parts=self.run_partition('SR-07.C8',envelope=envelope)
        with self.assertRaisesRegex(ValueError,'coverage'):
            merge_answers(envelope,parts[:1],[self.answer(parts[0])])

    @staticmethod
    def no_hover_fact(part):
        member=part['resolution']['top_nav.blocks']['members'][0]['candidate_id']
        before=next(s['sample_id'] for s in part['samples'] if 'hover_before[*]' in s['state_templates'])
        entered=next(s['sample_id'] for s in part['samples'] if 'hover_entered_stable[*]' in s['state_templates'])
        return {'type':'NO_HOVER_FEEDBACK','candidate_id':member,'cycle_id':member,
                'before_sample_id':before,'entered_sample_id':entered}

    def test_unique_authorized_hover_fact_only_reaches_its_member(self):
        envelope=self.envelope('DR-01.C1');parts=self.run_partition('DR-01.C1',envelope=envelope)
        answers=[self.answer(p) for p in parts]
        answers[0]=self.answer(parts[0],'FAIL')
        fact=self.no_hover_fact(parts[0]);answers[0]['member_results'][0]['observed_fact']=fact
        result=merge_answers(envelope,parts,answers)
        with_fact=[m for m in result['member_results'] if 'observed_fact' in m]
        self.assertEqual(len(with_fact),1)
        self.assertEqual(with_fact[0]['candidate_id'],fact['candidate_id'])
        self.assertEqual(with_fact[0]['observed_fact'],fact)
        fact['type']='mutated caller object'
        self.assertEqual(with_fact[0]['observed_fact']['type'],'NO_HOVER_FEEDBACK')

    def test_hover_fact_cannot_come_from_other_member_or_state(self):
        envelope=self.envelope('DR-01.C1');parts=self.run_partition('DR-01.C1',envelope=envelope)
        for poison in ['candidate_id','before_sample_id','cycle_id']:
            answers=[self.answer(p) for p in parts];answers[0]=self.answer(parts[0],'FAIL')
            fact=self.no_hover_fact(parts[0]);fact[poison]=self.no_hover_fact(parts[1])[poison]
            answers[0]['member_results'][0]['observed_fact']=fact
            with self.assertRaisesRegex(ValueError,'causal fact'):
                merge_answers(envelope,parts,answers)

    def test_hover_fact_not_allowed_for_other_property_or_pass(self):
        for eid,state in [('DR-01.C2','FAIL'),('DR-01.C1','PASS')]:
            envelope=self.envelope(eid);parts=self.run_partition(eid,envelope=envelope)
            answers=[self.answer(p,state) for p in parts]
            answers[0]['member_results'][0]['observed_fact']=self.no_hover_fact(parts[0])
            with self.assertRaisesRegex(ValueError,'not authorized'):
                merge_answers(envelope,parts,answers)

    def test_duplicate_hover_partition_cannot_supply_fact(self):
        envelope=self.envelope('DR-01.C1');parts=self.run_partition('DR-01.C1',envelope=envelope)
        duplicate=copy.deepcopy(parts[0]);duplicate['partition']['partition_id']='duplicate-hover'
        parts.append(duplicate);answers=[self.answer(p,'FAIL') for p in parts]
        answers[-1]['member_results'][0]['observed_fact']=self.no_hover_fact(duplicate)
        with self.assertRaisesRegex(ValueError,'coverage'):
            merge_answers(envelope,parts,answers)

    def test_supplemental_hover_state_capture_failure_blocks_chunk(self):
        packet=copy.deepcopy(self.packet)
        left=next(s for s in packet['samples'] if 'hover_left_stable[*]' in s['state_templates'])
        left['capture_status']='INCOMPLETE'
        parts=self.run_partition('DR-01.C1',packet=packet)
        blocked=[p for p in parts if p['invoke_status']=='BLOCKED_INCOMPLETE_EVIDENCE']
        self.assertEqual(len(blocked),1)
        self.assertTrue(any(g['reason']=='PARTITION_SAMPLE_ACQUISITION_GAP' for g in blocked[0]['capture_gaps']))

    def test_combined_hover_phase_frame_is_rejected(self):
        packet=copy.deepcopy(self.packet)
        left=next(s for s in packet['samples'] if 'hover_left_stable[*]' in s['state_templates'])
        left['state_templates'].append('hover_entered_stable[*]')
        with self.assertRaisesRegex(ValueError,'multiple hover phases'):
            self.run_partition('DR-01.C1',packet=packet)

    def test_claimed_choice_with_wrong_captured_selection_is_blocked(self):
        envelope=self.envelope('SR-07.C8')
        envelope['samples'][0]['snapshot']['targets']['search.category'][0]['control']['selected_text']='Wrong selection'
        parts=self.run_partition('SR-07.C8',envelope=envelope)
        self.assertEqual(parts[0]['invoke_status'],'BLOCKED_INCOMPLETE_EVIDENCE')
        self.assertTrue(any(g['reason']=='SOURCE_CHOICE_STATE_NOT_CONFIRMED' for g in parts[0]['capture_gaps']))


if __name__=='__main__':unittest.main()
