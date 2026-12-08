"""Compile explicit D acquisition instructions from B+C, without running a subject.

The plan is complete only as a declaration. Collector integration, target
assignment, sufficiency and Judge calibration have separate readiness flags.
"""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

from .profiles import recipe
from .compat import validate_saved
from ..compiler import digest
from ..gt_reference import RESOLUTION_POLICY
from ..policy import read_json, save_json


HERE = Path(__file__).resolve().parent.parent


def auxiliary_contexts(spec, registry, evidence_ids):
    """Declared auxiliary facts are context, not new scored subjects."""
    mapping = spec.get("sampling", {}).get("auxiliary_context_targets_by_evidence", {})
    if not isinstance(mapping, dict) or not set(mapping) <= set(evidence_ids):
        raise ValueError("auxiliary context references unknown Evidence")
    for evidence_id, targets in mapping.items():
        if (not isinstance(targets, list) or any(not isinstance(t, str) for t in targets)
                or len(targets) != len(set(targets)) or not set(targets) <= set(registry["targets"])):
            raise ValueError("auxiliary context references unknown or duplicate target: " + evidence_id)
    return mapping


def compile_plan(case: Path, directory: Path, spec_path: Path) -> dict:
    if not directory.resolve().is_relative_to(case.resolve()) or not spec_path.resolve().is_relative_to(case.resolve()):
        raise ValueError("D inputs/outputs must stay inside the case")
    binding_check = validate_saved(case, directory, directory / "gt_binding_spec.json")
    if binding_check["status"] != "PASS":
        raise ValueError("C bindings are incomplete")
    bundle = read_json(directory / "compiled_eval_rules.json")
    registry = read_json(directory / "target_registry.json")
    spec = read_json(spec_path)
    if spec["case_id"] != bundle["case_id"] or spec["compiled_sha256"] != digest(directory / "compiled_eval_rules.json"):
        raise ValueError("D declaration source mismatch")
    required_states = {s for r in bundle["requirements"] for c in r["conditions"] for s in c["required_states"]}
    if set(spec["state_templates"]) != required_states | set(spec.get("auxiliary_states", [])):
        raise ValueError("sampling state coverage mismatch")
    for key, state in spec["state_templates"].items():
        scenario = spec["scenarios"].get(state["scenario"])
        if not scenario or state["phase"] not in scenario["phases"]:
            raise ValueError("state has no executable scenario/phase: " + key)
        if any(t not in registry["targets"] for t in state.get("targets", [])):
            raise ValueError("unknown state target")
    for scenario_name, scenario in spec["scenarios"].items():
        if scenario["driver"] not in {"capture_initial", "open_dropdown_and_walk_actual_options", "select_each_source_choice_and_close", "hover_then_leave_each", "action_sequence"}:
            raise ValueError("unsupported declared driver")
        if scenario["driver"] == "action_sequence":
            allowed = {"hover", "click", "press", "scroll", "wait", "pointer_outside", "reset_page", "capture", "viewport", "unsupported", "wheel", "scrollbar_drag", "scroll_into_view"}
            declared = set(s for s, value in spec["state_templates"].items() if value["scenario"] == scenario_name)
            scheduled = set()
            for step in scenario.get("steps", []):
                if step["action"] not in allowed:
                    raise ValueError("unsupported action declaration: " + step["action"])
                if step.get("target") and step["target"] not in registry["targets"]:
                    raise ValueError("action target is not bound: " + step["target"])
                for field in ("capture_states", "before_capture_states", "after_capture_states", "release_capture_states"):
                    scheduled.update(step.get(field, []))
                if step.get("thumb_target") and step["thumb_target"] not in registry["targets"]:
                    raise ValueError("physical thumb target is not bound")
            if not scheduled <= declared:
                raise ValueError("capture state belongs to another scenario")
            missing = declared - scheduled
            if missing and not scenario.get("unsupported_states"):
                raise ValueError("declared states have no action/capture: " + str(sorted(missing)))
        if not scenario.get("restore"):
            raise ValueError("missing restore declaration")
        if scenario["driver"] == "hover_then_leave_each" and scenario["phases"] != ["before", "entered", "left"]:
            raise ValueError("hover cycle must keep before/entered/left")
        if scenario["driver"] == "select_each_source_choice_and_close":
            source = scenario["choice_source"]
            atom = next(a for r in bundle["requirements"] if r["id"] == source["requirement_id"]
                        for c in r["conditions"] if c["id"] == source["condition_id"]
                        for a in c["assertions"] if a["id"] == source["assertion_id"])
            if scenario["source_choices"] != atom["expected"]:
                raise ValueError("selection loop must cover every source choice in source order")
    context_map = auxiliary_contexts(spec, registry,
        [r["id"] + "." + c["id"] for r in bundle["requirements"] for c in r["conditions"]])
    conditions = []
    profiles = Counter()
    for requirement in bundle["requirements"]:
        for condition in requirement["conditions"]:
            atoms = []
            items = [(a["id"], a) for a in condition["assertions"]]
            if condition["judge"]:
                items.append(("JUDGE", condition["judge"]))
            role_targets = set(condition["targets"])
            for atom_id, atom in items:
                capture = recipe(atom["property"])
                profiles[capture["profile"]] += 1
                roles = atom.get("target_roles", {})
                for value in roles.values():
                    role_targets.update(value if isinstance(value, list) else [value])
                role_targets.update(atom["targets"])
                atoms.append({"atom_id": atom_id, "predicate": atom["predicate"],
                              "predicate_implementation": atom.get("implementation", "planned"),
                              "targets": atom["targets"], "target_roles": roles,
                              "quantifier": atom["quantifier"], "states": atom["states"],
                              "capture_recipe": capture,
                              "collector_support": "DECLARED; current GT rehearsal is raw acquisition only",
                              "truth_assertion": "not performed by Collector"})
            if not role_targets <= registry["targets"].keys():
                raise ValueError("condition references an unbound role target")
            contexts = set(role_targets) | set(context_map.get(requirement["id"] + "." + condition["id"], []))
            for target in list(contexts):
                parent = registry["targets"][target]["model_identity_plan"]["semantic_parent"]
                if parent:
                    contexts.add(parent)
            judge = condition["judge"]
            conditions.append({"evidence_id": requirement["id"] + "." + condition["id"],
                               "requirement_id": requirement["id"], "condition_id": condition["id"],
                               "dimension": requirement["dimension"], "source_check": condition["source_check"],
                               "source_fields": condition["source_fields"],
                               "applicability": condition["applicability"],
                               "targets": sorted(role_targets), "context_targets": sorted(contexts),
                               "route": condition["evaluation_route"], "combination": condition["combination"],
                               "required_states": condition["required_states"], "atoms": atoms,
                               "group_capture": "all actual applicable members; extras/duplicates/unmatched and partial blockage retained",
                               "judge_request_plan": None if not judge else {
                                   "source_requirement": requirement["description"],
                                   "source_condition": condition["source_check"],
                                   "judge_scope": judge["scope"], "mode": judge.get("mode", "mandatory"),
                                   "input": ["original input source fields", "same-condition structured facts",
                                             "all required state images and member/context crops", "target resolution audit", "capture gaps and causal/dependency records"],
                                   "required_before_invocation": "verified member/state coverage; sufficient evidence; for fallback, direct measurement is unavailable, not reliable FAIL",
                                   "excluded": ["GT screenshot as visual-quality standard", "unrelated requirement expectations", "severity scoring", "unverified inferred target absence"],
                                   "response": "PASS/FAIL/UNRESOLVED, cited sample/asset ids and per-member reasons; separately validate citations/coverage"}})
    sources = {**registry["sources"], "target_registry_sha256": digest(directory / "target_registry.json"),
               "gt_reference_sha256": digest(directory / "gt_reference.json"),
               "acquisition_spec_sha256": digest(spec_path),
               "capture_profiles_sha256": digest(HERE / "capture_profiles.py"),
               "plan_compiler_sha256": digest(Path(__file__))}
    plan = {"contract_version": "acquisition-plan/1.0", "case_id": bundle["case_id"],
            "status": "PREPARATION_ONLY", "sources": sources, "policy_id": bundle["policy_id"],
            "state_templates": spec["state_templates"], "scenarios": spec["scenarios"],
            "resolved_target_keys": list(registry["targets"]),
            "sampling": spec["sampling"], "runtime_adapters": spec["runtime_adapters"],
            "target_resolution": {"policy_file": "scripts/eval_rules_generation/preparation/target_resolution_policy.json",
                                  "policy_sha256": digest(RESOLUTION_POLICY),
                                  "sequence": ["capture actual candidate inventory at matching baseline/state",
                                               "global GT-feature assignment with rubric weights; retain alternatives/unmatched",
                                               "semantic role/attributes/text and relationship fallback",
                                               "optional API candidate-id/action assistance with program validation",
                                               "certify full groups, projections and ownership, or preserve evaluator failure"],
                                  "gate": "Collector needs a program-validated resolution certificate; no model use of GT selectors",
                                  "output_contract": "resolved-probes/1.0; candidates, members, owners, projections, scope completeness, methods/costs/ambiguities and actor",
                                  "implementation": "model assignment NOT_IMPLEMENTED; GT finite real-action rehearsal only"},
            "conditions": conditions,
            "gate_acquisition": [{"gate_id": gate["id"], "source_check": gate["check"],
                                  "facts": "immutable original submission, parse diagnostics, resource/request log and source locations",
                                  "interface": "independent gate executor; mandatory unsupported checks UNRESOLVED; no score deduction in Collector"}
                                 for gate in bundle["quality_gate"]],
            "packet_contract": "independent-evidence-packet/1.0",
            "dependency_handling": {"policy_version": "model-dependency-fail/1.0", "source": "DEC-029 / scoring rubric 6.5.2", "acquisition": "record actual missing states, reason, upstream fact/member references and causal evidence; never mark unsampled states captured", "judgment": "confirmed upstream model failure plus actual explicit blockage permits downstream FAIL; evaluator/unknown causes remain UNRESOLVED; classification and scoring are outside Collector"},
            "handoff": "execution entry validates source identities and resolution certificate, invokes independent Collector, then supplies condition packets to deterministic predicates or API Judge; aggregation remains separate",
            "coverage": {"requirements": len(bundle["requirements"]), "conditions": len(conditions),
                         "atoms_including_judge": sum(len(c["atoms"]) for c in conditions),
                         "judge_envelopes": sum(c["judge_request_plan"] is not None for c in conditions),
                         "state_templates": len(required_states), "scenarios": len(spec["scenarios"]),
                         "capture_profiles": dict(profiles)},
            "readiness": {"declaration_coverage": "COMPLETE", "GT_rehearsal": "SEPARATE_DIAGNOSTIC",
                          "formal_subject_assignment": False, "complete_predicate_executor": False,
                          "api_judge_and_human_agreement": "NOT_VALIDATED", "formal_evaluation": False},
            "formal_final_score": None}
    Draft202012Validator(read_json(HERE / "acquisition_plan_schema.json")).validate(plan)
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    plan = compile_plan(args.case, args.directory, args.spec)
    path = args.directory / "acquisition_plan.json"
    if args.validate_only:
        if read_json(path) != plan:
            raise ValueError("D plan is stale; review and regenerate")
    else:
        save_json(path, plan)
    print(__import__("json").dumps({"status": "VALID" if args.validate_only else "PLAN_DECLARED", "coverage": plan["coverage"], "formal_final_score": None}, ensure_ascii=False))


if __name__ == "__main__":
    main()
