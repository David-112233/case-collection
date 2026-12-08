"""Offline, scoped accounting of saved Judge API invocations: calls, tokens and cost.

Cost per successful request: the provider-reported usage.cost when logged (OpenRouter,
USD), otherwise recorded tokens x the configured judge price (judge_config.json
pricing_cny_per_million, CNY). Requests without usage stay unknown, never zero.
"""
from __future__ import annotations
import argparse,hashlib,json
from collections import Counter,defaultdict
from datetime import datetime,timezone
from decimal import Decimal
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
CASE_IDS=['004','116','153','141','120','142','159','115','190','105','109','070','135','137','149']
TOKEN_KEYS=('prompt_tokens','completion_tokens','total_tokens')
JUDGE_CONFIG=Path(__file__).with_name('judge_config.json')

def judge_prices():
    """{model: {input, cached_input, output}} in CNY per 1M tokens, from the active judge config."""
    config=json.loads(JUDGE_CONFIG.read_text(encoding='utf-8'));pricing=config.get('pricing_cny_per_million')
    return {config['model']:{k:Decimal(str(v)) for k,v in pricing.items()}} if pricing else {}

def request_cost(model,usage,prices):
    """('usd_reported', value) | ('cny_computed', value) | None."""
    if usage.get('cost') is not None:return 'usd_reported',Decimal(str(usage['cost']))
    unit=prices.get(model)
    if not unit:return None
    cached=((usage.get('prompt_tokens_details') or {}).get('cached_tokens') or 0)
    prompt=usage['prompt_tokens'];cached=min(cached,prompt)
    return 'cny_computed',(Decimal(prompt-cached)*unit['input']+Decimal(cached)*unit['cached_input']+Decimal(usage['completion_tokens'])*unit['output'])/Decimal(1_000_000)

def load(path):return json.loads(path.read_text(encoding='utf-8'))
def fingerprint(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def error_type(record):
    err=record.get('error') or {}
    return err.get('error_type') or err.get('type') or 'UNSPECIFIED'
def failure_status(record):
    err=record.get('error') or {};status=err.get('status_code')
    if status is None:status=(err.get('provider_error') or {}).get('code')
    return 'HTTP_'+str(status) if isinstance(status,int) or isinstance(status,str) and status.isdigit() else error_type(record)+'_NO_HTTP_STATUS'
def has_response(record):
    return bool(record.get('request_id') or record.get('response_id')) or 'content' in record and isinstance(record.get('usage'),dict)

def event_key(record):
    rid=record.get('request_id') or record.get('response_id')
    if rid:return 'provider_request_id:'+str(rid),'provider_request_id'
    for key in ('invocation_id','call_id'):
        if record.get(key):return key+':'+str(record[key]),'explicit_invocation_id'
    err=record.get('error') or {};at=record.get('at') or record.get('timestamp') or err.get('at')
    if at:
        identity={'at':at,'attempt':record.get('attempt'),'model_requested':record.get('model_requested'),
                  'prompt_sha256':record.get('actual_wire_prompt_sha256') or record.get('prompt_sha256'),
                  'image_sha256':record.get('image_sha256'),'requested_targets':record.get('requested_targets')}
        return 'invocation_metadata:'+fingerprint(identity),'invocation_metadata'
    return 'ambiguous_record_fingerprint:'+fingerprint(record),'ambiguous_record_fingerprint'

def summarize(records,exclusions,prices=None):
    prices=prices or {};costs=Counter();scope_costs=defaultdict(lambda:defaultdict(Decimal));model_costs=defaultdict(lambda:defaultdict(Decimal))
    costs['usd_reported']=Decimal(0);costs['cny_computed']=Decimal(0)
    grouped=defaultdict(list)
    for path,record,scope in records:
        if record.get('api_called') is False:
            exclusions['explicit_api_not_called']+=1;continue
        key,basis=event_key(record);grouped[key].append((path,record,scope,basis))
    groups=[];cache_only=[]
    for key,rows in grouped.items():
        originals=[r for r in rows if not r[1].get('reused_validated_response')]
        if not originals:
            cache_only.append(key);exclusions['cache_only_reference_groups_no_original_invocation_in_scope']+=1;continue
        groups.append((key,rows,originals))
    known=Counter();failures=Counter();rejected=Counter();dedupe=Counter();tokens=Counter();usage_known=Counter();by_scope=defaultdict(Counter);models=defaultdict(Counter);conflicts=[];times=[];credit_paths=[];usage_unknown=0
    for key,rows,originals in groups:
        representative=originals[0];scope=representative[2];dedupe[representative[3]]+=1
        response_rows=[r for r in originals if has_response(r[1])]
        model=next((r[1].get('model') for r in response_rows if r[1].get('model')),None) or next((r[1].get('model_requested') for r in originals if r[1].get('model_requested')),None) or 'UNKNOWN_NOT_RECORDED'
        known['logged_invocation_groups']+=1;by_scope[scope]['logged_invocations']+=1;models[model]['logged_invocations']+=1
        for row in originals:
            stamp=row[1].get('at') or (row[1].get('error') or {}).get('at')
            if stamp:times.append(stamp)
        if response_rows:
            known['successful_api_response_requests']+=1;by_scope[scope]['successful_api_responses']+=1;models[model]['successful_api_responses']+=1
            # API/HTTP response success does not mean valid JSON or a correct
            # functional verdict. These separate flags may overlap if the
            # same response was revalidated by a later local checker.
            bad={error_type(r[1]) for r in response_rows if r[1].get('error')}
            if any(r[1].get('invalid_targets') for r in response_rows):bad.add('INVALID_IDENTITY_ROWS')
            if bad:
                known['response_requests_with_local_validation_failure']+=1
                for kind in bad:rejected[kind]+=1
            if any(not r[1].get('error') and not r[1].get('invalid_targets') for r in rows):known['response_requests_with_a_locally_nonrejected_record']+=1
        else:
            known['failed_attempts_without_logged_response']+=1;by_scope[scope]['failed_without_response']+=1;models[model]['failed_without_response']+=1
            statuses={failure_status(r[1]) for r in originals}
            if len(statuses)!=1:conflicts.append({'event_key':key,'kind':'failure_status_conflict','values':sorted(statuses)})
            for status in statuses:failures[status]+=1
            if 'HTTP_402' in statuses:
                by_scope[scope]['http_402']+=1
                credit_paths.append(str(representative[0].relative_to(ROOT)).replace('\\','/'))
        complete_usage=True
        for token_key in TOKEN_KEYS:
            values={r[1].get('usage',{}).get(token_key) for r in rows if isinstance(r[1].get('usage'),dict) and isinstance(r[1]['usage'].get(token_key),int) and not isinstance(r[1]['usage'].get(token_key),bool)}
            if len(values)==1:
                value=next(iter(values));tokens[token_key]+=value;usage_known[token_key]+=1;by_scope[scope][token_key]+=value;models[model][token_key]+=value
            else:
                complete_usage=False
                if len(values)>1:conflicts.append({'event_key':key,'kind':'usage_conflict','field':token_key,'values':sorted(values)})
        if not complete_usage:usage_unknown+=1;by_scope[scope]['usage_unknown_or_incomplete']+=1
        elif response_rows:
            usage=next(r[1]['usage'] for r in response_rows if isinstance(r[1].get('usage'),dict))
            priced=request_cost(model,usage,prices)
            if priced is None:costs['requests_without_price']+=1;by_scope[scope]['requests_without_price']+=1
            else:
                kind,value=priced;costs[kind]+=value;scope_costs[scope][kind]+=value;model_costs[model][kind]+=value
    def money(table):return {k:str(v.quantize(Decimal('0.000001'))) if isinstance(v,Decimal) else v for k,v in table.items()}
    case_scopes=[s for s in scope_costs if s.startswith('case-')]
    per_case={kind:str((sum((scope_costs[s][kind] for s in case_scopes),Decimal(0))/len(case_scopes)).quantize(Decimal('0.000001')))
              for kind in ('usd_reported','cny_computed')} if case_scopes else {}
    return {'counts':dict(known),'known_token_totals':{k:tokens[k] for k in TOKEN_KEYS},
            'cost_totals':money(costs),'cost_by_case_or_shared_scope':{k:money(v) for k,v in sorted(scope_costs.items())},
            'cost_by_recorded_api_model':{k:money(v) for k,v in sorted(model_costs.items())},
            'average_cost_per_case_scope':per_case,
            'token_fields_known_request_counts':{k:usage_known[k] for k in TOKEN_KEYS},
            'usage_unknown_or_incomplete_request_count':usage_unknown,
            'failed_without_response_by_status':dict(sorted(failures.items())),
            'local_response_validation_failure_types':dict(sorted(rejected.items())),
            'deduplication':{'basis_counts':dict(dedupe),'included_log_record_count':sum(len(rows) for _,rows,_ in groups),
                'duplicate_or_reused_records_not_counted_as_new_calls':sum(len(rows)-1 for _,rows,_ in groups),
                'explicit_reuse_records':sum(bool(r.get('reused_validated_response')) for _,r,_ in records),
                'cache_only_groups_excluded':len(cache_only),'conflicts':conflicts},
            'by_case_or_shared_scope':{k:dict(v) for k,v in sorted(by_scope.items())},
            'by_recorded_api_model':{k:dict(v) for k,v in sorted(models.items())},
            'http_402_record_paths':sorted(credit_paths),
            'observed_log_time_range':{'earliest':min(times) if times else None,'latest':max(times) if times else None}}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,default=Path(__file__).with_name('score_outputs')/'api_usage_summary.json');args=parser.parse_args()
    roots=[next((ROOT/'cases').glob('case-'+i+'-*'))/'evaluation_runtime/experiment_v1' for i in CASE_IDS]+[ROOT/'scripts/eval_rules_generation/runtime/experiment']
    roots+=[p for p in sorted((ROOT/'cases').glob('case-*/evaluation_runtime_v2')) if p.is_dir()]
    started=datetime.now(timezone.utc).isoformat();records=[];errors=[];exclusions=Counter();files=[]
    for base in roots:
        scope=base.parents[1].name if base.name=='experiment_v1' else base.parent.name+'/runtime_v2' if base.name=='evaluation_runtime_v2' else 'shared_experiment'
        for path in base.rglob('attempt*.json'):
            # Invocation records are small. Never open evidence packets or
            # dynamically search response contents for apparent API calls.
            if path.stat().st_size>2_000_000:errors.append({'path':str(path.relative_to(ROOT)),'reason':'unexpected oversized attempt log; not read'});continue
            try:record=load(path)
            except (ValueError,OSError) as exc:errors.append({'path':str(path.relative_to(ROOT)),'reason':type(exc).__name__});continue
            if not isinstance(record,dict) or 'attempt' not in record or not any(k in record for k in ('content','error','usage','request_id')):
                exclusions['not_an_invocation_record']+=1;continue
            records.append((path,record,scope));files.append(path)
        # The two synthetic capability probes precede the attempt-log route.
        # A result.json copying response.json is deliberately not added twice.
        for directory in base.glob('probe_*'):
            if not directory.is_dir():continue
            response=directory/'response.json';result=directory/'result.json';request=directory/'request.json'
            path=response if response.exists() else result
            if not path.exists():continue
            record=load(path)
            if not has_response(record) and not record.get('error'):continue
            if request.exists():record={**record,'model_requested':load(request).get('model')}
            records.append((path,record,scope));files.append(path)
    result=summarize(records,exclusions,judge_prices())
    output={'contract_version':'experiment-api-usage-summary/1.1','generated_at_utc':datetime.now(timezone.utc).isoformat(),
      'scope':{'case_count':15,'case_ids':CASE_IDS,'extra_roots':'cases/*/evaluation_runtime_v2 (reported as <case>/runtime_v2)','roots':[str(p.relative_to(ROOT)).replace('\\','/') for p in roots],
               'read_started_at_utc':started,'actual_invocation_record_files_read':len(files),'excluded_record_counts':dict(exclusions),'read_errors':errors},
      **result,
      'definitions':{'successful_api_response_requests':'A recorded provider request ID or response content with usage exists; includes responses later rejected by local JSON/identity/evidence validation. This is not a correctness count.',
         'known_token_totals':'Only explicitly recorded nonconflicting integer provider usage fields, counted once per request/invocation. No response or usage is treated as unknown, never zero or estimated.',
         'failed_without_response_by_status':'Unique logged invocation failures without a saved API response. HTTP status is used when recorded; otherwise the saved error type. Local rejection of a returned response is separate.',
         'deduplication':'Provider request_id/response_id first; then explicit invocation IDs; then actual call timestamp plus attempt/model/prompt-or-image metadata. Explicit cached replays require an in-scope original invocation, and repeated response IDs count once.'},
      'limitations':['Only saved logs in the stated current experiment directories are counted; no provider account history, prior experiments or .env was used.',
        'Invocation timestamps distinguish failed requests that lack provider IDs, but cannot prove whether a timed-out request reached or was billed by the provider. Their usage remains unknown.',
        'Processes interrupted before writing an attempt file, unlogged SDK/provider-side retries, or undocumented differently named logs are outside observed totals.',
        'This is a filesystem snapshot while other workers may finish requests. Later appended logs require refreshing this offline summary.',
        'Token conflicts, if any, are listed and excluded per conflicted field. Matching response text or equal token counts alone never collapse separate requests.',
        'Cost is usage.cost as reported by OpenRouter (USD) when logged, else recorded tokens x judge_config.json pricing_cny_per_million (CNY, implicit-cache hits at the configured cached price). The two currencies are never added together; failed requests without usage are not priced.']}
    out=args.out;out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'path':str(out),'counts':result['counts'],'known_token_totals':result['known_token_totals'],'usage_unknown':result['usage_unknown_or_incomplete_request_count'],'failure_statuses':result['failed_without_response_by_status'],'deduplication':result['deduplication'],'read_errors':errors},ensure_ascii=False))

if __name__=='__main__':main()
