"""Uniform screenshots of current files for the authorized Codex appearance experiment."""
from pathlib import Path
import argparse
from playwright.sync_api import sync_playwright
from ..common import read,write,sha,now
from ...preparation.policy import POLICY_PATH

def run(root=Path('cases')):
    policy=read(POLICY_PATH)['environment']
    experiment=read(Path(__file__).with_name('experiment_policy.json'))
    records=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel=policy['browser_channel'],headless=True,ignore_default_args=['--hide-scrollbars'])
        try:
            for cid in experiment['case_ids']:
                case=next(root.glob('case-'+cid+'-*'))
                for model in experiment['models']:
                    path=(case/f'case-{cid}-{model}.html').resolve()
                    out=case/'evaluation_runtime/experiment_v1/visual'/model
                    if (out/'capture.json').exists():
                        saved=read(out/'capture.json')
                        if saved['output_sha256']==sha(path):records.append(saved);continue
                        raise ValueError('Visual subject changed; use a new version')
                    out.mkdir(parents=True,exist_ok=True)
                    context=browser.new_context(viewport=policy['viewport'],device_scale_factor=policy['device_scale_factor'],locale=policy['locale'],timezone_id=policy['timezone_id'],reduced_motion=policy['reduced_motion'],java_script_enabled=False)
                    blocked=[]
                    def route(request):
                        if request.request.url.startswith(('http://','https://')):blocked.append(request.request.url);request.abort()
                        else:request.continue_()
                    context.route('**/*',route)
                    page=context.new_page()
                    item={'case_id':'case-'+cid,'model_id':model,'output_path':str(path),'output_sha256':sha(path),'viewport':policy['viewport'],'captured_at':now(),'visual_score':None,'rating_author':'Codex'}
                    try:
                        page.goto(path.as_uri(),wait_until='load',timeout=30000)
                        page.evaluate('async()=>{await document.fonts.ready}')
                        page.wait_for_timeout(1000)
                        for filename,full in [('viewport.png',False),('fullpage.png',True)]:page.screenshot(path=str(out/filename),full_page=full,animations='allow')
                        item.update(status='CAPTURED',viewport_image=str((out/'viewport.png').resolve()),fullpage_image=str((out/'fullpage.png').resolve()),blocked_resources=blocked)
                    except Exception as exc:item.update(status='UNRESOLVED',error_type=type(exc).__name__)
                    finally:context.close()
                    assert sha(path)==item['output_sha256']
                    write(out/'capture.json',item);records.append(item)
                    print(cid,model,item['status'],flush=True)
        finally:browser.close()
    write(Path(__file__).with_name('visual_manifest.json'),{'captured_at':now(),'items':records,'boundary':'Codex appearance only; no functionality verdicts or human agreement inferred'})
    return records

if __name__=='__main__':run()
