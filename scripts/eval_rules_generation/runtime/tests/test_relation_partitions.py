"""Finite parent/child partitions: synthetic evidence plus immutable GT facts."""
import copy
import json
import unittest
from pathlib import Path

from scripts.eval_rules_generation.runtime.api_judge import portable_request, validate_answer, wire_request
from scripts.eval_rules_generation.runtime.common import read
from scripts.eval_rules_generation.runtime.judge_partitions import partition, merge_answers
from scripts.eval_rules_generation.runtime.target_roles import prepare_envelope


def fixture():
    parents=['c1','c2'];children=['cards.title','cards.image','cards.link']
    resolution={'cards':{'status':'RESOLVED','scope_complete':True,'members':[{'candidate_id':p} for p in parents]}}
    contexts={key:{'status':'RESOLVED','scope_complete':True,'members':[
        {'candidate_id':key+':'+p,'parent_member_id':p} for p in parents]} for key in children}
    contexts['shop']={'status':'RESOLVED','scope_complete':True,'members':[{'candidate_id':'shop'}]}
    relationship={'evaluation_unit':'per_subject','context_association':'parent_member_id','parent_target':'cards','description':'Each card owns its children.'}
    envelope={'case_id':'TEST','evidence_id':'R.C1','subject':{'subject_kind':'gt_diagnostic','output_sha256':'TEST'},
        'criterion':{'source_condition':'Each card owns title, image and link.','relationship':relationship},
        'resolution':resolution,'context_resolution':contexts,'capture_gaps':[],
        'invoke_status':'READY_FOR_SUFFICIENCY_VALIDATION','required_states':['static'],
        'role_contract':{'contract_version':'judge-target-roles/1.0','evidence_id':'R.C1',
            'source_condition':'Each card owns title, image and link.','subject_targets':['cards'],
            'required_context_targets':children,'required_states':['static'],**{k:v for k,v in relationship.items() if k!='description'}},
        'samples':[],'assets':[]}
    targets={}
    for key,target in {**resolution,**contexts}.items():
        targets[key]=[]
        for i,member in enumerate(target['members']):
            node={**member,'status':'CAPTURED','intersects_viewport':True,
                  'box_viewport':{'x':100+i*250,'y':100,'width':100,'height':100},
                  'box_document':{'x':100+i*250,'y':100,'width':100,'height':100}}
            targets[key].append(node)
    for index in range(2):
        sid=f's{index}';assets=[]
        for kind in ('viewport','document_context'):
            aid=f'{sid}:{kind}';assets.append(aid)
            envelope['assets'].append({'asset_id':aid,'sample_id':sid,'kind':kind})
        for key,nodes in targets.items():
            for node in nodes:
                aid=f"{sid}:{node['candidate_id']}";assets.append(aid)
                envelope['assets'].append({'asset_id':aid,'sample_id':sid,'kind':'target_context',
                    'candidate_id':node['candidate_id'],'logical_targets':[key],'target_fully_in_viewport':True})
        envelope['samples'].append({'sample_id':sid,'supplemental_view':index==1,'state_templates':['static'],
            'capture_status':'CAPTURED','stability':{'status':'PASS'},'asset_ids':assets,
            'snapshot':{'state':{'viewport':{'width':1000,'height':900}},'targets':copy.deepcopy(targets)}})
    condition={'evidence_id':'R.C1','required_states':['static'],'context_targets':['cards',*children,'shop'],
               'atoms':[{'predicate':'api_judge','capture_recipe':{'property':'per_card_perceived_membership'}}]}
    config={'contract_version':'judge-partition-plan/1.0','case_id':'TEST','properties':{
        'per_card_perceived_membership':{'mode':'per_subject_relation','evidence_ids':['R.C1']}}}
    packet={'case_id':'TEST','subject':envelope['subject']}
    return envelope,condition,packet,config


def answer(part):
    images=[a['asset_id'] for a in part['assets'] if a['kind']=='viewport']
    return {'evidence_id':part['evidence_id'],'verdict':'PASS','reason':'Synthetic check',
        'member_results':[{'target':key,'candidate_id':m['candidate_id'],'verdict':'PASS','reason':'Synthetic check',
            'sample_ids':[s['sample_id'] for s in part['samples']],'asset_ids':images}
            for key,target in part['resolution'].items() for m in target['members']],
        'sample_reviews':[{'sample_id':s['sample_id'],'sufficient':True,'reason':'Synthetic check',
            'asset_ids':[a for a in s['asset_ids'] if a in images]} for s in part['samples']]}


class RelationPartitionTests(unittest.TestCase):
    def test_own_children_all_views_common_images_and_original_preserved(self):
        envelope,condition,packet,config=fixture();original=copy.deepcopy(envelope)
        parts=partition(envelope,condition,packet,config)
        self.assertEqual(envelope,original);self.assertEqual(len(parts),2)
        for part in parts:
            owner=part['partition']['detail']['parent_member_id']
            self.assertEqual(part['criterion'],envelope['criterion'])
            self.assertEqual(part['required_states'],condition['required_states'])
            self.assertEqual([s['sample_id'] for s in part['samples']],['s0','s1'])
            self.assertEqual(part['partition']['relationship_scope']['excluded_auxiliary_context_targets'],['shop'])
            self.assertNotIn('shop',part['context_resolution'])
            for target in part['context_resolution'].values():
                self.assertTrue(all(m['parent_member_id']==owner for m in target['members']))
            for sample in part['samples']:
                self.assertNotIn('shop',sample['snapshot']['targets'])
                self.assertEqual([n['candidate_id'] for n in sample['snapshot']['targets']['cards']],[owner])
                for key in part['context_resolution']:
                    self.assertTrue(all(n['parent_member_id']==owner for n in sample['snapshot']['targets'][key]))
            self.assertEqual(sum(a['kind']=='viewport' for a in part['assets']),2)
            self.assertEqual(sum(a['kind']=='document_context' for a in part['assets']),2)
            self.assertTrue(all(a['candidate_id']==owner or a['candidate_id'].endswith(':'+owner)
                                for a in part['assets'] if a['kind']=='target_context'))

    def test_real_validate_and_merge_per_parent_pass(self):
        envelope,condition,packet,config=fixture();parts=partition(envelope,condition,packet,config)
        answers=[validate_answer(answer(part),portable_request(part)) for part in parts]
        merged=merge_answers(envelope,parts,answers)
        self.assertEqual(merged['verdict'],'PASS')
        self.assertEqual({m['candidate_id'] for m in merged['member_results']},{'c1','c2'})

    def test_requires_explicit_parent_association_not_inferred(self):
        envelope,condition,packet,config=fixture();envelope.pop('role_contract')
        with self.assertRaisesRegex(ValueError,'role contract'):partition(envelope,condition,packet,config)

    def test_missing_child_class_rejects_globally(self):
        envelope,condition,packet,config=fixture();envelope['context_resolution']['cards.title']['members'].pop()
        with self.assertRaisesRegex(ValueError,'mandatory child class'):partition(envelope,condition,packet,config)

    def test_orphan_or_unknown_owner_rejects(self):
        for value in (None,'foreign'):
            envelope,condition,packet,config=fixture();envelope['context_resolution']['cards.title']['members'][0]['parent_member_id']=value
            with self.subTest(owner=value),self.assertRaisesRegex(ValueError,'child owner'):partition(envelope,condition,packet,config)

    def test_duplicate_child_or_parent_rejects(self):
        for key in ('cards','cards.title'):
            envelope,condition,packet,config=fixture()
            target=(envelope['resolution'] if key=='cards' else envelope['context_resolution'])[key]
            target['members'].append(copy.deepcopy(target['members'][0]))
            with self.subTest(target=key),self.assertRaisesRegex(ValueError,'duplicate'):partition(envelope,condition,packet,config)

    def test_sample_owner_disagreement_or_extra_child_rejects(self):
        for mutation in ('owner','extra'):
            envelope,condition,packet,config=fixture();nodes=envelope['samples'][0]['snapshot']['targets']['cards.title']
            if mutation=='owner':nodes[0]['parent_member_id']='c2'
            else:nodes.append({**nodes[0],'candidate_id':'unbound-extra'})
            with self.subTest(mutation=mutation),self.assertRaisesRegex(ValueError,'unknown or has conflicting'):partition(envelope,condition,packet,config)

    def test_unresolved_child_scope_cannot_be_hidden(self):
        envelope,condition,packet,config=fixture();envelope['context_resolution']['cards.image']['scope_complete']=False
        with self.assertRaisesRegex(ValueError,'scope unresolved'):partition(envelope,condition,packet,config)

    def test_merge_cannot_cross_child_or_drop_parent_view(self):
        for mutation in ('child','view'):
            envelope,condition,packet,config=fixture();parts=partition(envelope,condition,packet,config)
            if mutation=='child':parts[0]['context_resolution']['cards.title']['members'][0]['parent_member_id']='c2'
            else:parts[0]['samples'].pop()
            with self.subTest(mutation=mutation),self.assertRaisesRegex(ValueError,'relationship'):merge_answers(envelope,parts,[answer(p) for p in parts])

    def test_immutable_gt_has_every_actual_card_and_smaller_requests(self):
        root=Path(__file__).resolve().parents[4];case=root/'cases/case-004-T2'
        directory=case/'evaluation_runtime/validation/gt_run_03/collection-01'
        packet=read(directory/'evidence_package.json');plan=read(case/'evaluation_preparation/v1/acquisition_plan.json')
        declaration=read(case/'evaluation_runtime/judge_partition_plan.json')
        declaration['properties']['per_card_perceived_membership']={'mode':'per_subject_relation','evidence_ids':['SR-32.C3']}
        envelope=prepare_envelope(plan,packet,'SR-32.C3',directory,{'partition_plan':declaration})
        sources={a['asset_id']:a for a in envelope['assets']};prepared=portable_request(envelope)
        for asset in prepared['assets']:asset['path']=sources[asset['asset_id']]['path']
        condition=next(c for c in plan['conditions'] if c['evidence_id']=='SR-32.C3')
        parts=partition(prepared,condition,packet,declaration)
        self.assertEqual(len(parts),len(envelope['resolution']['cards']['members']))
        size=lambda e:len(json.dumps(wire_request(portable_request(e)),ensure_ascii=False,separators=(',',':')))
        self.assertTrue(all(size(part)<size(prepared) for part in parts))
        self.assertTrue(all(part['invoke_status']=='READY_FOR_SUFFICIENCY_VALIDATION' for part in parts))


if __name__=='__main__':unittest.main()
