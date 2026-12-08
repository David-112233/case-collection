"""Small shared runtime IO; evidence directories are append-only per attempt."""
from __future__ import annotations
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def manual_rules_path(preparation):
    spec=read(Path(preparation)/'evidence_spec.json')
    config_path=Path(preparation)/'evaluation_config.json'
    config=read(config_path) if config_path.exists() else {}
    a=spec.get('manual_path');b=config.get('manual_rules_path')
    if a and b and a!=b:raise ValueError('conflicting manual rules paths')
    result=a or b or 'rules_drafts/manual_v1/eval_rules.json'
    if Path(result).is_absolute() or '..' in Path(result).parts:raise ValueError('invalid manual rules path')
    return result


def apply_condition_transform(config,release,compiled,plan,packet,rows):
    """Run an explicitly frozen case fact adapter before any Judge request."""
    import copy
    import importlib.util
    import sys
    relative=config.get('condition_transform_path')
    if not relative:return rows
    path=(ROOT/relative).resolve()
    if not path.is_relative_to(ROOT) or path.suffix!='.py':
        raise ValueError('invalid condition transform path')
    expected=release.get('files',{}).get(path.relative_to(ROOT).as_posix())
    if not expected or sha(path)!=expected:
        raise ValueError('condition transform is not bound to this release')
    name='_frozen_condition_transform_'+expected
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    try:
        spec.loader.exec_module(module)
        result=module.transform(*copy.deepcopy((compiled,plan,packet,rows)))
    finally:
        sys.modules.pop(name,None)
    identity=lambda values:[(r['evidence_id'],r['requirement_id'],r['condition_id'],r.get('mandatory',True)) for r in values]
    if not isinstance(result,list) or identity(result)!=identity(rows):
        raise ValueError('condition transform changed Evidence identity or order')
    return result

def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()

def now():
    return datetime.now(timezone.utc).isoformat()

def contained(directory, relative):
    path = (Path(directory) / relative).resolve()
    if not path.is_relative_to(Path(directory).resolve()):
        raise ValueError("path escapes artifact directory")
    return path

def new_directory(path):
    path = Path(path)
    path.mkdir(parents=True, exist_ok=False)
    return path

def error_record(exc, local=False):
    # Transport exceptions can contain credentials/headers. Do not serialize str(exc).
    reason=str(exc)[:1200] if local and isinstance(exc,ValueError) else "Stage failed; original evidence retained. Check the stage and error type."
    result={"error_type": type(exc).__name__, "status_code": getattr(exc, "status_code", None),
            "reason": reason, "at": now()}
    if getattr(exc,'safe_detail',None):result['provider_error']=exc.safe_detail
    return result

def validate_contract(name,value):
    from jsonschema import Draft202012Validator,FormatChecker
    schema=read(HERE/'runtime_contracts.schema.json')
    Draft202012Validator({**schema,'$ref':'#/$defs/'+name},format_checker=FormatChecker()).validate(value)
