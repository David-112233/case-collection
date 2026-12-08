"""Compile explicit Evidence declarations without NLP splitting, GT, API or model outputs.

The case's declarations are prepared/reviewed separately. This shared compiler
checks coverage and provenance, resolves approved tolerances and states runtime gaps.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

try:
    from .policy import POLICY_PATH, preflight, read_json, save_json, resolve_policy
except ImportError:
    from policy import POLICY_PATH, preflight, read_json, save_json, resolve_policy

HERE = Path(__file__).resolve().parent


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_expected(atom: dict[str, Any], source_check: str) -> None:
    """Reject obviously invented literal values; not a substitute for semantic review."""
    pred, expected = atom["predicate"], atom["expected"]
    if pred in {"number_close", "rem_close", "count_equal", "ratio_close"}:
        wanted = expected * 100 if pred == "ratio_close" else expected
        numbers = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", source_check)]
        if not isinstance(expected, (int, float)) or isinstance(expected, bool) or wanted not in numbers:
            raise ValueError("literal expected value not supported by its source Evidence: " + atom["id"])
    elif pred in {"text_exact", "selection_equal"}:
        if not isinstance(expected, str) or expected not in source_check:
            raise ValueError("literal text absent from source Evidence: " + atom["id"])
    elif pred in {"multiset_equal", "sequence_equal", "font_stack_prefix", "visual_order", "member_texts_equal"}:
        if not isinstance(expected, list) or not expected or not all(str(x) in source_check for x in expected):
            raise ValueError("sequence value absent from source Evidence: " + atom["id"])
    elif pred == "color_close":
        aliases = {"#ffffff": "白色", "#000000": "黑色"}
        if expected not in source_check and aliases.get(expected, "\x00") not in source_check:
            raise ValueError("color value absent from source Evidence: " + atom["id"])


def effective_scoring(policy: dict[str, Any], manual: dict[str, Any]) -> dict[str, Any]:
    """Central DEC-038 scoring for this case; Gate routing ids come from the reviewed manual."""
    p = policy["scoring_policy"]
    static, dynamic = bool(manual["static_requirements"]), bool(manual["dynamic_requirements"])
    weights = (p["static_weight"], p["dynamic_weight"]) if static and dynamic else (1, 0) if static else (0, 1)
    gates = manual["scoring"]["gates"]
    return {"mode": p["mode"], "version": p["version"], "dimension_base": p["dimension_base"],
            "severity_deductions": dict(p["severity_deductions"]),
            "dimension_floor": p["dimension_floor"], "final_floor": p["final_floor"],
            "static_weight": weights[0], "dynamic_weight": weights[1],
            "gates": {"fatal": {"gate_ids": list(gates["fatal"]["gate_ids"]), "final_score": 0},
                      "ordinary": {"gate_ids": list(gates["ordinary"]["gate_ids"]),
                                   "penalty_per_independent_violation": p["ordinary_independent_gate_penalty"]}}}


def compile_bundle(case_dir: Path, spec_path: Path, config_path: Path,
                   policy_path: Path = POLICY_PATH, manual_path: Path | None = None) -> dict[str, Any]:
    input_path = case_dir / "input.json"
    spec, config = read_json(spec_path), read_json(config_path)
    if policy_path == POLICY_PATH:
        policy_path = resolve_policy(config)
    policy = read_json(policy_path)
    manual_path = manual_path or case_dir / spec.get("manual_path", "rules_drafts/manual_v1/eval_rules.json")
    inp, manual = read_json(input_path), read_json(manual_path)
    if manual.get("output_contract_ref"):
        contract_path=(Path(__file__).resolve().parents[3] / config.get('output_contract_path',manual["output_contract_ref"])).resolve()
        if not contract_path.is_relative_to(Path(__file__).resolve().parents[3]):
            raise ValueError('output contract path escapes repository')
        expected_contract = read_json(contract_path)
        if policy.get("output_contract") != expected_contract:
            raise ValueError("output contract mismatch: new semantic rules cannot use legacy or changed policy")
    schema = read_json(HERE / "evidence_spec_schema.json")
    Draft202012Validator(schema).validate(spec)
    input_hash, manual_hash = digest(input_path), digest(manual_path)
    if spec["input_sha256"] != input_hash or spec["manual_sha256"] != manual_hash:
        raise ValueError("source changed: review the case declarations; do not silently refresh their fingerprints")
    if manual.get("input_sha256") != input_hash:
        raise ValueError("initial rules refer to another input version")
    input_case_id = inp.get("case_id", case_dir.name.split("-T")[0])
    if not (input_case_id == manual["case_id"] == spec["case_id"] == config["case_id"]):
        raise ValueError("case identity mismatch")
    if config["policy_id"] != policy["policy_id"]:
        raise ValueError("case config refers to another preparation policy")
    if config.get("individual_tolerances"):
        raise ValueError("individual tolerance overrides require a separate confirmed policy; none enabled here")
    # DEC-038: scoring comes only from the central policy. A manual's own
    # `scoring` block is a legacy record (often frozen) and is not compared.
    if policy["scoring_policy"].get("mode") != "evidence_severity":
        raise ValueError("preparation policy must use the evidence_severity scoring mode (DEC-038)")

    catalog = {x["predicate"]: x for x in read_json(HERE / "predicate_catalog.json")["predicates"]}
    declarations: dict[tuple[str, str], dict[str, Any]] = {}
    for item in spec["declarations"]:
        key = (item["requirement_id"], item["condition_id"])
        if key in declarations:
            raise ValueError("duplicate Evidence declaration: " + str(key))
        declarations[key] = item
    source = manual["static_requirements"] + manual["dynamic_requirements"]
    if len({r["id"] for r in source}) != len(source):
        raise ValueError("duplicate source Requirement")
    expected_keys = {(r["id"], e["id"]) for r in source for e in r["mandatory_evidence"]}
    if len(expected_keys) != sum(len(r["mandatory_evidence"]) for r in source):
        raise ValueError("duplicate source Evidence")
    if set(declarations) != expected_keys:
        raise ValueError("Evidence coverage mismatch; missing=" + str(sorted(expected_keys - declarations.keys()))
                         + "; extra=" + str(sorted(declarations.keys() - expected_keys)))
    target_keys = set(spec["logical_targets"])
    used_targets: set[str] = set()
    compiled, routes, implementations = [], Counter(), Counter()
    for req in source:
        conditions = []
        for condition in req["mandatory_evidence"]:
            declared = declarations[(req["id"], condition["id"])]
            if not declared["assertions"] and declared["judge"] is None:
                raise ValueError("empty execution route: " + req["id"] + "." + condition["id"])
            if not set(declared["targets"]) <= target_keys:
                raise ValueError("undefined logical target")
            if declared["judge"] and (declared["judge"]["expected"] != condition["check"] or
                                      not set(declared["judge"]["targets"]) <= set(declared["targets"])):
                raise ValueError("Judge expectation/target differs from source Evidence scope")
            used_targets.update(declared["targets"])
            atoms = []
            atom_ids = set()
            for item in declared["assertions"]:
                if item["id"] in atom_ids:
                    raise ValueError("duplicate atom ID within Evidence")
                atom_ids.add(item["id"])
                if item["predicate"] == "api_judge" or item["predicate"] not in catalog:
                    raise ValueError("unknown or misrouted predicate: " + item["predicate"])
                if not set(item["targets"]) <= set(declared["targets"]):
                    raise ValueError("atom target outside Evidence target scope")
                roles = item.get("target_roles", {})
                if not set(catalog[item["predicate"]].get("required_roles", [])) <= set(roles):
                    raise ValueError("relation target roles missing: " + req["id"] + "." + condition["id"])
                role_targets = [name for value in roles.values() for name in ([value] if isinstance(value, str) else value)]
                if not set(role_targets) <= set(item["targets"]):
                    raise ValueError("relation role points outside atom targets")
                prov = item["provenance"]
                source_fields = condition.get("source_fields", req["source_fields"])
                if (not set(prov["source_fields"]) <= set(source_fields) or
                        not all(field in inp for field in prov["source_fields"]) or
                        prov["quote"] not in condition["check"]):
                    raise ValueError("invalid atom provenance")
                literal_source = condition["check"]
                contract_ref = prov.get("input_contract_ref")
                if contract_ref:
                    referred = manual.get("input_contract", {}).get(contract_ref)
                    input_text = "\n".join(str(inp[field]) for field in prov["source_fields"])
                    if not isinstance(referred, list) or referred != item["expected"] or not all(str(x) in input_text for x in referred):
                        raise ValueError("invalid explicit source-list reference: " + str(contract_ref))
                    literal_source += "\n" + "\n".join(str(x) for x in referred)
                try:
                    check_expected(item, literal_source)
                except ValueError as exc:
                    raise ValueError(req["id"] + "." + condition["id"] + ": " + str(exc)) from exc
                atom = dict(item)
                tolerance_ref = (item["tolerance"] or {}).get("policy_ref")
                if tolerance_ref:
                    if tolerance_ref == "measurement.pixel_tolerance":
                        atom["tolerance"] = {"policy_ref": tolerance_ref, **policy["measurement"]["pixel_tolerance"]}
                    elif tolerance_ref == "measurement.color":
                        atom["tolerance"] = {"policy_ref": tolerance_ref, **policy["measurement"]["color"]}
                    else:
                        raise ValueError("unknown measurement policy reference")
                elif item["tolerance"] is not None:
                    raise ValueError("unconfirmed literal tolerance")
                atom["implementation"] = catalog[item["predicate"]]["implementation"]
                atom["definition"] = catalog[item["predicate"]]["definition"]
                implementations[atom["implementation"]] += 1
                atoms.append(atom)
            route = "hybrid" if atoms and declared["judge"] else "deterministic" if atoms else "api_judge"
            routes[route] += 1
            compiled_condition = {
                "id": condition["id"], "source_kind": condition["kind"],
                "source_check": condition["check"], "source_target": condition["target"],
                "source_fields": condition.get("source_fields", req["source_fields"]),
                "mandatory": condition.get("mandatory", True),
                "applicability": {"source": condition.get("applies_when"),
                                  "dependencies": condition.get("depends_on", []),
                                  "interpretation": "per fact and member; not whole-Requirement PASS",
                                  "blocked_aggregation": "confirmed_model_dependency_FAIL_per_Requirement",
                                  "dependency_policy_version": "model-dependency-fail/1.0"},
                "targets": declared["targets"], "evaluation_route": route,
                "combination": ("deterministic_or_authorized_judge_if_measurement_unavailable"
                                if declared["judge"] and declared["judge"].get("mode") == "fallback"
                                else "all_assertions_and_qualitative_judge" if route == "hybrid" else route),
                "assertions": atoms, "judge": declared["judge"],
                "required_states": list(dict.fromkeys([state for atom in atoms for state in atom["states"]]
                                                       + (declared["judge"]["states"] if declared["judge"] else []))),
                "evidence_requirements": declared["evidence_requirements"],
                "coverage_note": declared["coverage_note"],
                "capture_support": "awaiting_target_binding_and_acquisition_plan",
                "runtime_ready": False}
            conditions.append(compiled_condition)
        compiled.append({key: req[key] for key in ("id", "dimension", "type", "region", "description", "source_fields", "target", "attribution") if key in req})
        compiled[-1]["conditions"] = conditions
        if "driver" in req:
            compiled[-1]["source_driver"] = req["driver"]
    if used_targets != target_keys:
        raise ValueError("unused logical targets: " + str(sorted(target_keys - used_targets)))
    gate_ids = {g["id"] for g in manual["quality_gate"]}
    configured_gate_ids = set(manual["scoring"]["gates"]["fatal"]["gate_ids"] + manual["scoring"]["gates"]["ordinary"]["gate_ids"])
    if gate_ids != configured_gate_ids:
        raise ValueError("Gate/scoring configuration coverage mismatch")
    if inp.get("forbidden") and "G5" not in gate_ids:
        raise ValueError("case-specific forbidden constraints require explicit Gate routing")
    pending_questions = [q for q in manual.get("review_questions", []) if "pending" in q["status"]]
    result = {
        "contract_version": "compiled-evidence-preparation/1.0", "case_id": manual["case_id"],
        "status": "PREPARATION_ONLY", "formal_final_score": None,
        "sources": {"input_sha256": input_hash, "manual_sha256": manual_hash,
                    "spec_sha256": digest(spec_path), "config_sha256": digest(config_path),
                    "policy_sha256": digest(policy_path), "catalog_sha256": digest(HERE / "predicate_catalog.json"),
                    "manual_rule_status": manual["rule_status"]},
        "policy_id": policy["policy_id"], "case_config": config,
        "logical_targets": spec["logical_targets"], "requirements": compiled,
        "quality_gate": manual["quality_gate"], "scoring": effective_scoring(policy, manual),
        "source_scoring": manual["scoring"],
        "source_measure_policy": manual.get("measure_policy", {}),
        "source_review_questions": manual.get("review_questions", []),
        "remaining_policy_questions": pending_questions,
        "coverage": {"requirements": len(source), "mandatory_evidence": len(expected_keys),
                     "compiled_evidence": len(declarations), "routes": dict(routes),
                     "atomic_predicate_implementations": dict(implementations),
                     "logical_targets": len(target_keys),
                     "interpretation": "explicit declaration coverage; not proof of semantic correctness or capture sufficiency"},
        "readiness": {"A_environment": "see environment_check.json", "B_declarations": "COMPILED",
                      "gt_anchors": "NOT_BOUND", "acquisition_plan": "NOT_BUILT",
                      "model_target_assignment": "NOT_IMPLEMENTED_IN_THIS_CHAIN",
                      "api_judge": "NOT_VALIDATED", "formal_evaluation": False}}
    Draft202012Validator(read_json(HERE / "compiled_eval_rules_schema.json")).validate(result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, required=True)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--policy", type=Path, default=POLICY_PATH)
    parser.add_argument("--manual", type=Path, default=None, help="reviewed rules file; default rules_drafts/manual_v1/eval_rules.json")
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    if args.policy == POLICY_PATH:
        args.policy = resolve_policy(read_json(args.config))
    if not args.out.resolve().is_relative_to(args.case.resolve()):
        parser.error("case preparation artifacts must be written inside the case directory")
    bundle = compile_bundle(args.case, args.spec, args.config, args.policy, args.manual)
    if args.validate_only:
        existing = read_json(args.out / "compiled_eval_rules.json")
        if existing != bundle:
            raise ValueError("saved compiled rules do not match current sources and declarations")
        print(json.dumps({"status": "VALID", "coverage": bundle["coverage"]}, ensure_ascii=False))
        return 0
    env = preflight(read_json(args.policy), read_json(args.config)) if args.preflight else None
    if env:
        env["policy_sha256"] = digest(args.policy)
        env["config_sha256"] = digest(args.config)
        save_json(args.out / "environment_check.json", env)
    elif (args.out / "environment_check.json").is_file():
        previous = read_json(args.out / "environment_check.json")
        if previous.get("policy_sha256") == digest(args.policy) and previous.get("config_sha256") == digest(args.config):
            env = previous
    save_json(args.out / "compiled_eval_rules.json", bundle)
    summary = {"contract_version": "preparation-check/1.0", "case_id": bundle["case_id"],
               "status": "AB_COMPLETE" if env and env["status"] == "PASS" else "B_COMPILED_A_NOT_VERIFIED",
               "sources": bundle["sources"], "coverage": bundle["coverage"],
               "checks": {"schema": "PASS", "Evidence_ID_coverage": "PASS",
                          "provenance_and_literal_sanity": "PASS", "policy_consistency": "PASS",
                          "GT_read_by_compiler": False, "API_called": False, "model_output_read": False},
               "readiness": bundle["readiness"], "remaining_policy_questions": bundle["remaining_policy_questions"],
               "environment_check": {"status": env["status"] if env else "NOT_VERIFIED",
                                     "captured_at_utc": env.get("captured_at_utc") if env else None,
                                     "fresh_preflight_this_invocation": args.preflight},
               "limitations": ["A/B only; no anchor binding or final acquisition plan", "declarations require later runtime and sufficiency validation",
                               "closed native control text and native popup appearance capture still require validation"],
               "formal_final_score": None}
    save_json(args.out / "preparation_check.json", summary)
    print(json.dumps({"status": summary["status"], "out": str(args.out), "coverage": bundle["coverage"]}, ensure_ascii=False))
    return 0 if env is None or env["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
