"""Synthetic subject/context coverage; never human labels or model scoring."""
import copy
import json
import unittest
from pathlib import Path

from scripts.eval_rules_generation.runtime.judge_revalidation import coverage_assessment, revalidate_optional_views


def member(candidate, parent=None):
    value={'candidate_id':candidate}
    if parent is not None:value['parent_member_id']=parent
    return value


def resolved(*members):
    return {'status':'RESOLVED','scope_complete':True,'members':list(members)}


def box(x=0,y=0,width=100,height=100):
    return {'x':x,'y':y,'width':width,'height':height}


def node(identity,bounds):
    return {**identity,'status':'CAPTURED','is_native_option':False,'has_box':True,
            'box_viewport':bounds,'box_document':copy.deepcopy(bounds),'intersects_viewport':bounds['y']<800}


def role_request(subjects=None,contexts=None,mode='whole_group',association='shared_scope',parent=None):
    subjects=subjects if subjects is not None else {'widget':resolved(member('w'))}
    contexts=contexts if contexts is not None else {'container':resolved(member('c'))}
    condition='Synthetic declared relation; no visual correctness is inferred by coverage.'
    contract={'contract_version':'judge-target-roles/1.0','evidence_id':'R.C1','source_condition':condition,
              'subject_targets':list(subjects),'required_context_targets':list(contexts),'required_states':['static'],
              'evaluation_unit':mode,'context_association':association}
    if parent:contract['parent_target']=parent
    request={'evidence_id':'R.C1','required_states':['static'],'criterion':{'source_condition':condition},
             'resolution':subjects,'context_resolution':contexts,'role_contract':contract,
             'partition':{'mode':'unpartitioned','judge_property':'unrelated_legacy_property','detail':{}},
             'samples':[],'assets':[]}
    observations={key:[node(m,box()) for m in target['members']] for key,target in {**subjects,**contexts}.items()}
    sample={'sample_id':'s0','state_templates':['static'],'iteration':{},'capture_status':'CAPTURED',
            'stability':{'status':'PASS'},'snapshot':{'state':{'viewport':{'width':1000,'height':800}},'targets':observations},
            'asset_ids':['a0'],'supplemental_view':False}
    request['samples']=[sample];request['assets']=[{'asset_id':'a0','sample_id':'s0','kind':'viewport'}]
    answer={'evidence_id':'R.C1','verdict':'PASS','reason':'Synthetic supplied judgments, not evaluator truth.',
        'member_results':[{'target':key,'candidate_id':m['candidate_id'],'verdict':'PASS','reason':'Synthetic subject judgment.',
                           'sample_ids':['s0'],'asset_ids':['a0']} for key,target in subjects.items() for m in target['members']],
        'sample_reviews':[{'sample_id':'s0','sufficient':True,'reason':'Synthetic sufficient view.','asset_ids':['a0']}],
        'independent_unresolved':[]}
    return answer,request


def parent_request():
    subjects={'owners':resolved(member('p1'),member('p2'))}
    contexts={key:resolved(member(key+'1','p1'),member(key+'2','p2')) for key in ['titles','images','links']}
    answer,request=role_request(subjects,contexts,'per_subject','parent_member_id','owners')
    first=request['samples'][0]
    second=copy.deepcopy(first);second.update(sample_id='s1',asset_ids=['a1'])
    request['samples'].append(second)
    for index,sample in enumerate(request['samples']):
        for target,nodes in sample['snapshot']['targets'].items():
            for n in nodes:
                owner=n.get('parent_member_id',n['candidate_id'])
                y=20 if owner=='p'+str(index+1) else 1000
                b=box(20,y,200,200) if target=='owners' else box(30,y+10,100,40)
                n.update(box_viewport=b,box_document=copy.deepcopy(b),intersects_viewport=y<800)
    request['assets']=[{'asset_id':'a'+str(index),'sample_id':'s'+str(index),'kind':'target_context',
                       'candidate_id':'p'+str(index+1),'target_fully_in_viewport':True,
                       'pixel_box_viewport':[10,10,230,230]} for index in range(2)]
    for index,row in enumerate(answer['member_results']):row.update(sample_ids=['s'+str(index)],asset_ids=['a'+str(index)])
    answer['sample_reviews']=[{'sample_id':'s'+str(index),'sufficient':True,'reason':'Owner and children visible.',
                              'asset_ids':['a'+str(index)]} for index in range(2)]
    return answer,request


class ContextRoleTests(unittest.TestCase):
    def assert_gap(self,answer,request,kind=None):
        report=coverage_assessment(answer,request)
        self.assertTrue(report['gaps'])
        if kind:self.assertIn(kind,[g['type'] for g in report['gaps']])
        derived=revalidate_optional_views(answer,request)
        self.assertNotEqual(derived['verdict'],'PASS')
        self.assertTrue(derived['independent_unresolved'])
        return derived

    def test_context_has_coverage_without_api_member_verdict(self):
        answer,request=role_request()
        originals=copy.deepcopy((answer,request))
        report=coverage_assessment(answer,request)
        self.assertFalse(report['gaps'])
        self.assertEqual([u['target'] for u in report['units'] if u.get('role')=='context'],['container'])
        self.assertEqual(len(answer['member_results']),1)
        self.assertEqual((answer,request),originals)

    def test_auxiliary_context_is_not_new_mandatory_scope(self):
        answer,request=role_request()
        request['context_resolution']['optional_page']={'status':'UNRESOLVED','members':[]}
        self.assertFalse(coverage_assessment(answer,request)['gaps'])

    def test_missing_or_uncertified_context_cannot_disappear(self):
        for alteration in ['missing','empty','scope','status','duplicate']:
            with self.subTest(alteration=alteration):
                answer,request=role_request();target=request['context_resolution']['container']
                if alteration=='missing':request['context_resolution'].pop('container')
                elif alteration=='empty':target['members']=[]
                elif alteration=='scope':target['scope_complete']=False
                elif alteration=='status':target['status']='UNRESOLVED'
                else:target['members'].append(copy.deepcopy(target['members'][0]))
                self.assert_gap(answer,request,'CONTEXT_RESOLUTION_GAP')

    def test_missing_context_observation_is_independent_gap(self):
        answer,request=role_request()
        request['samples'][0]['snapshot']['targets'].pop('container')
        self.assert_gap(answer,request,'MANDATORY_CONTEXT_STATE_GAP')

    def test_complete_subject_crop_does_not_certify_surrounding_context(self):
        answer,request=role_request()
        request['samples'][0]['snapshot']['targets']['container'][0]['box_viewport']=box(0,0,400,300)
        request['assets'][0].update(kind='target_context',candidate_id='w',target_fully_in_viewport=True,
                                    pixel_box_viewport=[0,0,100,100])
        self.assert_gap(answer,request,'MANDATORY_CONTEXT_STATE_GAP')

    def test_separate_subject_context_crops_do_not_make_joint_view(self):
        answer,request=role_request()
        request['samples'][0]['snapshot']['targets']['container'][0]['box_viewport']=box(300)
        request['assets'][0].update(kind='target_context',candidate_id='w',target_fully_in_viewport=True,
                                    pixel_box_viewport=[0,0,100,100])
        request['assets'].append({'asset_id':'context','sample_id':'s0','kind':'target_context','candidate_id':'c',
                                 'target_fully_in_viewport':True,'pixel_box_viewport':[300,0,400,100]})
        request['samples'][0]['asset_ids'].append('context');answer['sample_reviews'][0]['asset_ids'].append('context')
        report=coverage_assessment(answer,request)
        self.assertTrue(all(u['status']=='COVERED' for u in report['units'] if u.get('role')))
        self.assert_gap(answer,request,'MANDATORY_RELATION_CONTEXT_GAP')

    def test_context_must_exist_in_each_original_required_state(self):
        answer,request=role_request()
        for target in [request,request['role_contract']]:target['required_states']=['before','entered']
        request['samples'][0]['state_templates']=['before']
        entered=copy.deepcopy(request['samples'][0]);entered.update(sample_id='s1',state_templates=['entered'],asset_ids=['a1'])
        entered['snapshot']['targets'].pop('container');request['samples'].append(entered)
        request['assets'].append({'asset_id':'a1','sample_id':'s1','kind':'viewport'})
        answer['member_results'][0].update(sample_ids=['s0','s1'],asset_ids=['a0','a1'])
        answer['sample_reviews'].append({'sample_id':'s1','sufficient':True,'reason':'Only subject seen.','asset_ids':['a1']})
        self.assert_gap(answer,request,'MANDATORY_CONTEXT_STATE_GAP')

    def test_hover_context_follows_subject_cycle_not_context_id(self):
        answer,request=role_request()
        state='hover_entered[*]'
        request['required_states']=request['role_contract']['required_states']=[state]
        request['partition']={'mode':'per_hover_member','detail':{'candidate_id':'w','cycle_states':[state]}}
        sample=request['samples'][0];sample['state_templates']=[state];sample['iteration']={'member_id':'w','cycle_id':'w'}
        self.assertFalse(coverage_assessment(answer,request)['gaps'])
        sample['iteration']={'member_id':'c','cycle_id':'c'}
        self.assert_gap(answer,request,'MANDATORY_CONTEXT_STATE_GAP')

    def test_parent_association_preserves_each_owner_and_all_child_classes(self):
        answer,request=parent_request()
        report=coverage_assessment(answer,request)
        self.assertFalse(report['gaps'])
        groups=[u for u in report['units'] if u.get('type')=='RELATION_CONTEXT']
        self.assertEqual(len(groups),2)
        self.assertTrue(all(len(u['members'])==4 for u in groups))

    def test_per_subject_relation_partition_needs_only_its_declared_owner(self):
        answer,request=parent_request()
        request['resolution']['owners']['members']=request['resolution']['owners']['members'][:1]
        for target in request['context_resolution'].values():target['members']=target['members'][:1]
        request['partition']={'mode':'per_subject_relation','detail':{'parent_target':'owners','parent_member_id':'p1'}}
        request['samples']=request['samples'][:1];request['assets']=request['assets'][:1]
        for key,nodes in request['samples'][0]['snapshot']['targets'].items():request['samples'][0]['snapshot']['targets'][key]=nodes[:1]
        answer['member_results']=answer['member_results'][:1];answer['sample_reviews']=answer['sample_reviews'][:1]
        report=coverage_assessment(answer,request)
        self.assertFalse(report['gaps'],report['gaps'])
        self.assertEqual(len([u for u in report['units'] if u.get('type')=='RELATION_CONTEXT']),1)
        request['partition']['detail']['parent_member_id']='p2'
        self.assert_gap(answer,request,'ROLE_DECLARATION_GAP')

    def test_relation_partition_cannot_leave_foreign_owner_context_unaccounted(self):
        answer,request=parent_request()
        request['resolution']['owners']['members']=request['resolution']['owners']['members'][:1]
        request['partition']={'mode':'per_subject_relation','detail':{'parent_target':'owners','parent_member_id':'p1'}}
        answer['member_results']=answer['member_results'][:1]
        self.assert_gap(answer,request,'INVALID_RELATION_OWNER')

    def test_wrong_parent_and_missing_child_are_unresolved(self):
        for mode in ['unknown_owner','wrong_owner','snapshot_owner','missing_class']:
            with self.subTest(mode=mode):
                answer,request=parent_request()
                if mode=='unknown_owner':request['context_resolution']['images']['members'][0]['parent_member_id']='missing'
                elif mode=='wrong_owner':request['context_resolution']['images']['members'][0]['parent_member_id']='p2'
                elif mode=='snapshot_owner':request['samples'][0]['snapshot']['targets']['images'][0]['parent_member_id']='p2'
                else:request['context_resolution']['links']['members']=request['context_resolution']['links']['members'][1:]
                self.assert_gap(answer,request)

    def test_paired_subjects_need_no_fabricated_context_member(self):
        answer,request=role_request({'first':resolved(member('f')),'second':resolved(member('s'))},{},'paired')
        self.assertFalse(coverage_assessment(answer,request)['gaps'])
        request['resolution']['first']['members'].append(member('ambiguous'))
        self.assert_gap(answer,request,'AMBIGUOUS_RELATION_PAIR')

    def test_real_fail_and_independent_unknown_both_remain(self):
        answer,request=role_request();answer['verdict']='FAIL';answer['member_results'][0]['verdict']='FAIL'
        original_gap={'type':'INDEPENDENT_VISUAL_UNKNOWN','reason':'Separate observation unknown.'}
        answer['independent_unresolved']=[original_gap]
        request['context_resolution'].pop('container')
        derived=self.assert_gap(answer,request,'CONTEXT_RESOLUTION_GAP')
        self.assertEqual(derived['verdict'],'FAIL')
        self.assertEqual(derived['raw_verdict'],'FAIL')
        self.assertEqual(derived['member_results'],answer['member_results'])
        self.assertIn(original_gap,derived['independent_unresolved'])

    def test_normal_api_validation_retains_context_gap_beside_subject_result(self):
        from scripts.eval_rules_generation.runtime.api_judge import validate_answer
        for verdict in ['PASS','FAIL']:
            with self.subTest(verdict=verdict):
                answer,request=role_request();answer['verdict']=verdict;answer['member_results'][0]['verdict']=verdict
                request['context_resolution'].pop('container')
                derived=validate_answer(answer,request)
                self.assertEqual(derived['verdict'],'FAIL' if verdict=='FAIL' else 'UNRESOLVED')
                self.assertIn('CONTEXT_RESOLUTION_GAP',[g.get('type') for g in derived['independent_unresolved']])
                self.assertEqual(derived['member_results'][0]['verdict'],verdict)

    def test_document_context_supports_relationship_without_context_verdict(self):
        from scripts.eval_rules_generation.runtime.tests.test_optional_view_revalidation import document_relation
        answer,request,_=document_relation()
        request['context_resolution']={'hero':request['resolution'].pop('hero')}
        request['role_contract']={'contract_version':'judge-target-roles/1.0','evidence_id':request['evidence_id'],
            'source_condition':request['criterion']['source_condition'],'subject_targets':['hero.message'],
            'required_context_targets':['hero'],'required_states':request['required_states'],
            'evaluation_unit':'per_subject','context_association':'shared_scope'}
        answer['member_results']=[r for r in answer['member_results'] if r['target']=='hero.message']
        derived=revalidate_optional_views(answer,request)
        self.assertEqual(derived['verdict'],'PASS')
        self.assertFalse(derived['independent_unresolved'])
        request['assets'][-1]['capture_validity']['viewport_unchanged']=False
        self.assert_gap(answer,request,'MANDATORY_CONTEXT_STATE_GAP')

    def test_optional_view_does_not_erase_missing_context(self):
        answer,request=role_request();request['context_resolution'].pop('container')
        sample=copy.deepcopy(request['samples'][0]);sample.update(sample_id='s1',asset_ids=['a1'],supplemental_view=True)
        request['samples'].append(sample);request['assets'].append({'asset_id':'a1','sample_id':'s1','kind':'viewport'})
        review={'sample_id':'s1','sufficient':False,'reason':'Optional view insufficient.','asset_ids':['a1']}
        answer.update(verdict='UNRESOLVED',independent_unresolved=[copy.deepcopy(review)])
        answer['sample_reviews'].append(review)
        derived=self.assert_gap(answer,request)
        self.assertFalse(derived['revalidation']['basis']['optional_review_ids'])

    def test_malformed_role_contract_cannot_silently_fall_back_to_legacy(self):
        for field,value in [('required_states',['undeclared']),('source_condition','changed criterion'),
                            ('context_association','guess_nearest'),('required_context_targets',['container','container'])]:
            with self.subTest(field=field):
                answer,request=role_request();request['role_contract'][field]=value
                self.assert_gap(answer,request,'ROLE_DECLARATION_GAP')

    def test_all_fifteen_case_role_declarations_cover_and_fail_closed(self):
        from scripts.eval_rules_generation.runtime.target_roles import prepare_envelope
        root=Path(__file__).resolve().parents[4]
        case=root/'cases/case-004-T2'
        plan=json.loads((case/'evaluation_preparation/v1/acquisition_plan.json').read_text(encoding='utf-8'))
        packet=json.loads((case/'evaluation_runtime/validation/gt_run_02/collection-01/evidence_package.json').read_text(encoding='utf-8'))
        partitions=json.loads((case/'evaluation_runtime/judge_partition_plan.json').read_text(encoding='utf-8'))
        table=partitions['target_roles_by_evidence']
        self.assertEqual(len(table),15)
        self.assertEqual(sum(bool(v['context_targets']) for v in table.values()),12)
        self.assertEqual(sum(v['relationship']['evaluation_unit']=='paired' for v in table.values()),3)
        for eid,declaration in table.items():
            with self.subTest(evidence_id=eid):
                # Reuse exact approved identities/roles, then synthesize only
                # unit-test geometry. These are not replacement packet images.
                request=prepare_envelope(plan,packet,eid,None,{'partition_plan':partitions})
                required={**request['resolution'],**{k:request['context_resolution'][k]
                    for k in request['role_contract']['required_context_targets']}}
                targets={key:[node(m,box()) for m in target['members']] for key,target in required.items()}
                request['samples']=[{'sample_id':'synthetic','state_templates':request['required_states'],
                    'iteration':{},'capture_status':'CAPTURED','stability':{'status':'PASS'},
                    'synthetic_metadata_only':True,'snapshot':{'state':{'viewport':{'width':1000,'height':800}},'targets':targets},
                    'asset_ids':['synthetic-image']}]
                request['assets']=[{'asset_id':'synthetic-image','sample_id':'synthetic','kind':'viewport'}]
                answer={'evidence_id':eid,'verdict':'PASS','reason':'Synthetic coverage fixture; no semantic judgment.',
                    'member_results':[{'target':key,'candidate_id':m['candidate_id'],'verdict':'PASS','reason':'Synthetic subject.',
                        'sample_ids':['synthetic'],'asset_ids':['synthetic-image']} for key,target in request['resolution'].items() for m in target['members']],
                    'sample_reviews':[{'sample_id':'synthetic','sufficient':True,'reason':'Synthetic view.',
                        'asset_ids':['synthetic-image']}],'independent_unresolved':[]}
                report=coverage_assessment(answer,request)
                self.assertFalse(report['gaps'],report['gaps'])
                if declaration['context_targets']:
                    request['context_resolution'].pop(declaration['context_targets'][0])
                    self.assert_gap(answer,request,'CONTEXT_RESOLUTION_GAP')
                else:
                    target=declaration['subject_targets'][1]
                    request['samples'][0]['snapshot']['targets'][target][0]['box_viewport']['y']=900
                    self.assert_gap(answer,request,'MANDATORY_RELATION_CONTEXT_GAP')


if __name__=='__main__':unittest.main()
