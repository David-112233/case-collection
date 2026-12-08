"""Declared member/state partitioning without changing Evidence semantics.

This module never splits natural-language conditions or selects favorable data.
All applicable members and states are verified before any API call. Unavailable
coverage raises ValueError so the caller must preserve an UNRESOLVED result.
"""
from __future__ import annotations

import copy
from collections import defaultdict
from .sample_sufficiency import sample_capture_sufficient


def _members(envelope):
    return {(key,m['candidate_id']) for key,t in envelope['resolution'].items() for m in t['members']}


def _property(condition):
    values={a.get('capture_recipe',{}).get('property') for a in condition.get('atoms',[]) if a.get('predicate')=='api_judge'}-{None}
    if not values and condition.get('judge',{}).get('property'):
        values={condition['judge']['property']}
    if len(values)!=1:
        raise ValueError('EVAL-JUDGE-PARTITION: one explicit Judge property is required')
    return next(iter(values))


def _relation_inventory(envelope, condition):
    """Certify every actual parent/child association before making any part."""
    role=envelope.get('role_contract',{})
    parent=role.get('parent_target')
    children=role.get('required_context_targets',[])
    if (role.get('contract_version')!='judge-target-roles/1.0'
            or role.get('evaluation_unit')!='per_subject'
            or role.get('context_association')!='parent_member_id'
            or role.get('subject_targets')!=[parent] or set(envelope['resolution'])!={parent}
            or not children or len(children)!=len(set(children))
            or role.get('required_states')!=condition['required_states']
            or role.get('source_condition')!=envelope['criterion']['source_condition']):
        raise ValueError('EVAL-JUDGE-PARTITION: per-subject relation requires an exact parent/child role contract')
    subject=envelope['resolution'][parent]
    if subject.get('status')!='RESOLVED' or not subject.get('scope_complete'):
        raise ValueError('EVAL-JUDGE-PARTITION: parent scope unresolved')
    parents=[m['candidate_id'] for m in subject['members']]
    if not parents or len(parents)!=len(set(parents)):
        raise ValueError('EVAL-JUDGE-PARTITION: empty or duplicate parent identity')
    context=envelope.get('context_resolution',{})
    if not set(children)<=set(context) or not set(context)<=set(condition['context_targets'])-{parent}:
        raise ValueError('EVAL-JUDGE-PARTITION: missing or unknown context class')
    ownership={};rows=[];groups={p:{key:[] for key in children} for p in parents}
    candidate_owners={}
    for key in children:
        target=context[key]
        if target.get('status')!='RESOLVED' or not target.get('scope_complete'):
            raise ValueError('EVAL-JUDGE-PARTITION: mandatory child scope unresolved')
        for member in target['members']:
            candidate=member['candidate_id'];owner=member.get('parent_member_id');pair=(key,candidate)
            if pair in ownership:
                raise ValueError('EVAL-JUDGE-PARTITION: duplicate child identity')
            if owner not in groups or candidate in candidate_owners and candidate_owners[candidate]!=owner:
                raise ValueError('EVAL-JUDGE-PARTITION: unknown or conflicting child owner')
            ownership[pair]=owner;candidate_owners[candidate]=owner
            rows.append({'target':key,'candidate_id':candidate,'parent_member_id':owner})
            groups[owner][key].append(copy.deepcopy(member))
    if any(not members for child_groups in groups.values() for members in child_groups.values()):
        raise ValueError('EVAL-JUDGE-PARTITION: parent lacks a mandatory child class')
    for sample in envelope['samples']:
        for key in [parent]+children:
            nodes=sample['snapshot']['targets'].get(key,[])
            ids=[node['candidate_id'] for node in nodes]
            if len(ids)!=len(set(ids)):
                raise ValueError('EVAL-JUDGE-PARTITION: duplicate sampled relationship object')
            for node in nodes:
                candidate=node['candidate_id']
                if key==parent:
                    if candidate not in groups:raise ValueError('EVAL-JUDGE-PARTITION: sampled parent is outside the declared scope')
                elif (key,candidate) not in ownership or node.get('parent_member_id')!=ownership[(key,candidate)]:
                    raise ValueError('EVAL-JUDGE-PARTITION: sampled child is unknown or has conflicting ownership')
    audit={'parent_target':parent,'subject_member_ids':parents,'required_context_targets':list(children),
           'mandatory_context_members':rows,
           'excluded_auxiliary_context_targets':sorted(set(context)-set(children)),
           'status':'COMPLETE_DECLARED_PARENT_ASSOCIATION'}
    return parent,groups,audit


def _relation_parts(envelope, condition):
    parent,groups,audit=_relation_inventory(envelope,condition)
    known_pairs={(r['target'],r['candidate_id']) for r in audit['mandatory_context_members']}
    known_ids={m for _,m in known_pairs}|set(groups)
    auxiliary=set(audit['excluded_auxiliary_context_targets'])
    parts=[]
    for index,(candidate,children) in enumerate(groups.items()):
        scoped=copy.deepcopy(envelope)
        child_pairs={(key,m['candidate_id']) for key,rows in children.items() for m in rows}
        own_ids={m for _,m in child_pairs}|{candidate}
        scoped['context_resolution']={key:{**copy.deepcopy(envelope['context_resolution'][key]),'members':members}
                                       for key,members in children.items()}
        assets=[];excluded=[]
        for asset in scoped['assets']:
            if asset['kind'] in {'viewport','document_context'} or asset.get('candidate_id') in own_ids:
                assets.append(asset)
            else:
                if (asset.get('candidate_id') not in known_ids
                        and not set(asset.get('logical_targets',[])).intersection(auxiliary)):
                    raise ValueError('EVAL-JUDGE-PARTITION: image references an unknown relation object')
                excluded.append(asset['asset_id'])
        scoped['assets']=assets;asset_ids={a['asset_id'] for a in assets}
        for sample in scoped['samples']:
            observed=sample['snapshot']['targets']
            sample['snapshot']['targets']={parent:[n for n in observed.get(parent,[]) if n['candidate_id']==candidate],
                **{key:[n for n in observed.get(key,[]) if (key,n['candidate_id']) in child_pairs] for key in children}}
            sample['asset_ids']=[aid for aid in sample['asset_ids'] if aid in asset_ids]
        detail={'parent_target':parent,'parent_member_id':candidate,
                'excluded_other_context_asset_ids':excluded}
        part=_build(scoped,scoped['samples'],scoped['assets'],{(parent,candidate)},
                    f'relation-{index:03d}','per_subject_relation',set(children),detail)
        part['partition']['relationship_scope']=copy.deepcopy(audit)
        parts.append(part)
    return parts


def _verify_relation_parts(envelope, parts):
    role=envelope['role_contract'];parent=role['parent_target'];keys=role['required_context_targets']
    expected={(key,m['candidate_id']):m['parent_member_id']
              for key in keys for m in envelope['context_resolution'][key]['members']}
    seen={};samples={s['sample_id'] for s in envelope['samples']}
    for part in parts:
        detail=part['partition']['detail'];owner=detail.get('parent_member_id')
        if (part['partition']['mode']!='per_subject_relation' or part.get('role_contract')!=role
                or detail.get('parent_target')!=parent or _members(part)!={(parent,owner)}
                or set(part.get('context_resolution',{}))!=set(keys)
                or {s['sample_id'] for s in part['samples']}!=samples):
            raise ValueError('partition relationship scope or declared views changed before merging')
        for key,target in part['context_resolution'].items():
            if not target['members']:raise ValueError('partition relationship lost a mandatory child class')
            for member in target['members']:
                pair=(key,member['candidate_id'])
                if pair in seen or expected.get(pair)!=owner or member.get('parent_member_id')!=owner:
                    raise ValueError('partition relationship lost, duplicated or crossed a mandatory child')
                seen[pair]=owner
        scope=part['partition'].get('relationship_scope',{})
        declared={(r['target'],r['candidate_id']):r['parent_member_id'] for r in scope.get('mandatory_context_members',[])}
        if declared!=expected or len(declared)!=len(scope.get('mandatory_context_members',[])):
            raise ValueError('partition relationship global coverage audit changed')
    if seen!=expected:raise ValueError('partition relationship omitted a mandatory child')


def _build(envelope, samples, assets, selected, identifier, mode, context_keys, detail=None, blocked_reason=None):
    if not selected or not samples and not blocked_reason:
        raise ValueError('EVAL-JUDGE-PARTITION: empty member or state partition')
    part=copy.deepcopy(envelope)
    part['source_condition']=envelope['criterion']['source_condition']
    part['resolution']={}
    for key,target in envelope['resolution'].items():
        keep=[m for m in target['members'] if (key,m['candidate_id']) in selected]
        if keep:
            part['resolution'][key]={**copy.deepcopy(target),'members':copy.deepcopy(keep)}
    if _members(part)!=selected:
        raise ValueError('EVAL-JUDGE-PARTITION: invented member identity')
    chosen_ids={identifier for _,identifier in selected}
    sample_ids=[s['sample_id'] for s in samples]
    if len(sample_ids)!=len(set(sample_ids)):
        raise ValueError('EVAL-JUDGE-PARTITION: duplicated sample')
    asset_map={a['asset_id']:a for a in assets}
    part['samples']=copy.deepcopy(samples)
    used=set()
    for sample in part['samples']:
        observed=sample['snapshot']['targets']
        retained={}
        for key,nodes in observed.items():
            if key in envelope['resolution']:
                retained[key]=[n for n in nodes if (key,n['candidate_id']) in selected]
            elif key in context_keys:
                retained[key]=nodes
        sample['snapshot']['targets']=retained
        kept=[]
        for aid in sample['asset_ids']:
            a=asset_map.get(aid)
            if not a or a.get('sample_id')!=sample['sample_id']:
                raise ValueError('EVAL-JUDGE-PARTITION: missing or mismatched image')
            if a['kind'] in {'viewport','document_context','popup_closed_comparator'} or a.get('candidate_id') in chosen_ids or set(a.get('logical_targets',[])).intersection(context_keys):
                kept.append(aid);used.add(aid)
        sample['asset_ids']=kept
        if not kept:
            raise ValueError('EVAL-JUDGE-PARTITION: required sample has no contextual image')
    part['assets']=[copy.deepcopy(a) for a in assets if a['asset_id'] in used]
    part['partition']={'contract_version':'judge-partition/1.0','partition_id':identifier,'mode':mode,
        'members':[{'target':k,'candidate_id':m} for k,m in sorted(selected)],
        'sample_ids':sample_ids,'detail':detail or {},
        'boundary':'Same complete source condition and expected values; only declared applicable members/states are assigned to this request.'}
    if mode=='per_source_choice':
        choice=detail['source_choice']
        part['capture_gaps']=[g for g in part.get('capture_gaps',[]) if
            (g.get('source_choice') in (None,choice)) and (not g.get('sample_id') or g['sample_id'] in sample_ids)]
        if blocked_reason:
            part['capture_gaps'].append({'reason':blocked_reason,'source_choice':choice,'branch_id':choice})
            part['partition']['missing_state_gaps']=[{'type':'MISSING_SOURCE_CHOICE_STATE',
                'target':key,'candidate_id':member,'branch_id':choice,'reason':'Required closed selected state was not acquired.'}
                for key,member in sorted(selected)]
        # A claimed choice label is not enough: require the captured native
        # control to actually be in that selected state, without changing it.
        for sample in part['samples']:
            for key,member in selected:
                nodes=[n for n in sample['snapshot']['targets'].get(key,[]) if n['candidate_id']==member]
                if len(nodes)!=1 or nodes[0].get('control',{}).get('selected_text')!=choice:
                    part['capture_gaps'].append({'reason':'SOURCE_CHOICE_STATE_NOT_CONFIRMED','source_choice':choice,'sample_id':sample['sample_id']})
    # The original handoff may not include context appended by the partitioner
    # (e.g. C1's left phase). Validate each newly selected observation as well.
    part.setdefault('capture_gaps',[])
    for sample in part['samples']:
        if not sample_capture_sufficient(sample):
            part['capture_gaps'].append({'reason':'PARTITION_SAMPLE_ACQUISITION_GAP','sample_id':sample['sample_id']})
        for key,member in selected:
            nodes=[n for n in sample['snapshot']['targets'].get(key,[]) if n['candidate_id']==member]
            if len(nodes)!=1 or nodes[0].get('status')!='CAPTURED':
                part['capture_gaps'].append({'reason':'PARTITION_MEMBER_OBSERVATION_GAP','target':key,'candidate_id':member,'sample_id':sample['sample_id']})
    if any(t.get('status')!='RESOLVED' or not t.get('scope_complete') for t in part['resolution'].values()):
        part['capture_gaps'].append({'reason':'EVAL-ASSIGN-FAIL'})
    if part['capture_gaps']:
        part['invoke_status']='BLOCKED_INCOMPLETE_EVIDENCE'
    elif mode=='per_source_choice':
        part['invoke_status']='READY_FOR_SUFFICIENCY_VALIDATION'
    return part


def partition(envelope, condition, packet, partition_plan):
    """Return independently Judgeable envelopes; raises on incomplete coverage.

    condition is an acquisition_plan condition. Packet is the validated complete
    acquisition packet, used to recover full hover-cycle context and group IDs.
    """
    if envelope['evidence_id']!=condition['evidence_id'] or envelope.get('case_id')!=packet.get('case_id'):
        raise ValueError('EVAL-JUDGE-PARTITION: condition/case mismatch')
    if envelope['subject']!=packet['subject']:
        raise ValueError('EVAL-JUDGE-PARTITION: subject mismatch')
    if partition_plan.get('contract_version')!='judge-partition-plan/1.0' or partition_plan.get('case_id')!=packet['case_id']:
        raise ValueError('EVAL-JUDGE-PARTITION: invalid plan identity')
    envelope=copy.deepcopy(envelope)
    envelope['required_states']=list(condition['required_states'])
    prop=_property(condition)
    declaration=partition_plan.get('evidence',{}).get(envelope['evidence_id'],partition_plan.get('properties',{}).get(prop))
    if declaration is None:
        part=_build(envelope,envelope['samples'],envelope['assets'],_members(envelope),'whole','unpartitioned',set(condition.get('context_targets',[]))-set(envelope['resolution']))
        part['partition']['judge_property']=prop
        return [part]
    if envelope['evidence_id'] not in declaration.get('evidence_ids',[]):
        raise ValueError('EVAL-JUDGE-PARTITION: undeclared Evidence/property pairing')
    original=_members(envelope)
    if not original:
        raise ValueError('EVAL-JUDGE-PARTITION: empty original scope')
    mode=declaration['mode'];parts=[];required_samples=set();excluded_samples=[]
    contexts=set(condition.get('context_targets',[]))-set(envelope['resolution'])
    if mode=='per_hover_member':
        cycles=declaration.get('cycle_states_by_target')
        if cycles is not None and (set(cycles)!=set(envelope['resolution'])
                or declaration.get('independent_target_cycles') is not True
                or any(len(v)!=3 or len(set(v))!=3 for v in cycles.values())
                or not set(condition['required_states'])<=set().union(*(set(v) for v in cycles.values()))):
            raise ValueError('EVAL-JUDGE-PARTITION: incomplete independent target cycle declaration')
        states=set(declaration.get('cycle_states',[]))
        if cycles is None and len(states)!=3:
            raise ValueError('EVAL-JUDGE-PARTITION: full hover cycle declaration required')
        for index,member in enumerate(sorted(original)):
            key,candidate=member
            if cycles is not None:states=set(cycles[key])
            samples=[s for s in packet['samples'] if s.get('iteration',{}).get('member_id')==candidate and states.intersection(s['state_templates'])]
            if any(s.get('iteration',{}).get('cycle_id')!=candidate for s in samples):
                raise ValueError('EVAL-JUDGE-PARTITION: crossed hover member cycle')
            if any(len(states.intersection(s['state_templates']))!=1 for s in samples):
                raise ValueError('EVAL-JUDGE-PARTITION: one frame cannot establish multiple hover phases')
            if any(not any(state in s['state_templates'] for s in samples) for state in states):
                raise ValueError('EVAL-JUDGE-PARTITION: missing before/entered/left phase')
            required_samples.update(s['sample_id'] for s in samples)
            detail={'candidate_id':candidate,'cycle_states':sorted(states)}
            if cycles is not None:
                detail.update(target=key,original_required_states=list(condition['required_states']),cycle_states_by_target=cycles,independent_target_cycles=True)
            part=_build(envelope,samples,packet['assets'],{member},f'hover-{index:03d}',mode,contexts,detail)
            if cycles is not None:part['required_states']=sorted(states.intersection(condition['required_states']))
            parts.append(part)
    elif mode=='per_source_choice':
        state=declaration['state'];scenario=declaration['scenario']
        choices=partition_plan['source_choices'][scenario]
        if not choices or len(choices)!=len(set(choices)):
            raise ValueError('EVAL-JUDGE-PARTITION: missing or duplicated frozen source choices')
        records=[s for s in envelope['samples'] if state in s['state_templates']]
        observed={s.get('iteration',{}).get('source_choice') for s in records}
        if observed-set(choices):
            raise ValueError('EVAL-JUDGE-PARTITION: unexpected source choice')
        # Optional per-Evidence split: each Evidence owns exactly one frozen
        # choice; sibling choices' samples are excluded, never re-judged.
        owned=declaration.get('choice_by_evidence')
        if owned is not None:
            if sorted(owned.values())!=sorted(choices) or set(owned)!=set(declaration['evidence_ids']):
                raise ValueError('EVAL-JUDGE-PARTITION: choice_by_evidence must own every frozen choice once')
            mine=owned[envelope['evidence_id']]
            excluded_samples.extend({'sample_id':s['sample_id'],'reason':'Frozen source choice owned by a sibling Evidence.'}
                                    for s in records if s.get('iteration',{}).get('source_choice')!=mine)
        for index,choice in enumerate(choices):
            if owned is not None and choice!=owned[envelope['evidence_id']]:
                continue
            samples=[s for s in records if s.get('iteration',{}).get('source_choice')==choice]
            required_samples.update(s['sample_id'] for s in samples)
            parts.append(_build(envelope,samples,envelope['assets'],original,f'choice-{index:03d}',mode,contexts,{'source_choice':choice,'branch_id':choice,'state':state},blocked_reason='MISSING_SOURCE_CHOICE' if not samples else None))
    elif mode=='per_declared_states':
        if envelope.get('role_contract'):
            raise ValueError('EVAL-JUDGE-PARTITION: state partition does not support a cross-state role contract')
        groups=declaration.get('state_groups',[])
        expected_states=set(condition['required_states'])
        declared_states=[state for group in groups for state in group.get('states',[])]
        if (not groups or len(declared_states)!=len(set(declared_states))
                or set(declared_states)!=expected_states):
            raise ValueError('EVAL-JUDGE-PARTITION: state groups must partition every required state exactly once')
        seen_samples=set()
        for index,group in enumerate(groups):
            states=set(group['states'])
            records=[s for s in envelope['samples'] if states.intersection(s['state_templates'])]
            if not records or any(not any(state in s['state_templates'] for s in records) for state in states):
                raise ValueError('EVAL-JUDGE-PARTITION: declared state has no actual observation')
            ids={s['sample_id'] for s in records}
            if seen_samples.intersection(ids):
                raise ValueError('EVAL-JUDGE-PARTITION: sample crosses declared state groups')
            seen_samples.update(ids);required_samples.update(ids)
            part=_build(envelope,records,envelope['assets'],original,
                group.get('id',f'states-{index:03d}'),mode,contexts,{'states':sorted(states)})
            part['required_states']=sorted(states)
            parts.append(part)
    elif mode=='per_subject_relation':
        parts=_relation_parts(envelope,condition)
        required_samples.update(s['sample_id'] for s in envelope['samples'])
    elif mode=='declared_control_groups':
        claimed=set()
        resolution=packet['resolution']['targets']
        for group in declaration['groups']:
            ids=set()
            for key in group.get('members_from',[]):
                if resolution.get(key,{}).get('status')!='RESOLVED' or not resolution[key].get('scope_complete'):
                    raise ValueError('EVAL-JUDGE-PARTITION: option group identity unresolved')
                ids.update(m['candidate_id'] for m in resolution[key]['members'])
            if group['membership']=='intersection':selected={(k,m) for k,m in original if m in ids}
            elif group['membership']=='complement':selected={(k,m) for k,m in original if m not in ids}
            else:raise ValueError('EVAL-JUDGE-PARTITION: unsupported declared membership')
            if claimed.intersection(selected):raise ValueError('EVAL-JUDGE-PARTITION: overlapping declared control groups')
            claimed.update(selected)
            records=[s for s in envelope['samples'] if group['state'] in s['state_templates']]
            if group.get('visible_static_views_only'):
                retained=[]
                for s in records:
                    visible=any(n.get('intersects_viewport') and (k,n['candidate_id']) in selected for k,nodes in s['snapshot']['targets'].items() for n in nodes)
                    if visible:retained.append(s)
                    else:excluded_samples.append({'sample_id':s['sample_id'],'reason':'Declared static group has no member visible in this supplemental viewport.'})
                records=retained
                for key,member in selected:
                    if not any(n.get('intersects_viewport') for s in records for n in s['snapshot']['targets'].get(key,[]) if n['candidate_id']==member):
                        raise ValueError('EVAL-JUDGE-PARTITION: static text member lacks a visible view')
            if group.get('all_actual_options'):
                expected_indices=set(range(len(selected)))
                if {s.get('iteration',{}).get('actual_option_index') for s in records}!=expected_indices:
                    raise ValueError('EVAL-JUDGE-PARTITION: missing actual option view')
            required_samples.update(s['sample_id'] for s in records)
            parts.append(_build(envelope,records,envelope['assets'],selected,group['id'],mode,contexts,{'state':group['state']}))
        if claimed!=original:raise ValueError('EVAL-JUDGE-PARTITION: missing original control member')
    else:
        raise ValueError('EVAL-JUDGE-PARTITION: unsupported mode '+str(mode))
    covered_members=set().union(*(_members(p) for p in parts))
    covered_samples={s['sample_id'] for p in parts for s in p['samples']}
    original_samples={s['sample_id'] for s in envelope['samples']}
    exclusions={x['sample_id'] for x in excluded_samples}
    if covered_members!=original or covered_samples!=required_samples or original_samples-covered_samples-exclusions:
        raise ValueError('EVAL-JUDGE-PARTITION: incomplete member/state coverage')
    audit={'original_member_count':len(original),'original_sample_ids':sorted(original_samples),
           'covered_sample_ids':sorted(covered_samples),'excluded_context_samples':excluded_samples,
           'partition_ids':[p['partition']['partition_id'] for p in parts],
           'status':'COMPLETE_DECLARED_PARTITION'}
    if mode=='per_declared_states':
        audit['original_required_states']=list(condition['required_states'])
        audit['state_assignments']={p['partition']['partition_id']:list(p['required_states']) for p in parts}
    for p in parts:
        p['partition']['coverage']=copy.deepcopy(audit)
        p['partition']['judge_property']=prop
    return parts


def _combine(states):
    return 'FAIL' if 'FAIL' in states else 'UNRESOLVED' if not states or 'UNRESOLVED' in states else 'PASS'


def _validated_observed_fact(row, part):
    """Allow only a same-member, same-cycle causal fact from the declared route.

    Answer validation remains the primary boundary; this additional merge check
    prevents an otherwise valid neighboring partition from supplying the fact.
    """
    fact=row.get('observed_fact')
    if fact is None:return None
    declaration=part['partition']
    member=row.get('candidate_id')
    if (not isinstance(fact,dict) or declaration.get('mode')!='per_hover_member'
            or declaration.get('judge_property')!='hover_triggers_border_change'
            or len(_members(part))!=1 or (row.get('target'),member) not in _members(part)
            or fact.get('type')!='NO_HOVER_FEEDBACK' or row.get('verdict')!='FAIL'
            or fact.get('candidate_id')!=member or fact.get('cycle_id')!=member):
        raise ValueError('partition causal fact is not authorized for this member and property')
    samples={s['sample_id']:s for s in part['samples']}
    for field,state in (('before_sample_id','hover_before[*]'),('entered_sample_id','hover_entered_stable[*]')):
        sid=fact.get(field);sample=samples.get(sid,{})
        if (sid not in row.get('sample_ids',[]) or state not in sample.get('state_templates',[])
                or sample.get('iteration',{}).get('member_id')!=member
                or sample.get('iteration',{}).get('cycle_id')!=member
                or sample.get('capture_status')!='CAPTURED'
                or sample.get('stability',{}).get('status')!='PASS'):
            raise ValueError('partition causal fact cites another member, cycle or invalid state')
    return copy.deepcopy(fact)


def _merge_light_answers(envelope, parts, answers):
    """Merge only size-limit shards; no legacy citation/coverage revalidation."""
    from .api_judge import LIGHT_PROTOCOL, light_member_roster
    protocol=envelope.get('judge_protocol',LIGHT_PROTOCOL)
    if not parts or len(parts)!=len(answers):
        raise ValueError('light partition answer count mismatch')
    members=defaultdict(list); gaps=[]; accounted=set(); unspecified=False
    for index,(part,answer) in enumerate(zip(parts,answers)):
        if part.get('evidence_id')!=envelope['evidence_id'] or answer.get('evidence_id')!=envelope['evidence_id']:
            raise ValueError('light partition Evidence mismatch')
        if part.get('criterion')!=envelope.get('criterion') or part.get('subject')!=envelope.get('subject'):
            raise ValueError('light partition changed frozen criterion/subject')
        roster=light_member_roster(part)
        expected={(m.get('target'),m['candidate_id']) for m in roster}
        accounted.update(expected)
        rows=copy.deepcopy(answer.get('member_results',[]))
        no_failure_identity=(protocol in {'light-judge/1.1','light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'} and answer.get('verdict')=='FAIL'
                             and answer.get('failure_members_unspecified') is True)
        unspecified=unspecified or no_failure_identity
        if not rows and answer.get('verdict')=='UNRESOLVED':
            rows=[{'target':m.get('target'),'candidate_id':m['candidate_id'],'member_id':m['member_id'],
                   'verdict':'UNRESOLVED','reason':answer['reason'],'sample_ids':[],'asset_ids':[],
                   'judge_protocol':protocol} for m in roster]
        actual={(r.get('target'),r.get('candidate_id')) for r in rows}
        if ((no_failure_identity and (not actual<=expected or len(rows)!=len(actual)))
                or (not no_failure_identity and (actual!=expected or len(rows)!=len(expected)))):
            raise ValueError('light partition lost member identities')
        for row in rows:
            row.update(judge_protocol=protocol)
            members[(row.get('target'),row['candidate_id'])].append(row)
        gaps.extend(copy.deepcopy(answer.get('independent_unresolved',[])))
        if answer.get('verdict')=='UNRESOLVED' and not answer.get('independent_unresolved'):
            gaps.append({'reason':answer.get('reason','Judge unavailable'), 'partition_index':index})
    original={(m.get('target'),m['candidate_id']) for m in light_member_roster(envelope)}
    if (accounted if protocol in {'light-judge/1.1','light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'} else set(members))!=original:
        raise ValueError('light merge lost original members')
    merged=[]
    for (target,candidate),rows in members.items():
        state=_combine([r['verdict'] for r in rows])
        row={**rows[0], 'verdict':state,
             'reason':' / '.join(dict.fromkeys(r['reason'] for r in rows)), 'sample_ids':[], 'asset_ids':[]}
        if len(rows)>1:row['partition_results']=rows
        merged.append(row)
    verdict=_combine([a['verdict'] for a in answers]+[r['verdict'] for r in merged]+(['UNRESOLVED'] if gaps else []))
    result={'evidence_id':envelope['evidence_id'], 'verdict':verdict,
            'raw_verdict':_combine([a.get('raw_verdict',a['verdict']) for a in answers]),
            'reason':' / '.join(dict.fromkeys(a['reason'] for a in answers)),
            'member_results':merged,'sample_reviews':[], 'independent_unresolved':gaps,
            'failed_members':[r.get('member_id',r['candidate_id']) for r in merged if r['verdict']=='FAIL'],
            'unresolved_members':[r.get('member_id',r['candidate_id']) for r in merged if r['verdict']=='UNRESOLVED'],
            'partition_results':copy.deepcopy(answers), 'partition_count':len(parts), 'judge_protocol':protocol}
    if protocol in {'light-judge/1.1','light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'}:
        result['failure_members_unspecified']=unspecified
        result['unresolved_members']=list(dict.fromkeys(result['unresolved_members']+
            [g['member_id'] for g in gaps if isinstance(g,dict) and g.get('member_id')]))
        if protocol in {'light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'}:
            result['failed_members']=list(dict.fromkeys(result['failed_members']))
    return result


def merge_answers(envelope, parts, answers):
    """Merge already validated partition answers, retaining every independent gap.

    A transport failure with empty member_results is expanded to the responsible
    members as UNRESOLVED. Do not revalidate the merged answer against the old
    unpartitioned sample list: hover parts deliberately include full-cycle context.
    """
    if envelope.get('judge_protocol') in {'light-judge/1.0','light-judge/1.1','light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'}:
        return _merge_light_answers(envelope,parts,answers)
    if not parts or len(parts)!=len(answers):raise ValueError('partition answer count mismatch')
    if len({p['partition']['partition_id'] for p in parts})!=len(parts):raise ValueError('duplicate partition identity')
    from .judge_revalidation import _declared_states
    for part in parts:
        if part['partition']['mode']=='per_declared_states' or part['partition'].get('detail',{}).get('cycle_states_by_target'):
            _declared_states(part)
    if any(p.get('evidence_id')!=envelope['evidence_id'] or p.get('subject')!=envelope.get('subject') or
           p.get('criterion')!=envelope.get('criterion') for p in parts):
        raise ValueError('partition condition or subject changed before merging')
    if parts[0]['partition']['mode']=='unpartitioned':
        if len(parts)!=1 or {s['sample_id'] for s in parts[0]['samples']}!={s['sample_id'] for s in envelope['samples']}:
            raise ValueError('unpartitioned answer lost required samples')
    else:
        coverage=parts[0]['partition'].get('coverage',{})
        actual_partitions={p['partition']['partition_id'] for p in parts}
        actual_samples={s['sample_id'] for p in parts for s in p['samples']}
        if (any(p['partition'].get('coverage')!=coverage for p in parts)
                or set(coverage.get('partition_ids',[]))!=actual_partitions
                or set(coverage.get('covered_sample_ids',[]))!=actual_samples
                or set(coverage.get('original_sample_ids',[]))!={s['sample_id'] for s in envelope['samples']}):
            raise ValueError('partition merge lost or changed declared member/state coverage')
    if any(p['partition']['mode']=='per_subject_relation' for p in parts):
        _verify_relation_parts(envelope,parts)
    members=defaultdict(list);reviews=defaultdict(list);gaps=[]
    for part,answer in zip(parts,answers):
        pid=part['partition']['partition_id']
        from .judge_revalidation import revalidate_optional_views
        # Recompute from this partition; never trust an API's non_blocking flag.
        answer=revalidate_optional_views(answer,part)
        missing_state_gaps=part['partition'].get('missing_state_gaps',[])
        if answer.get('evidence_id')!=envelope['evidence_id']:
            raise ValueError('partition answer Evidence mismatch')
        expected=_members(part)
        rows=answer.get('member_results',[])
        if not rows and answer.get('verdict')=='UNRESOLVED':
            rows=[{'target':k,'candidate_id':m,'verdict':'UNRESOLVED','reason':answer.get('reason','API unavailable'),'sample_ids':[],'asset_ids':[]} for k,m in sorted(expected)]
        if {(r['target'],r['candidate_id']) for r in rows}!=expected or len(rows)!=len(expected):
            raise ValueError('partition answer omitted or duplicated members')
        for row in rows:
            _validated_observed_fact(row,part)
            branch=part['partition'].get('detail',{}).get('branch_id')
            extra={'branch_id':branch} if branch is not None else {}
            merged_row={**copy.deepcopy(row),'partition_id':pid,**extra}
            independent=list(row.get('independent_unresolved',[]))
            if row['verdict']=='UNRESOLVED':
                if missing_state_gaps:
                    independent.extend(g for g in missing_state_gaps if g['target']==row['target'] and g['candidate_id']==row['candidate_id'])
                elif not independent:
                    independent.append({'type':'PARTITION_JUDGE_UNRESOLVED','target':row['target'],
                        'candidate_id':row['candidate_id'],'reason':row['reason'],**extra})
            merged_row['independent_unresolved']=independent
            members[(row['target'],row['candidate_id'])].append(merged_row)
        supplied_reviews=answer.get('sample_reviews',[])
        if not supplied_reviews and answer.get('verdict')=='UNRESOLVED':
            supplied_reviews=[{'sample_id':s['sample_id'],'sufficient':False,'reason':answer.get('reason','API unavailable'),'asset_ids':[]} for s in part['samples']]
        expected_samples={s['sample_id'] for s in part['samples']}
        if len(supplied_reviews)!=len(expected_samples) or {r['sample_id'] for r in supplied_reviews}!=expected_samples:
            raise ValueError('partition answer omitted or duplicated sample reviews')
        for review in supplied_reviews:reviews[review['sample_id']].append({**copy.deepcopy(review),'partition_id':pid})
        # An API call blocked solely by a missing source state is represented by
        # the precise typed branch gap below, not a second control-wide unknown.
        if not missing_state_gaps:
            gaps.extend({'partition_id':pid,**g} if isinstance(g,dict) else {'partition_id':pid,'reason':g} for g in answer.get('independent_unresolved',[]))
    if set(members)!=_members(envelope):raise ValueError('merged answer missing original member')
    merged=[]
    for (key,member),rows in members.items():
        state=_combine([r['verdict'] for r in rows])
        merged.append({'target':key,'candidate_id':member,'verdict':state,
            'reason':'All declared member/state partitions aggregated; see partition_results.',
            'sample_ids':list(dict.fromkeys(s for r in rows for s in r.get('sample_ids',[]))),
            'asset_ids':list(dict.fromkeys(s for r in rows for s in r.get('asset_ids',[]))),
            'partition_results':rows,'branch_results':[r for r in rows if r.get('branch_id') is not None]})
        if len(rows)==1 and rows[0].get('observed_fact'):
            merged[-1]['observed_fact']=copy.deepcopy(rows[0]['observed_fact'])
        gaps.extend(g for r in rows for g in r.get('independent_unresolved',[]))
    sample_reviews=[]
    for sample,rows in reviews.items():
        sample_reviews.append({'sample_id':sample,'sufficient':all(r['sufficient'] for r in rows),
            'reason':'All applicable partition reviews retained.','asset_ids':list(dict.fromkeys(a for r in rows for a in r.get('asset_ids',[]))),
            'partition_reviews':rows})
        gaps.extend(r for r in rows if not r['sufficient'] and r.get('coverage_assessment',{}).get('blocking') is not False)
    states=[r['verdict'] for r in merged]+(['UNRESOLVED'] if gaps else [])
    return {'evidence_id':envelope['evidence_id'],'verdict':_combine(states),
        'raw_verdict':_combine([a.get('raw_verdict',a['verdict']) for a in answers]),
        'reason':'Same Evidence evaluated through complete declared member/state partitions.',
        'member_results':merged,'sample_reviews':sample_reviews,'independent_unresolved':gaps,
        'partition_results':answers,'partition_count':len(parts)}
