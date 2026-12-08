"""Regression coverage for mandatory states and optional supplemental views.

These tests use immutable GT diagnostics or explicit synthetic observations.
They perform no API calls and never read tested-model outputs. The pure
function returns an audited derived answer without changing either input.
"""
import copy
import importlib
import json
import unittest
from pathlib import Path


ROOT=Path(__file__).resolve().parents[4]
GT_RUN=ROOT/'cases/case-004-T2/evaluation_runtime/validation/judge_full_01/judge'


def revalidate(answer,request,policy=None):
    module=importlib.import_module('scripts.eval_rules_generation.runtime.judge_revalidation')
    return module.revalidate_optional_views(answer,request,coverage_policy=policy)


def synthetic_relation():
    members=[('hero','h'),('hero.message','m')]
    request={'evidence_id':'R.C1','required_states':['static'],
        'criterion':{'source_condition':'The message belongs to the hero region.'},
        'resolution':{k:{'status':'RESOLVED','scope_complete':True,'members':[{'candidate_id':m}]} for k,m in members},
        'partition':{'mode':'unpartitioned','judge_property':'synthetic_relation','detail':{}},
        'samples':[],'assets':[]}
    for index in range(2):
        sid='s'+str(index);aid='a'+str(index)
        request['samples'].append({'sample_id':sid,'supplemental_view':index==1,
            'state_templates':['static'],'iteration':{},'capture_status':'CAPTURED','stability':{'status':'PASS'},
            'snapshot':{'state':{'viewport':{'width':1000,'height':800}},'targets':{
                k:[{'candidate_id':m,'status':'CAPTURED','is_native_option':False,
                    'intersects_viewport':index==0,
                    'box_viewport':{'x':0,'y':0 if index==0 else -1000,'width':100 if m=='h' else 80,'height':100 if m=='h' else 20}}]
                for k,m in members}},'asset_ids':[aid]})
        request['assets'].append({'asset_id':aid,'sample_id':sid,'kind':'viewport'})
    reviews=[{'sample_id':'s0','sufficient':True,'reason':'Both relation participants are visible.','asset_ids':['a0']},
             {'sample_id':'s1','sufficient':False,'reason':'Supplemental tile does not contain the participants.','asset_ids':['a1']}]
    answer={'evidence_id':'R.C1','verdict':'UNRESOLVED','reason':'A supplemental tile is insufficient.',
        'member_results':[{'target':k,'candidate_id':m,'verdict':'PASS','reason':'Criterion established in s0.','sample_ids':['s0'],'asset_ids':['a0']} for k,m in members],
        'sample_reviews':reviews,'independent_unresolved':[copy.deepcopy(reviews[1])]}
    policy={'same_view_target_sets':[['hero','hero.message']]}
    return answer,request,policy


def document_relation():
    answer,request,policy=synthetic_relation()
    sample=request['samples'][0]
    sample['snapshot']['state']['document']={'width':1000,'height':1600}
    members=[]
    for key,nodes in sample['snapshot']['targets'].items():
        node=nodes[0];node['box_viewport']['y']=950 if key=='hero' else 970
        node['box_document']=copy.deepcopy(node['box_viewport']);node['intersects_viewport']=False
        members.append({'target':key,'candidate_id':node['candidate_id'],'box_document':copy.deepcopy(node['box_document']),
                        'has_box':True,'is_native_option':False,'observation_status':'CAPTURED'})
    asset={'asset_id':'document0','sample_id':'s0','kind':'document_context',
        'logical_targets':['hero','hero.message'],'coordinate_space':'document_css_pixels',
        'document_bounds':{'x':0,'y':0,'width':1000,'height':1600},
        'pixel_size':{'width':1000,'height':1600},'css_to_image_scale':{'x':1,'y':1},'members':members,
        'capture_validity':{'status':'PASS','viewport_unchanged':True,'scroll_unchanged':True,
            'document_extent_unchanged':True,'target_snapshot_unchanged':True,'matches_linked_sample':True,
            'png_size_matches_bounds':True,'within_png_byte_limit':True,'fonts_ready':True,
            'source_sample_captured':True,'state_snapshot_unchanged':True,'is_truncated':False}}
    request['assets'].append(asset);sample['asset_ids'].append('document0')
    for row in answer['member_results']:row['asset_ids']=['document0']
    answer['sample_reviews'][0]['asset_ids']=['document0']
    return answer,request,policy


class OptionalViewRevalidationTests(unittest.TestCase):
    def test_gt_sr25_member_pass_only_optional_tile_gap_can_reaggregate(self):
        for eid in ['SR-25.C1','SR-25.C2']:
            path=GT_RUN/eid/'part-001'
            answer=json.loads((path/'result.json').read_text('utf-8'))
            request=json.loads((path/'request.json').read_text('utf-8'))
            raw_answer,raw_request=copy.deepcopy(answer),copy.deepcopy(request)
            result=revalidate(answer,request,{'same_view_target_sets':[['hero','hero.message']]})
            self.assertEqual(result['verdict'],'PASS')
            self.assertEqual(result['raw_verdict'],'UNRESOLVED')
            self.assertEqual(result['revalidation']['status'],'REAGGREGATED_OPTIONAL_VIEW_ONLY')
            self.assertTrue(result['revalidation']['basis'])
            self.assertEqual(answer,raw_answer)
            self.assertEqual(request,raw_request)

    def test_synthetic_optional_partial_view_does_not_add_a_requirement(self):
        answer,request,policy=synthetic_relation()
        result=revalidate(answer,request,policy)
        self.assertEqual(result['verdict'],'PASS')
        self.assertEqual(result['raw_verdict'],'UNRESOLVED')
        self.assertFalse(result['independent_unresolved'])

    def test_missing_required_state_cannot_be_skipped_when_no_sample_eligible(self):
        answer,request,policy=synthetic_relation()
        request['required_states'].append('hover_entered[*]')
        self.assertNotEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_supplemental_label_does_not_make_unique_mandatory_phase_optional(self):
        answer,request,policy=synthetic_relation()
        request['required_states']=['static','hover_entered[*]']
        request['samples'][1]['state_templates']=['hover_entered[*]']
        request['samples'][1]['iteration']={'member_id':'h','cycle_id':'h'}
        self.assertNotEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_missing_actual_member_cannot_disappear_from_coverage(self):
        answer,request,policy=synthetic_relation()
        request['resolution']['hero.message']['members'].append({'candidate_id':'missing-member'})
        self.assertNotEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_member_unresolved_is_not_reinterpreted_as_pass(self):
        answer,request,policy=synthetic_relation()
        answer['member_results'][1]['verdict']='UNRESOLVED'
        answer['member_results'][1]['reason']='Cannot establish the relation from any image.'
        self.assertNotEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_existing_fail_including_semantic_judge_error_is_not_corrected(self):
        answer,request,policy=synthetic_relation()
        answer['evidence_id']=request['evidence_id']='SR-03.C4'
        answer['verdict']='FAIL';answer['member_results'][0]['verdict']='FAIL'
        answer['member_results'][0]['reason']='A raw semantic decision which this program must not reinterpret.'
        result=revalidate(answer,request,policy)
        self.assertEqual(result['verdict'],'FAIL')
        self.assertEqual(result['member_results'],answer['member_results'])
        self.assertFalse(result['independent_unresolved'])  # Redundant tile is not a new check, even when a member fails.

    def test_extra_context_state_does_not_add_requirement(self):
        answer,request,policy=synthetic_relation()
        request['samples'][1].update(supplemental_view=False,state_templates=['context_before'])
        result=revalidate(answer,request,policy)
        self.assertEqual(result['verdict'],'PASS')
        self.assertEqual(result['member_results'],answer['member_results'])
        self.assertFalse(result['independent_unresolved'])

    def test_declared_before_state_remains_mandatory(self):
        answer,request,policy=synthetic_relation()
        request['samples'][1].update(supplemental_view=False,state_templates=['context_before'])
        request['required_states'].append('context_before')
        self.assertEqual(revalidate(answer,request,policy)['verdict'],'UNRESOLVED')

    def test_fail_keeps_independent_unknown_besides_redundant_view(self):
        answer,request,policy=synthetic_relation()
        answer['verdict']='FAIL';answer['member_results'][0]['verdict']='FAIL'
        answer['independent_unresolved'].append({'reason':'Different required interaction was not captured.'})
        result=revalidate(answer,request,policy)
        self.assertEqual(result['verdict'],'FAIL')
        self.assertIn({'reason':'Different required interaction was not captured.'},result['independent_unresolved'])

    def test_non_supplemental_insufficiency_is_still_blocking(self):
        answer,request,policy=synthetic_relation()
        request['samples'][1]['supplemental_view']=False
        self.assertNotEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_foreign_member_crop_cannot_establish_coverage(self):
        answer,request,policy=synthetic_relation()
        request['assets'][0].update(kind='target_context',candidate_id='unrelated',target_fully_in_viewport=True)
        self.assertNotEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_no_full_view_of_target_remains_unresolved(self):
        answer,request,policy=synthetic_relation()
        request['samples'][0]['snapshot']['targets']['hero.message'][0]['box_viewport']['y']=-100
        request['samples'][0]['snapshot']['targets']['hero.message'][0]['intersects_viewport']=False
        self.assertNotEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_relation_parts_seen_separately_do_not_prove_joint_context(self):
        answer,request,policy=synthetic_relation()
        # Each individual member has a complete view, but never together.
        request['samples'][0]['snapshot']['targets']['hero.message'][0]['box_viewport']['y']=-1000
        request['samples'][0]['snapshot']['targets']['hero.message'][0]['intersects_viewport']=False
        request['samples'][1]['snapshot']['targets']['hero.message'][0]['box_viewport']['y']=10
        request['samples'][1]['snapshot']['targets']['hero.message'][0]['intersects_viewport']=True
        answer['member_results'][1].update(sample_ids=['s1'],asset_ids=['a1'])
        answer['sample_reviews'][1].update(sufficient=True,reason='Message alone is visible.')
        # Third optional tile creates the legacy overall-UNRESOLVED trigger.
        third=copy.deepcopy(request['samples'][0]);third['sample_id']='s2';third['supplemental_view']=True;third['asset_ids']=['a2']
        request['samples'].append(third);request['assets'].append({'asset_id':'a2','sample_id':'s2','kind':'viewport'})
        review={'sample_id':'s2','sufficient':False,'reason':'No joint relation view.','asset_ids':['a2']}
        answer['sample_reviews'].append(review);answer['independent_unresolved']=[copy.deepcopy(review)]
        result=revalidate(answer,request,policy)
        self.assertNotEqual(result['verdict'],'PASS')
        self.assertIn('MANDATORY_RELATION_CONTEXT_GAP',
                      [gap['type'] for gap in result['revalidation']['basis']['gaps']])

    def test_wrong_selection_instance_cannot_cover_required_choice(self):
        answer,request,policy=synthetic_relation()
        request['required_states']=['category_selected_closed[*]']
        request['partition']['mode']='per_source_choice'
        request['partition']['detail']={'source_choice':'Books','branch_id':'Books',
                                       'state':'category_selected_closed[*]'}
        for sample in request['samples']:
            sample['state_templates']=['category_selected_closed[*]']
            sample['iteration']={'source_choice':'All','actual_option_index':0}
        self.assertNotEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_independent_unknown_besides_optional_view_is_not_removed(self):
        answer,request,policy=synthetic_relation()
        answer['independent_unresolved'].append({'reason':'Unknown action error not attributable to a supplemental viewport.'})
        self.assertNotEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_api_cannot_authorize_ignoring_its_own_mandatory_gap(self):
        answer,request,policy=synthetic_relation()
        request['required_states'].append('unacquired_mandatory_state')
        answer['sample_reviews'][1]['non_blocking']=True
        answer['revalidation']={'status':'REAGGREGATED_OPTIONAL_VIEW_ONLY','basis':'untrusted API assertion'}
        self.assertNotEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_normal_api_validation_and_merge_accept_justified_union_coverage(self):
        from scripts.eval_rules_generation.runtime.api_judge import validate_answer
        from scripts.eval_rules_generation.runtime.judge_partitions import merge_answers
        answer,request,policy=synthetic_relation()
        request['coverage_policy']=policy
        request['partition']['partition_id']='whole'
        # Under the clarified protocol a Judge may correctly return overall PASS
        # while describing one redundant supplemental image as insufficient alone.
        answer['verdict']='PASS';answer['independent_unresolved']=[]
        validated=validate_answer(answer,request)
        self.assertEqual(validated['verdict'],'PASS')
        self.assertFalse(validated['sample_reviews'][1]['sufficient'])
        merged=merge_answers(request,[copy.deepcopy(request)],[validated])
        self.assertEqual(merged['verdict'],'PASS')
        self.assertFalse(merged['sample_reviews'][1]['sufficient'])
        self.assertFalse(merged['independent_unresolved'])

    def test_normal_api_does_not_trust_forged_non_blocking_label(self):
        from scripts.eval_rules_generation.runtime.api_judge import validate_answer
        answer,request,policy=synthetic_relation()
        request['coverage_policy']=policy;request['required_states'].append('missing_phase')
        answer['verdict']='PASS';answer['sample_reviews'][1]['non_blocking']=True
        try:result=validate_answer(answer,request)
        except ValueError:return  # Caller records validation failure as UNRESOLVED.
        self.assertNotEqual(result['verdict'],'PASS')

    def test_valid_document_context_can_jointly_cover_below_viewport_members(self):
        answer,request,policy=document_relation()
        self.assertEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_document_context_must_be_valid_and_untruncated(self):
        for field,value in [('status','UNRESOLVED'),('viewport_unchanged',False),('scroll_unchanged',False),
                            ('target_snapshot_unchanged',False),('matches_linked_sample',False),('is_truncated',True)]:
            answer,request,policy=document_relation()
            request['assets'][-1]['capture_validity'][field]=value
            self.assertNotEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_document_context_bounds_must_cover_complete_member_boxes(self):
        answer,request,policy=document_relation()
        request['assets'][-1]['document_bounds']['height']=1000
        request['assets'][-1]['pixel_size']['height']=1000
        self.assertNotEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_document_context_numeric_pixel_geometry_must_match(self):
        answer,request,policy=document_relation()
        request['assets'][-1]['pixel_size']['height']=800
        self.assertNotEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_document_context_cannot_stand_in_for_native_popup_paint(self):
        answer,request,policy=document_relation()
        request['required_states']=['category_options_expanded']
        for sample in request['samples']:sample['state_templates']=['category_options_expanded']
        for node in request['samples'][0]['snapshot']['targets']['hero.message']:node['is_native_option']=True
        request['assets'][-1]['members'][1]['is_native_option']=True
        self.assertNotEqual(revalidate(answer,request,policy)['verdict'],'PASS')

    def test_partition_retains_declared_document_context(self):
        from scripts.eval_rules_generation.runtime.judge_partitions import partition
        base=ROOT/'cases/case-004-T2/evaluation_preparation/v1'
        plan=json.loads((base/'acquisition_plan.json').read_text('utf-8'))
        packet=json.loads((base/'gt_acquisition_diagnostic/evidence_packet.json').read_text('utf-8'))
        config=json.loads((base.parent.parent/'evaluation_runtime/judge_partition_plan.json').read_text('utf-8'))
        from scripts.eval_rules_generation.preparation.evidence_packet import judge_handoff
        condition=next(c for c in plan['conditions'] if c['evidence_id']=='SR-25.C1')
        envelope=judge_handoff(plan,packet,'SR-25.C1')
        asset=copy.deepcopy(document_relation()[1]['assets'][-1]);asset['sample_id']=envelope['samples'][0]['sample_id']
        envelope['assets'].append(asset);envelope['samples'][0]['asset_ids'].append(asset['asset_id'])
        parts=partition(envelope,condition,packet,config)
        self.assertTrue(any(a['asset_id']=='document0' for a in parts[0]['assets']))

    def test_json_retry_feedback_reports_parser_location_and_quote_escaping(self):
        from scripts.eval_rules_generation.runtime import api_judge
        document='{"reason":"unescaped "quote" inside"}'
        try:json.loads(document)
        except json.JSONDecodeError as exc:
            feedback=api_judge.validation_retry_feedback(exc)
            self.assertIn(exc.msg,feedback)
            self.assertIn(str(exc.lineno),feedback)
            self.assertIn(str(exc.colno),feedback)
            self.assertIn('double quotes',feedback)
            self.assertIn('control characters',feedback)
            self.assertIn('\\n',feedback)
            self.assertNotIn(document,feedback)
        else:self.fail('test fixture should produce a JSONDecodeError')

    def test_contrast_partition_requires_only_its_declared_control_state(self):
        from scripts.eval_rules_generation.runtime.tests.test_judge_partitions import PartitionTests
        from scripts.eval_rules_generation.runtime.api_judge import validate_answer
        PartitionTests.setUpClass();helper=PartitionTests()
        condition=helper.conditions['SR-02.C5']
        for part in helper.run_partition('SR-02.C5'):
            # The root API wrapper supplies the whole condition's state list.
            # Explicit partition.detail.state controls applicability, not which
            # samples happen to be present in this request.
            part['required_states']=condition['required_states']
            answer=helper.answer(part)
            self.assertEqual(validate_answer(answer,part)['verdict'],'PASS')

    def test_missing_declared_control_state_is_not_optional(self):
        from scripts.eval_rules_generation.runtime.tests.test_judge_partitions import PartitionTests
        PartitionTests.setUpClass();helper=PartitionTests()
        parts=helper.run_partition('SR-02.C5')
        part=next(p for p in parts if p['partition']['detail']['state']=='category_options_expanded')
        part['required_states']=helper.conditions['SR-02.C5']['required_states']
        answer=helper.answer(part);answer['verdict']='UNRESOLVED'
        # Keep observations/images but remove the declared required state label.
        for sample in part['samples']:sample['state_templates']=['language_options_expanded']
        self.assertNotEqual(revalidate(answer,part)['verdict'],'PASS')

    def test_hover_phase_from_another_member_cannot_complete_coverage(self):
        from scripts.eval_rules_generation.runtime.tests.test_judge_partitions import PartitionTests
        PartitionTests.setUpClass();helper=PartitionTests()
        part=helper.run_partition('DR-01.C1')[0]
        part['required_states']=helper.conditions['DR-01.C1']['required_states']
        answer=helper.answer(part);answer['verdict']='UNRESOLVED'
        for sample in part['samples']:
            if 'hover_entered_stable[*]' in sample['state_templates']:
                sample['iteration']={'member_id':'foreign-member','cycle_id':'foreign-member'}
        self.assertNotEqual(revalidate(answer,part)['verdict'],'PASS')


if __name__=='__main__':unittest.main()
