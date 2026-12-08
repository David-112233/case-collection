"""Reuse accepted partial-run replies only for identical observed requests."""
from __future__ import annotations
import copy
import json
from pathlib import Path
from ..common import read,write,sha,fingerprint


def observation_identity(request):
    value=copy.deepcopy(request)
    # Attachment packaging and filesystem locations are not observations.
    value.pop('image_selection',None)
    for asset in value.get('assets',[]):
        asset.pop('path',None);asset.pop('source_asset_path',None)
    for sample in value.get('samples',[]):
        sample.pop('historical_unresolved_targets',None)
        sample.pop('historical_invalidated_targets',None)
    return fingerprint(value)


def condition_directory(run,evidence_id):
    """An interrupted successor may not have reached this Evidence yet."""
    current=Path(run).resolve();seen=set()
    while current not in seen:
        seen.add(current);candidate=current/'judge'/evidence_id
        if any(candidate.glob('part-*/request.json')):return candidate
        manifest=current/'run_manifest.json'
        if not manifest.exists():return None
        parent=read(manifest).get('parent_run')
        if not parent:return None
        current=Path(parent).resolve()
    raise ValueError('Partial resume parent cycle')


def reuse(request, prior, out, config, validate):
    if prior is None:return None
    prior=Path(prior);path=prior/'request.json'
    if not path.exists():return None
    previous=read(path)
    if observation_identity(previous)!=observation_identity(request):return None
    attempt_paths=list(reversed(sorted(prior.glob('attempt-*.json'))))
    # A prior resumed run may itself have reused the immutable API reply.
    # Follow its recorded original file only after verifying both identities;
    # never treat a copied result.json as a new authoritative API response.
    if (prior/'reuse.json').exists():
        link=read(prior/'reuse.json');original_request=Path(link['source_request']);original_attempt=Path(link['source_attempt'])
        if (original_request.exists() and original_attempt.exists()
                and sha(original_request)==link['source_request_sha256']
                and sha(original_attempt)==link['source_attempt_sha256']
                and observation_identity(read(original_request))==observation_identity(request)):
            attempt_paths.append(original_attempt)
    for attempt_path in attempt_paths:
        attempt=read(attempt_path)
        if attempt.get('validation')!='PASS' or attempt.get('model') not in config.get('accepted_response_models',[config['model']]):continue
        try:answer=validate(json.loads(attempt['content']),previous)
        except (ValueError,TypeError,KeyError):continue
        out=Path(out);out.mkdir(parents=True,exist_ok=False)
        write(out/'request.json',request);write(out/'result.json',answer)
        write(out/'reuse.json',{'source_request':str(path.resolve()),'source_request_sha256':sha(path),
            'source_attempt':str(attempt_path.resolve()),'source_attempt_sha256':sha(attempt_path),
            'observed_request_sha256':observation_identity(request),
            'boundary':'Exact criterion, scope, states, observations, image bytes and citations; only attachment/file-path encoding ignored.'})
        return answer
    return None


def prior_windows(envelope, condition, prior, make_request):
    """Retain old partition boundaries only while their complete facts match."""
    if prior is None:return [],0
    samples=envelope['samples'];windows=[];offset=0
    for path in sorted(Path(prior).glob('part-*/request.json')):
        previous=read(path);ids=[s['sample_id'] for s in previous.get('samples',[])]
        current=samples[offset:offset+len(ids)]
        if not ids or ids!=[s['sample_id'] for s in current]:break
        request,_=make_request(envelope,condition,current,previous['mode'])
        if observation_identity(request)!=observation_identity(previous):break
        windows.append(current);offset+=len(current)
    return windows,offset
