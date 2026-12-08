"""Requirement batching for light-judge/1.0; each Evidence retains its own grade."""
from __future__ import annotations

import copy
import hashlib
import json

from ..common import fingerprint, new_directory, now, write
from .severity import (LIGHT_PROTOCOL, LIGHT_PROMPT, VERSION, PROTOCOL, Client,
                       ValidationError, build_light_request, validate_answer, _unknown, _error)

PROMPT_SHA256=hashlib.sha256(LIGHT_PROMPT.encode('utf-8')).hexdigest()


def grade_failed_evidence(rows, contexts, config, out, *, call=None):
    """Retry only malformed JSON or missing IDs; valid uncertainty is final."""
    identifiers=[r.get('evidence_id') for r in rows]
    if any(not isinstance(e,str) or not e for e in identifiers) or len(identifiers)!=len(set(identifiers)):
        raise ValueError('Evidence rows must have unique explicit identities.')
    attempts_limit=config.get('max_attempts',2)
    if type(attempts_limit) is not int or not 1<=attempts_limit<=4:
        raise ValueError('At most four total severity attempts are allowed.')
    output=new_directory(out); caller=call; total_calls=0; results={}; groups={}
    safe_config={k:copy.deepcopy(config[k]) for k in ('enabled','model','accepted_response_models','provider',
        'temperature','timeout_seconds','max_attempts','max_output_tokens','max_request_characters','judge_protocol') if k in config}
    write(output/'protocol.json',{'contract_version':VERSION,'judge_protocol':LIGHT_PROTOCOL,
        'protocol':PROTOCOL,'prompt_sha256':PROMPT_SHA256,'config':safe_config})
    for row in rows:
        if row.get('verdict')!='FAIL':continue
        eid=row['evidence_id']
        try:
            request=build_light_request(row,contexts.get(eid))
            groups.setdefault(row['requirement_id'],[]).append(request)
        except Exception as exc:
            result=_unknown(eid,str(exc) if isinstance(exc,ValidationError) else 'Severity preparation unavailable.')
            result.update(requirement_id=row.get('requirement_id'),condition_verdict='FAIL',attempt_count=0,
                          judge_protocol=LIGHT_PROTOCOL,judge_model=config.get('model'))
            results[eid]=result
            write(output/'preflight'/f'{len(results):04d}.json',{'evidence_id':eid,'error':_error(exc)})
    for number,(rid,requests) in enumerate(groups.items(),1):
        directory=new_directory(output/f'{number:04d}-requirement')
        pending=list(requests); attempted={r['evidence_id']:0 for r in requests}
        write(directory/'request.json',{'judge_protocol':LIGHT_PROTOCOL,'requirement_id':rid,'evidence':requests})
        for attempt in range(1,attempts_limit+1):
            if not pending:break
            data={'judge_protocol':LIGHT_PROTOCOL,'requirement_id':rid,'evidence':pending}
            prompt=LIGHT_PROMPT+'\nFAILURE_DATA\n'+json.dumps(data,ensure_ascii=False,separators=(',',':'))
            record={'attempt':attempt,'at':now(),'model_requested':config.get('model'),
                    'judge_protocol':LIGHT_PROTOCOL,'prompt_sha256':PROMPT_SHA256,
                    'request_sha256':hashlib.sha256(prompt.encode('utf-8')).hexdigest(),
                    'task_ids':[r['evidence_id'] for r in pending], 'api_called':False}
            next_pending=[]
            try:
                if len(prompt)>config.get('max_request_characters',60000):
                    raise ValidationError('Severity request exceeds capability; no facts truncated.')
                if call is None and config.get('enabled') is not True:
                    raise ValidationError('Severity API is disabled.')
                if caller is None:caller=Client(config)
                total_calls+=1;record['api_called']=True
                for request in pending:attempted[request['evidence_id']]+=1
                response=caller(prompt,[])
                raw=response if isinstance(response,dict) else {k:getattr(response,k,None) for k in
                    ('content','model','usage','request_id','finish_reason','response_id')}
                record.update({k:copy.deepcopy(raw.get(k)) for k in
                    ('content','model','usage','request_id','finish_reason','response_id')})
                if raw.get('model') not in config.get('accepted_response_models',[config.get('model')]):
                    raise ValidationError('Unexpected actual severity model.')
                if raw.get('finish_reason') not in (None,'stop'):
                    raise ValidationError('Incomplete severity response.')
                document=json.loads(raw['content'])
                answers=document.get('answers',{}) if isinstance(document,dict) else {}
                if not isinstance(answers,dict):answers={}
                record['validated']=[];record['invalid']={}
                for request in pending:
                    eid=request['evidence_id']
                    if eid not in answers:
                        next_pending.append(request);continue
                    try:
                        results[eid]=validate_answer(answers[eid],request)
                        record['validated'].append(eid)
                    except (ValidationError,TypeError,KeyError) as exc:
                        results[eid]=_unknown(eid,'Severity contract invalid: '+str(exc))
                        record['invalid'][eid]=str(exc)
            except json.JSONDecodeError as exc:
                record['error']=_error(exc);next_pending=pending
            except Exception as exc:
                record['error']=_error(exc)
                if type(exc).__name__=='BudgetExhausted':
                    if record['api_called']:
                        total_calls-=1
                        for request in pending:attempted[request['evidence_id']]-=1
                    record['api_called']=False
                for request in pending:
                    results[request['evidence_id']]=_unknown(request['evidence_id'],
                        'Severity transport or preparation failed; no deduction imputed.')
            write(directory/f'attempt-{attempt:02d}.json',record)
            pending=next_pending
        for request in requests:
            eid=request['evidence_id']
            if eid not in results:
                results[eid]=_unknown(eid,'Severity JSON or Evidence ID missing after bounded attempts.')
            results[eid].update(requirement_id=rid,condition_verdict='FAIL',attempt_count=attempted[eid],
                artifact_directory=directory.relative_to(output).as_posix(),judge_protocol=LIGHT_PROTOCOL,
                judge_model=config.get('model'),prompt_sha256=PROMPT_SHA256)
        write(directory/'result.json',{'results':[results[r['evidence_id']] for r in requests]})
    ordered=[results[r['evidence_id']] for r in rows if r.get('verdict')=='FAIL']
    bundle={'contract_version':VERSION,'judge_protocol':LIGHT_PROTOCOL,
        'status':'COMPLETE' if all(r['status']=='SCORED' for r in ordered) else 'PARTIAL',
        'results':ordered,'failed_evidence_count':len(ordered),'api_calls':total_calls,
        'requirement_requests':len(groups),'config_sha256':fingerprint(safe_config),
        'input_rows_sha256':fingerprint(rows),'contexts_sha256':fingerprint(contexts),
        'judge_model':config.get('model'),'prompt_sha256':PROMPT_SHA256,
        'boundary':'Only severity transport changed; one independent level per FAIL Evidence under DEC-038.'}
    write(output/'severity_results.json',bundle)
    return bundle
