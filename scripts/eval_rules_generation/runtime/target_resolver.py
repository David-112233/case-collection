"""Finite, auditable subject candidate assignment, independent of correctness.

All selectors are generated from the subject DOM. GT text and geometry are soft
identity hints. Group enumeration never filters by expected text/count/order.
Unsupported and ambiguous identities remain evaluator-side UNRESOLVED.
"""
from __future__ import annotations

import collections
import json
import math
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent


def normalized(text):
    return ' '.join(unicodedata.normalize('NFKC', text or '').casefold().split())


def text_similarity(left, right):
    """Character multiset Sørensen-Dice; multiplicity and all characters retained."""
    a, b = collections.Counter(normalized(left)), collections.Counter(normalized(right))
    if not a and not b:
        return 1.0
    return 2 * sum((a & b).values()) / max(1, sum(a.values()) + sum(b.values()))


def geometry_similarity(left, right, viewport):
    """Mean bounded differences of centers and sizes, normalized by viewport.

    This evaluator parameterization is explicit, not a new scoring tolerance;
    calibration is still required before claiming reliable arbitrary layouts.
    """
    width, height = max(1, viewport['width']), max(1, viewport['height'])
    a, b = left['box_document'], right['box_document']
    distances = [abs(a['x']+a['width']/2-b['x']-b['width']/2)/width,
                 abs(a['y']+a['height']/2-b['y']-b['height']/2)/height,
                 abs(a['width']-b['width'])/width, abs(a['height']-b['height'])/height]
    return max(0.0, 1-sum(min(1, d) for d in distances)/4)


def assignment_cost(reference, candidate, viewport):
    geometry = geometry_similarity(reference, candidate, viewport)
    text = reference.get('text_normalized', '')
    return 1-(.7*text_similarity(text, candidate.get('text_normalized', ''))+.3*geometry) if normalized(text) else 1-geometry


def hungarian(costs):
    """Rectangular minimum-cost injective assignment with explicit dummy columns."""
    if not costs:
        return []
    n, original_m = len(costs), len(costs[0])
    m = max(n, original_m)
    matrix = [list(row)+[2.0]*(m-original_m) for row in costs]
    u, v, p, way = [0.0]*(n+1), [0.0]*(m+1), [0]*(m+1), [0]*(m+1)
    for i in range(1,n+1):
        p[0]=i; j0=0; minimum=[math.inf]*(m+1); used=[False]*(m+1)
        while True:
            used[j0]=True; i0=p[j0]; delta=math.inf; j1=0
            for j in range(1,m+1):
                if not used[j]:
                    cur=matrix[i0-1][j-1]-u[i0]-v[j]
                    if cur<minimum[j]: minimum[j]=cur;way[j]=j0
                    if minimum[j]<delta: delta=minimum[j];j1=j
            for j in range(m+1):
                if used[j]:u[p[j]]+=delta;v[j]-=delta
                else:minimum[j]-=delta
            j0=j1
            if p[j0]==0:break
        while True:
            j1=way[j0];p[j0]=p[j1];j0=j1
            if j0==0:break
    result=[None]*n
    for j in range(1,m+1):
        if p[j] and j<=original_m:result[p[j]-1]=j-1
    return result


def resolve_inventory(inventory, registry, reference, subject, config):
    if registry['case_id'] != reference['case_id'] or registry['case_id'] != config.get('case_id'):
        raise ValueError('resolver case identity mismatch')
    if set(config['targets']) != set(registry['targets']):
        raise ValueError('resolver target configuration coverage mismatch')
    all_candidates=inventory['candidates']; by_id={c['candidate_id']:c for c in all_candidates}
    elements=[c for c in all_candidates if c['kind']=='element' and (c['rendered'] or c['native_option'])]
    refs={f['ref']:f for f in reference['features']}
    ref_elements=[f for f in reference['features'] if f['kind']=='element']
    viewport=inventory['viewport']; maximum=config.get('maximum_cost', .5)
    epsilon=config.get('ambiguity_epsilon', 1e-6)
    costs=[[assignment_cost(f,c,viewport) for c in elements] for f in ref_elements]
    assigned=hungarian(costs); global_map={}; assignment=[]
    for i,j in enumerate(assigned):
        row={'reference_ref':ref_elements[i]['ref'],'candidate_id':elements[j]['candidate_id'] if j is not None else None,
             'cost':costs[i][j] if j is not None else None}
        tied=j is not None and any(k!=j and abs(value-row['cost'])<=epsilon for k,value in enumerate(costs[i]))
        row['accepted']=j is not None and row['cost']<=maximum and not tied
        row['ambiguity']='EQUAL_COST_CANDIDATES' if tied else None
        if row['accepted']:global_map[row['reference_ref']]=by_id[row['candidate_id']]
        assignment.append(row)
    output={}; ref_candidate_identity={}
    for key,t in registry['targets'].items():
        for index,member in enumerate(t['gt_binding']['members']):
            candidate=global_map.get(member['ref'])
            if candidate:
                ref_candidate_identity.setdefault((key,candidate['candidate_id']), (member['ref'],index))

    def inside(candidate, parent):
        node=by_id.get(candidate.get('owner_id') or candidate['candidate_id'])
        while node:
            if node['candidate_id']==parent['candidate_id']:return True
            node=by_id.get(node.get('parent_id'))
        return False

    def scoped(scope, candidates=elements, include_self=False):
        parents=output.get(scope,{}).get('members',[]) if scope else []
        if scope and output.get(scope,{}).get('status')!='RESOLVED':return []
        return [c for c in candidates if not scope or any(inside(c,by_id[p['candidate_id']]) and (include_self or c['candidate_id']!=p['candidate_id']) for p in parents)]

    def probe(c, key, parent=None):
        fields=['candidate_id','selector','kind','text_node_index','start_utf16','end_utf16']
        result={k:c[k] for k in fields if k in c}
        if parent:result['parent_member_id']=parent['candidate_id']
        identity=ref_candidate_identity.get((key,c['candidate_id']))
        if parent and parent.get('source_member_index') is not None:
            result.update(source_member_index=parent['source_member_index'],parent_reference_ref=parent.get('reference_ref'),identity_basis='SEMANTIC_CHILD_OF_ASSIGNED_PARENT')
            if identity and identity[1]==parent['source_member_index']:result['reference_ref']=identity[0]
        elif identity:
            result.update(reference_ref=identity[0],source_member_index=identity[1],identity_basis='GT_TEXT_GEOMETRY_ASSIGNMENT')
        else:result['identity_basis']='SUBJECT_SEMANTIC_ENUMERATION'
        return result

    def select_anchor(key, options, reference_ref=None):
        members=registry['targets'][key]['gt_binding']['members']
        ref=refs[reference_ref or members[0]['ref']]
        ranked=sorted([(assignment_cost(ref,c,viewport), c) for c in options],key=lambda v:(v[0],v[1]['document_order']))
        audit=[{'candidate_id':c['candidate_id'],'cost':round(cost,8)} for cost,c in ranked[:12]]
        if not ranked:return [], 'NO_CANDIDATE_IN_SUPPORTED_SCOPE', audit
        if len(ranked)>1 and abs(ranked[0][0]-ranked[1][0])<=epsilon:
            return [],'AMBIGUOUS_IDENTITY',audit
        if ranked[0][0]>maximum:
            # A unique semantic slot may still contain incorrect text/appearance.
            if len(ranked)!=1:return [],'LOW_SIMILARITY_ASSIGNMENT',audit
            return [probe(ranked[0][1],key)],None,audit
        globally_assigned=global_map.get(ref['ref'])
        if globally_assigned and any(c['candidate_id']==globally_assigned['candidate_id'] for _,c in ranked):
            selected=globally_assigned
        else:selected=ranked[0][1]
        return [probe(selected,key)],None,audit

    def children(c):
        actual=[]
        for identifier in c.get('child_ids',[]):
            child=by_id.get(identifier)
            if not child or child['kind']!='element':continue
            if child['rendered']:actual.append(child)
            elif child.get('display')=='contents':actual.extend(children(child))
        return actual

    pending=dict(config['targets'])
    for _ in range(len(pending)+1):
        progressed=False
        for key,spec in list(pending.items()):
            dependencies=list(spec.get('union',[]))+([spec['scope']] if spec.get('scope') else [])+spec.get('exclude',[])
            if any(k not in output for k in dependencies):continue
            progressed=True;mode=spec['mode']; members=[];gap=None;audit=[];visual_group=[]
            pool=scoped(spec.get('scope'))
            if spec.get('scope') and output[spec['scope']]['status']!='RESOLVED':gap='PARENT_SCOPE_UNRESOLVED'
            elif mode=='document_surface':
                roots=[c for c in all_candidates if c.get('kind')=='element' and c.get('tag')=='body']
                if len(roots)!=1:
                    gap='DOCUMENT_BODY_IDENTITY_UNRESOLVED'
                else:
                    members=[{**probe(roots[0],key),'identity_basis':'DOCUMENT_BODY_SEMANTIC_ROLE'}]
                    audit=[{'candidate_id':roots[0]['candidate_id'],'semantic_role':'document.body; no text/color/geometry matching'}]
            elif mode=='anchor':
                pool=[c for c in pool if not c['native_option']]
                family=spec.get('family')
                if family=='container':pool=[c for c in pool if children(c) and c['tag'] not in {'select','option'}]
                if family=='control':pool=[c for c in pool if c['control_type'] or c['attributes'].get('role') in {'combobox','button','textbox'}]
                if family=='input':pool=[c for c in pool if c['tag'] in {'input','textarea'} or c['attributes'].get('role')=='textbox']
                if family=='select':pool=[c for c in pool if c['tag']=='select' or c['attributes'].get('role')=='combobox']
                if family=='button':pool=[c for c in pool if c['tag']=='button' or c['attributes'].get('role')=='button' or c['tag']=='input' and c['attributes'].get('type') in {'button','submit'}]
                if family=='image':
                    semantic=[c for c in pool if c['tag'] in {'img','svg','canvas'} or c['attributes'].get('role')=='img' or c['background_image']!='none']
                    pool=semantic or [c for c in pool if not children(c) and not c['has_direct_text'] and not c['control_type']]
                if family=='link':pool=[c for c in pool if c['tag']=='a' or c['attributes'].get('role')=='link']
                if family=='text':pool=[c for c in pool if c['has_direct_text'] and not children(c)]
                members,gap,audit=select_anchor(key,pool)
            elif mode=='children':
                parent=by_id[output[spec['scope']]['members'][0]['candidate_id']]
                actual=children(parent)
                # A sole wrapper is transparent for group enumeration, with its
                # complete children retained regardless of count or text.
                while len(actual)==1 and children(actual[0]) and not actual[0]['has_direct_text'] and actual[0]['tag'] not in {'select','a','button'}:
                    actual=children(actual[0])
                members=[probe(c,key) for c in actual]
                if spec.get('group_family')=='cards':
                    for c in actual:
                        descendants=[d for d in elements if d['candidate_id']!=c['candidate_id'] and inside(d,c)]
                        heading=any(d['tag'] in {'h1','h2','h3','h4','h5','h6'} or d['attributes'].get('role')=='heading' for d in descendants)
                        media=any(d['tag'] in {'img','svg','canvas'} or d['attributes'].get('role')=='img' or d['background_image']!='none' or not children(d) and not d['has_direct_text'] and not d['control_type'] for d in descendants)
                        link=any(d['tag']=='a' or d['attributes'].get('role')=='link' for d in descendants)
                        semantic=c['tag']=='article' or c['attributes'].get('role')=='article'
                        if not semantic and sum([heading,media,link])<2:
                            gap='UNCLASSIFIED_OBJECT_IN_GROUP_SCOPE'
                            audit.append({'candidate_id':c['candidate_id'],'reason':'retained extra object; card identity not certified'})
            elif mode=='visual_member':
                candidates=[by_id[p['candidate_id']] for p in output[spec['scope']]['members']]
                visual_group=candidates
                try:
                    ordered=visual_order(candidates,spec.get('visual_order_tolerance_px',1.0))
                    index=spec['index']
                    if type(index) is not int or index<1 or index>len(ordered):
                        gap='VISUAL_MEMBER_INDEX_UNAVAILABLE'
                    else:
                        members=[probe(ordered[index-1],key)]
                    audit=[{'candidate_id':c['candidate_id'],'visual_index':i+1,'box_document':c['box_document']} for i,c in enumerate(ordered)]
                except ValueError as exc:
                    gap=str(exc)
            elif mode=='options':
                parent=by_id[output[spec['scope']]['members'][0]['candidate_id']]
                if parent['tag']!='select':gap='CUSTOM_CONTROL_OPTION_ENUMERATION_UNSUPPORTED'
                else:members=[probe(c,key) for c in pool if c['native_option']]
            elif mode=='union':
                if any(output[k]['status']!='RESOLVED' for k in spec['union']):gap='UNION_MEMBER_UNRESOLVED'
                seen=set()
                for other in spec['union']:
                    for p in output[other]['members']:
                        if p['candidate_id'] not in seen:members.append(p.copy());seen.add(p['candidate_id'])
                members.sort(key=lambda p:by_id[p['candidate_id']]['document_order'])
            elif mode=='control_text':
                if any(output[k]['status']!='RESOLVED' for k in spec['union']):gap='CONTROL_SCOPE_UNRESOLVED'
                selected=[]
                for k in spec['text_controls']:
                    parents=[by_id[p['candidate_id']] for p in output[k]['members']]
                    selected.extend(c for c in all_candidates if c['kind'] in {'selected_text','placeholder','text_run'} and any(inside(c,p) for p in parents))
                for k in spec['option_groups']:
                    selected.extend(by_id[p['candidate_id']] for p in output[k]['members'])
                members=[probe(c,key) for c in sorted({c['candidate_id']:c for c in selected}.values(),key=lambda c:c['document_order'])]
            elif mode in {'text_inventory','projection','segment'}:
                kinds={'text_run','placeholder','selected_text'} if mode=='text_inventory' else {spec.get('kind','text_segment')}
                candidates=scoped(spec.get('scope'), all_candidates,include_self=True)
                candidates=[c for c in candidates if c['kind'] in kinds and (mode!='segment' or c.get('segment_class')==spec['segment_class'])]
                if mode=='text_inventory':members=[probe(c,key) for c in candidates]
                else:members,gap,audit=select_anchor(key,candidates)
            elif mode=='links':
                excluded={p['candidate_id'] for k in spec.get('exclude',[]) for p in output[k]['members']}
                if any(output[k]['status']!='RESOLVED' for k in spec.get('exclude',[])):gap='EXCLUDED_ROLE_UNRESOLVED'
                members=[probe(c,key) for c in pool if (c['tag']=='a' or c['attributes'].get('role')=='link') and c['candidate_id'] not in excluded]
            elif mode=='per_parent':
                for parent in output[spec['scope']]['members']:
                    possible=[c for c in pool if inside(c,by_id[parent['candidate_id']])]
                    family=spec['family']
                    if family=='heading':possible=[c for c in possible if c['tag'] in {'h1','h2','h3','h4','h5','h6'} or c['attributes'].get('role')=='heading']
                    elif family=='image':
                        semantic=[c for c in possible if c['tag'] in {'img','svg','canvas'} or c['attributes'].get('role')=='img' or c['background_image']!='none']
                        possible=semantic or [c for c in possible if not children(c) and not c['has_direct_text'] and not c['control_type']]
                    elif family=='link':possible=[c for c in possible if c['tag']=='a' or c['attributes'].get('role')=='link']
                    if len(possible)==1:members.append(probe(possible[0],key,parent))
                    else:gap='MISSING_OR_AMBIGUOUS_CHILD_IN_ACTUAL_MEMBER';audit.append({'parent_member_id':parent['candidate_id'],'candidates':[c['candidate_id'] for c in possible]})
            else:gap='UNSUPPORTED_RESOLUTION_MODE'
            if not members and not gap:gap='EMPTY_SCOPE_WITHOUT_ABSENCE_CERTIFICATE'
            output[key]={'status':'UNRESOLVED' if gap else 'RESOLVED','scope_complete':not bool(gap),'members':members,
                         'method':mode,'identity_mode':mode,'reason':gap,'candidates':audit,'absence_certified':False,
                         'identity_dependencies':list(dict.fromkeys(dependencies)),
                         'enumeration':'subject visual vertical order; complete parent group retained' if mode=='visual_member' else 'subject DOM order; no expected-value filtering'}
            if mode=='visual_member':
                output[key].update(visual_order_group=[{'candidate_id':c['candidate_id'],'selector':c['selector']} for c in visual_group],
                                   visual_order_scope=spec['scope'],
                                   visual_order_index=spec['index']-1 if type(spec.get('index')) is int else None,visual_order_axis='top',
                                   visual_order_tolerance_px=spec.get('visual_order_tolerance_px',1.0))
            del pending[key]
        if not progressed:break
    for key in pending:output[key]={'status':'UNRESOLVED','scope_complete':False,'members':[],'reason':'CONFIG_DEPENDENCY_CYCLE','absence_certified':False}
    return {'contract_version':'resolved-probes/1.0','case_id':registry['case_id'],'subject_sha256':subject['output_sha256'],
            'method':'GLOBAL_ASSIGNMENT_AND_SEMANTIC_SCOPE','actor':'program','candidate_ids':list(by_id),'targets':output,
            'assignment':assignment,'inventory':inventory,'parameters':{'text_weight':.7,'geometry_weight':.3,'maximum_cost':maximum,'ambiguity_epsilon':epsilon},
            'calibration_status':'NOT_VALIDATED_AGAINST_INDEPENDENT_HUMAN_LABELS','formal_final_score':None}


def visual_order(candidates, tolerance=1.0):
    """A positional identity uses observed geometry, never expected content."""
    import math
    for candidate in candidates:
        box=candidate.get('box_document',{})
        if any(not isinstance(box.get(k),(int,float)) or not math.isfinite(box[k]) for k in ('y','height')) or box['height']<=0:
            raise ValueError('VISUAL_ORDER_GEOMETRY_UNRESOLVED')
    ordered=sorted(candidates,key=lambda c:c['box_document']['y'])
    for first,second in zip(ordered,ordered[1:]):
        a,b=first['box_document'],second['box_document']
        # Partial overlap can retain clear order. Equal tops or reversed centres
        # cannot certify one vertical ordering (e.g. nested/overlaid members).
        if b['y']-a['y']<=tolerance or b['y']+b['height']/2-a['y']-a['height']/2<=tolerance:
            raise ValueError('VISUAL_ORDER_AMBIGUOUS')
    return ordered


def enforce_identity_declarations(certificate, config=None):
    """Retain semantic constraints when an API changes the binding method.

    This never repairs a subject or assigns correctness. A resolved positional
    target needs its complete currently resolved parent group for every-state
    verification. Missing parent identity remains unresolved.
    """
    targets=certificate['targets']
    if config:
        for key,spec in config['targets'].items():
            target=targets[key]
            target['identity_mode']=spec['mode']
            if spec['mode']=='visual_member':
                target.update(visual_order_scope=spec['scope'],visual_order_index=spec['index']-1,
                              visual_order_axis='top',visual_order_tolerance_px=spec.get('visual_order_tolerance_px',1.0))
    for key,target in targets.items():
        if target.get('identity_mode')!='visual_member' or not target.get('visual_order_scope'):
            continue
        parent=targets.get(target['visual_order_scope'],{})
        if parent.get('status')!='RESOLVED' or parent.get('scope_complete') is not True or not parent.get('members'):
            target.update(status='UNRESOLVED',scope_complete=False,reason='VISUAL_PARENT_SCOPE_UNRESOLVED',visual_order_group=[])
        else:
            target['visual_order_group']=[{'candidate_id':m['candidate_id'],'selector':m['selector']} for m in parent['members']]
    return certificate


def resolve(page, registry, reference, subject, config=None):
    if config is None:
        raise ValueError('an explicit case resolver configuration is required')
    inventory=page.evaluate((HERE/'candidate_snapshot.js').read_text(encoding='utf-8'))
    result=resolve_inventory(inventory,registry,reference,subject,config)
    if config.get('binding_validation')=='binding-types/1.2.2-r2':
        from .binding_validation_v1_2_2 import validate_bindings
        result=validate_bindings(result,registry,config)
    elif config.get('binding_validation')=='binding-types/1.2.2':
        from .binding_validation import validate_bindings
        result=validate_bindings(result,registry,config)
    return result
