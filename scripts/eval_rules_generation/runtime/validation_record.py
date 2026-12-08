"""Source-bound v6 GT validation records. No human acceptance is implied."""
from __future__ import annotations
import argparse
from pathlib import Path
from .common import ROOT,read,write,sha,now

FILES={'gt_run_manifest':'run_manifest.json','evidence_verdicts':'evidence_verdicts.json','score_result':'score_result.json'}

def reference(path):
    path=Path(path).resolve()
    if not path.is_relative_to(ROOT):raise ValueError('validation evidence outside repository')
    return {'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path)}

def checked(record):
    path=(ROOT/record['path']).resolve()
    if not path.is_relative_to(ROOT) or sha(path)!=record['sha256']:
        raise ValueError('GT validation evidence changed')
    return path

def verified_gt(bundle_id,validation):
    """Return False for an incomplete GT; a claimed PASS must prove its artifacts."""
    if validation.get('gt_status')!='PASS':return False
    if validation.get('bundle_id')!=bundle_id or validation.get('mandatory_unresolved')!=0:
        raise ValueError('GT validation summary identity/coverage mismatch')
    refs=validation.get('gt_evidence',{})
    if set(refs)!=set(FILES):raise ValueError('GT PASS requires run, verdict and score evidence')
    paths={key:checked(value) for key,value in refs.items()}
    if len({path.parent for path in paths.values()})!=1 or any(paths[k].name!=name for k,name in FILES.items()):
        raise ValueError('GT validation must reference one complete run')
    run=read(paths['gt_run_manifest']);rows=read(paths['evidence_verdicts']);score=read(paths['score_result'])
    if run.get('state')!='COMPLETED' or run.get('bundle_id')!=bundle_id or run.get('failed_stage') or score.get('runtime_error'):
        raise ValueError('GT run incomplete or belongs to another bundle')
    for stage in ('release_preflight','environment_preflight','quality_gate','source_postflight'):
        events=[r for r in run.get('stages',[]) if r.get('stage')==stage]
        if not events or events[-1].get('status')!='PASS':raise ValueError('GT stage not passed: '+stage)
    subject=run.get('subject',{})
    if subject.get('subject_kind')!='gt_diagnostic' or subject.get('diagnostic_source')!='ground_truth':
        raise ValueError('GT validation cannot use a model or synthetic fixture')
    release_path=Path(run['release_path']).resolve()
    if not release_path.is_relative_to(ROOT) or sha(release_path)!=run['release_sha256']:
        raise ValueError('GT release record changed')
    release=read(release_path)
    if release.get('bundle_id')!=bundle_id:raise ValueError('GT release bundle mismatch')
    case=(ROOT/release['paths']['case']).resolve()
    gt=(case/'ground_truth.html').resolve()
    gt_key=gt.relative_to(ROOT).as_posix()
    if Path(subject['output_path']).resolve()!=gt or subject.get('output_sha256')!=release['files'].get(gt_key) or sha(gt)!=subject['output_sha256']:
        raise ValueError('GT source identity mismatch')
    if subject.get('input_sha256')!=release['files'].get((case/'input.json').relative_to(ROOT).as_posix()):
        raise ValueError('GT input identity mismatch')
    compiled_path=(ROOT/release['paths']['preparation']/'compiled_eval_rules.json').resolve()
    if sha(compiled_path)!=release['files'].get(compiled_path.relative_to(ROOT).as_posix()):
        raise ValueError('GT compiled rules changed')
    compiled=read(compiled_path)
    expected={r['id']+'.'+c['id'] for r in compiled['requirements'] for c in r['conditions']}
    mandatory={r['id']+'.'+c['id'] for r in compiled['requirements'] for c in r['conditions'] if c.get('mandatory',True)}
    actual={r['evidence_id']:r for r in rows}
    if not mandatory or len(actual)!=len(rows) or set(actual)!=expected:
        raise ValueError('GT Evidence coverage incomplete or duplicated')
    if any(actual[e].get('verdict')!='PASS' or actual[e].get('unresolved_atoms') or actual[e].get('unresolved_details') or actual[e].get('independent_unresolved') for e in mandatory):
        raise ValueError('GT mandatory Evidence failed or unresolved')
    score_conditions=[(r['requirement_id']+'.'+c['condition_id'],c) for r in score.get('requirements',[]) for c in r.get('conditions',[])]
    score_rows=dict(score_conditions)
    if len(score_rows)!=len(score_conditions) or set(score_rows)!=expected or any(score_rows[e].get('verdict')!='PASS' or score_rows[e].get('unresolved_details') for e in mandatory):
        raise ValueError('GT score Evidence coverage/verdict mismatch')
    if score.get('case_id')!=compiled.get('case_id') or score.get('unresolved') or score.get('validation_errors'):
        raise ValueError('GT score contains unresolved/error conditions')
    gates=score.get('gates',[])
    if not gates or any(g.get('verdict')!='PASS' for g in gates):raise ValueError('GT gates did not pass')
    diagnostics=score.get('diagnostics',{})
    if diagnostics.get('failed_evidence')!=0 or diagnostics.get('ungraded_failed_evidence')!=0 or diagnostics.get('condition_coverage')!=1 or diagnostics.get('final_score')!=10:
        raise ValueError('GT score is not complete and passing')
    return True

def create(run_directory,technical_record,out):
    run_directory=Path(run_directory).resolve();out=Path(out)
    if out.exists():raise ValueError('validation records are immutable')
    run=read(run_directory/'run_manifest.json');technical=read(technical_record)
    record={'contract_version':'v6-preparation-validation/1.0','recorded_at':now(),'bundle_id':run['bundle_id'],
        'technical_status':technical.get('technical_status',technical.get('status')),
        'technical_evidence':reference(technical_record),'gt_status':'PASS','mandatory_unresolved':0,
        'gt_evidence':{key:reference(run_directory/name) for key,name in FILES.items()},
        'boundary':'Program GT self-test and technical checks only; not human agreement or user acceptance.'}
    verified_gt(run['bundle_id'],record)
    write(out,record);return record

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gt-run',type=Path,required=True);parser.add_argument('--technical-record',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();create(args.gt_run,args.technical_record,args.out);print('Verified GT validation:',args.out)
