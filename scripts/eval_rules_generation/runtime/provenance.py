"""Admit existing outputs against pre-generation frozen semantic sources.

The executable bundle is issued now. Its timestamp is never presented as the
semantic freeze or generation date. No model HTML is repaired by this adapter.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from .common import ROOT, read, write, sha, manual_rules_path
from scripts.model_output_generation.generation_common import build_prompt, normalize_html_response

MODE = 'frozen-sources-existing-output/1.0'

def ref(path):
    path=Path(path).resolve()
    if not path.is_relative_to(ROOT):raise ValueError('provenance source outside repository')
    return {'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path)}

def checked(record):
    path=(ROOT/record['path']).resolve()
    if not path.is_relative_to(ROOT) or sha(path)!=record['sha256']:
        raise ValueError('generation provenance source changed')
    return path

FILE_ALIASES = {
    'input': 'input.json',
    'ground_truth': 'ground_truth.html',
    'eval_rules': 'rules_drafts/manual_v2/eval_rules.json',
}

def freeze_files(frozen):
    """Canonical relative-path -> sha256 for both freeze record schemas."""
    files = frozen.get('frozen_files')
    if files is not None:
        return dict(files)
    result = {}
    for key, value in (frozen.get('files') or {}).items():
        relative = value.get('path') if isinstance(value, dict) and value.get('path') else key
        relative = FILE_ALIASES.get(relative, relative)
        digest = value.get('sha256') if isinstance(value, dict) else value
        if not relative or not digest:
            raise ValueError('incomplete frozen file record')
        result[relative] = digest
    return result

def freeze_recorded_at(frozen):
    return frozen.get('frozen_at') or frozen.get('frozen_date') or frozen.get('date')

def freeze_template_sha(frozen):
    prompt = frozen.get('generation_prompt') or {}
    return prompt.get('template_sha256') or prompt.get('sha256')

def prompt_mode(entry):
    """'expanded' when the batch pinned one prompt text per case.

    The b27 wrapper froze a case-specific prompt file before generation instead
    of expanding a shared template at send time. In that mode the pinned prompt
    file, not the template, is the pre-generation semantic artifact.
    """
    mode = entry.get('prompt_mode', 'template')
    if mode not in {'template', 'expanded'}:
        raise ValueError('unknown generation prompt mode')
    return mode

def pinned_prompt(batch, case_name, entry):
    relative = entry.get('prompt_file') or 'frozen_prompt.txt'
    path = batch / 'cases' / case_name / relative
    if not path.is_file():
        raise ValueError('pinned generation prompt missing')
    # Universal newlines: the batch hashed the re-encoded text, not the stored bytes.
    return path, path.read_text(encoding='utf-8')

def generation_prompt(batch, case_name, entry, template, input_data):
    if prompt_mode(entry) == 'expanded':
        return pinned_prompt(batch, case_name, entry)[1]
    return build_prompt(template.read_text(encoding='utf-8'), input_data)

def freeze_upper_bound(value):
    # Date-only records cannot prove an exact intraday ordering. Use the end
    # of that date conservatively; never invent a more precise freeze time.
    if len(value)==10:return datetime.fromisoformat(value).replace(tzinfo=timezone.utc)+timedelta(days=1)
    result=datetime.fromisoformat(value)
    if result.tzinfo is None:raise ValueError('ambiguous semantic freeze time')
    return result

def freeze_time(provenance, freeze_path, frozen):
    """Return (reported value, lower bound for generation time).

    A freeze record that lacks an exact time may be paired with an explicit
    ordering-evidence record. That record must hash-bind this exact freeze file
    and may use the freeze file's real mtime; it cannot claim a time earlier
    than a recorded date or different from a recorded exact timestamp.
    """
    recorded = freeze_recorded_at(frozen)
    evidence = provenance.get('ordering_evidence')
    if evidence:
        data = read(checked(evidence))
        if data.get('freeze_sha256') != sha(freeze_path):
            raise ValueError('ordering evidence does not bind the freeze record')
        value = data.get('semantic_frozen_at')
        if not value or len(value) == 10:
            raise ValueError('ordering evidence needs an exact semantic_frozen_at')
        exact = datetime.fromisoformat(value)
        if exact.tzinfo is None:
            raise ValueError('ambiguous ordering-evidence time')
        if recorded:
            if len(recorded) == 10:
                start = datetime.fromisoformat(recorded).replace(tzinfo=timezone.utc)
                if not start <= exact < start + timedelta(days=1):
                    conflict = data.get('recorded_time_conflict') or {}
                    if conflict.get('observed_at') != value or not conflict.get('basis'):
                        raise ValueError('ordering evidence outside the recorded freeze date')
            elif datetime.fromisoformat(recorded) != exact:
                raise ValueError('ordering evidence differs from the recorded freeze time')
        return value, exact
    if not recorded:
        raise ValueError('freeze record has no time and no ordering evidence')
    return recorded, freeze_upper_bound(recorded)

def validate_existing(release,case,manifest):
    p=manifest['generation_provenance']
    if p.get('mode')=='semantic-first-generation/1.0':
        return validate_semantic(release,case,manifest)
    if p.get('mode')!=MODE:raise ValueError('unknown generation provenance mode')
    paths={k:checked(v) for k,v in p['sources'].items()}
    required={'freeze','batch_manifest','input_snapshot','rules_snapshot','prompt_template','raw_response','selection'}
    if set(paths)!=required:raise ValueError('incomplete generation provenance inventory')
    frozen=read(paths['freeze']);batch=read(paths['batch_manifest']);raw=read(paths['raw_response'])
    semantic_frozen_at,generation_floor=freeze_time(p,paths['freeze'],frozen)
    if p.get('semantic_frozen_at')!=semantic_frozen_at or p.get('executable_frozen_at')!=release['frozen_at']:
        raise ValueError('reported freeze timestamps differ from source records')
    if frozen['case_id']!=release['case_id']:raise ValueError('semantic freeze case mismatch')
    if frozen.get('status') not in {'FROZEN_BY_USER','AGENT_DECIDED'}:raise ValueError('semantic rules not frozen')
    entry=next((r for r in batch['cases'] if r['case']==case.name),None)
    if not entry:raise ValueError('case missing from generation batch')
    prep=ROOT/release['paths']['preparation']
    manual=manual_rules_path(prep)
    files=freeze_files(frozen)
    for relative,key,field in [('input.json','input_snapshot','input_sha256'),(manual,'rules_snapshot','manual_sha256')]:
        actual=sha(case/relative)
        if actual!=files.get(relative) or actual!=sha(paths[key]) or actual!=entry[field]:
            raise ValueError('frozen input/rules do not match generation and evaluation')
        if release['files'].get((case/relative).relative_to(ROOT).as_posix())!=actual:
            raise ValueError('semantic sources missing from executable release')
    if sha(case/'ground_truth.html')!=files['ground_truth.html']:
        raise ValueError('frozen GT changed')
    batch_dir=paths['batch_manifest'].parent
    if prompt_mode(entry)=='template':
        if sha(paths['prompt_template'])!=freeze_template_sha(frozen) or sha(paths['prompt_template'])!=batch['prompt_template_sha256']:
            raise ValueError('generation prompt template changed')
    else:
        pinned,text=pinned_prompt(batch_dir,case.name,entry)
        recorded_prompt=frozen.get('generation_prompt') or {}
        stored=sha(pinned);normalized=hashlib.sha256(text.encode('utf-8')).hexdigest()
        if recorded_prompt.get('sha256') not in {stored,normalized}:
            raise ValueError('pinned generation prompt differs from the frozen prompt')
    prompt=generation_prompt(batch_dir,case.name,entry,paths['prompt_template'],read(paths['input_snapshot']))
    prompt_hash=hashlib.sha256(prompt.encode('utf-8')).hexdigest()
    if prompt_hash!=raw['prompt_sha256'] or prompt_hash!=manifest['generation_prompt_sha256']:
        raise ValueError('original generation prompt mismatch')
    if Path(manifest['generation_prompt_path']).read_bytes()!=prompt.encode('utf-8'):
        raise ValueError('reconstructed prompt is not original prompt')
    chosen=next(r for r in read(paths['selection'])['cases'] if r['case']==case.name)['models'][manifest['model_id']]
    if checked(ref(ROOT/chosen['raw_response_file']))!=paths['raw_response']:
        raise ValueError('selected response identity mismatch')
    if raw['case']!=case.name or raw['requested_model']!=manifest['model_id'] or raw['response_model']!=manifest['response_model']:
        raise ValueError('generation model/case identity mismatch')
    if raw['response_id']!=chosen['response_id'] or raw['response_id']!=manifest['generation_response_id']:
        raise ValueError('generation response ID mismatch')
    generated=datetime.fromtimestamp(raw['created'],timezone.utc)
    if generated.isoformat()!=manifest['generated_at']:raise ValueError('generation timestamp changed')
    if generated<generation_floor:raise ValueError('generation predates provable semantic freeze')
    created=datetime.fromisoformat(batch['created_at_utc'])
    if created.tzinfo is None or generated<created:raise ValueError('generation predates batch snapshot')
    output=Path(manifest['output_path']).resolve()
    if output!=(ROOT/chosen['output_file']).resolve() or sha(output)!=chosen['output_sha256']:
        raise ValueError('selected output changed')
    if output.read_text(encoding='utf-8')!=normalize_html_response(raw['content']):
        raise ValueError('output differs from original normalized response')
    response=raw.get('raw_response',{})
    if isinstance(response,str):response=json.loads(response)
    if response.get('id')!=raw['response_id'] or response.get('created')!=raw['created'] or response.get('model')!=raw['response_model']:
        raise ValueError('raw response metadata mismatch')
    if response['choices'][0]['message']['content']!=raw['content']:
        raise ValueError('raw response content mismatch')
    if manifest['evaluation_bundle_id']!=release['bundle_id']:raise ValueError('evaluation bundle mismatch')
    return output

def create_manifest(release_path,batch_path,model,out,ordering_evidence=None):
    from .release import validate
    release=validate(release_path);case=ROOT/release['paths']['case'];batch=Path(batch_path).resolve()
    if out.exists():raise ValueError('subject manifests are immutable; choose a new path')
    selection=batch/'generation_summary.json'
    selected=next(r for r in read(selection)['cases'] if r['case']==case.name)['models'][model]
    raw_path=ROOT/selected['raw_response_file'];raw=read(raw_path)
    snapshot=batch/'cases'/case.name;freeze=snapshot/'FREEZE_v2.json'
    entry=next((r for r in read(batch/'manifest.json')['cases'] if r['case']==case.name),None)
    if not entry:raise ValueError('case missing from generation batch')
    manual=manual_rules_path(ROOT/release['paths']['preparation'])
    template=batch/'output_prompt_v1.txt'
    prompt_path=out.with_suffix('.prompt.txt')
    if prompt_path.exists():raise ValueError('prompt snapshot already exists')
    prompt_path.parent.mkdir(parents=True,exist_ok=True)
    prompt_path.write_bytes(generation_prompt(batch,case.name,entry,template,read(snapshot/'input.json')).encode('utf-8'))
    provenance={'mode':MODE,'sources':{k:ref(v) for k,v in {
        'freeze':freeze,'batch_manifest':batch/'manifest.json','input_snapshot':snapshot/'input.json',
        'rules_snapshot':snapshot/manual,'prompt_template':template,'raw_response':raw_path,'selection':selection}.items()},
        'executable_frozen_at':release['frozen_at'],
        'boundary':'Semantic sources frozen before generation; executable evaluator prepared afterwards under user authorization 2026-10-20. No claim of pre-generation executor or Judge freeze.'}
    if ordering_evidence is not None:
        provenance['ordering_evidence']=ref(ordering_evidence)
    semantic_frozen_at,_=freeze_time(provenance,freeze,read(freeze))
    provenance['semantic_frozen_at']=semantic_frozen_at
    manifest={'contract_version':'subject-manifest/1.1','case_id':release['case_id'],'subject_kind':'model_output',
        'model_id':model,'response_model':raw['response_model'],'generation_response_id':raw['response_id'],
        'output_path':str((ROOT/selected['output_file']).resolve()),'output_sha256':selected['output_sha256'],
        'input_sha256':sha(snapshot/'input.json'),'generation_prompt_path':str(prompt_path.resolve()),
        'generation_prompt_sha256':sha(prompt_path),'generated_at':datetime.fromtimestamp(raw['created'],timezone.utc).isoformat(),
        'evaluation_bundle_id':release['bundle_id'],'generation_provenance':provenance}
    validate_existing(release,case,manifest)
    write(out,manifest)
    return manifest

RULES_CLARIFICATION='manual-rules-user-clarification/1.0'
_ACCEPTED_SOURCE_CHANGES={}  # (path, frozen sha) -> verified current sha
CLARIFIABLE_FIELDS={'check','user_clarification_20261117'}


def _rules_bytes(rules,serialization):
    text=json.dumps(rules,ensure_ascii=False,indent=serialization['indent'])+('\n' if serialization['trailing_newline'] else '')
    return text.replace('\n','\r\n').encode('utf-8') if serialization['line_ending']=='CRLF' else text.encode('utf-8')


def register_rules_clarification(frozen,record):
    """Admit a user wording clarification of manual rules made after generation.

    The record lists every changed field with its frozen and current value.
    Reversing those changes on the current rules must reproduce the frozen
    bytes exactly, so nothing else can differ. The generation prompt must not
    contain any frozen rule text (rules are never sent to the generator).
    """
    from scripts.model_output_generation import semantic_generation as sg
    frozen_manual=frozen['sources']['manual']
    if (record.get('policy')!=RULES_CLARIFICATION or record.get('frozen_manual')!=frozen_manual
            or record['current_manual']['path']!=frozen_manual['path']):
        raise ValueError('rules clarification does not match the semantic freeze')
    current=checked(record['current_manual']);rules=read(current)
    requirements={r['id']:r for r in rules['static_requirements']+rules.get('dynamic_requirements',[])}
    prompt=(ROOT/frozen['sources']['expanded_prompt']['path']).read_text(encoding='utf-8')
    for change in record['changes']:
        if change['field'] not in CLARIFIABLE_FIELDS:
            raise ValueError('rules clarification may only change check wording and its note')
        condition=[c for c in requirements[change['requirement']]['mandatory_evidence'] if c['id']==change['condition']]
        if len(condition)!=1 or condition[0].get(change['field'])!=change['current']:
            raise ValueError('rules clarification current value mismatch')
        if change['frozen'] is None: del condition[0][change['field']]
        else:
            if change['frozen'] in prompt: raise ValueError('frozen rule text was part of the generation prompt')
            condition[0][change['field']]=change['frozen']
    if hashlib.sha256(_rules_bytes(rules,record['serialization'])).hexdigest()!=frozen_manual['sha256']:
        raise ValueError('reversing the clarification does not reproduce the frozen rules')
    _ACCEPTED_SOURCE_CHANGES[(frozen_manual['path'],frozen_manual['sha256'])]=record['current_manual']['sha256']
    if not getattr(sg.checked,'accepts_clarified_rules',False):
        original=sg.checked
        def clarified_checked(source,_original=original):
            current=_ACCEPTED_SOURCE_CHANGES.get((source.get('path'),source.get('sha256')))
            return _original({'path':source['path'],'sha256':current} if current else source)
        clarified_checked.accepts_clarified_rules=True
        sg.checked=clarified_checked
    return record['current_manual']['sha256']


def register_manifest_clarification(manifest):
    p=manifest['generation_provenance']
    if 'rules_clarification' not in p: return None
    return register_rules_clarification(read(checked(p['sources']['freeze'])),p['rules_clarification'])


def validate_semantic(release,case,manifest):
    """Bind newly generated immutable semantic-first artifacts to a later executor."""
    from scripts.model_output_generation import semantic_generation as sg
    p=manifest['generation_provenance']
    clarified=register_manifest_clarification(manifest)
    if set(p['sources'])!={'freeze','receipt'}:
        raise ValueError('semantic provenance inventory mismatch')
    frozen_path=checked(p['sources']['freeze']);receipt_path=checked(p['sources']['receipt'])
    frozen=sg.validate_freeze(frozen_path);receipt=read(receipt_path)
    from .semantic_policy_compatibility import validate_binding
    validate_binding(release,frozen,p.get('policy_compatibility'))
    if receipt.get('status') not in {'COMPLETE','INCOMPLETE_OUTPUT'} or receipt.get('mode')!=sg.MODE:
        raise ValueError('generation receipt is not complete')
    if checked(receipt['sources']['freeze'])!=frozen_path or receipt['semantic_bundle_id']!=frozen['semantic_bundle_id']:
        raise ValueError('receipt semantic identity mismatch')
    if frozen['case_id']!=release['case_id'] or receipt['case_id']!=release['case_id']:
        raise ValueError('semantic case mismatch')
    if (ROOT/frozen['case']).resolve()!=case.resolve():
        raise ValueError('evaluation case differs from semantic snapshot')
    if p['semantic_frozen_at']!=frozen['frozen_at'] or p['executable_frozen_at']!=release['frozen_at']:
        raise ValueError('freeze timestamp mismatch')
    if manifest['evaluation_bundle_id']!=release['bundle_id']:
        raise ValueError('evaluation bundle mismatch')
    if datetime.fromisoformat(receipt['generated_at'])<=datetime.fromisoformat(frozen['frozen_at']):
        raise ValueError('generation did not follow semantic freeze')
    paths={key:checked(value) for key,value in receipt['sources'].items()}
    if set(paths)!={'freeze','response','output','prompt','request'}:
        raise ValueError('receipt artifact inventory mismatch')
    raw=read(paths['response']);request=read(paths['request'])
    if receipt['status']=='INCOMPLETE_OUTPUT':
        admission=raw_gate_intake(frozen,receipt,raw)
        if p.get('raw_gate_intake')!=admission:
            raise ValueError('raw response gate intake declaration missing or changed')
    elif 'raw_gate_intake' in p:
        raise ValueError('unexpected raw response gate intake declaration')
    if raw['content'].encode('utf-8')!=paths['output'].read_bytes():
        raise ValueError('HTML differs from original unmodified response')
    raw_response=raw.get('raw_response')
    if raw_response:
        wire=json.loads(raw_response) if isinstance(raw_response,str) else raw_response
        if (wire.get('id')!=raw['response_id'] or wire.get('model')!=raw['response_model'] or
            wire['choices'][0]['message']['content']!=raw['content']):
            raise ValueError('raw API response mismatch')
    for key,source in [('input','input.json'),('ground_truth','ground_truth.html')]:
        if sha(case/source)!=frozen['sources'][key]['sha256']:
            raise ValueError('semantic source differs from evaluation')
    prep=ROOT/release['paths']['preparation']
    manual_sha=clarified or frozen['sources']['manual']['sha256']
    if sha(case/manual_rules_path(prep))!=manual_sha:
        raise ValueError('manual rules differ from semantic freeze')
    # The executable release must include semantic input, GT, rules and policies.
    for key in ('input','manual','ground_truth','output_contract','evaluation_policy'):
        record=frozen['sources'][key]
        if release['files'].get(record['path'])!=(manual_sha if key=='manual' else record['sha256']):
            raise ValueError('semantic source not bound in executable release: '+key)
    if ref(paths['prompt'])['sha256']!=frozen['sources']['expanded_prompt']['sha256']:
        raise ValueError('generation prompt differs from semantic freeze')
    if request['prompt']['sha256']!=sha(paths['prompt']) or request['started_at']!=receipt['generated_at']:
        raise ValueError('request provenance mismatch')
    if request['sdk_max_retries']!=0 or request['model']!=receipt['model_id']:
        raise ValueError('request configuration differs')
    if manifest['generation_prompt_sha256']!=sha(paths['prompt']) or Path(manifest['generation_prompt_path']).resolve()!=paths['prompt']:
        raise ValueError('manifest prompt mismatch')
    if manifest['output_sha256']!=sha(paths['output']) or Path(manifest['output_path']).resolve()!=paths['output']:
        raise ValueError('manifest output mismatch')
    for key in ('model_id','response_model','generation_response_id','generated_at'):
        if manifest[key]!=receipt[key]:raise ValueError('manifest response identity mismatch')
    if raw['requested_model']!=receipt['model_id'] or raw['response_model']!=receipt['response_model'] or raw['response_id']!=receipt['generation_response_id']:
        raise ValueError('receipt response identity mismatch')
    if manifest['input_sha256']!=frozen['sources']['input']['sha256']:
        raise ValueError('manifest input mismatch')
    return paths['output']


def raw_gate_intake(frozen,receipt,raw):
    """Admit original stopped responses to G1/G4 without normalizing their text.

    Generator format checks are not scoring gates. This adapter leaves their
    historical receipt status unchanged and validates a separate intake claim.
    """
    from decimal import Decimal, InvalidOperation
    from types import SimpleNamespace
    from scripts.model_output_generation import semantic_generation as sg
    from bailian_generation import build_usage_record
    if receipt.get('status')!='INCOMPLETE_OUTPUT' or raw.get('finish_reason')!='stop':
        raise ValueError('raw gate intake requires a normally stopped original response')
    if not isinstance(raw.get('content'),str) or not raw['content'].strip():
        raise ValueError('raw gate intake lacks original content')
    try:
        wire=json.loads(raw['raw_response']) if isinstance(raw['raw_response'],str) else raw['raw_response']
        choice=wire['choices'][0]
        if (not wire.get('id') or wire['id']!=raw['response_id'] or wire['model']!=raw['response_model']
            or type(wire['created']) is not int or wire['created']!=raw['created']
            or choice['finish_reason']!='stop' or choice['message']['content']!=raw['content']):
            raise ValueError('raw gate intake wire metadata mismatch')
        usage=wire['usage'];captured=raw['usage']
        for key in ('prompt_tokens','completion_tokens'):
            if type(usage.get(key)) is not int or usage[key]<0 or captured.get(key)!=usage[key]:
                raise ValueError('raw gate intake usage missing or inconsistent')
        if usage['prompt_tokens']<=0:
            raise ValueError('raw gate intake prompt usage absent')
        # The usage object recorded by the SDK may include null optional fields;
        # compare billing fields, not serialization-specific optional defaults.
        wire_cached=(usage.get('prompt_tokens_details') or {}).get('cached_tokens',0) or 0
        captured_cached=(captured.get('prompt_tokens_details') or {}).get('cached_tokens',0) or 0
        if type(wire_cached) is not int or not 0<=wire_cached<=usage['prompt_tokens'] or wire_cached!=captured_cached:
            raise ValueError('raw gate intake cached usage mismatch')
        amount=Decimal(str(receipt['cost_cny']))
        if not amount.is_finite() or amount<0:
            raise ValueError('raw gate intake cost unknown')
        result=SimpleNamespace(usage=captured,model=raw['response_model'],created=raw['created'],
                               response_id=raw['response_id'],finish_reason=raw['finish_reason'])
        priced=build_usage_record(sg.profile(receipt['model_id']),frozen['case_id'],result,receipt['model_id'])
        if amount!=Decimal(priced['cost_cny']):
            raise ValueError('raw gate intake cost does not match original provider usage')
    except (KeyError,TypeError,IndexError,InvalidOperation,json.JSONDecodeError) as exc:
        raise ValueError('raw gate intake requires complete wire response, usage and known cost') from exc
    return {'policy':'raw-response-gate-intake/1.0','original_receipt_status':'INCOMPLETE_OUTPUT',
            'finish_reason':'stop','raw_bytes_preserved':True,
            'boundary':'Original response admitted to G1/G4 without HTML repair or removal of Markdown fences. Generator format status is preserved, not a scoring decision.'}


def bind_semantic(release_path,receipt_path,out,policy_compatibility=None,rules_clarification=None):
    from .release import validate
    release=validate(release_path);receipt=read(receipt_path)
    frozen_path=checked(receipt['sources']['freeze']);frozen=read(frozen_path)
    clarification=read(rules_clarification) if rules_clarification else None
    if clarification: register_rules_clarification(frozen,clarification)
    output=checked(receipt['sources']['output']);prompt=checked(receipt['sources']['prompt'])
    manifest={'contract_version':'subject-manifest/1.1','case_id':release['case_id'],
        'subject_kind':'model_output','model_id':receipt['model_id'],'response_model':receipt['response_model'],
        'generation_response_id':receipt['generation_response_id'],'generated_at':receipt['generated_at'],
        'output_path':str(output),'output_sha256':sha(output),
        'input_sha256':frozen['sources']['input']['sha256'],'generation_prompt_path':str(prompt),
        'generation_prompt_sha256':sha(prompt),'evaluation_bundle_id':release['bundle_id'],
        'generation_provenance':{'mode':'semantic-first-generation/1.0',
          'semantic_frozen_at':frozen['frozen_at'],'executable_frozen_at':release['frozen_at'],
          'sources':{'freeze':ref(frozen_path),'receipt':ref(receipt_path)},
          'boundary':frozen['execution_boundary']}}
    if clarification: manifest['generation_provenance']['rules_clarification']=clarification
    if policy_compatibility is not None:
        from .semantic_policy_compatibility import admission_for
        manifest['generation_provenance']['policy_compatibility']=admission_for(release,frozen,policy_compatibility)
    if receipt.get('status')=='INCOMPLETE_OUTPUT':
        manifest['generation_provenance']['raw_gate_intake']=raw_gate_intake(
            frozen,receipt,read(checked(receipt['sources']['response'])))
    validate_semantic(release,ROOT/release['paths']['case'],manifest)
    from scripts.model_output_generation.semantic_generation import write as immutable_write
    immutable_write(out,manifest)
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--release',type=Path,required=True);p.add_argument('--batch',type=Path,required=True)
    p.add_argument('--model',required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--ordering-evidence',type=Path,
                   help='hash-bound exact freeze ordering record for date-only/undated FREEZE_v2')
    a=p.parse_args();create_manifest(a.release,a.batch,a.model,a.out,a.ordering_evidence);print('Verified existing output provenance:',a.out)
