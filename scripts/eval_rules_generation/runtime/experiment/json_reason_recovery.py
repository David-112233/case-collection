"""Explicit local recovery for one observed fixed-schema JSON quoting defect.

Not installed as a general response parser. The caller must retain raw bytes,
record this derivation and run the original severity schema/reference validator.
"""
from __future__ import annotations

import hashlib
import json
import re

from .severity import validate_answer


def recover_reason(raw,request):
    """Only insert escapes into a uniquely bounded plain reason string."""
    def unique_object(pairs):
        if len({key for key,_ in pairs})!=len(pairs):
            raise ValueError('Duplicate JSON fields make the response ambiguous.')
        return dict(pairs)
    load=lambda text:json.loads(text,object_pairs_hook=unique_object)
    try:
        load(raw)
    except json.JSONDecodeError:
        pass
    else:
        raise ValueError('Already valid JSON does not need this limited repair.')
    starts=list(re.finditer(r'"reason"\s*:\s*"',raw))
    ends=list(re.finditer(r'"\s*,\s*"evidence_refs"\s*:',raw))
    if len(starts)!=1 or len(ends)!=1 or starts[0].end()>ends[0].start():
        raise ValueError('Reason field boundaries are not unique.')
    start,end=starts[0].end(),ends[0].start()
    reason=raw[start:end]
    if '\\' in reason or any(ord(c)<32 for c in reason) or '"' not in reason:
        raise ValueError('Only plain reason text with unescaped quotes is supported.')
    # Everything outside reason must already parse under the exact fixed schema.
    skeleton=load(raw[:start]+'FORMAT_PLACEHOLDER'+raw[end:])
    if list(skeleton)!=['evidence_id','status','deduction','level','reason','evidence_refs']:
        raise ValueError('Unsupported field order, missing fields, or extra fields.')
    escaped=json.dumps(reason,ensure_ascii=False)[1:-1]
    repaired=raw[:start]+escaped+raw[end:]
    answer=load(repaired)
    if answer['reason']!=reason:
        raise ValueError('Reason character content must remain exactly unchanged.')
    if {k:v for k,v in answer.items() if k!='reason'}!={k:v for k,v in skeleton.items() if k!='reason'}:
        raise ValueError('Non-reason fields changed.')
    validated=validate_answer(answer,request)
    digest=lambda text:hashlib.sha256(text.encode('utf-8')).hexdigest()
    return {'status':'LOCALLY_RECOVERED_AND_SCHEMA_VALIDATED',
            'method':'escape-only-uniquely-bounded-plain-reason/1.0',
            'raw_content_sha256':digest(raw),'repaired_content_sha256':digest(repaired),
            'repaired_content':repaired,'validated_answer':validated,
            'reason_character_content_unchanged':True,
            'outside_reason_bytes_unchanged':True,
            'inserted_escape_count':reason.count('"'),
            'boundary':'No API call, numeric choice, new evidence, semantic text edit, or general JSON repair.'}
