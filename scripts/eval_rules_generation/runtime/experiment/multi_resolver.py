"""Finite reference-assisted target identities for the prepared experiment cases.

This module never imports GT selectors into a subject probe. Groups enumerate
all actual candidates in the selected structural scope, without expected count,
color, dimension, option text, or correctness filtering. Ambiguity stays a gap.
"""
from __future__ import annotations
from pathlib import Path
from collections import defaultdict
from ..target_resolver import geometry_similarity, text_similarity

HERE=Path(__file__).resolve().parent
FAMILIES={'heading':{'h1','h2','h3','h4','h5','h6'},'control':{'button','label','input','select','textarea'},'image':{'img','svg','canvas','picture'},'link':{'a'},'paragraph':{'p'},'list_item':{'li'},'text':{'span','strong','b','em','i','text','figcaption'},'container':{'div','section','main','article','form','ul','ol','figure','picture','a'}}

def family(tag):
    for name,tags in FAMILIES.items():
        if tag in tags:return name
    return 'other'

def make_config(registry,reference):
    refs={f['ref']:f for f in reference['features']};targets={}
    bound_sets={k:{m['ref'] for m in t['gt_binding']['members']} for k,t in registry['targets'].items()}
    def ref_inside(ref,parent):
        seen=set()
        while ref and ref not in seen:
            if ref==parent:return True
            seen.add(ref);ref=refs.get(ref,{}).get('parent_ref')
        return False
    for key,t in registry['targets'].items():
        members=t['gt_binding']['members'];features=[refs[m['ref']] for m in members]
        parent=t['model_identity_plan'].get('semantic_parent')
        tags=sorted({f.get('tag','') for f in features})
        mode='group' if t['cardinality']=='group' else 'anchor'
        if features and all(f['kind']=='text_run' for f in features):mode='text_inventory'
        if tags in [['body'],['html']]:mode='page'
        targets[key]={'mode':mode,'scope':parent,'reference_refs':[m['ref'] for m in members],
                      'families':sorted({family(t) for t in tags}),'reference_tags':tags,
                      'description':t['description'],'allow_hidden':True}
        if mode=='group':
            owner_refs={f.get('parent_ref') for f in features}-{None}
            possible=[k for k,s in bound_sets.items() if k!=key and s==owner_refs]
            if possible:
                targets[key]['scope']=possible[0];targets[key]['group_mode']='direct_children'
            elif parent:
                scoped={f['ref'] for f in reference['features'] if f['kind']=='element' and f.get('tag') in tags and any(ref_inside(f['ref'],r) and f['ref']!=r for r in bound_sets[parent])}
                if scoped==bound_sets[key]:targets[key]['group_mode']='descendants'
    return {'contract_version':'experiment-target-config/1.0','case_id':registry['case_id'],'targets':targets,
            'maximum_cost':.72,'ambiguity_epsilon':1e-6,
            'boundary':'Finite DOM family/soft reference identity. Alternate representations may remain unresolved. Reference tags are soft, never requirements.'}

def resolve_inventory(inventory,registry,reference,subject,config,seeded_targets=None):
    if set(config['targets'])!=set(registry['targets']):raise ValueError('target config coverage mismatch')
    candidates=inventory['candidates'];byid={c['candidate_id']:c for c in candidates}
    refs={f['ref']:f for f in reference['features']};viewport=inventory['viewport'];result=dict(seeded_targets or {})
    if not result.keys()<=registry['targets'].keys():raise ValueError('seeded target not declared')
    for key,t in result.items():
        if t.get('status')!='RESOLVED' or not t.get('members') or any(m['candidate_id'] not in byid or m['selector']!=byid[m['candidate_id']]['selector'] for m in t['members']):raise ValueError('invalid seeded identity: '+key)
    elements=[c for c in candidates if c['kind']=='element']
    def inside(c,p):
        node=byid.get(c.get('owner_id') or c['candidate_id'])
        while node:
            if node['candidate_id']==p:return True
            node=byid.get(node.get('parent_id'))
        return False
    def cost(ref,c):
        text=ref.get('text_normalized','');geo=geometry_similarity(ref,c,viewport)
        semantic=text_similarity(text,c.get('text_normalized','')) if text else geo
        kind=1 if ref.get('tag')==c.get('tag') else .6 if family(ref.get('tag',''))==family(c.get('tag','')) else .1
        left=len(ref.get('child_refs',[]));right=len(c.get('child_ids',[]))
        structure=1-abs(left-right)/max(1,left,right)
        return 1-(.35*semantic+.4*geo+.15*kind+.1*structure)
    def probe(c,ref=None,parent=None):
        row={k:c[k] for k in ('candidate_id','selector','kind','text_node_index') if k in c}
        if ref:row['reference_ref']=ref
        if parent:row['parent_member_id']=parent
        row['identity_basis']='SUBJECT_DOM_WITH_SOFT_REFERENCE';return row
    pending={k:v for k,v in config['targets'].items() if k not in result}
    for _ in range(len(pending)+1):
        progress=False
        for key,spec in list(pending.items()):
            scope=spec.get('scope')
            if scope and scope not in result:continue
            progress=True;gap=None;chosen=[];audit=[];mode=spec['mode']
            parents=result.get(scope,{}).get('members',[]) if scope else []
            pool=[c for c in elements if not scope or any(inside(c,p['candidate_id']) and c['candidate_id']!=p['candidate_id'] for p in parents)]
            reference_features=[refs[r] for r in spec['reference_refs']]
            if scope and result[scope]['status']!='RESOLVED':gap='PARENT_SCOPE_UNRESOLVED'
            elif mode=='page':chosen=[probe(elements[0])]
            elif mode=='text_inventory':
                chosen=[probe(c) for c in candidates if c['kind']=='text_run' and (not scope or any(inside(c,p['candidate_id']) for p in parents))]
            elif mode=='anchor':
                ref=reference_features[0]
                # A single object can share its parent's node (paint projections).
                if scope and set(spec['reference_refs']).intersection(config['targets'][scope]['reference_refs']):pool+= [byid[p['candidate_id']] for p in parents]
                preferred=[c for c in pool if family(c['tag']) in spec['families']]
                pool=preferred or pool
                ranked=sorted([(cost(ref,c),c) for c in pool],key=lambda v:(v[0],v[1]['document_order']))
                audit=[{'candidate_id':c['candidate_id'],'cost':round(v,6)} for v,c in ranked[:8]]
                if not ranked:gap='NO_CANDIDATE'
                elif len(ranked)>1 and abs(ranked[0][0]-ranked[1][0])<=config['ambiguity_epsilon']:gap='AMBIGUOUS_IDENTITY'
                elif ranked[0][0]>config['maximum_cost']:gap='LOW_IDENTITY_CONFIDENCE'
                else:chosen=[probe(ranked[0][1],ref['ref'])]
            else:
                # Group members of a repeated semantic family, never capped at
                # the reference count. Extra siblings remain observable.
                pool=[c for c in pool if family(c['tag']) in spec['families']]
                exact=[c for c in pool if c['tag'] in spec['reference_tags']]
                pool=exact or pool
                if spec.get('group_mode') in {'direct_children','descendants'}:
                    if spec['group_mode']=='direct_children':
                        parent_ids={p['candidate_id'] for p in parents};pool=[c for c in pool if c.get('parent_id') in parent_ids]
                    chosen=[probe(c,parent=c.get('parent_id')) for c in sorted(pool,key=lambda c:c['document_order'])]
                    if not chosen:gap='EMPTY_GROUP_SCOPE'
                    result[key]={'status':'UNRESOLVED' if gap else 'RESOLVED','scope_complete':not bool(gap),'members':chosen,'method':spec['group_mode'],'reason':gap,'candidates':[],'absence_certified':False,'enumeration':'all actual family members in declared parent scopes'}
                    del pending[key]
                    continue
                clusters=defaultdict(list)
                for c in pool:clusters[c.get('parent_id')].append(c)
                if not clusters:gap='NO_GROUP_CANDIDATE'
                else:
                    # A bounded set of spatial identity exemplars avoids an
                    # O(3750^2) comparison for the drawing board. This changes
                    # only locator ranking; every actual member is retained.
                    identity_refs=reference_features if len(reference_features)<=12 else [reference_features[round(i*(len(reference_features)-1)/11)] for i in range(12)]
                    def cluster_cost(group):
                        return sum(min(cost(ref,c) for c in group) for ref in identity_refs)/len(identity_refs)
                    ranked=sorted([(cluster_cost(v),k,v) for k,v in clusters.items()],key=lambda x:(x[0],str(x[1])))
                    audit=[{'parent_id':k,'cost':round(v,6),'actual_count':len(g)} for v,k,g in ranked[:8]]
                    if len(ranked)>1 and abs(ranked[0][0]-ranked[1][0])<=config['ambiguity_epsilon']:gap='AMBIGUOUS_GROUP_SCOPE'
                    elif ranked[0][0]>config['maximum_cost']:gap='LOW_GROUP_IDENTITY_CONFIDENCE'
                    else:
                        _,parent,group=ranked[0]
                        chosen=[probe(c,parent=parent) for c in sorted(group,key=lambda c:c['document_order'])]
                        # Spatially distributed reference owners require multiple
                        # groups. Do not certify only a convenient first cluster.
                        refparents={f.get('parent_ref') for f in reference_features}
                        if len(refparents-{None})>1:gap='MULTIPLE_OWNER_GROUP_REQUIRES_EXPLICIT_MAPPING'
            if not chosen and not gap:gap='EMPTY_SCOPE'
            result[key]={'status':'UNRESOLVED' if gap else 'RESOLVED','scope_complete':not bool(gap),'members':chosen,'method':mode,'reason':gap,'candidates':audit,'absence_certified':False,'enumeration':'all actual members in chosen scope; no expected count/value filtering'}
            del pending[key]
        if not progress:break
    for key in pending:result[key]={'status':'UNRESOLVED','scope_complete':False,'members':[],'reason':'UNKNOWN_OR_CYCLIC_PARENT_SCOPE','absence_certified':False}
    return {'contract_version':'resolved-probes/1.0','case_id':registry['case_id'],'subject_sha256':subject['output_sha256'],'method':'EXPERIMENT_FINITE_REFERENCE_SCOPE','actor':'program','candidate_ids':list(byid),'targets':result,'inventory':inventory,'calibration_status':'NOT_HUMAN_VALIDATED','formal_final_score':None}

def resolve(page,registry,reference,subject,config):
    return resolve_inventory(page.evaluate((HERE/'multi_inventory.js').read_text('utf8')),registry,reference,subject,config)
