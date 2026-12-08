"""Generate only case230 outputs, with unchanged raw responses and usage records."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from decimal import Decimal
import importlib
import json
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from scripts.model_output_generation import semantic_generation as sg
from scripts.model_output_generation.generation_common import build_prompt, load_input_json
from bailian_generation import build_usage_record

BATCH = Path(__file__).resolve().parent
CASE = ROOT/'cases/case-230-T1'
OUTPUTS = ROOT/'evaluations/R02_20261117_static-v3/cases/case-230-T1/outputs'
PLAN = [('generate_kimi_k3_output', 65536), ('generate_deepseek_output', 49152),
        ('generate_qwen_output', 32768)]


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def request_and_preserve(client, prompt, overrides, folder):
    # Save provider bytes before checking content so empty responses retain usage.
    from scripts.common.llm_client import CompletionResult
    request = dict(model=client.settings.model_name,
                   messages=[{'role':'user','content':prompt}],
                   temperature=client.settings.temperature, **overrides)
    if client.settings.provider:
        request.setdefault('extra_body', {})['provider'] = {
            'only':[client.settings.provider], 'allow_fallbacks':False}
    raw = client.client.chat.completions.with_raw_response.create(**request)
    with (folder/'provider_response.txt').open('xb') as stream:
        stream.write(raw.text.encode('utf-8'))
    response = raw.parse()
    choice = response.choices[0] if response.choices else None
    content = choice.message.content if choice else ''
    return CompletionResult(
        content=content or '', model=response.model or client.settings.model_name,
        created=getattr(response,'created',None), response_id=getattr(response,'id',None),
        finish_reason=getattr(choice,'finish_reason',None),
        usage=response.usage.model_dump() if response.usage else {},
        request_parameters={k:v for k,v in request.items() if k!='messages'},
        status_code=raw.status_code, request_id=raw.headers.get('x-request-id'),
        response_length=len(content or ''), raw_response=raw.text)


def prepare():
    if (BATCH/'manifest.json').exists():
        raise ValueError('Existing batch is immutable; do not repeat calls')
    raw = (CASE/'input.json').read_bytes()
    (BATCH/'input.json').write_bytes(raw)
    template_path = ROOT/'scripts/model_output_generation/output_prompt_v2.txt'
    template = template_path.read_text(encoding='utf-8')
    (BATCH/'prompt_template.txt').write_text(template, encoding='utf-8')
    prompt = build_prompt(template, load_input_json(CASE, 'case-230'))
    (BATCH/'prompt.txt').write_text(prompt, encoding='utf-8')
    case_prompt = CASE/'generation_prompt_v2.txt'
    if case_prompt.exists() and case_prompt.read_bytes() != (BATCH/'prompt.txt').read_bytes():
        raise ValueError('Case prompt differs from latest input expansion')
    plans = []
    for module, limit in PLAN:
        profile = importlib.import_module(module).PROFILE
        plans.append({'model':profile.label, 'module':module, 'profile':sg.ref(sg.HERE/(module+'.py')),
                      'config_path':profile.env_path.relative_to(ROOT).as_posix(),
                      'extra_body':({'enable_thinking': True} if profile.label=='kimi-k3' else profile.extra_body), **sg.estimate(prompt, profile, limit)})
    reserved = sum(Decimal(p['reservation_cny']) for p in plans)
    if reserved > Decimal('10'):
        raise ValueError('Initial generation reservations exceed10CNY')
    manifest = {'case_id':'case-230', 'scope':'generation_only_no_scoring', 'prepared_at':sg.now(),
                'input_source':sg.ref(CASE/'input.json'), 'input_snapshot':sg.ref(BATCH/'input.json'),
                'prompt':sg.ref(BATCH/'prompt.txt'), 'template':sg.ref(template_path),
                'plans':plans, 'initial_reserved_cny':str(reserved), 'sdk_max_retries':0,'timeout_seconds':3600,
                'source_prompt_note':'Prompt expanded from latest case input using the current v2 template and saved in the batch directory.'}
    save(BATCH/'manifest.json',manifest)
    print(json.dumps({'status':'PREPARED','models':[p['model'] for p in plans],
                      'reserved_cny':str(reserved)},ensure_ascii=False),flush=True)


def generate(plan, manifest):
    model = plan['model']
    folder = BATCH/model
    folder.mkdir(exist_ok=False)
    state = {'model':model,'status':'RESERVED','started_at':sg.now(),
             'reservation_cny':plan['reservation_cny']}
    save(folder/'status.json',state)
    client = None
    try:
        sg.checked(plan['profile']);sg.checked(manifest['prompt']);sg.checked(manifest['input_source'])
        profile = importlib.import_module(plan['module']).PROFILE
        prompt = (BATCH/'prompt.txt').read_text(encoding='utf-8')
        overrides = {'max_tokens':plan['max_tokens']}
        if plan['extra_body']:
            overrides['extra_body'] = plan['extra_body']
        save(folder/'request.json',{'model':model,'prompt':manifest['prompt'],
             'input':manifest['input_snapshot'],'request_overrides':overrides,'sdk_max_retries':0,'timeout_seconds':3600,
             'configuration_path':plan['config_path'],'started_at':state['started_at']})
        client = sg.configured_client(profile, 3600)
        endpoint = urlsplit(client.settings.base_url)
        if endpoint.scheme != 'https' or endpoint.hostname != 'maas.qianwenaiapi.com':
            raise ValueError('Configured API destination differs from the expected endpoint')
        state['status']='DISPATCHED';save(folder/'status.json',state)
        result = request_and_preserve(client, prompt, overrides, folder)
        raw = {'content':result.content,'response_model':result.model,'finish_reason':result.finish_reason,
               'response_id':result.response_id,'created':result.created,'usage':result.usage,
               'raw_response':result.raw_response,'received_at':sg.now()}
        save(folder/'response.json',raw)
        (folder/'original.html').write_bytes(result.content.encode('utf-8'))
        if not result.usage or not {'prompt_tokens','completion_tokens'}.issubset(result.usage):
            raise ValueError('Provider usage missing; retain reservation')
        usage=build_usage_record(profile,'case-230',result,model)
        save(folder/'usage.json',usage)
        state.update(cost_cny=usage['cost_cny'],finish_reason=result.finish_reason,
                     response_model=result.model,usage=result.usage)
        lowered=result.content.lower()
        complete=(result.model==model and result.finish_reason=='stop' and '<!doctype html' in lowered and '</html>' in lowered
                  and lowered.find('<!doctype html')<lowered.rfind('</html>'))
        if complete:
            OUTPUTS.mkdir(parents=True,exist_ok=True)
            target=OUTPUTS/(model+'.html')
            with target.open('xb') as stream:
                stream.write(result.content.encode('utf-8'))
            state.update(status='COMPLETE',output=sg.ref(target))
        else:
            state['status']='INCOMPLETE_OUTPUT'
    except Exception as exc:
        state.update(status='FAILED_USAGE_UNKNOWN' if 'cost_cny' not in state else 'FAILED_WITH_USAGE',
                     error_type=type(exc).__name__,http_status=getattr(exc,'status_code',None))
    finally:
        if client is not None:client.client.close()
        state['finished_at']=sg.now();save(folder/'status.json',state)
    print(json.dumps({k:state.get(k) for k in ('model','status','cost_cny','finish_reason','error_type','http_status')},ensure_ascii=False),flush=True)
    return state


def run():
    manifest=sg.read(BATCH/'manifest.json')
    for key in ('input_source', 'input_snapshot', 'prompt', 'template'):
        sg.checked(manifest[key])
    if (BATCH/'input.json').read_bytes() != (CASE/'input.json').read_bytes():
        raise ValueError('Input snapshot is not current')
    case_prompt = CASE/'generation_prompt_v2.txt'
    if case_prompt.exists() and (BATCH/'prompt.txt').read_bytes() != case_prompt.read_bytes():
        raise ValueError('Case prompt mismatch')
    expanded = build_prompt((ROOT/'scripts/model_output_generation/output_prompt_v2.txt').read_text(encoding='utf-8'), load_input_json(CASE, 'case-230'))
    if (BATCH/'prompt.txt').read_text(encoding='utf-8') != expanded:
        raise ValueError('Prompt does not reflect latest input')
    for plan in manifest['plans']:
        sg.checked(plan['profile'])
        if (OUTPUTS/(plan['model']+'.html')).exists():
            raise ValueError('Output already exists')
    with (BATCH/'started.json').open('x',encoding='utf-8') as f:
        json.dump({'started_at':sg.now(),'parallel_models':3},f)
    states=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(generate,p,manifest) for p in manifest['plans']]
        for future in as_completed(jobs):states.append(future.result())
    known=sum(Decimal(s['cost_cny']) for s in states if 'cost_cny' in s)
    unknown=sum(Decimal(s['reservation_cny']) for s in states if 'cost_cny' not in s)
    summary={'completed_at':sg.now(),'complete_count':sum(s['status']=='COMPLETE' for s in states),
             'known_cost_cny':str(known),'unknown_reserved_cny':str(unknown),'results':states,
             'cost_basis':'Provider usage times repository historical tariffs; not invoice',
             'scoring_api_calls':0,'case_source_modified':False}
    save(BATCH/'summary.json',summary)
    print(json.dumps({k:summary[k] for k in ('complete_count','known_cost_cny','unknown_reserved_cny')},ensure_ascii=False),flush=True)
    return 0 if summary['complete_count']==3 else 1


if __name__=='__main__':
    if '--prepare' in sys.argv:prepare()
    elif '--execute' in sys.argv:raise SystemExit(run())
    else:raise SystemExit('Specify --prepare or --execute')
