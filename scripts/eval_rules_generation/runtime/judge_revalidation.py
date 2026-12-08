"""Member/state image coverage and narrow, auditable optional-view reaggregation.

Geometry certifies image coverage, never correctness. A redundant supplemental
view cannot add a Requirement. No original FAIL or member UNRESOLVED is repaired.
"""
from __future__ import annotations
import argparse
import copy
import math
from pathlib import Path
from .common import read, write, fingerprint, sha, new_directory
from .sample_sufficiency import sample_capture_sufficient

VERSION='member-state-coverage/1.0'
JOINT_PROPERTIES={
    'perceived_region_membership','perceived_even_distribution','two_visual_lines',
    'perceived_search_membership','link_group_between_business_parts',
    'image_presented_as_Hero_background','content_group_centered',
    'message_overlays_Hero_bottom_region','moderate_bottom_inset','moderate_four_side_inner_padding'}


def _box_inside(box,bounds):
    keys=('x','y','width','height')
    if not all(isinstance(x.get(k),(int,float)) and not isinstance(x.get(k),bool) and math.isfinite(x[k]) for x in (box,bounds) for k in keys):return False
    return (box['width']>0 and box['height']>0 and bounds['width']>0 and bounds['height']>0
        and box['x']>=bounds['x'] and box['y']>=bounds['y']
        and box['x']+box['width']<=bounds['x']+bounds['width']
        and box['y']+box['height']<=bounds['y']+bounds['height'])


def image_covers_member(asset,sample,target,node):
    """Actual coordinate bounds only; native popup pixels use their own route."""
    if asset.get('sample_id')!=sample.get('sample_id'):return False
    kind=asset.get('kind')
    if kind=='target_context':
        return asset.get('candidate_id')==node.get('candidate_id') and asset.get('target_fully_in_viewport') is True
    if kind=='viewport':
        if node.get('is_native_option'):
            return sample.get('native_popup',{}).get('pixel_signal',{}).get('detected') is True and any('options_expanded' in s for s in sample.get('state_templates',[]))
        viewport=sample.get('snapshot',{}).get('state',{}).get('viewport',{})
        return _box_inside(node.get('box_viewport',{}),{'x':0,'y':0,**viewport})
    if kind!='document_context' or node.get('is_native_option'):return False
    validity=asset.get('capture_validity',{})
    required=('viewport_unchanged','scroll_unchanged','document_extent_unchanged','target_snapshot_unchanged',
              'matches_linked_sample','png_size_matches_bounds','within_png_byte_limit','fonts_ready',
              'source_sample_captured','state_snapshot_unchanged')
    if validity.get('status')!='PASS' or validity.get('is_truncated') is not False or any(validity.get(k) is not True for k in required):return False
    if asset.get('coordinate_space')!='document_css_pixels':return False
    bounds=asset.get('document_bounds',{});pixels=asset.get('pixel_size',{});scale=asset.get('css_to_image_scale',{})
    if not _box_inside(node.get('box_document',{}),bounds):return False
    for axis,dimension in [('x','width'),('y','height')]:
        p,s=pixels.get(dimension),scale.get(axis)
        if not isinstance(p,(int,float)) or isinstance(p,bool) or not isinstance(s,(int,float)) or isinstance(s,bool) or not math.isfinite(p) or not math.isfinite(s) or p<=0 or s<=0:return False
        if not math.isclose(p,bounds[dimension]*s,rel_tol=1e-9,abs_tol=1e-6):return False
    refs=[m for m in asset.get('members',[]) if m.get('target')==target and m.get('candidate_id')==node.get('candidate_id')]
    return len(refs)==1 and refs[0].get('has_box') is True and refs[0].get('observation_status')=='CAPTURED' and not refs[0].get('is_native_option') and refs[0].get('box_document')==node.get('box_document')


def _declared_states(request):
    states=request.get('required_states')
    if not isinstance(states,list) or not states or len(set(states))!=len(states):raise ValueError('missing explicit required-state declaration')
    part=request.get('partition',{});mode=part.get('mode','unpartitioned');detail=part.get('detail',{})
    if mode=='per_declared_states':
        coverage=part.get('coverage',{});assignments=coverage.get('state_assignments',{})
        original=coverage.get('original_required_states',[])
        flattened=[s for group in assignments.values() for s in group]
        if (coverage.get('status')!='COMPLETE_DECLARED_PARTITION'
                or not original or len(original)!=len(set(original))
                or set(assignments)!=set(coverage.get('partition_ids',[]))
                or len(flattened)!=len(set(flattened)) or set(flattened)!=set(original)
                or assignments.get(part.get('partition_id'))!=states
                or detail.get('states')!=states or any('[*]' in s for s in states)):
            raise ValueError('invalid complete declared-state partition contract')
        return states
    if mode in {'per_source_choice','declared_control_groups'}:
        state=detail.get('state')
        if state not in states:raise ValueError('partition state is not an original required state')
        if mode=='per_source_choice' and not isinstance(detail.get('source_choice'),str):raise ValueError('missing declared source choice')
        return [state]
    if mode=='per_hover_member':
        cycle=detail.get('cycle_states',[])
        cycles=detail.get('cycle_states_by_target')
        if cycles is not None:
            target=detail.get('target');original=detail.get('original_required_states',[])
            if (detail.get('independent_target_cycles') is not True
                    or set(request.get('resolution',{}))!={target}
                    or set(cycles.get(target,[]))!=set(cycle) or len(cycle)!=3
                    or any(len(v)!=3 or len(set(v))!=3 for v in cycles.values())
                    or not set(original)<=set().union(*(set(v) for v in cycles.values()))
                    or set(states)!=set(original).intersection(cycle)):
                raise ValueError('invalid independent target cycle responsibility')
        if not set(states)<=set(cycle) or not detail.get('candidate_id'):raise ValueError('invalid member/cycle state declaration')
        return states
    if mode=='per_subject_relation':
        contract=request.get('role_contract',{})
        parent=detail.get('parent_target');owner=detail.get('parent_member_id')
        members=request.get('resolution',{}).get(parent,{}).get('members',[])
        if (not parent or not owner or contract.get('evaluation_unit')!='per_subject'
                or contract.get('context_association')!='parent_member_id'
                or contract.get('parent_target')!=parent or contract.get('subject_targets')!=[parent]
                or set(request.get('resolution',{}))!={parent}
                or len(members)!=1 or members[0].get('candidate_id')!=owner):
            raise ValueError('invalid declared parent scope for relation partition')
        if any('[*]' in state for state in states):raise ValueError('iterated relation partitions need a separately declared state responsibility')
        return states
    if mode not in {'unpartitioned',None}:raise ValueError('unsupported state applicability mode')
    if any('[*]' in s for s in states):raise ValueError('iterated states require declared member/choice responsibility')
    return states


def _eligible(sample,state,member,request):
    if state not in sample.get('state_templates',[]):return False
    part=request.get('partition',{});mode=part.get('mode');detail=part.get('detail',{})
    iteration=sample.get('iteration',{})
    if mode=='per_hover_member':
        return member==detail.get('candidate_id') and iteration.get('member_id')==member and iteration.get('cycle_id')==member
    if mode=='per_source_choice':return iteration.get('source_choice')==detail['source_choice']
    return True


def _optional_review_ids(reviews,samples,states):
    """Only after complete required coverage: extra views/states add no check."""
    return [sid for sid,r in reviews.items() if r.get('sufficient') is False
            and (samples[sid].get('supplemental_view') is True
                 or (bool(samples[sid].get('state_templates'))
                     and not set(samples[sid]['state_templates']).intersection(states)))]


def _role_inventory(resolution,keys,role,report):
    inventory={}
    if not isinstance(resolution,dict):resolution={}
    for key in keys:
        target=resolution.get(key,{})
        if not isinstance(target,dict):target={}
        members=target.get('members',[])
        valid=(target.get('status')=='RESOLVED' and target.get('scope_complete') is True
               and isinstance(members,list) and bool(members))
        ids=[m.get('candidate_id') for m in members if isinstance(m,dict)] if isinstance(members,list) else []
        valid=valid and len(ids)==len(members) and all(isinstance(m,str) and m for m in ids) and len(set(ids))==len(ids)
        if not valid:
            report['gaps'].append({'type':role.upper()+'_RESOLUTION_GAP','target':key,
                'reason':'Mandatory target lacks a unique, nonempty, certified member inventory.'})
            continue
        inventory.update({(key,m['candidate_id']):m for m in members})
    return inventory


def _role_groups(subjects,contexts,contract,report):
    """Build only the declared shared or observed parent-member associations."""
    mode=contract['evaluation_unit'];association=contract['context_association']
    everyone={**subjects,**contexts}
    if association=='shared_scope':
        if mode=='paired' and (len(contract['subject_targets'])!=2 or
                any(sum(k==target for k,m in subjects)!=1 for target in contract['subject_targets'])):
            report['gaps'].append({'type':'AMBIGUOUS_RELATION_PAIR',
                'reason':'Shared-scope paired evaluation requires one resolved member in each of two declared subject targets.'})
            return []
        return [set(everyone)] if mode in {'whole_group','paired'} else [{pair,*contexts} for pair in subjects]
    parent=contract.get('parent_target')
    owners={member for key,member in everyone if key==parent}
    if not parent or not owners:
        report['gaps'].append({'type':'MISSING_RELATION_OWNER','target':parent});return []
    owner_of={}
    for pair,member in everyone.items():
        owner=pair[1] if pair[0]==parent else member.get('parent_member_id')
        if owner not in owners:
            report['gaps'].append({'type':'INVALID_RELATION_OWNER','target':pair[0],
                'candidate_id':pair[1],'parent_member_id':owner})
        else:owner_of[pair]=owner
    groups=[];used_context=set()
    for subject in subjects:
        owner=owner_of.get(subject)
        if owner is None:continue
        group={subject}
        for target in contract['required_context_targets']:
            peers={pair for pair in contexts if pair[0]==target and owner_of.get(pair)==owner}
            if not peers:
                report['gaps'].append({'type':'MISSING_RELATION_CHILD','target':target,
                    'parent_member_id':owner,'subject':{'target':subject[0],'candidate_id':subject[1]}})
            group.update(peers);used_context.update(peers)
        groups.append(group)
    for target,member in set(contexts)-used_context:
        report['gaps'].append({'type':'UNASSOCIATED_REQUIRED_CONTEXT','target':target,'candidate_id':member})
    return groups


def _context_image_covers(asset,sample,target,node):
    # A real crop of a subject can also show its surrounding context. Its actual
    # bounds, not its label or intended owner, establish geometric inclusion.
    if asset.get('sample_id')!=sample.get('sample_id'):return False
    if asset.get('kind')!='target_context':return image_covers_member(asset,sample,target,node)
    if node.get('is_native_option'):return False
    box=asset.get('pixel_box_viewport',[])
    if not isinstance(box,list) or len(box)!=4 or not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in box):return False
    return _box_inside(node.get('box_viewport',{}),{'x':box[0],'y':box[1],'width':box[2]-box[0],'height':box[3]-box[1]})


def _role_coverage_assessment(answer,request,coverage_policy=None):
    report={'contract_version':VERSION,'units':[],'gaps':[],'optional_review_ids':[],
            'target_roles_contract':'judge-target-roles/1.0'}
    contract=request['role_contract']
    try:
        if not isinstance(contract,dict) or contract.get('contract_version')!='judge-target-roles/1.0':raise ValueError('unsupported target-role contract')
        for field in ('subject_targets','required_context_targets','required_states'):
            values=contract.get(field)
            if not isinstance(values,list) or any(not isinstance(v,str) or not v for v in values) or len(set(values))!=len(values):raise ValueError('invalid '+field)
        if not contract['subject_targets'] or not contract['required_states']:raise ValueError('empty mandatory subject/state scope')
        if contract.get('evidence_id')!=request.get('evidence_id'):raise ValueError('role/condition identity mismatch')
        if contract.get('source_condition')!=request.get('criterion',{}).get('source_condition'):raise ValueError('role/source condition mismatch')
        if set(contract['subject_targets'])!=set(request.get('resolution',{})):raise ValueError('subject target inventory mismatch')
        if set(contract['subject_targets'])&set(contract['required_context_targets']):raise ValueError('subject/context roles overlap')
        if contract.get('evaluation_unit') not in {'whole_group','per_subject','paired'}:raise ValueError('unsupported evaluation unit')
        if contract.get('context_association') not in {'shared_scope','parent_member_id'}:raise ValueError('unsupported context association')
        if contract['context_association']=='parent_member_id' and (contract['evaluation_unit']!='per_subject'
                or contract['subject_targets']!=[contract.get('parent_target')] or not contract['required_context_targets']):
            raise ValueError('parent-member association requires declared parent subjects and child context')
        if set(contract['required_states'])!=set(request.get('required_states',[])):raise ValueError('role/required state mismatch')
        states=_declared_states(request)
    except (ValueError,TypeError) as exc:
        report['gaps'].append({'type':'ROLE_DECLARATION_GAP','reason':str(exc)});return report
    # An explicit role contract is authoritative for this condition. A second
    # ad-hoc policy must not silently narrow its context or pairing scope.
    if coverage_policy is not None or request.get('coverage_policy') is not None:
        report['gaps'].append({'type':'CONFLICTING_ROLE_COVERAGE_POLICY'})
    subjects=_role_inventory(request['resolution'],contract['subject_targets'],'subject',report)
    contexts=_role_inventory(request.get('context_resolution',{}),contract['required_context_targets'],'context',report)
    groups=_role_groups(subjects,contexts,contract,report)
    expected=set(subjects);rows={(r.get('target'),r.get('candidate_id')):r for r in answer.get('member_results',[])}
    samples={s['sample_id']:s for s in request.get('samples',[])};assets={a['asset_id']:a for a in request.get('assets',[])}
    reviews={r.get('sample_id'):r for r in answer.get('sample_reviews',[])}
    if not expected or set(rows)!=expected or len(rows)!=len(answer.get('member_results',[])):
        report['gaps'].append({'type':'MEMBER_COVERAGE_GAP','reason':'API member results must cover exactly the subject inventory.'})
    if len(samples)!=len(request.get('samples',[])) or len(assets)!=len(request.get('assets',[])):
        report['gaps'].append({'type':'DUPLICATE_EVIDENCE_ID'})
    if set(reviews)!=set(samples) or len(reviews)!=len(answer.get('sample_reviews',[])):
        report['gaps'].append({'type':'SAMPLE_REVIEW_GAP','reason':'Sample reviews are missing or duplicated.'})
    supports={}
    for pair in sorted(set(subjects)|set(contexts)):
        key,member=pair;is_context=pair in contexts;role='context' if is_context else 'subject'
        row=rows.get(pair,{})
        for state in states:
            unit={'role':role,'target':key,'candidate_id':member,'required_state':state,'sample_ids':[],'asset_ids':[]}
            for sid,sample in samples.items():
                responsible=request.get('partition',{}).get('detail',{}).get('candidate_id') if is_context and request.get('partition',{}).get('mode')=='per_hover_member' else member
                if not _eligible(sample,state,responsible,request):continue
                if reviews.get(sid,{}).get('sufficient') is not True:continue
                if not sample_capture_sufficient(sample):continue
                nodes=[n for n in sample.get('snapshot',{}).get('targets',{}).get(key,[]) if n.get('candidate_id')==member]
                if len(nodes)!=1 or nodes[0].get('status')!='CAPTURED':continue
                if contract['context_association']=='parent_member_id' and key!=contract.get('parent_target'):
                    declared=contexts[pair] if is_context else subjects[pair]
                    if nodes[0].get('parent_member_id')!=declared.get('parent_member_id'):continue
                if not is_context and request.get('partition',{}).get('mode')=='per_source_choice':
                    if nodes[0].get('control',{}).get('selected_text')!=request['partition']['detail']['source_choice']:continue
                if is_context:
                    cited=set(reviews[sid].get('asset_ids',[]))
                    cited.update(aid for r in rows.values() if sid in r.get('sample_ids',[]) for aid in r.get('asset_ids',[]))
                else:
                    cited=set(row.get('asset_ids',[])) if sid in row.get('sample_ids',[]) else set()
                for aid in cited&set(sample.get('asset_ids',[])):
                    asset=assets.get(aid,{})
                    covered=(_context_image_covers if is_context else image_covers_member)(asset,sample,key,nodes[0])
                    if covered:unit['sample_ids'].append(sid);unit['asset_ids'].append(aid)
            unit['sample_ids']=sorted(set(unit['sample_ids']));unit['asset_ids']=sorted(set(unit['asset_ids']))
            unit['status']='COVERED' if unit['sample_ids'] else 'UNRESOLVED'
            report['units'].append(unit);supports[(key,member,state)]=set(unit['sample_ids'])
            if not unit['sample_ids']:report['gaps'].append({'type':'MANDATORY_CONTEXT_STATE_GAP' if is_context else 'MANDATORY_MEMBER_STATE_GAP',**unit})
    for group in groups:
        for state in states:
            shared=set.intersection(*(supports.get((k,m,state),set()) for k,m in group)) if group else set()
            joint_assets=[]
            for sid in shared:
                sample=samples[sid]
                cited=set(reviews[sid].get('asset_ids',[]))
                cited.update(aid for pair in group&expected for aid in rows.get(pair,{}).get('asset_ids',[]))
                for aid in cited&set(sample.get('asset_ids',[])):
                    asset=assets.get(aid,{})
                    nodes=[(key,next(n for n in sample['snapshot']['targets'][key] if n['candidate_id']==member)) for key,member in group]
                    if all(_context_image_covers(asset,sample,key,node) for key,node in nodes):joint_assets.append(aid)
            unit={'type':'RELATION_CONTEXT','evaluation_unit':contract['evaluation_unit'],
                'context_association':contract['context_association'],
                'members':[{'target':k,'candidate_id':m,'role':'subject' if (k,m) in subjects else 'context'} for k,m in sorted(group)],
                'required_state':state,'asset_ids':sorted(set(joint_assets)),
                'status':'COVERED' if joint_assets else 'UNRESOLVED'}
            report['units'].append(unit)
            if not joint_assets:report['gaps'].append({**unit,'type':'MANDATORY_RELATION_CONTEXT_GAP'})
    if not report['gaps']:
        report['optional_review_ids']=_optional_review_ids(reviews,samples,states)
    return report


def coverage_assessment(answer,request,coverage_policy=None):
    """Generate mandatory units from declarations, then test cited image union."""
    if 'role_contract' in request:return _role_coverage_assessment(answer,request,coverage_policy)
    report={'contract_version':VERSION,'units':[],'gaps':[],'optional_review_ids':[]}
    try:states=_declared_states(request)
    except ValueError as exc:
        report['gaps'].append({'type':'STATE_DECLARATION_GAP','reason':str(exc)});return report
    expected={(key,m['candidate_id']) for key,t in request['resolution'].items() for m in t['members']}
    rows={(r.get('target'),r.get('candidate_id')):r for r in answer.get('member_results',[])}
    samples={s['sample_id']:s for s in request.get('samples',[])};assets={a['asset_id']:a for a in request.get('assets',[])}
    reviews={r.get('sample_id'):r for r in answer.get('sample_reviews',[])}
    if not expected or set(rows)!=expected or len(rows)!=len(answer.get('member_results',[])):
        report['gaps'].append({'type':'MEMBER_COVERAGE_GAP','reason':'Actual member inventory differs from the declared resolution.'})
    if set(reviews)!=set(samples) or len(reviews)!=len(answer.get('sample_reviews',[])):
        report['gaps'].append({'type':'SAMPLE_REVIEW_GAP','reason':'Sample reviews are missing or duplicated.'})
    supports={}
    for key,member in sorted(expected):
        row=rows.get((key,member),{})
        for state in states:
            unit={'target':key,'candidate_id':member,'required_state':state,'sample_ids':[],'asset_ids':[]}
            for aid in row.get('asset_ids',[]):
                asset=assets.get(aid,{});sample=samples.get(asset.get('sample_id'),{})
                sid=sample.get('sample_id')
                if sid not in row.get('sample_ids',[]) or not _eligible(sample,state,member,request):continue
                if reviews.get(sid,{}).get('sufficient') is not True:continue
                if not sample_capture_sufficient(sample):continue
                nodes=[n for n in sample.get('snapshot',{}).get('targets',{}).get(key,[]) if n.get('candidate_id')==member]
                if len(nodes)!=1 or nodes[0].get('status')!='CAPTURED':continue
                if request.get('partition',{}).get('mode')=='per_source_choice':
                    choice=request['partition']['detail']['source_choice']
                    if nodes[0].get('control',{}).get('selected_text')!=choice:continue
                if image_covers_member(asset,sample,key,nodes[0]):
                    unit['sample_ids'].append(sid);unit['asset_ids'].append(aid)
            unit['sample_ids']=sorted(set(unit['sample_ids']));unit['asset_ids']=sorted(set(unit['asset_ids']))
            unit['status']='COVERED' if unit['sample_ids'] else 'UNRESOLVED'
            report['units'].append(unit);supports[(key,member,state)]=set(unit['sample_ids'])
            if unit['status']!='COVERED':report['gaps'].append({'type':'MANDATORY_MEMBER_STATE_GAP',**unit})
    policy=coverage_policy if coverage_policy is not None else request.get('coverage_policy')
    prop=request.get('partition',{}).get('judge_property')
    joint_sets=[]
    if policy is not None:
        if set(policy)-{'same_view_target_sets'}:report['gaps'].append({'type':'UNSUPPORTED_COVERAGE_POLICY'})
        for keys in policy.get('same_view_target_sets',[]):
            if not keys or not set(keys)<=set(request['resolution']):report['gaps'].append({'type':'INVALID_RELATION_SCOPE'});continue
            joint_sets.append({pair for pair in expected if pair[0] in keys})
    elif prop in JOINT_PROPERTIES:joint_sets=[expected]
    elif prop=='per_card_perceived_membership':
        parents=request['resolution'].get('cards',{}).get('members',[])
        for parent in parents:
            group={('cards',parent['candidate_id'])}
            for key,target in request['resolution'].items():
                if key=='cards':continue
                children=[m for m in target['members'] if m.get('parent_member_id')==parent['candidate_id']]
                if not children:report['gaps'].append({'type':'MISSING_RELATION_CHILD','target':key,'parent_member_id':parent['candidate_id']})
                group.update((key,m['candidate_id']) for m in children)
            joint_sets.append(group)
    elif len(request['resolution'])>1:
        report['gaps'].append({'type':'UNDECLARED_RELATION_CONTEXT_POLICY','property':prop})
    for group in joint_sets:
        for state in states:
            shared=set.intersection(*(supports.get((k,m,state),set()) for k,m in group)) if group else set()
            joint_assets=[]
            for sid in shared:
                sample=samples[sid]
                cited={aid for k,m in group for aid in rows.get((k,m),{}).get('asset_ids',[])}
                for aid in cited:
                    asset=assets.get(aid,{})
                    if asset.get('sample_id')!=sid:continue
                    complete=True
                    for key,member in group:
                        node=next(n for n in sample['snapshot']['targets'][key] if n['candidate_id']==member)
                        if asset.get('kind')=='target_context':
                            box=asset.get('pixel_box_viewport',[])
                            bounds={'x':box[0],'y':box[1],'width':box[2]-box[0],'height':box[3]-box[1]} if len(box)==4 else {}
                            covered=_box_inside(node.get('box_viewport',{}),bounds)
                        else:covered=image_covers_member(asset,sample,key,node)
                        complete=complete and covered
                    if complete:joint_assets.append(aid)
            unit={'type':'RELATION_CONTEXT','members':[{'target':k,'candidate_id':m} for k,m in sorted(group)],
                  'required_state':state,'asset_ids':sorted(set(joint_assets)),'status':'COVERED' if joint_assets else 'UNRESOLVED'}
            report['units'].append(unit)
            if not joint_assets:report['gaps'].append({**unit,'type':'MANDATORY_RELATION_CONTEXT_GAP'})
    # A false sample review is redundant only after complete mandatory coverage
    # was independently established in other sufficient reviewed views.
    if not report['gaps']:
        report['optional_review_ids']=_optional_review_ids(reviews,samples,states)
    return report


def _is_optional_gap(gap,reviews,ids):
    if not isinstance(gap,dict) or gap.get('sample_id') not in ids:return False
    review=reviews[gap['sample_id']]
    return gap.get('sufficient') is False and gap.get('reason')==review.get('reason') and set(gap.get('asset_ids',[]))==set(review.get('asset_ids',[]))


def revalidate_optional_views(answer,request,coverage_policy=None):
    """No API call. Return a derived answer; preserve every original input byte."""
    result=copy.deepcopy(answer);result['raw_verdict']=answer.get('verdict')
    # API-provided annotations are untrusted; only this computation can classify
    # a false supplemental review as nonblocking.
    for review in result.get('sample_reviews',[]):
        review.pop('non_blocking',None);review.pop('coverage_assessment',None)
    report=coverage_assessment(answer,request,coverage_policy)
    reviews={r.get('sample_id'):r for r in answer.get('sample_reviews',[])}
    optional=set(report['optional_review_ids'])
    other_gaps=[g for g in answer.get('independent_unresolved',[]) if not _is_optional_gap(g,reviews,optional)]
    blocking_reviews=[r for r in answer.get('sample_reviews',[]) if not r.get('sufficient') and r['sample_id'] not in optional]
    eligible=(answer.get('verdict') in {'PASS','FAIL','UNRESOLVED'} and bool(answer.get('member_results'))
              and all(r.get('verdict') in {'PASS','FAIL'} for r in answer['member_results'])
              and bool(optional) and not report['gaps'] and not other_gaps and not blocking_reviews)
    status='REAGGREGATED_OPTIONAL_VIEW_ONLY' if eligible and answer['verdict']=='UNRESOLVED' else 'VALIDATED_UNION_COVERAGE' if eligible else 'UNCHANGED'
    if eligible:
        result['verdict']='FAIL' if any(r['verdict']=='FAIL' for r in answer['member_results']) else 'PASS'
        result['independent_unresolved']=[]
        for review in result['sample_reviews']:
            if review['sample_id'] in optional:
                review['coverage_assessment']={'blocking':False,'basis':'Other sufficiently reviewed views cover every declared mandatory member/state and relation context.'}
    if 'role_contract' in request and report['gaps']:
        # Context insufficiency is an evaluator gap, never a context FAIL or a
        # reason to erase a separately confirmed subject FAIL.
        gaps=result.get('independent_unresolved',[])+report['gaps']
        result['independent_unresolved']=list({fingerprint(g):g for g in gaps}.values())
        if result.get('verdict')=='PASS':result['verdict']='UNRESOLVED'
        status='RETAINED_MANDATORY_ROLE_GAPS'
    result['revalidation']={'contract_version':VERSION,'status':status,'raw_answer_sha256':fingerprint(answer),
        'request_sha256':fingerprint(request),'basis':report,
        'boundary':'Only redundant supplemental-view aggregation is corrected; original member judgments and source criterion are unchanged.'}
    return result


def derive_file(answer_path,request_path,out,coverage_policy=None):
    out=new_directory(out)
    answer,request=read(answer_path),read(request_path)
    result=revalidate_optional_views(answer,request,coverage_policy)
    write(out/'provenance.json',{'raw_answer_path':str(Path(answer_path).resolve()),'raw_answer_sha256':sha(answer_path),
        'request_path':str(Path(request_path).resolve()),'request_sha256':sha(request_path),'api_calls':0,'originals_modified':False})
    write(out/'derived_result.json',result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--answer',type=Path,required=True);parser.add_argument('--request',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();result=derive_file(args.answer,args.request,args.out)
    print(result['raw_verdict'],'->',result['verdict'],result['revalidation']['status'])
