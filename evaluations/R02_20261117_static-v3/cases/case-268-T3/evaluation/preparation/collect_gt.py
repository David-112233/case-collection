"""Local, no-Judge GT acquisition diagnostic. Output directories are append-only."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[6]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'scripts/case_tools/evaluation_common'))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import swiftshader_launch
swiftshader_launch.install()
import case_actions
case_actions.install()
from playwright.sync_api import sync_playwright
from scripts.eval_rules_generation.runtime.common import read,write,sha
from scripts.eval_rules_generation.runtime.evidence_collector import collect
from scripts.eval_rules_generation.preparation.acquisition_rehearsal import gt_certificate

PREP=Path(__file__).resolve().parent
CASE=PREP.parents[1]
out=PREP/('gt_local_'+(sys.argv[1] if len(sys.argv)>1 else '01'))
out.mkdir(exist_ok=False)
path=CASE/'ground_truth.html'
subject={'case_id':'case-268','subject_kind':'gt_diagnostic','input_sha256':sha(CASE/'input.json'),
         'output_sha256':sha(path),'output_path':str(path),'diagnostic_source':'ground_truth'}
policy=read(ROOT/read(PREP/'evaluation_config.json')['policy_path'])
certificate=gt_certificate(read(PREP/'target_registry.json'),read(PREP/'gt_reference.json'),sha(path))
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel=policy['environment']['browser_channel'],headless=True)
    try:
        packet=collect(browser,path,subject,read(PREP/'acquisition_plan.json'),certificate,policy,
            read(PREP/'environment_check.json'),read(CASE/'input.json'),out,sha(PREP/'acquisition_plan.json'),
            collector_config=read(CASE/'evaluation/runtime/runtime_config.json'))
    finally:
        browser.close()
summary={'status':packet['collector_status'],'conditions':len(packet['conditions']),
         'samples':len(packet['samples']),'outcomes':packet['scenario_outcomes'],
         'new_tabs':packet['supplemental_new_tabs'],'external_api_calls':0}
write(out/'diagnostic_summary.json',summary)
print(summary)
