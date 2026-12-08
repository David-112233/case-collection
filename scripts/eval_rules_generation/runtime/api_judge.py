"""Bounded multimodal Judge protocol. No Codex participation at runtime."""
from __future__ import annotations
import base64
import copy
import json
import sys
import threading
from dataclasses import replace
from pathlib import Path
from .common import ROOT, HERE, read, write, sha, fingerprint, contained, new_directory, now, error_record,validate_contract
from ..preparation.evidence_packet import judge_handoff
from .judge_revalidation import coverage_assessment, image_covers_member, revalidate_optional_views
from .target_roles import prepare_envelope
from .judge_answer_skeleton import add_answer_skeleton, retry_details

VERDICTS={'PASS','FAIL','UNRESOLVED'}
LIGHT_PROTOCOL='light-judge/1.0'
LIGHT_PROTOCOL_V1_1='light-judge/1.1'
LIGHT_PROTOCOL_V1_2='light-judge/1.2'
LIGHT_PROTOCOL_V1_2_1='light-judge/1.2.1'
LIGHT_PROTOCOL_V1_2_2='light-judge/1.2.2'


def light_member_roster(request):
    """Local short identifiers map back to the original logical member identities."""
    if 'members' in request:
        return [dict(m, member_id=m.get('member_id', m.get('candidate_id')))
                for m in request['members']]
    return [{'member_id':m['candidate_id'], 'candidate_id':m['candidate_id'], 'target':target}
            for target, group in request.get('resolution', {}).items() for m in group['members']]


def validate_light_answer(answer, request):
    """Validate the lightweight answer; JSON and missing task IDs are checked by transport.

    No screenshot citation, coverage proof or per-sample review is required.
    Invalid semantic fields are left UNRESOLVED by the caller, never retried.
    """
    if not isinstance(answer, dict):
        raise ValueError('invalid light Judge answer')
    if not isinstance(answer.get('verdict'), str) or answer['verdict'] not in VERDICTS:
        raise ValueError('invalid light Judge verdict')
    if not isinstance(answer.get('reason'), str) or not answer['reason'].strip():
        raise ValueError('invalid light Judge reason')
    roster=light_member_roster(request)
    allowed={m['member_id'] for m in roster}
    for field in ('failed_members', 'unresolved_members'):
        value=answer.get(field)
        if not isinstance(value, list) or any(not isinstance(m, str) or m not in allowed for m in value):
            raise ValueError('invalid light Judge member identifiers')
    failed=set(answer['failed_members']); unknown=set(answer['unresolved_members'])
    rows=[]; gaps=[]
    for member in roster:
        mid=member['member_id']
        state='FAIL' if mid in failed else 'UNRESOLVED' if mid in unknown else answer['verdict']
        row={'target':member.get('target'), 'candidate_id':member['candidate_id'], 'member_id':mid,
             'verdict':state, 'reason':answer['reason'], 'sample_ids':[], 'asset_ids':[],
             'judge_protocol':LIGHT_PROTOCOL}
        rows.append(row)
        # A listed uncertainty remains independent even if the same member fails.
        if mid in unknown or state=='UNRESOLVED':
            gaps.append({**row, 'verdict':'UNRESOLVED'})
    if answer['verdict']=='UNRESOLVED' and not gaps:
        gaps.append({'reason':answer['reason'], 'verdict':'UNRESOLVED'})
    verdict=merge_verdict([answer['verdict']]+[r['verdict'] for r in rows]+(['UNRESOLVED'] if gaps else []))
    return {'evidence_id':request['evidence_id'], 'verdict':verdict, 'raw_verdict':answer['verdict'],
            'reason':answer['reason'], 'member_results':rows, 'sample_reviews':[],
            'independent_unresolved':gaps, 'failed_members':list(dict.fromkeys(answer['failed_members'])),
            'unresolved_members':list(dict.fromkeys(answer['unresolved_members'])), 'judge_protocol':LIGHT_PROTOCOL}

def validate_light_answer_v1_1(answer, request, *, protocol=LIGHT_PROTOCOL_V1_1):
    """Validate 1.1 without inventing failures for unlisted members."""
    # Reuse only the historical field validation, not its member inference.
    validated=validate_light_answer(answer,request)
    failed=set(answer['failed_members']); unknown=set(answer['unresolved_members'])
    unspecified=answer['verdict']=='FAIL' and not failed
    rows=[];gaps=[]
    for member in light_member_roster(request):
        mid=member['member_id']
        if unspecified and mid not in unknown:
            continue  # Evidence FAIL is known; this member's verdict was not supplied.
        state=('FAIL' if mid in failed else 'UNRESOLVED' if mid in unknown
               else 'PASS' if answer['verdict']=='FAIL' else answer['verdict'])
        row={'target':member.get('target'),'candidate_id':member['candidate_id'],'member_id':mid,
             'verdict':state,'reason':answer['reason'],'sample_ids':[],'asset_ids':[],
             'judge_protocol':protocol}
        rows.append(row)
        if mid in unknown or state=='UNRESOLVED':gaps.append({**row,'verdict':'UNRESOLVED'})
    if answer['verdict']=='UNRESOLVED' and not gaps:
        gaps.append({'reason':answer['reason'],'verdict':'UNRESOLVED'})
    validated.update(verdict=merge_verdict([answer['verdict']]+[r['verdict'] for r in rows]+
                                          (['UNRESOLVED'] if gaps else [])),
                     member_results=rows,independent_unresolved=gaps,
                     failure_members_unspecified=unspecified,judge_protocol=protocol)
    return validated


def validate_light_answer_v1_2(answer, request):
    return validate_light_answer_v1_1(answer, request, protocol=LIGHT_PROTOCOL_V1_2)


def validate_light_answer_v1_2_2(answer, request):
    return validate_light_answer_v1_1(answer, request, protocol=LIGHT_PROTOCOL_V1_2_2)


def validate_light_answer_v1_2_1(answer, request):
    return validate_light_answer_v1_1(answer, request, protocol=LIGHT_PROTOCOL_V1_2_1)


class TransportError(RuntimeError):
    def __init__(self,exc,detail):
        super().__init__('API transport failure')
        self.status_code=getattr(exc,'status_code',None)
        self.safe_detail=dict(detail)
        # Type names distinguish read timeouts, connection errors and response
        # parsing failures without persisting secret-bearing exception text.
        chain=[];seen=set();cause=exc
        while cause is not None and id(cause) not in seen and len(chain)<8:
            seen.add(id(cause));chain.append(type(cause).__name__)
            cause=getattr(cause,'__cause__',None) or getattr(cause,'__context__',None)
        self.safe_detail['cause_types']=chain

class BudgetExhausted(RuntimeError):
    safe_detail={'category':'EVAL-JUDGE-CALL-BUDGET','message':'No more API calls permitted in this run.'}

class BudgetedClient:
    def __init__(self,config):
        self.config=config;self.calls=0;self.lock=threading.Lock();self.unavailable=None
    def __call__(self,prompt,images):
        with self.lock:
            if self.unavailable is not None:raise self.unavailable
            if self.calls>=self.config['max_calls_per_run']:raise BudgetExhausted()
            self.calls+=1
        try:
            return Client(self.config)(prompt,images)
        except TransportError as exc:
            # Stop repeated billable/network retries for a known unavailable
            # model or credentials. Evidence still receives UNRESOLVED.
            if exc.status_code in {401,403} or (exc.status_code==404 and exc.safe_detail.get('code')=='model_not_found'):
                with self.lock:self.unavailable=exc
            raise

def merge_verdict(values):
    values=list(values)
    return 'FAIL' if 'FAIL' in values else 'UNRESOLVED' if not values or 'UNRESOLVED' in values else 'PASS'

def portable_request(envelope):
    """Keep full selected facts; no text truncation or correctness-based filtering."""
    request=copy.deepcopy(envelope)
    # Requirements give context, but only this mandatory condition is judged.
    request['criterion'].pop('source_requirement',None)
    selected_assets=set()
    asset_lookup={a['asset_id']:a for a in request['assets']}
    relevant_targets=set(request['resolution']) | set(request.get('role_contract',{}).get('required_context_targets',[]))
    relevant_samples=[]
    for sample in request['samples']:
        member=sample.get('iteration',{}).get('member_id')
        # In hover cycles only the active member is being checked at this instant.
        # Auxiliary context retains every observed member (e.g. other cards'
        # lines must remain hidden); it does not become a scored subject.
        if member:
            for key,nodes in sample['snapshot']['targets'].items():
                if key in request['resolution']:
                    sample['snapshot']['targets'][key]=[n for n in nodes if n['candidate_id']==member]
        kept=[]
        for aid in sample['asset_ids']:
            asset=asset_lookup.get(aid)
            if asset and (not member or asset['kind'] in {'viewport','document_context'} or asset.get('candidate_id')==member):
                kept.append(aid)
                selected_assets.add(aid)
        sample['asset_ids']=kept
        # A supplemental page tile with no target in view adds no evidence for
        # this condition. Keep all non-supplemental required state observations.
        relevant=not sample.get('supplemental_view') or any(
            n.get('intersects_viewport') for key,nodes in sample['snapshot']['targets'].items()
            if key in relevant_targets for n in nodes)
        if relevant:relevant_samples.append(sample)
        for nodes in sample['snapshot']['targets'].values():
            for node in nodes:
                # These are identity and observed-state facts, never required GT appearance.
                # Compact repeated CSS ancestry; the complete raw observations stay on disk.
                node.pop('ancestry',None)
                extra=node.get('runtime_observation')
                if extra:
                    extra.pop('paint_ancestry',None)
    request['samples']=relevant_samples
    selected_assets={aid for s in relevant_samples for aid in s['asset_ids']}
    request['assets']=[a for a in request['assets'] if a['asset_id'] in selected_assets]
    for a in request['assets']:
        a['path']='attached-image:'+str(next(i for i,x in enumerate(request['assets'],1) if x['asset_id']==a['asset_id']))
    return request

def wire_request(request):
    """Lossless interning of repeated CSS facts; no sentence or text chopping."""
    value=copy.deepcopy(request);facts={};identities={}
    for sample in value['samples']:
        for nodes in sample['snapshot']['targets'].values():
            for node in nodes:
                for field in ('computed_style','pseudo','paint_validation'):
                    if field not in node:continue
                    identity=fingerprint(node[field])
                    if identity not in identities:
                        fid='f'+str(len(facts));identities[identity]=fid;facts[fid]=node[field]
                    node[field]={'fact_ref':identities[identity]}
    value['shared_facts']=facts
    value['fact_reference_contract']='Replace each {fact_ref: id} by shared_facts[id]. This is lossless deduplication, not omitted evidence.'
    return value

def validate_answer(answer, request):
    validate_contract('judge_response',answer)
    required={'evidence_id','verdict','reason','member_results','sample_reviews'}
    if not isinstance(answer,dict) or not required<=answer.keys() or answer['evidence_id']!=request['evidence_id']:
        raise ValueError('invalid Judge identity/schema')
    if answer['verdict'] not in VERDICTS or not isinstance(answer['reason'],str) or not answer['reason'].strip():
        raise ValueError('invalid Judge verdict/reason')
    sample_map={s['sample_id']:s for s in request['samples']}
    asset_map={a['asset_id']:a for a in request['assets']}
    expected={(key,m['candidate_id']) for key,t in request['resolution'].items() for m in t['members']}
    rows=answer['member_results']
    identities=[(r.get('target'),r.get('candidate_id')) for r in rows]
    if len(identities)!=len(set(identities)) or set(identities)!=expected:
        raise ValueError('Judge omitted/duplicated/invented member')
    for row in rows:
        if row.get('verdict') not in VERDICTS or not row.get('reason'):
            raise ValueError('invalid member verdict')
        samples=row.get('sample_ids',[]);assets=row.get('asset_ids',[])
        if not set(samples)<=sample_map.keys() or not set(assets)<=asset_map.keys():
            raise ValueError('invented evidence citation')
        if row['verdict'] in {'PASS','FAIL'}:
            if not samples or not assets:
                raise ValueError('decisive visual verdict lacks evidence')
            observed={s['sample_id'] for s in request['samples'] if any(n['candidate_id']==row['candidate_id'] for n in s['snapshot']['targets'].get(row['target'],[]))}
            if not set(samples)<=observed:
                raise ValueError('member cites another member observation')
            if any(asset_map[a]['sample_id'] not in samples for a in assets):
                raise ValueError('asset and sample identity mismatch')
            adequate=[]
            for aid in assets:
                asset=asset_map[aid];sample=sample_map[asset['sample_id']]
                node=next((n for n in sample['snapshot']['targets'].get(row['target'],[]) if n['candidate_id']==row['candidate_id']),{})
                valid=image_covers_member(asset,sample,row['target'],node)
                if valid:adequate.append(sample)
            if not adequate:raise ValueError('visual verdict cites no complete view of its own member')
        fact=row.get('observed_fact')
        if fact is not None:
            if request.get('allowed_typed_fact')!='NO_HOVER_FEEDBACK' or fact.get('type')!='NO_HOVER_FEEDBACK' or row['verdict']!='FAIL' or fact.get('candidate_id')!=row['candidate_id']:
                raise ValueError('unauthorized causal fact')
            for field,state in (('before_sample_id','hover_before[*]'),('entered_sample_id','hover_entered_stable[*]')):
                sample=sample_map.get(fact.get(field),{})
                if sample.get('iteration',{}).get('member_id')!=row['candidate_id'] or sample.get('iteration',{}).get('cycle_id')!=fact.get('cycle_id') or state not in sample.get('state_templates',[]) or sample.get('sample_id') not in samples:
                    raise ValueError('causal fact cycle/state mismatch')
    reviews=answer['sample_reviews']
    if len(reviews)!=len(sample_map) or {r.get('sample_id') for r in reviews}!=sample_map.keys():
        raise ValueError('required state samples not all reviewed')
    for r in reviews:
        if type(r.get('sufficient')) is not bool or not r.get('reason'):
            raise ValueError('invalid sufficiency review')
        if not set(r.get('asset_ids',[]))<=set(sample_map[r['sample_id']]['asset_ids']):
            raise ValueError('sample review cites foreign image')
        if r['sufficient'] and not r.get('asset_ids'):
            raise ValueError('sufficient visual state has no image')
    # Required units come from the frozen declaration/partition, never from the
    # samples which happen to exist. Supplemental views may support those units
    # jointly; they do not create additional Requirements.
    report=coverage_assessment(answer,request)
    for gap in report['gaps']:
        if gap.get('type')=='MANDATORY_MEMBER_STATE_GAP':
            row=next((r for r in rows if r['target']==gap['target'] and r['candidate_id']==gap['candidate_id']),{})
            if row.get('verdict')=='PASS':raise ValueError('member verdict omits a declared required state/choice/cycle')
    normalized=copy.deepcopy(answer)
    supplied=answer.get('independent_unresolved',[])
    if not isinstance(supplied,list):raise ValueError('invalid independent gap inventory')
    gaps=supplied+[r for r in rows if r['verdict']=='UNRESOLVED']+[r for r in reviews if not r['sufficient']]+report['gaps']
    normalized['independent_unresolved']=list({fingerprint(g):g for g in gaps}.values())
    derived=revalidate_optional_views(normalized,request)
    expected_verdict=merge_verdict([r['verdict'] for r in rows]+(['UNRESOLVED'] if derived.get('independent_unresolved') else []))
    if derived['verdict']!=expected_verdict:
        raise ValueError('Judge aggregate disagrees with declared member/state coverage')
    return derived


def validation_retry_feedback(exc,request=None,answer=None):
    if isinstance(exc,json.JSONDecodeError):
        return ('\nRETRY VALIDATION: JSON parser error: '+exc.msg+' at line '+str(exc.lineno)+', column '+str(exc.colno)+
                '. Escape embedded double quotes as \\"; escape newlines as \\n, tabs as \\t and all other control characters. '
                'Use single quotes or 「」 when quoting page text inside reason strings. '
                'Return one valid JSON object only. Do not change the frozen criterion or invent observations.')
    if isinstance(exc,ValueError):
        feedback='\nRETRY VALIDATION: '+str(exc)[:500]+'. Follow the original exact member/state/citation contract; do not invent observations.'
        if request is not None:
            feedback+='\nCONTRACT_REPAIR_DETAILS\n'+json.dumps(retry_details(answer,request),ensure_ascii=False,separators=(',',':'))
        return feedback
    return ''

class Client:
    def __init__(self,config):
        sys.path.insert(0,str(ROOT/'scripts'))
        from common.llm_client import LLMSettings, OpenAICompatibleChatClient
        original=LLMSettings.from_env(timeout_seconds=config['timeout_seconds'],max_retries=0)
        configured=replace(original,model_name=config['model'],provider=config.get('provider'),
                           temperature=config.get('temperature',0),json_mode=True)
        self.client=OpenAICompatibleChatClient(configured)
        self.config=config

    def __call__(self,prompt,images):
        try:
            return self.client.complete_with_usage(prompt,request_overrides={'max_tokens':self.config['max_output_tokens']},
                                                  image_data_urls=images,image_detail='high')
        except Exception as exc:
            # Keep only server error code/message, with credentials removed. Never persist headers/body.
            detail={'code':None,'message':'No structured provider error.'}
            try:
                body=json.loads(getattr(exc,'raw_body','') or '{}')
                err=body.get('error',{})
                if isinstance(err,dict):
                    message=str(err.get('message',''))
                    secret=self.client.settings.api_key
                    if secret:message=message.replace(secret,'[REDACTED]')
                    if 'data:image' in message:message='Provider rejected multimodal request; image payload omitted.'
                    detail={'code':err.get('code'),'message':message[:1200]}
            except Exception:pass
            raise TransportError(exc,detail) from None

def unresolved(evidence_id,reason):
    return {'evidence_id':evidence_id,'verdict':'UNRESOLVED','reason':reason,'member_results':[],
            'sample_reviews':[],'independent_unresolved':[{'reason':reason}]}

def retryable_image_transport(error,config):
    """Observed service intermittency for verified local PNG data URLs only.

    This changes no verdict; semantic answers (including UNRESOLVED) are never
    retried here. The existing max_attempts and global call budget still apply.
    """
    detail=error.get('provider_error',{})
    return (config.get('retry_transient_image_url_error') is True
            and error.get('status_code')==400
            and detail.get('code')=='invalid_parameter_error'
            and detail.get('message')=='The provided URL does not appear to be valid. Ensure it is correctly formatted.')

def judge(plan,packet,evidence_id,directory,out,config,call=None):
    out=new_directory(out)
    envelope=prepare_envelope(plan,packet,evidence_id,Path(directory),config)
    condition=next(c for c in plan['conditions'] if c['evidence_id']==evidence_id)
    sources={a['asset_id']:a for a in envelope['assets']}
    envelope=portable_request(envelope)
    for a in envelope['assets']:a['path']=sources[a['asset_id']]['path']
    from .judge_partitions import partition,merge_answers
    try:
        parts=partition(envelope,condition,packet,config.get('partition_plan',{'contract_version':'judge-partition-plan/1.0','case_id':plan['case_id'],'properties':{}}))
        write(out/'partition_manifest.json',{'evidence_id':evidence_id,'parts':[p.get('partition') for p in parts]})
        answers=[]
        for index,part in enumerate(parts):
            answers.append(judge_single(part,condition,directory,out/f'part-{index+1:03d}',config,call))
        result=merge_answers(envelope,parts,answers)
        result['attempt_count']=sum(a.get('attempt_count',0) for a in answers)
        result['config_sha256']=fingerprint(config)
    except Exception as exc:
        result=unresolved(evidence_id,'Judge partition/merge validation failed')
        result['error']=error_record(exc,local=True)
    write(out/'result.json',result)
    return result

def judge_single(envelope,condition,directory,out,config,call=None):
    out=new_directory(out);evidence_id=envelope['evidence_id']
    request=portable_request(envelope)
    assigned=(envelope.get('partition',{}).get('mode')=='per_declared_states' or bool(envelope.get('partition',{}).get('detail',{}).get('cycle_states_by_target')))
    request['required_states']=(envelope['required_states'] if assigned else condition['required_states'])
    request['allowed_typed_fact']='NO_HOVER_FEEDBACK' if any(a['capture_recipe']['property']=='hover_triggers_border_change' for a in condition['atoms']) else None
    add_answer_skeleton(request)
    write(out/'request.json',request)
    if envelope['invoke_status']!='READY_FOR_SUFFICIENCY_VALIDATION':
        result=unresolved(evidence_id,envelope['invoke_status']);write(out/'result.json',result);return result
    wire=wire_request(request)
    write(out/'wire_request.json',wire)
    serialized=json.dumps(wire,ensure_ascii=False,separators=(',',':'))
    if len(request['assets'])>config['max_images'] or len(serialized)>config['max_request_characters']:
        result=unresolved(evidence_id,'EVAL-JUDGE-REQUEST-LIMIT: no evidence truncated');write(out/'result.json',result);return result
    if not config.get('enabled') and call is None:
        result=unresolved(evidence_id,'API Judge disabled in selected config');write(out/'result.json',result);return result
    images=[]
    original_assets={a['asset_id']:a for a in envelope['assets']}
    for asset in request['assets']:
        source=original_assets[asset['asset_id']]
        path=contained(directory,source['path'])
        if sha(path)!=source['sha256']:raise ValueError('image changed before API call')
        images.append('data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode('ascii'))
    prompt=(HERE/'judge_prompt.txt').read_text(encoding='utf8')+'\nEVIDENCE_DATA\n'+serialized
    write(out/'call_identity.json',{'config':config,'config_sha256':fingerprint(config),'prompt_sha256':fingerprint(prompt),
        'images':[{'asset_id':a['asset_id'],'sha256':a['sha256']} for a in request['assets']]})
    attempts=[];result=None
    try:
        caller=call or Client(config)
        feedback=''
        for attempt in range(config['max_attempts']):
            record={'attempt':attempt+1,'at':now(),'model_requested':config['model']}
            answer=None
            try:
                attempt_prompt=prompt+feedback
                record['prompt_sha256']=fingerprint(attempt_prompt)
                response=caller(attempt_prompt,images)
                raw=response if isinstance(response,dict) else {
                    'content':response.content,'model':response.model,'usage':response.usage,
                    'request_id':response.request_id,'finish_reason':response.finish_reason}
                record.update(raw)
                if raw.get('finish_reason') not in (None,'stop'):
                    raise ValueError('incomplete API answer')
                if raw.get('model') not in config.get('accepted_response_models',[config['model']]):
                    raise ValueError('unexpected actual API model')
                answer=json.loads(raw['content'])
                result=validate_answer(answer,request)
                record['validation']='PASS'
            except Exception as exc:
                record['error']=error_record(exc,local=isinstance(exc,ValueError));record['validation']='UNRESOLVED'
                feedback=validation_retry_feedback(exc,request,answer)
            attempts.append(record);write(out/f'attempt-{attempt+1:02d}.json',record)
            if result is not None:break
            if record.get('error',{}).get('status_code') in {400,401,403,404,413,422} and not retryable_image_transport(record['error'],config):break
            if record.get('error',{}).get('error_type')=='BudgetExhausted':break
        if result is None:result=unresolved(evidence_id,'API transport or response validation failed')
    except Exception as exc:
        write(out/'client_error.json',error_record(exc));result=unresolved(evidence_id,'API configuration unavailable')
    result['attempt_count']=len(attempts)
    result['config_sha256']=fingerprint(config)
    write(out/'result.json',result)
    return result

def apply_judge(row,result):
    row=copy.deepcopy(row)
    if not row.get('judge_required'):
        raise ValueError('Judge cannot overwrite an unauthorized/determinate route')
    row['judge_result']=result
    row['atoms']=[a for a in row.get('atoms',[]) if a['atom_id']!='J1']
    members=[{**r,'evidence_refs':['sample:'+s for s in r.get('sample_ids',[])]+['asset:'+a for a in r.get('asset_ids',[])]} for r in result.get('member_results',[])]
    row['atoms'].append({'atom_id':'J1','predicate':'api_judge','verdict':result['verdict'],'reason':result['reason'],
        'members':members,'evidence_refs':list(dict.fromkeys(a for r in members for a in r['evidence_refs']))})
    if result.get('judge_protocol') in {LIGHT_PROTOCOL,LIGHT_PROTOCOL_V1_1,LIGHT_PROTOCOL_V1_2,LIGHT_PROTOCOL_V1_2_1,LIGHT_PROTOCOL_V1_2_2}:
        row['judge_protocol']=result['judge_protocol']
        row['atoms'][-1]['judge_protocol']=result['judge_protocol']
        if result.get('failure_members_unspecified'):
            row['atoms'][-1]['failure_members_unspecified']=True
    # Fallback represents the same fact as unavailable direct measurement; replace only that gap.
    if row.get('judge_mode')=='fallback':
        original=[a for a in row['atoms'] if a['atom_id']!='J1']
        if any(a['verdict']=='FAIL' for a in original):raise ValueError('Judge fallback cannot override numeric FAIL')
        for atom in original:
            if atom['verdict']=='UNRESOLVED':
                atom['superseded_by']='J1'
                atom['supersession_reason']='authorized same-fact visual fallback; raw direct observations retained'
        row['verdict']=result['verdict']
        row['unresolved_atoms']=[{'atom_id':'J1','reason':r} for r in result.get('independent_unresolved',[])]
    else:
        direct=[a['verdict'] for a in row['atoms'] if a['atom_id']!='J1' and a.get('kind')!='judge_placeholder']
        row['verdict']=merge_verdict(direct+[result['verdict']])
        row['unresolved_atoms']=[a for a in row.get('unresolved_atoms',[]) if (a.get('atom_id') if isinstance(a,dict) else a)!='J1']
        row['unresolved_atoms'] += [{'atom_id':'J1','reason':r} for r in result.get('independent_unresolved',[])]
    row['reason']='Program predicates and validated bounded API Judge.'
    return row
