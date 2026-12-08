"""Freeze runnable, source-bound candidate bundles; reliability acceptance is external."""
from __future__ import annotations
import argparse
from datetime import datetime
from importlib.metadata import version
from pathlib import Path
from .common import ROOT,HERE,read,write,sha,fingerprint,now,manual_rules_path
from ..preparation.compile_dispatch import compile_plan
from ..preparation.policy import POLICY_PATH,resolve_policy

PREP_FILES=('evaluation_config.json','evidence_spec.json','compiled_eval_rules.json','gt_binding_spec.json',
            'target_registry.json','gt_reference.json','acquisition_spec.json','acquisition_plan.json')
CHECK_KEYS={'sources_valid','technical_validation','full_gt_self_test','judge_human_agreement','research_acceptance'}
V6_CHECK_KEYS={'sources_valid','technical_validation','full_gt_self_test'}
DEPENDENCIES=('playwright','Pillow','jsonschema','tinycss2','openai')

def repository_path(relative):
    path=(ROOT/relative).resolve()
    if not path.is_relative_to(ROOT):raise ValueError('release path escapes repository')
    return path


def execution_support_files(config):
    """Optional, explicit repository-local code/data dependencies of an executor."""
    entries=config.get('execution_support_paths',[])
    if not isinstance(entries,list):raise ValueError('execution_support_paths must be a list')
    paths=[]
    seen=set()
    for entry in entries:
        if not isinstance(entry,str) or not entry.strip():
            raise ValueError('execution support path must be a nonempty string')
        relative=Path(entry)
        if relative.is_absolute() or relative.drive or relative.root:
            raise ValueError('execution support path must be repository-relative')
        path=repository_path(entry)
        if path in seen:raise ValueError('duplicate execution support path')
        if path.suffix not in {'.py','.json','.txt','.js'} or not path.is_file():
            raise ValueError('execution support path must name an existing .py/.json/.txt/.js file')
        seen.add(path)
        paths.append(path)
    return paths

def readiness(bundle_id,records,policy='legacy'):
    checks={'sources_valid':True,'technical_validation':False,'full_gt_self_test':False,
            'judge_human_agreement':False,'research_acceptance':False}
    for record in records.values():
        if sha(repository_path(record['path']))!=record['sha256']:raise ValueError('validation record changed')
    if 'validation' in records:
        v=read(repository_path(records['validation']['path']))
        if v.get('bundle_id')!=bundle_id:raise ValueError('validation belongs to another code/config bundle')
        checks['technical_validation']=v.get('technical_status')=='PASS'
        checks['full_gt_self_test']=v.get('gt_status')=='PASS' and v.get('mandatory_unresolved')==0
        if policy=='v6':
            from .validation_record import verified_gt, checked
            checks['full_gt_self_test']=verified_gt(bundle_id,v)
            if 'technical_evidence' in v:
                technical=read(checked(v['technical_evidence']))
                checks['technical_validation']=checks['technical_validation'] and technical.get('technical_status',technical.get('status'))=='PASS'
    if 'approval' in records and policy != 'v6':
        a=read(repository_path(records['approval']['path']))
        if a.get('bundle_id')!=bundle_id or a.get('decision_source')!='user' or not a.get('confirmed_by'):
            raise ValueError('external acceptance identity/provenance missing')
        for key in ('judge_reliability_accepted','release_accepted'):
            if type(a.get(key)) is not bool:
                raise ValueError('acceptance field must be a JSON boolean: '+key)
        agreement_path=repository_path(a['agreement_path']);agreement=read(agreement_path)
        protocol_path=repository_path(a['protocol_path']);protocol=read(protocol_path)
        if sha(agreement_path)!=a['agreement_sha256'] or sha(protocol_path)!=a['protocol_sha256']:
            raise ValueError('acceptance evidence changed')
        if agreement.get('bundle_id')!=bundle_id or agreement.get('status')!='MEASURED_NOT_ACCEPTED':
            raise ValueError('agreement not measured for this bundle')
        checks['judge_human_agreement']=a['judge_reliability_accepted'] is True and not agreement.get('case_split_leakage') and any(x['split']=='holdout' for x in agreement.get('metrics',[]))
        checks['research_acceptance']=a['release_accepted'] is True and protocol.get('status')=='USER_CONFIRMED' and bool(protocol.get('acceptance_thresholds'))
    if policy == 'v6':
        return {key:checks[key] for key in V6_CHECK_KEYS}
    return checks

def bundle_files(case,preparation,runtime):
    # The reviewed rules file is named by the case declaration; default manual_v1.
    manual=manual_rules_path(preparation)
    paths=[case/'input.json',case/'ground_truth.html',case/manual]
    config=read(preparation/'evaluation_config.json')
    policy_path=resolve_policy(config,ROOT)
    paths.append(policy_path)
    if config.get('output_contract_path'):
        contract_path=repository_path(config['output_contract_path'])
        if read(contract_path)!=read(policy_path).get('output_contract'):
            raise ValueError('frozen output contract differs from selected policy')
        paths.append(contract_path)
    paths += [preparation/f for f in PREP_FILES]
    paths += [runtime/'resolver_config.json',runtime/'judge_config.json',runtime/'runtime_config.json',runtime/'dependency_plan.json',runtime/'judge_partition_plan.json']
    runtime_config=read(runtime/'runtime_config.json')
    paths += execution_support_files(runtime_config)
    if runtime_config.get('condition_transform_path'):
        transform=repository_path(runtime_config['condition_transform_path'])
        if transform.suffix!='.py':raise ValueError('condition transform must be a frozen Python module')
        paths.append(transform)
    paths += list((preparation/'gt_reference_images').glob('*.png'))
    paths += [p for folder in (HERE,HERE.parent/'preparation') for p in folder.iterdir()
              if p.is_file() and p.suffix in {'.py','.js','.json','.txt'}]
    paths += [p for p in (HERE.parent/'preparation'/'multi_case').rglob('*')
              if p.is_file() and p.suffix in {'.py','.js','.json','.txt'} and '__pycache__' not in p.parts]
    paths += [ROOT/'scripts/common/llm_client.py', ROOT/'scripts/model_output_generation/generation_common.py']
    paths += [HERE/'experiment'/'resolve_api.py']
    judge_config=read(runtime/'judge_config.json')
    protocol=judge_config.get('judge_protocol',judge_config.get('transport_protocol'))
    if protocol in {'light-judge/1.0','light-judge/1.1','light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'}:
        paths += [HERE/'experiment'/'severity.py',HERE/'experiment'/'light_severity.py']
        if protocol in {'light-judge/1.1','light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'}:paths.append(HERE/'experiment'/'light_severity_v1_1.py')
        if protocol=='light-judge/1.2.2':paths.append(HERE/'experiment'/'light_severity_v1_2_2.py')
        if isinstance(judge_config.get('light_batch_plan'),str):
            paths.append(repository_path(judge_config['light_batch_plan']))
        if protocol in {'light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'} and isinstance(judge_config.get('light_measurement_plan'),str):
            paths.append(repository_path(judge_config['light_measurement_plan']))
    return {p.resolve().relative_to(ROOT).as_posix():sha(p) for p in sorted(set(paths))}


def light_judge_identity(runtime):
    """Bind the opt-in protocol, exact fixed prompt and batch table to this release."""
    # The mandatory inventory checks config existence in actual bundles. This
    # optional metadata helper also supports legacy synthetic inventory tests.
    try:config=read(runtime/'judge_config.json')
    except FileNotFoundError:return None
    protocol=config.get('judge_protocol',config.get('transport_protocol'))
    if protocol not in {'light-judge/1.0','light-judge/1.1','light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'}:return None
    if protocol=='light-judge/1.2.2':
        from .light_judge_v1_2_2 import PROMPT_SHA256
    elif protocol=='light-judge/1.2.1':
        from .light_judge_v1_2_1 import PROMPT_SHA256
    elif protocol=='light-judge/1.2':
        from .light_judge_v1_2 import PROMPT_SHA256
    elif protocol=='light-judge/1.1':
        from .light_judge_v1_1 import PROMPT_SHA256
    else:
        from .light_judge import PROMPT_SHA256
    from .light_batching import load_plan
    plan=load_plan(config)
    identity={'judge_model':config['model'],'judge_protocol':protocol,
              'prompt_sha256':PROMPT_SHA256,'batch_plan_sha256':fingerprint(plan)}
    if protocol in {'light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'}:
        measurement=config.get('light_measurement_plan')
        if isinstance(measurement,str):measurement=read(repository_path(measurement))
        if not isinstance(measurement,dict):raise ValueError('Light 1.2 requires a frozen measurement plan')
        if (measurement.get('protocol')!=protocol or measurement.get('version')!='light-measurement-plan/'+protocol.split('/')[1]
                or measurement.get('plan_sha256')!=fingerprint({k:v for k,v in measurement.items() if k!='plan_sha256'})
                or any(e.get('status')=='REVIEW_REQUIRED' for e in measurement.get('conditions',[]))):
            raise ValueError('Light 1.2 measurement plan is not frozen and reviewed')
        identity['measurement_plan_sha256']=fingerprint(measurement)
    return identity

def release_reference(path):
    """Release records may live outside the repo; preserve an auditable location."""
    path=Path(path).resolve()
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()

def referenced_release(value):
    path=Path(value)
    return path.resolve() if path.is_absolute() else repository_path(value)

def timestamp(value,label):
    try:
        result=datetime.fromisoformat(value)
    except (TypeError,ValueError) as exc:
        raise ValueError('invalid release timestamp: '+label) from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError('release timestamp requires timezone: '+label)
    return result

def freeze(case,preparation,runtime,out,validation=None,approval=None,previous_release=None):
    if out.exists():raise ValueError('release files are immutable; choose a new version')
    if (preparation/'evidence_spec.json').is_file():
        manual=read(case/manual_rules_path(preparation))
        if manual.get('output_contract_ref'):
            config=read(preparation/'evaluation_config.json') if (preparation/'evaluation_config.json').is_file() else {}
            selected=read(resolve_policy(config,ROOT))
            if selected.get('output_contract')!=read(repository_path(config.get('output_contract_path',manual['output_contract_ref']))):
                raise ValueError('output contract mismatch: release requires an explicitly bound compatible policy')
    # Missing preparation files still fail in compile_plan/bundle_files below.
    plan=compile_plan(case,preparation,preparation/'acquisition_spec.json')
    if plan!=read(preparation/'acquisition_plan.json'):raise ValueError('stale preparation plan')
    files=bundle_files(case,preparation,runtime)
    dependencies={name:version(name) for name in DEPENDENCIES}
    paths={'case':case.resolve().relative_to(ROOT).as_posix(),
           'preparation':preparation.resolve().relative_to(ROOT).as_posix(),
           'runtime':runtime.resolve().relative_to(ROOT).as_posix()}
    bundle_id=fingerprint({'files':files,'dependencies':dependencies,'paths':paths})
    issued_at=now();frozen_at=issued_at;previous_record=None
    if previous_release is not None:
        previous_path=Path(previous_release).resolve()
        previous=validate(previous_path)
        if any(previous.get(key)!=value for key,value in
               (('bundle_id',bundle_id),('files',files),('dependencies',dependencies),('paths',paths))):
            raise ValueError('previous release is not the identical frozen bundle; cannot inherit its date')
        frozen_at=previous['frozen_at']
        if timestamp(issued_at,'issued_at')<timestamp(previous.get('issued_at',frozen_at),'previous issued_at'):
            raise ValueError('new release issuance predates its predecessor')
        previous_record={'path':release_reference(previous_path),'sha256':sha(previous_path)}
    records={}
    if validation:
        records['validation']={'path':str(validation.resolve().relative_to(ROOT)),'sha256':sha(validation)}
    if approval:
        records['approval']={'path':str(approval.resolve().relative_to(ROOT)),'sha256':sha(approval)}
    checks=readiness(bundle_id,records,'v6')
    release={'contract_version':'evaluation-release/1.1','publication_policy':'v6/2026-10-20','case_id':plan['case_id'],'bundle_id':bundle_id,
        'frozen_at':frozen_at,'issued_at':issued_at,'files':files,'dependencies':dependencies,'checks':checks,'validation_records':records,
        'publication_ready':all(checks.values()),'status':'READY' if all(checks.values()) else 'RUNNABLE_CANDIDATE',
        'paths':paths,
        'limits':['Only declared finite collectors/resolvers; unsupported routes remain UNRESOLVED.',
                  'Codex preparation only; formal execution is program/API.',
                  'Candidate freeze is not scientific acceptance.']}
    if previous_record is not None:release['previous_release']=previous_record
    config_path=preparation/'evaluation_config.json'
    if config_path.is_file() and read(config_path).get('policy_path'):
        selected=resolve_policy(read(config_path),ROOT)
        release['policy_ref']={'path':selected.relative_to(ROOT).as_posix(),'sha256':sha(selected),
                               'policy_id':read(selected)['policy_id']}
    identity=light_judge_identity(runtime)
    if identity is not None:release['judge_identity']=identity
    write(out,release);return release

def validate(path,_seen=None):
    path=Path(path).resolve()
    seen=set() if _seen is None else set(_seen)
    if path in seen:raise ValueError('release provenance cycle')
    seen.add(path)
    release=read(path)
    contract=release.get('contract_version')
    if contract not in {'evaluation-release/1.0','evaluation-release/1.1'}:raise ValueError('unknown release')
    policy='v6' if contract=='evaluation-release/1.1' else 'legacy'
    if policy=='v6' and release.get('publication_policy')!='v6/2026-10-20':raise ValueError('unknown publication policy')
    if set(release.get('checks',{}))!=(V6_CHECK_KEYS if policy=='v6' else CHECK_KEYS) or any(type(v) is not bool for v in release['checks'].values()):
        raise ValueError('invalid release check inventory')
    if set(release.get('dependencies',{}))!=set(DEPENDENCIES):raise ValueError('invalid dependency inventory')
    paths=release.get('paths',{})
    if set(paths)!={'case','preparation','runtime'}:raise ValueError('invalid release load paths')
    case,preparation,runtime=(repository_path(paths[k]) for k in ('case','preparation','runtime'))
    if not preparation.is_relative_to(case) or not runtime.is_relative_to(case):raise ValueError('case artifact path mismatch')
    if release.get('files')!=bundle_files(case,preparation,runtime):raise ValueError('release file inventory changed or incomplete')
    config_path=preparation/'evaluation_config.json'
    if config_path.is_file() and read(config_path).get('policy_path'):
        selected=resolve_policy(read(config_path),ROOT)
        expected={'path':selected.relative_to(ROOT).as_posix(),'sha256':sha(selected),'policy_id':read(selected)['policy_id']}
        if release.get('policy_ref')!=expected:raise ValueError('release policy binding mismatch')
    elif release.get('policy_ref'):
        raise ValueError('release policy reference lacks explicit configuration')
    identity=light_judge_identity(runtime)
    if identity is not None and release.get('judge_identity')!=identity:
        raise ValueError('light Judge model/protocol/prompt/batch identity changed')
    for relative,expected in release['files'].items():
        source=(ROOT/relative).resolve()
        if not source.is_relative_to(ROOT) or sha(source)!=expected:raise ValueError('release source changed: '+relative)
    for name,expected in release['dependencies'].items():
        if version(name)!=expected:raise ValueError('runtime dependency mismatch: '+name)
    if fingerprint({'files':release['files'],'dependencies':release['dependencies'],'paths':paths})!=release['bundle_id']:
        raise ValueError('release identity mismatch')
    if release['checks']!=readiness(release['bundle_id'],release.get('validation_records',{}),policy):
        raise ValueError('publication checks lack matching validation/acceptance evidence')
    if read(case/'input.json').get('case_id',case.name.split('-T')[0])!=release['case_id']:raise ValueError('release case identity mismatch')
    if release['publication_ready']!=all(release['checks'].values()):raise ValueError('publication readiness inconsistent')
    frozen=timestamp(release.get('frozen_at'),'frozen_at')
    issued=timestamp(release.get('issued_at',release.get('frozen_at')),'issued_at')
    if issued<frozen:raise ValueError('release issuance predates original freeze')
    if 'previous_release' in release:
        previous_record=release['previous_release']
        if not isinstance(previous_record,dict) or set(previous_record)!={'path','sha256'}:
            raise ValueError('invalid previous release reference')
        previous_path=referenced_release(previous_record['path'])
        if sha(previous_path)!=previous_record['sha256']:raise ValueError('previous release record changed')
        previous=validate(previous_path,_seen=seen)
        if any(previous.get(key)!=release.get(key) for key in ('bundle_id','files','dependencies','paths')):
            raise ValueError('release provenance changes the frozen bundle')
        if previous['frozen_at']!=release['frozen_at']:
            raise ValueError('release does not preserve the original freeze timestamp')
        if issued<timestamp(previous.get('issued_at',previous['frozen_at']),'previous issued_at'):
            raise ValueError('release issuance predates its predecessor')
    return release

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--case',type=Path,required=True);p.add_argument('--preparation',type=Path,required=True)
    p.add_argument('--runtime',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--validation',type=Path);p.add_argument('--approval',type=Path)
    p.add_argument('--previous-release',type=Path,help='Retain original frozen_at only for a validated identical bundle')
    a=p.parse_args();r=freeze(a.case,a.preparation,a.runtime,a.out,a.validation,a.approval,a.previous_release)
    print(r['status'],r['bundle_id'])
