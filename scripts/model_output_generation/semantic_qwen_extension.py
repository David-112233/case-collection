"""Frozen, additive Qwen 3.8 Max adapter; never overrides old profiles.

The original semantic generator and existing runtime files stay unchanged.
Import/register alone never loads credentials. Generation is dry-run by default.
"""
from __future__ import annotations
import argparse
import copy
import importlib
import json
from decimal import Decimal
from pathlib import Path

from . import semantic_generation as sg

MODEL = 'qwen3.8-max'
MODULE = 'generate_qwen_output'
CONTRACT = 'semantic-profile-extension/1.0'
SELF = Path(__file__).resolve()
CORE_PROFILES = {'kimi-k3': 'generate_kimi_k3_output', 'glm-5.3': 'generate_glm_5_3_output',
                 'deepseek-v4-pro-0813': 'generate_deepseek_output'}


def register():
    """Idempotently add this exact profile; reject any conflicting registration."""
    if any(sg.PROFILES.get(key) != module for key, module in CORE_PROFILES.items()):
        raise ValueError('original profile registration changed; extension cannot override it')
    if MODEL in sg.PROFILES and sg.PROFILES[MODEL] != MODULE:
        raise ValueError('Qwen profile already registered with another module')
    p = importlib.import_module(MODULE).PROFILE
    if p.label != MODEL:
        raise ValueError('Qwen profile label mismatch')
    if p.env_path.resolve() != (sg.ROOT / 'scripts/.env.qwen').resolve():
        raise ValueError('Qwen generation must use the explicitly selected .env.qwen profile')
    if MODEL not in sg.PROFILES:
        sg.PROFILES[MODEL] = MODULE
    return p


def freeze(round_dir, case, manual, template, output_contract, evaluation_policy, out,
           *, cap_cny='1.3', authority='User authorized Qwen 3.8 Max replacement; preparation only; no API execution; user-approved round cap35'):
    register()
    out = Path(out).resolve()
    if out.exists():
        raise ValueError('final extension freeze is immutable; choose a new path')
    if not Decimal(str(cap_cny)).is_finite() or Decimal(str(cap_cny)) <= 0:
        raise ValueError('positive finite allocation required')
    assembly_dir = out.parent / (out.stem + '.assembly')
    assembly_dir.mkdir(parents=True, exist_ok=False)
    base_path = assembly_dir / 'base.json'
    # This private construction artifact is immediately wrapped in a format
    # which the original validate_freeze rejects (no top-level bundle ID).
    # Only the separate final record is an executable extension freeze.
    base = sg.freeze(round_dir, case, manual, template, output_contract, evaluation_policy,
                     base_path, plan={MODEL: {'cap_cny': str(cap_cny), 'max_tokens': 32768}},
                     authority=authority)
    assembly = {'contract_version': 'semantic-profile-extension-assembly/1.0',
                'execution_allowed': False, 'status': 'ASSEMBLY_ONLY_NOT_EXECUTABLE',
                'base_freeze': base}
    sg.write(base_path, assembly, replace=True)
    final = copy.deepcopy(base)
    final.pop('semantic_bundle_id')
    final['frozen_at'] = sg.now()
    final['generator_sources'][SELF.name] = sg.ref(SELF)
    profile_source = sg.HERE / (MODULE + '.py')
    final['generator_sources'][profile_source.name] = sg.ref(profile_source)
    final['profile_extension'] = {
        'contract_version': CONTRACT, 'model_id': MODEL, 'profile_module': MODULE,
        'extension_source': sg.ref(SELF), 'assembly': sg.ref(base_path),
        'credential_profile': 'scripts/.env.qwen',
        'round_budget_cap_cny': '35',
        'budget_boundary': 'This model allocation does not raise the round cap or authorize Judge spending. The round controller must include all existing actual costs and unknown holds before execution.'}
    final['semantic_bundle_id'] = sg.digest(final)
    sg.write(out, final)
    validate_freeze(out)
    return final


def validate_freeze(path):
    frozen = sg.validate_freeze(path)
    extension = frozen.get('profile_extension', {})
    if (extension.get('contract_version') != CONTRACT or extension.get('model_id') != MODEL
            or extension.get('profile_module') != MODULE
            or extension.get('extension_source') != sg.ref(SELF)
            or frozen.get('generator_sources', {}).get(SELF.name) != sg.ref(SELF)
            or set(frozen['generation_plan']) != {MODEL}
            or extension.get('credential_profile') != 'scripts/.env.qwen'
            or extension.get('round_budget_cap_cny') != '35'):
        raise ValueError('missing or inconsistent explicit Qwen extension freeze')
    profile_source = sg.ref(sg.HERE / (MODULE + '.py'))
    allocation = frozen['generation_plan'][MODEL]
    if (allocation['profile_source'] != profile_source
            or frozen['generator_sources'].get(MODULE + '.py') != profile_source
            or allocation['max_tokens'] != 32768):
        raise ValueError('Qwen profile source or token limit differs from explicit freeze')
    assembly = sg.read(sg.checked(extension['assembly']))
    if (assembly.get('execution_allowed') is not False
            or assembly.get('contract_version') != 'semantic-profile-extension-assembly/1.0'):
        raise ValueError('extension assembly must be non-executable')
    base = assembly['base_freeze']
    expected = base.copy(); bundle = expected.pop('semantic_bundle_id')
    if (sg.digest(expected) != bundle or base['sources'] != frozen['sources']
            or base['generation_plan'] != frozen['generation_plan']
            or base['case'] != frozen['case'] or base['round'] != frozen['round']):
        raise ValueError('final freeze differs from its original semantic assembly')
    register()
    return frozen


def generate(freeze_path, *, execute=False, timeout=600, client=None):
    validate_freeze(freeze_path)
    return sg.generate(freeze_path, MODEL, execute=execute, timeout=timeout, client=client)


def register_for_receipt(receipt_path):
    """Use before runtime provenance validation, including stopped fenced HTML."""
    receipt = sg.read(receipt_path)
    if receipt.get('model_id') != MODEL:
        raise ValueError('receipt is not the explicitly registered Qwen model')
    frozen = validate_freeze(sg.checked(receipt['sources']['freeze']))
    if receipt.get('semantic_bundle_id') != frozen['semantic_bundle_id']:
        raise ValueError('receipt differs from extension freeze')
    return frozen


def register_for_manifest(manifest_path):
    """Round wrappers call this before evaluate.run for a Qwen subject manifest."""
    manifest = sg.read(manifest_path)
    if manifest.get('model_id') != MODEL:
        raise ValueError('manifest is not the explicitly registered Qwen model')
    provenance = manifest['generation_provenance']
    frozen = register_for_receipt(sg.checked(provenance['sources']['receipt']))
    if provenance['sources']['freeze'] != sg.read(sg.checked(provenance['sources']['receipt']))['sources']['freeze']:
        raise ValueError('manifest and receipt freeze identity differs')
    return frozen


def bind(release_path, receipt_path, out):
    register_for_receipt(receipt_path)
    from scripts.eval_rules_generation.runtime.provenance import bind_semantic
    return bind_semantic(release_path, receipt_path, out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    f = commands.add_parser('freeze')
    for name in ('round', 'case', 'manual', 'template', 'output-contract', 'evaluation-policy', 'out'):
        f.add_argument('--' + name, type=Path, required=True)
    f.add_argument('--cap-cny', default='1.3')
    g = commands.add_parser('generate')
    g.add_argument('--freeze', type=Path, required=True)
    g.add_argument('--execute', action='store_true')
    g.add_argument('--timeout', type=float, default=600)
    b = commands.add_parser('bind')
    for name in ('release', 'receipt', 'out'):
        b.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'freeze':
        frozen = freeze(args.round, args.case, args.manual, args.template, args.output_contract,
                        args.evaluation_policy, args.out, cap_cny=args.cap_cny)
        print(json.dumps({'semantic_bundle_id': frozen['semantic_bundle_id'],
                          'generation_plan': frozen['generation_plan']}, ensure_ascii=False))
    elif args.command == 'generate':
        print(json.dumps(generate(args.freeze, execute=args.execute, timeout=args.timeout), ensure_ascii=False))
    else:
        bind(args.release, args.receipt, args.out)
        print('Verified Qwen subject manifest:', args.out)


if __name__ == '__main__':
    main()
