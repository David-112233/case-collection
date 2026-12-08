"""Targeted saved-artifact checks; no subject evaluation or score publication."""
from pathlib import Path
from .run import source_design
from .compat import compile_bundle, validate_saved
from .plan import compile_plan
from ..policy import read_json


def check(directory: Path, stage: str) -> dict:
    case, design = source_design(directory)
    if stage == 'preparation':
        compiled = compile_bundle(case,directory/'evidence_spec.json',directory/'evaluation_config.json')
        if compiled != read_json(directory/'compiled_eval_rules.json'):
            raise ValueError('saved compiled rules are stale')
        manual = read_json(case/design['manual_rules_path'])
        expected = {(r['id'],c['id']):c['check'] for key in ('static_requirements','dynamic_requirements')
                    for r in manual.get(key,[]) for c in r['mandatory_evidence']}
        actual = {(r['id'],c['id']):c['source_check'] for r in compiled['requirements'] for c in r['conditions']}
        if expected != actual:
            raise ValueError('source Evidence identity or full check changed')
        for r in compiled['requirements']:
            for c in r['conditions']:
                if c['judge'] and c['judge']['expected'] != c['source_check']:
                    raise ValueError('Judge full source criterion was rewritten')
        result = {'evidence_count':len(expected),'coverage':compiled['coverage']}
    elif stage == 'gt_binding':
        result = validate_saved(case,directory,directory/'gt_binding_spec.json')
        if result['status'] != 'PASS':raise ValueError(str(result['errors']))
    elif stage == 'acquisition_plan':
        plan = compile_plan(case,directory,directory/'acquisition_spec.json')
        if plan != read_json(directory/'acquisition_plan.json'):
            raise ValueError('saved acquisition plan is stale')
        result = {'coverage':plan['coverage'],'readiness':plan['readiness']}
    else:
        raise ValueError('unknown check stage')
    return {'case_id':design['case_id'],'stage':stage,'status':'PASS','details':result,'formal_final_score':None}


def case_entry(filename: str, stage: str):
    import json
    print(json.dumps(check(Path(filename).resolve().parent,stage),ensure_ascii=False))
