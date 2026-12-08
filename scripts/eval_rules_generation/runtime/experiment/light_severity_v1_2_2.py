"""One severity request per FAIL Evidence for light-judge/1.1."""
from __future__ import annotations

import copy
import hashlib
import json

from ..common import fingerprint, new_directory, now, write
from .severity import (VERSION, PROTOCOL as SEVERITY_POLICY, Client, ValidationError,
                       _failed_facts, _unknown, _error, validate_answer, CONTINUOUS_SCALE)

from .light_severity_v1_1 import PROMPT_V1_2
from pathlib import Path
PROTOCOL='light-judge/1.2.2'
ANCHOR_PATH=Path(__file__).resolve().parents[2]/'preparation'/'severity_anchors_v1_1.json'
_ANCHOR=json.loads(ANCHOR_PATH.read_text(encoding='utf-8'))
PROMPT=PROMPT_V1_2+'\n'+_ANCHOR['prompt_text']
PROMPT_SHA256=hashlib.sha256(PROMPT.encode('utf-8')).hexdigest()


def _continuous(prompt):
    """DEC-049 bands: same level definitions, the value is picked inside the band."""
    for old,new in (('light=0.5：','light 扣 0.25–0.75：'),('medium=1：','medium 扣 0.75–1.25：'),
                    ('severe=1.5：','severe 扣 1.25–1.75：'),('"deduction":0.5,','"deduction":0.45,')):
        if prompt.count(old)!=1:raise RuntimeError('Severity prompt changed; continuous variant cannot be derived.')
        prompt=prompt.replace(old,new)
    return prompt+('\n先按上面定义定档，再在该档范围内取一个两位小数作为 deduction：'
                   '刚超过下一档的取下段，典型情况取中段，接近上一档的取上段；reason 写出定档和取值的依据。')


PROMPT_CONTINUOUS=_continuous(PROMPT)
PROMPT_CONTINUOUS_SHA256=hashlib.sha256(PROMPT_CONTINUOUS.encode('utf-8')).hexdigest()
FORMAT_RETRY='FORMAT: Return the required answers object; use only identifiers from allowed_evidence_refs, including judge_reason; never quote reason text as an identifier.'


def protocol_prompt(protocol, scale=None):
    if protocol != PROTOCOL:raise ValidationError('Unsupported light severity protocol.')
    if scale is None:return PROMPT,PROMPT_SHA256
    if scale==CONTINUOUS_SCALE:return PROMPT_CONTINUOUS,PROMPT_CONTINUOUS_SHA256
    raise ValidationError('Unsupported severity scale.')


def build_request(row, context, *, protocol=PROTOCOL):
    """Build from existing failure facts and frozen assertions, never infer requirements."""
    protocol_prompt(protocol)
    if row.get('verdict')!='FAIL':raise ValidationError('Only confirmed FAIL Evidence may enter severity grading.')
    if not isinstance(context,dict) or not isinstance(context.get('source_condition'),str) or not context['source_condition'].strip():
        raise ValidationError('Exact original source_condition is required.')
    if context.get('requirement_id')!=row.get('requirement_id'):
        raise ValidationError('Requirement identity differs from the failed row.')
    judge=row.get('judge_result',{})
    facts=_failed_facts(row)
    roster=judge.get('member_results',[])
    candidate_to_member={m['candidate_id']:(m['candidate_id'] if protocol in {'light-judge/1.2','light-judge/1.2.1',PROTOCOL} else
                                          m['member_id'] if m['member_id'].startswith(row['evidence_id']+'.')
                                           else row['evidence_id']+'.'+m['member_id']) for m in roster
                         if isinstance(m.get('candidate_id'),str) and isinstance(m.get('member_id'),str)}
    supplied=set(judge.get('failed_members',[]))
    if judge.get('judge_protocol')=='light-judge/1.0' and judge.get('partition_results'):
        # Historical merge recomputed the summary list from its over-broad
        # member inference. Only leaf answers retain the model's explicit list.
        def declared_failures(value):
            parts=value.get('partition_results',[])
            if parts:return {mid for part in parts for mid in declared_failures(part)}
            return set(value.get('failed_members',[]))
        supplied=declared_failures(judge)
    declared_candidates={m['candidate_id'] for m in roster
                         if m.get('member_id') in supplied or m.get('candidate_id') in supplied}
    # Historical 1.0 material may contain inferred FAILs for unlisted members.
    # The 1.1 request uses the explicit Judge failure list, without changing the raw result.
    if supplied:
        facts=[f for f in facts if f.get('predicate')!='api_judge' or not f.get('candidate_id')
               or f['candidate_id'] in declared_candidates]
    elif judge.get('verdict')=='FAIL':
        facts=[f for f in facts if f.get('predicate')!='api_judge']
        if isinstance(judge.get('reason'),str) and judge['reason'].strip():
            facts.append({'predicate':'api_judge','reason':judge['reason']})
    if not facts and isinstance(judge.get('reason'),str) and judge['reason'].strip():
        facts=[{'predicate':'api_judge','reason':judge['reason']}]
    if not facts or any(not isinstance(f.get('reason'),str) or not f['reason'].strip() for f in facts):
        raise ValidationError('Confirmed failure facts need a nonempty reason; no default severity.')
    frozen={a['id']:a for a in context.get('frozen_assertions',[]) if isinstance(a,dict) and a.get('id')}
    candidates=list(dict.fromkeys(f['candidate_id'] for f in facts if isinstance(f.get('candidate_id'),str)))
    # Use one namespace throughout this Evidence. Program-only failures retain
    # original candidate IDs; fully mapped Judge failures retain task-qualified IDs.
    use_member_ids=bool(candidates) and all(c in candidate_to_member for c in candidates)
    members=[candidate_to_member[c] if use_member_ids else c for c in candidates]
    for fact in facts:
        fact.pop('evidence_refs',None)
        atom=frozen.get(fact.get('atom_id'))
        if atom and (not fact.get('predicate') or atom.get('predicate')==fact['predicate']):
            for key in ('property','expected','expected_kind','tolerance'):
                if key in atom:fact[key]=copy.deepcopy(atom[key])
            if 'expected' in atom:fact['expected_source']='frozen_assertions.'+atom['id']
        if fact.get('property')=='computed_font_family_stack' and 'observed' in fact:
            fact['observed_meaning']='observed 是完整的计算字体栈，按实际 fontFamily 的全部逗号分隔项记录；不是截取的前缀。'
        if use_member_ids and fact.get('candidate_id'):
            fact['member_id']=candidate_to_member[fact.pop('candidate_id')]
    reason=judge.get('reason') or row.get('reason')
    if not isinstance(reason,str) or not reason.strip():reason=' / '.join(dict.fromkeys(f['reason'] for f in facts))
    unspecified=bool(judge.get('failure_members_unspecified')) or (judge.get('verdict')=='FAIL' and not supplied)
    return {'contract_version':VERSION,'judge_protocol':protocol,'evidence_id':row['evidence_id'],
            'requirement_id':row['requirement_id'],'condition_verdict':'FAIL',
            'source_condition':context['source_condition'],
            'requirement_description':context.get('requirement_description'),
            'failure_facts':facts,'failed_members':list(dict.fromkeys(members)),
            'failed_members_note':'未列出具体成员；不得推断所有成员失败。' if unspecified else '仅列出已确认失败的成员。',
            'failure_members_unspecified':unspecified,'judge_reason':reason,
            'independent_unresolved':copy.deepcopy(row.get('independent_unresolved',judge.get('independent_unresolved',[]))),
            'allowed_evidence_refs':list(dict.fromkeys([row['evidence_id']]+members+['judge_reason']))}


SAME_REASON='同 failure_facts[].reason，原文不重复。'


def single_reason(request):
    """Opt-in (frozen per case): drop the verbatim repeat of the Judge reason.

    build_request copies the Judge reason into both failure_facts[].reason and
    judge_reason; when every fact already carries exactly that text, the second
    copy adds tokens and no information. Facts, members and allowed refs
    (including the judge_reason identifier) are unchanged.
    """
    reasons={f.get('reason') for f in request['failure_facts']}
    if reasons=={request.get('judge_reason')}:
        request=copy.deepcopy(request)
        request['judge_reason']=SAME_REASON
    return request


def build_prompt(request, scale=None):
    """Pure offline request rendering; there are no severity image attachments."""
    protocol=request.get('judge_protocol',PROTOCOL)
    prompt,_=protocol_prompt(protocol,scale)
    data={'judge_protocol':protocol,'requirement_id':request['requirement_id'],'evidence':[request]}
    return prompt+'\nFAILURE_DATA\n'+json.dumps(data,ensure_ascii=False,separators=(',',':'))


def grade_failed_evidence(rows, contexts, config, out, *, call=None):
    protocol=config.get('judge_protocol',config.get('transport_protocol',PROTOCOL))
    scale=config.get('severity_scale')
    _,prompt_sha256=protocol_prompt(protocol,scale)
    identifiers=[r.get('evidence_id') for r in rows]
    if any(not isinstance(e,str) or not e for e in identifiers) or len(identifiers)!=len(set(identifiers)):
        raise ValueError('Evidence rows must have unique explicit identities.')
    attempts_limit=min(2,config.get('max_attempts',2))
    if type(attempts_limit) is not int or not 1<=attempts_limit<=4:
        raise ValueError('At most four total severity attempts are allowed.')
    output=new_directory(out);caller=call;results=[];total_calls=0;prepared=0
    safe_config={k:copy.deepcopy(config[k]) for k in ('enabled','model','accepted_response_models','provider',
        'temperature','timeout_seconds','max_attempts','max_output_tokens','max_request_characters','judge_protocol','transport_protocol',
        'severity_scale') if k in config}
    write(output/'protocol.json',{'contract_version':VERSION,'judge_protocol':protocol,
        'protocol':SEVERITY_POLICY,'prompt_sha256':prompt_sha256,'config':safe_config})
    for row in rows:
        if row.get('verdict')!='FAIL':continue
        eid=row['evidence_id'];result=None;attempted=0
        directory=new_directory(output/f'{len(results)+1:04d}-evidence')
        try:
            request=build_request(row,contexts.get(eid),protocol=protocol)
            if config.get('light_severity_single_reason') is True:request=single_reason(request)
            prompt=build_prompt(request,scale);prepared+=1
            write(directory/'request.json',request)
            # The scale is stated once in the prompt; validation reads it here, not from the sent data.
            checked=dict(request,deduction_scale=scale) if scale else request
            for attempt in range(1,attempts_limit+1):
                record={'attempt':attempt,'at':now(),'model_requested':config.get('model'),
                        'judge_protocol':protocol,'prompt_sha256':prompt_sha256,
                        'request_sha256':hashlib.sha256((prompt+('\n'+FORMAT_RETRY if attempt>1 else '')).encode('utf-8')).hexdigest(),
                        'format_reminder':attempt>1,
                        'task_ids':[eid],'api_called':False}
                retry=False
                try:
                    if len(prompt)>config.get('max_request_characters',60000):
                        raise ValidationError('Severity request exceeds capability; no facts truncated.')
                    if call is None and config.get('enabled') is not True:
                        raise ValidationError('Severity API is disabled.')
                    if caller is None:caller=Client(config)
                    total_calls+=1;attempted+=1;record['api_called']=True
                    response=caller(prompt+('\n'+FORMAT_RETRY if attempt>1 else ''),[])
                    raw=response if isinstance(response,dict) else {k:getattr(response,k,None) for k in
                        ('content','model','usage','request_id','finish_reason','response_id')}
                    record.update(copy.deepcopy(raw))
                    if raw.get('model') not in config.get('accepted_response_models',[config.get('model')]):
                        raise ValidationError('Unexpected actual severity model.')
                    if raw.get('finish_reason') not in (None,'stop'):raise ValidationError('Incomplete severity response.')
                    document=json.loads(raw['content'])
                    answers=document.get('answers',{}) if isinstance(document,dict) else {}
                    if not isinstance(answers,dict) or eid not in answers:
                        retry=True
                    else:
                        result=validate_answer(answers[eid],checked)
                except json.JSONDecodeError as exc:
                    record['error']=_error(exc);retry=True
                except ValidationError as exc:
                    record['error']=_error(exc);retry=True;result=None
                except Exception as exc:
                    record['error']=_error(exc)
                    if type(exc).__name__=='BudgetExhausted' and record['api_called']:
                        total_calls-=1;attempted-=1;record['api_called']=False
                    result=_unknown(eid,'Severity contract or transport unavailable; no deduction imputed.')
                write(directory/f'attempt-{attempt:02d}.json',record)
                if not retry:break
            if result is None:result=_unknown(eid,'Severity JSON or Evidence ID missing after bounded attempts.')
        except Exception as exc:
            result=_unknown(eid,str(exc) if isinstance(exc,ValidationError) else 'Severity preparation unavailable.')
            write(directory/'preflight.json',{'evidence_id':eid,'error':_error(exc)})
        if scale:result['deduction_scale']=scale
        result.update(requirement_id=row.get('requirement_id'),condition_verdict='FAIL',attempt_count=attempted,
                      artifact_directory=directory.relative_to(output).as_posix(),judge_protocol=protocol,
                      judge_model=config.get('model'),prompt_sha256=prompt_sha256)
        results.append(result);write(directory/'result.json',result)
    bundle={'contract_version':VERSION,'judge_protocol':protocol,
            'status':'COMPLETE' if all(r['status']=='SCORED' for r in results) else 'PARTIAL',
            'results':results,'failed_evidence_count':len(results),'api_calls':total_calls,
            'evidence_requests':prepared,'config_sha256':fingerprint(safe_config),
            'input_rows_sha256':fingerprint(rows),'contexts_sha256':fingerprint(contexts),
            'judge_model':config.get('model'),'prompt_sha256':prompt_sha256,
            'boundary':'One independent request and severity level per FAIL Evidence; DEC-038 unchanged.'}
    if scale:bundle.update(deduction_scale=scale,
                           boundary='One request per FAIL Evidence; level as DEC-038, deduction inside the DEC-049 band.')
    write(output/'severity_results.json',bundle)
    return bundle
