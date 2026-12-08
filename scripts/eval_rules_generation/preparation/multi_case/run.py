"""Build A-D from explicit authored case declarations; never read model outputs."""
from __future__ import annotations

import argparse
import json
import faulthandler
from pathlib import Path

from ..compiler import digest
from ..policy import POLICY_PATH, read_json, save_json, preflight, resolve_policy
from .compat import compile_bundle, checked_path, build_reference, isolated
from .plan import compile_plan
from .rehearsal import rehearse

ROOT = Path(__file__).resolve().parents[4]


def source_design(directory):
    case = directory.parents[1]
    design = read_json(directory / "case_declarations.json")
    manual = checked_path(case, design["manual_rules_path"])
    for key, path in {"input_sha256":case/"input.json", "manual_sha256":manual, "gt_sha256":case/"ground_truth.html"}.items():
        if design[key] != digest(path):
            raise ValueError("source changed; review explicit design instead of refreshing hash: "+key)
    return case, design


def build_evidence(directory):
    case, design = source_design(directory)
    spec = {k:design[k] for k in ("case_id","input_sha256","manual_sha256","logical_targets","declarations")}
    spec["contract_version"] = "evidence-declaration/1.0"
    config = {"contract_version":"case-preparation-config/1.0", "case_id":design["case_id"],
              "policy_id":design.get('policy_id',read_json(POLICY_PATH)["policy_id"]), "manual_rules_path":design["manual_rules_path"],
              "auxiliary_targets":design.get("auxiliary_targets",[]),
              "baseline_font_files":design.get("baseline_font_files",[]), "individual_tolerances":{},
              "font_source":"current input and DEC-028; no downloaded fonts", "state_requirements":design.get("design_notes",[]),
              "dependency_policy_version":"model-dependency-fail/1.0", "formal_final_score":None}
    for key in ('policy_path','output_contract_path'):
        if design.get(key):config[key]=design[key]
    policy=read_json(resolve_policy(config))
    if policy.get('output_contract'):
        config['font_source']='Current input and explicitly bound output contract; observed font resources recorded.'
    save_json(directory/"evidence_spec.json",spec)
    save_json(directory/"evaluation_config.json",config)
    compiled = compile_bundle(case,directory/"evidence_spec.json",directory/"evaluation_config.json")
    save_json(directory/"compiled_eval_rules.json",compiled)
    environment = preflight(policy, config)
    save_json(directory/"environment_check.json",environment)
    save_json(directory/"preparation_check.json",{"case_id":design["case_id"], "status":"PREPARATION_ONLY",
             "environment":environment["status"],"coverage":compiled["coverage"],"source_rules_unchanged":True,
             "semantic_design":"explicit per-Evidence mapping; source checks are never split by punctuation",
             "formal_final_score":None})
    return compiled


def build_binding(directory):
    case, design = source_design(directory)
    manifest = {"contract_version":"gt-binding-spec/1.0", "case_id":design["case_id"],
                "sources":{k:design[k] for k in ("input_sha256","manual_sha256","gt_sha256")},
                "targets":design["bindings"], "reference_crop_targets":design.get("reference_crop_targets",[
                    key for key,target in design["logical_targets"].items() if target["cardinality"] == "single"]),
                "purpose":"reference identity only; selectors and observed measures are not model requirements",
                "formal_final_score":None}
    manifest["sources"]["compiled_sha256"] = digest(directory/"compiled_eval_rules.json")
    for binding in manifest["targets"].values():
        if binding.get("kind") == "per_parent" and not binding.get("semantic_parent"):
            binding["semantic_parent"] = binding["parent_target"]
    save_json(directory/"gt_binding_spec.json",manifest)
    return build_reference(case,directory)


def build_acquisition(directory):
    case, design = source_design(directory)
    bundle = read_json(directory/"compiled_eval_rules.json")
    required = {s for r in bundle["requirements"] for c in r["conditions"] for s in c["required_states"]}
    spec = {k:design[k] for k in ("case_id","state_templates","scenarios","sampling","runtime_adapters")}
    spec["sampling"] = dict(spec["sampling"])
    spec["sampling"]["sampling_gaps"] = [*spec["sampling"].get("sampling_gaps", []), *design.get("sampling_gaps", [])]
    spec.update(contract_version="acquisition-spec/1.0", compiled_sha256=digest(directory/"compiled_eval_rules.json"),
                auxiliary_states=sorted(set(spec["state_templates"])-required))
    save_json(directory/"acquisition_spec.json",spec)
    plan = compile_plan(case,directory,directory/"acquisition_spec.json")
    save_json(directory/"acquisition_plan.json",plan)
    return plan


def wrappers(directory):
    for filename, function in (("build_evidence_spec.py","build_evidence"),("build_gt_binding_spec.py","build_binding"),("build_acquisition_spec.py","build_acquisition")):
        text = ('"""Case-specific explicit declarations; shared A-D builder."""\n'
                'from pathlib import Path\nimport sys\n'
                'ROOT = Path(__file__).resolve().parents[4]\nsys.path.insert(0, str(ROOT))\n'
                'from scripts.eval_rules_generation.preparation.multi_case.run import '+function+'\n'
                'if __name__ == "__main__":\n    '+function+'(Path(__file__).resolve().parent)\n')
        (directory/filename).write_text(text,encoding="utf-8")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case",type=Path,required=True)
    parser.add_argument("--stage",choices=["all","ab","c","d","rehearse"],default="all")
    parser.add_argument("--out",type=Path)
    parser.add_argument("--trace-stall",action="store_true")
    args=parser.parse_args()
    if args.trace_stall:faulthandler.dump_traceback_later(45,repeat=True)
    case=args.case.resolve();directory=case/"evaluation_preparation/v1"
    if not case.is_relative_to(ROOT/"cases"):
        parser.error("only repository case directories are accepted; no subject/model HTML path")
    wrappers(directory)
    if args.stage in {"all","ab"}:build_evidence(directory)
    if args.stage in {"all","c"}:
        check=build_binding(directory)
        if check["status"]!="PASS":raise ValueError("reference binding unresolved: "+str(check["errors"]))
    if args.stage in {"all","d"}:build_acquisition(directory)
    if args.stage in {"all","rehearse"}:
        out=args.out or directory/"gt_acquisition_diagnostic"
        if out.exists():raise ValueError("use a new diagnostic directory; previous evidence is preserved")
        result=rehearse(case,directory,out)
        print(json.dumps(result,ensure_ascii=False))
    else:print(json.dumps({"case_id":case.name,"stage":args.stage,"status":"BUILT","formal_final_score":None}))


if __name__=="__main__":main()
