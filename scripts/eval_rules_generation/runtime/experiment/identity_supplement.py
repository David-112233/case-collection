"""One bounded identity repair, then capture and append actual observations."""
from __future__ import annotations
import copy,json
from pathlib import Path
from playwright.sync_api import sync_playwright
from ...preparation.policy import POLICY_PATH,read_json
from ...preparation.multi_case.storage import save_json
from .multi_capture import collect
from .resolve_api import fallback
from .stable_capture import wait_fonts
from .supplement_static import merge,digest

def repair(case,base,out,patch,identity_dir,*,target,description,scenarios,judge_config):
    case,base,out,patch,identity_dir=map(lambda p:Path(p).resolve(),(case,base,out,patch,identity_dir))
    if any(p.exists() for p in (out,patch,identity_dir)):raise ValueError('new repair paths required')
    registry=read_json(case/'evaluation_preparation/v1/target_registry.json')
    original_registry=copy.deepcopy(registry)
    registry['targets'][target]['description']=description
    registry['targets'][target]['model_identity_plan']['semantic_role']=description
    certificate=read_json(base/'target_bindings.json')
    if certificate['targets'][target]['status']=='RESOLVED':raise ValueError('only unresolved identity can be repaired')
    if any(v['status']!='RESOLVED' for k,v in certificate['targets'].items() if k!=target):raise ValueError('repair must isolate one unresolved target')
    manifest=read_json(base/'run_manifest.json');plan_path=base/'acquisition_plan.json'
    if not plan_path.exists():plan_path=Path(manifest.get('plan_path',case/'evaluation_preparation/v1/acquisition_plan.json'))
    plan=read_json(plan_path);subject=read_json(base/'subject_manifest.json')
    if digest(plan_path)!=manifest['plan_sha256'] or digest(base/'original.html')!=subject['output_sha256']:raise ValueError('source identity changed')
    identity_dir.mkdir(parents=True)
    save_json(identity_dir/'scope_description.json',{'target':target,'original_description':original_registry['targets'][target]['description'],'runtime_identity_description':description,'criterion_change':False,'reason':'Separate actual identity/representation from expected count or GT DOM wrappers.'})
    baseline=read_json(POLICY_PATH)['environment']
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel=baseline['browser_channel'],headless=True,ignore_default_args=['--hide-scrollbars'])
        context=browser.new_context(viewport=baseline['viewport'],device_scale_factor=baseline['device_scale_factor'],locale=baseline['locale'],timezone_id=baseline['timezone_id'],reduced_motion=baseline['reduced_motion'],java_script_enabled=False)
        url=(base/'original.html').as_uri()
        context.route('**/*',lambda route:route.continue_() if route.request.url.split('#',1)[0].split('?',1)[0]==url or route.request.url.startswith(('data:','about:')) else route.abort())
        try:
            page=context.new_page();page.goto(url);wait_fonts(page)
            inventory=page.evaluate(Path(__file__).with_name('multi_inventory.js').read_text('utf-8'))
            byid={r['candidate_id']:r for r in inventory['candidates']}
            for row in certificate['targets'].values():
                for member in row.get('members',[]):
                    current=byid.get(member['candidate_id'])
                    if not current or any(current.get(k)!=member.get(k) for k in ('selector','kind')):raise ValueError('existing identity is not preserved in fresh inventory')
            certificate['inventory']=inventory
            certificate=fallback(page,certificate,registry,read_json(Path(judge_config)),identity_dir/'api',single_only=False)
        finally:context.close();browser.close()
    save_json(identity_dir/'target_bindings.json',certificate)
    if certificate['targets'][target]['status']!='RESOLVED':
        result={'status':'UNRESOLVED','target':target,'identity_directory':str(identity_dir)};save_json(identity_dir/'summary.json',result);return result
    result=collect(case,base/'original.html',patch,subject['model_id'],certificate_path=identity_dir/'target_bindings.json',scenarios=scenarios,api_resolve=False,plan_override=plan_path)
    states=[k for k,v in plan['state_templates'].items() if v['scenario'] in scenarios]
    merged=merge(case,base,patch,out,plan_path,allowed_identity_updates=[target],replaced_states=states)
    summary={'status':'COMPLETED','target':target,'capture':str(out),'patch_summary':result,'merged_summary':merged,'identity_directory':str(identity_dir)}
    save_json(identity_dir/'summary.json',summary);return summary

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--job',type=Path,required=True);a=p.parse_args();job=read_json(a.job)
    result=repair(**job);print(json.dumps({k:v for k,v in result.items() if k not in ('patch_summary',)},ensure_ascii=False))
