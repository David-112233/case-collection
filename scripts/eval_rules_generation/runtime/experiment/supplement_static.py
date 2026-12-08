"""Collect genuinely stable initial evidence and merge without losing old IDs."""
from __future__ import annotations
import argparse,copy,hashlib,json,os,shutil
from pathlib import Path
from ...preparation.policy import read_json
from ...preparation.multi_case.storage import save_json
from ...preparation.evidence_packet import link_conditions,validate_packet
from ...preparation.multi_case.coverage import audit_steps
from .multi_capture import collect

STATIC='static_initial_no_hover_no_focus'

def digest(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def effective_plan(case,base,packet):
    candidates=[base/'acquisition_plan.json']
    if (base/'run_manifest.json').exists():
        value=read_json(base/'run_manifest.json').get('plan_path')
        if value:candidates.append(Path(value))
    candidates.append(case/'evaluation_preparation/v1/acquisition_plan.json')
    for path in candidates:
        if path.exists() and digest(path)==packet['plan_sha256']:return path
    raise ValueError('cannot identify exact source sampling plan')

def link_file(source,destination):
    destination.parent.mkdir(parents=True,exist_ok=True)
    try:os.link(source,destination)
    except OSError:shutil.copyfile(source,destination)

def merge(case,base,patch,out,plan_path,*,allowed_identity_updates=None,replaced_states=None):
    if out.exists():raise ValueError('new merged directory required')
    before_hash=digest(base/'evidence_packet.json');packet=read_json(base/'evidence_packet.json');extra=read_json(patch/'evidence_packet.json');plan=read_json(plan_path)
    for key in ('case_id','plan_sha256','plan_sources'):
        if packet[key]!=extra[key]:raise ValueError('supplement identity mismatch: '+key)
    if packet['subject']!=extra['subject']:raise ValueError('subject identity changed in supplement')
    allowed=set(allowed_identity_updates or [])
    before_targets=packet['resolution']['targets'];after_targets=extra['resolution']['targets']
    if set(before_targets)!=set(after_targets):raise ValueError('target registry changed in supplement')
    for key in before_targets:
        if before_targets[key]==after_targets[key]:continue
        if key not in allowed or before_targets[key]['status']=='RESOLVED' or after_targets[key]['status']!='RESOLVED':
            raise ValueError('unapproved target identity change: '+key)
    if allowed:packet['resolution']=extra['resolution']
    replaced=set(replaced_states or [STATIC])
    if not replaced<=plan['state_templates'].keys():raise ValueError('unknown replacement state')
    out.mkdir(parents=True)
    for asset in packet['assets']:
        old=asset['path'];new='base/'+old;link_file(base/old,out/new);asset['path']=new
    old_sample_ids={s['sample_id'] for s in packet['samples']}
    for sample in packet['samples']:
        for key in allowed:
            if key not in sample['snapshot']['targets']:continue
            rows=sample['snapshot']['targets'][key]
            if before_targets[key]['status']=='RESOLVED' or rows:
                raise ValueError('identity repair cannot rewrite previously observed target facts')
            # An old empty unresolved placeholder is not an observation under
            # the new identity. Retain it explicitly as history, never backfill
            # that sample with newly discovered objects or erase its provenance.
            sample.setdefault('historical_unresolved_targets',{})[key]={
                'observed_rows':rows,'status':before_targets[key]['status'],
                'parent_packet_sha256':before_hash}
            del sample['snapshot']['targets'][key]
    sample_map={s['sample_id']:f"s{len(packet['samples'])+i:04d}" for i,s in enumerate(extra['samples'])}
    asset_map={a['asset_id']:f"a{len(packet['assets'])+i:05d}" for i,a in enumerate(extra['assets'])}
    if set(sample_map.values())&old_sample_ids or set(asset_map.values())&{a['asset_id'] for a in packet['assets']}:raise ValueError('new IDs collide with base')
    for asset in extra['assets']:
        asset['asset_id']=asset_map[asset['asset_id']]
        if asset.get('sample_id'):asset['sample_id']=sample_map[asset['sample_id']]
        old=asset['path'];asset['path']='supplement/'+old;link_file(patch/old,out/asset['path']);packet['assets'].append(asset)
    for sample in packet['samples']:
        for raw in sample.get('stability',{}).get('raw_observations',[]):
            old=raw['path'];link_file(base/old,out/('base/'+old));raw['path']='base/'+old
    for sample in extra['samples']:
        sample['sample_id']=sample_map[sample['sample_id']];sample['asset_ids']=[asset_map[i] for i in sample['asset_ids']]
        for raw in sample.get('stability',{}).get('raw_observations',[]):
            old=raw['path'];raw['path']='supplement/'+old;link_file(patch/old,out/raw['path'])
        packet['samples'].append(sample)
    # The original samples/IDs/bytes remain; only active condition links prefer
    # the new static observation. Old API references can still be audited.
    usable=[s for s in packet['samples'] if not (s['sample_id'] in old_sample_ids and replaced.intersection(s['state_templates']))]
    packet['conditions']=link_conditions(plan,usable,packet['resolution'])
    packet['collector_status']='CAPTURE_COMPLETED' if all(c['capture_status']=='CAPTURED' for c in packet['conditions']) else 'INCOMPLETE'
    packet['supplement_provenance']={'parent_capture_directory':str(base.resolve()),'parent_packet_sha256':before_hash,
        'supplement_directory':str(patch.resolve()),'supplement_packet_sha256':digest(patch/'evidence_packet.json'),
        'preserved_base_sample_ids':True,'preserved_base_asset_ids_and_bytes':True,'replaced_active_states':sorted(replaced),
        'identity_updates':sorted(allowed),
        'old_static_sample_ids':[s['sample_id'] for s in packet['samples'] if s['sample_id'] in old_sample_ids and STATIC in s['state_templates']]}
    audit_steps(plan,packet);validate_packet(packet)
    shutil.copyfile(plan_path,out/'acquisition_plan.json');save_json(out/'subject_manifest.json',packet['subject']);save_json(out/'target_bindings.json',packet['resolution'])
    link_file(base/'original.html',out/'original.html')
    if (base/'initial.png').exists():link_file(base/'initial.png',out/'initial.png')
    summary={'status':packet['collector_status'],'case_id':case.name,'model_id':packet['subject']['model_id'],
             'counts':{'samples':len(packet['samples']),'assets':len(packet['assets']),'conditions':len(packet['conditions']),
                       'captured_conditions':sum(c['capture_status']=='CAPTURED' for c in packet['conditions']),
                       'stable_supplement_samples':sum(s.get('stability',{}).get('status')=='PASS' for s in extra['samples'])},
             'parent_capture_directory':str(base.resolve()),'parent_packet_sha256':before_hash,'formal_final_score':None}
    # Large trace packets (115 exceeds 3 GiB) must not allocate an additional
    # full JSON string while the parsed packet is already resident.
    with (out/'evidence_packet.json').open('w',encoding='utf-8',newline='\n') as stream:
        json.dump(packet,stream,ensure_ascii=False,indent=2);stream.write('\n')
    save_json(out/'acquisition_check.json',summary)
    save_json(out/'run_manifest.json',{'status':'COMPLETED','source_path':str(base/'original.html'),'plan_path':str((out/'acquisition_plan.json').resolve()),
        'plan_sha256':digest(plan_path),'parent_capture_directory':str(base.resolve()),'parent_packet_sha256':before_hash,'result':summary,'formal_final_score':None})
    if digest(base/'evidence_packet.json')!=before_hash:raise ValueError('base evidence unexpectedly changed')
    return summary

def supplement(case,base,patch,out):
    case,base,patch,out=map(lambda p:Path(p).resolve(),(case,base,patch,out))
    packet=read_json(base/'evidence_packet.json');plan_path=effective_plan(case,base,packet);plan=read_json(plan_path)
    certificate=base/'target_bindings.json'
    if not certificate.exists():
        certificate=case/'evaluation_runtime/experiment/static_specs'/(digest(base/'evidence_packet.json')[:16]+'-certificate.json')
        save_json(certificate,packet['resolution'])
    scenario=plan['state_templates'][STATIC]['scenario']
    model_id=packet['subject']['model_id']
    # merge() loads the base once; do not retain a second multi-GiB parsed copy.
    del packet
    collect(case,base/'original.html',patch,model_id,certificate_path=certificate,scenarios=[scenario],api_resolve=False,plan_override=plan_path)
    return merge(case,base,patch,out,plan_path)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('case','base','patch','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();print(json.dumps(supplement(a.case,a.base,a.patch,a.out),ensure_ascii=False))
