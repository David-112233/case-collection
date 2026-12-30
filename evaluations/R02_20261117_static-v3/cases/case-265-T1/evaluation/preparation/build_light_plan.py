"""Prepare case-265 Light Judge 1.2.2 declarations without reading submissions.

Plan-building steps are the ones every R02 case uses. Case-265 only: the page label, notes taken from the rules'
render_baseline (TRACED_NOTE, EDGE_NOTE, BORDER_NOTE), the native views of the papercut (detail_views.py), four static states and
one still sequence. Budget: no GT Judge run (user 2026-12-27), each output's Judge run at most 3 CNY (user 2026-12-22).

This is a case preparation helper, not an API runner. Inputs are frozen source and standard
preparation artifacts. No verdicts, source HTML or prior scores participate in field selection or
fixed batching.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / "scripts/eval_rules_generation/runtime/light_batching.py").is_file())
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common")]

import judge_notes

from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime.common import fingerprint, read, sha, write
from scripts.eval_rules_generation.runtime.experiment import light_severity_v1_2_2 as severity
from scripts.eval_rules_generation.runtime.light_batching import build_plan, load_plan
from scripts.eval_rules_generation.runtime.target_roles import _declaration

HERE = Path(__file__).resolve().parent
CASE = HERE.parents[1]
PROTOCOL = "light-judge/1.2.2"


def source_record(path):
    path = Path(path).resolve()
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha(path)}


def case_measurements(acquisition):
    """Whole-page target only: page-level CSS facts say nothing about the
    papercut, so no style/geometry facts are selected; the Judge reads the
    full-page screenshots and the enlarged views. Numeric tokens in case-265
    conditions are viewport sizes, part counts and rough proportions; the Judge applies the visual criterion only."""
    overrides, exceptions = {}, {}
    for condition in acquisition["conditions"]:
        eid, text = condition["evidence_id"], condition["source_check"]
        selected = light._measurement_fields({"criterion": {"source_condition": text}})
        fields = light._validated_fields({"style": [], "geometry": False})
        if fields != selected:
            overrides[eid] = fields
        if light._numeric_tokens(text):
            exceptions[eid] = "Digits are viewport sizes, part counts or rough proportions, not CSS measurements; the Judge judges visually."
    plan = light.build_measurement_plan(acquisition, overrides, exceptions)
    unresolved = [entry["evidence_id"] for entry in plan["conditions"]
                  if entry["status"] == "REVIEW_REQUIRED"]
    if unresolved:
        raise ValueError("Numeric measurement selection needs explicit review: " + ", ".join(unresolved))
    plan.update(prospective_freeze=False,
                boundary="Source-only preparation. No model output inspected. Freeze timing and generation chronology are recorded separately by the round owner.",
                revised_after_observing_outputs=False)
    plan["plan_sha256"] = fingerprint({k: v for k, v in plan.items() if k != "plan_sha256"})
    return plan


def build_documents(acquisition, compiled, registry, input_data, destination,
                    source_records=None, partition=None):
    """Pure preparation. Use CLI schema validation for actual disk inputs."""
    case_id = acquisition["case_id"]
    if case_id != "case-265" or compiled["case_id"] != case_id or registry["case_id"] != case_id:
        raise ValueError("This case helper requires case-265 source identities")
    conditions = acquisition["conditions"]
    expected = {r["id"] + "." + c["id"]: c
                for r in compiled["requirements"] for c in r["conditions"]}
    if len(conditions) != len(expected) or {c["evidence_id"] for c in conditions} != set(expected):
        raise ValueError("Acquisition must cover compiled Evidence exactly once")
    groups = {}
    for condition in conditions:
        eid = condition["evidence_id"]
        original = expected[eid]
        if condition["source_check"] != original["source_check"] or condition["required_states"] != original["required_states"]:
            raise ValueError("Acquisition source condition or required states drifted: " + eid)
        if not condition["required_states"] or not set(condition["required_states"]) <= acquisition["state_templates"].keys():
            raise ValueError("Missing declared capture states: " + eid)
        if not set(condition["context_targets"]) <= registry["targets"].keys():
            raise ValueError("Unknown acquisition context target: " + eid)
        for atom in condition["atoms"]:
            if not set(atom["targets"]) <= set(condition["context_targets"]):
                raise ValueError("Atom target outside acquisition context: " + eid)
        # Stable first-occurrence order, with both viewports kept in the same
        # task for invariant Evidence. Different states never become deductions.
        key = tuple(condition["required_states"])
        groups.setdefault(key, []).append(eid)
    # Static viewport states share a capture location; the still sequence stays one exact state set. Any other driver is rejected.
    def driver(state):
        return acquisition["scenarios"][acquisition["state_templates"][state]["scenario"]]["driver"]
    families = {}
    for states in groups:
        drivers = {driver(s) for s in states}
        if drivers == {"capture_initial"}:
            families[states] = ("same_region_initial_static", "Stable declared static capture states; no output or verdict selection.")
        elif drivers == {"action_sequence"}:
            families[states] = ("exact_declared_state_set", "One declared still sequence; no output or verdict selection.")
        else:
            raise ValueError("Case265 builder only groups initial static states or the still sequence: " + ",".join(states))
    capture_groups = {"case_id": case_id, "groups": [
        {"group_id": f"S{index:03d}", "evidence_ids": ids,
         "basis": {"capture_family": families[states][0],
                   "required_states": list(states),
                   "description": families[states][1]}}
        for index, (states, ids) in enumerate(groups.items(), 1)]}
    batch = build_plan(conditions, capture_groups, source_records=source_records,
                       protocol=PROTOCOL)
    batch.update(status="SOURCE_ONLY_PREPARATION_REQUIRES_ROUND_FREEZE",
                 prospective_freeze=False)
    batch["plan_sha256"] = fingerprint({k: v for k, v in batch.items() if k != "plan_sha256"})
    measurements = case_measurements(acquisition)
    partition = copy.deepcopy(partition) if partition is not None else {
        "contract_version": "judge-partition-plan/1.0", "case_id": case_id,
        "properties": {}, "source_choices": {}, "target_roles_by_evidence": {},
        "boundary": "No case004 partitions copied. Preserve every declared subject and required viewport; runtime may split size-limited tasks without adding scoring units."}
    if partition.get("case_id") != case_id or partition.get("contract_version") != "judge-partition-plan/1.0":
        raise ValueError("Invalid partition identity")
    if partition.get("properties"):
        raise ValueError("Custom partition modes require a separate case265 review")
    roles = partition.get("target_roles_by_evidence", {})
    if set(roles) - set(expected):
        raise ValueError("Target role table names unknown Evidence")
    for condition in conditions:
        eid = condition["evidence_id"]
        if eid in roles:
            atoms = [a for a in condition["atoms"] if a["predicate"] == "api_judge"]
            if len(atoms) != 1:
                raise ValueError("Explicit roles need exactly one Judge atom: " + eid)
            _declaration(condition, atoms[0], roles[eid])
    config = {
        "model": "qwen3.8-max", "accepted_response_models": ["qwen3.8-max"],
        "provider": None, "temperature": 0, "timeout_seconds": 300,
        "max_attempts": 2, "max_output_tokens": 6000, "max_images": 128,
        "max_request_characters": 700000, "max_calls_per_run": 200,
        "enabled": False, "status": "OFFLINE_TEMPLATE_REQUIRES_VALIDATED_RELEASE_AND_SUBJECT_BUDGET",
        "judge_protocol": PROTOCOL, "transport_protocol": PROTOCOL,
        "structured_output": "json_schema", "supports_json_schema": True,
        "partition_plan": partition, "light_batch_plan": batch,
        "light_measurement_plan": measurements,
        "light_asset_directory": str(Path(destination).resolve() / "future_crops"),
        "source_code": None, "source_code_decision": "EXCLUDED",
        "source_code_reason": "Full frozen input, condition, selected facts and visual evidence; no model HTML transmitted by Judge preparation.",
        "light_text_tokens_per_character": 0.34,
        "light_input_fields": copy.deepcopy(input_data),
        # Fail-closed template; actual GT/output budget must be explicitly bound.
        "budget_cny": 0,
        **batch["limits"],
    }
    light.load_measurement_plan(config, acquisition)
    load_plan(config)
    budget = {
        "contract_version": "case265-cost-allocation/1.0", "round_id": "R02_20261117_static-v3",
        "case_cap_cny": None, "gt_cap_cny": 0, "model_cap_cny": 3, "model_count": 3,
        "subject_caps_cny": {"GT": 0, "kimi-k3": 3, "deepseek-v4-pro-0813": 3, "qwen3.8-max": 3},
        "budget_source": "User 2026-12-27 (case-255 thread): GT自检不需要调用接口，而是直接由你来评分即可. User 2026-12-22: 每份输出评测额度3元，不是生成额度. No total cap.",
        "client": "scripts.eval_rules_generation.runtime.cost_control.CostClient",
        "judge_entry": "scripts.eval_rules_generation.runtime.light_judge_v1_2_2.execute",
        "severity_entry": "scripts.eval_rules_generation.runtime.experiment.light_severity_v1_2_2.grade_failed_evidence",
        "requirements": [
            "Judge verdict, format/member retries and severity share the same subject CostClient and ledger.",
            "Reserve before sending; SETTLED adds usage-priced cost; UNKNOWN retains reservation and halts calls.",
            "Case occupied cost is sum of all settled amounts and unknown reservations, never only successful calls.",
            "Each subject stops before a reservation would reach its own cap; no total cap (run_paid_evaluation.py).",
        ],
    }
    binding = {
        "contract_version": "case265-light-binding-contract/1.0", "case_id": case_id,
        "binding_validation": "binding-types/1.2.2-r2",
        "required_member_fields": ["candidate_id"],
        "required_resolution_fields": ["status", "scope_complete", "members"],
        "candidate_identity": "Page-global candidate_id including text-run suffix; stable across tasks/states, never renumbered per Evidence.",
        "visual_order": "Single whole-page target; the layers, moon, snow, trees and deer are located visually by the Judge from the page image and the enlarged views.",
        "text_targets": "Bind visible text runs or generated-content identities; annotate noninteractive_text only where this case explicitly declares that role.",
        "parent_member_id": "Required for explicit parent_member_id role associations; never infer from matching expected content.",
        "multi_state_evidence": "Collect every required state once, return one Evidence verdict/severity; missing evaluator evidence remains UNRESOLVED.",
        "program_boundary": "Only reliable direct DOM/style/geometry predicates may decide. Selected CSS facts here are auxiliary, not a deterministic verdict or invented threshold.",
        "context_boundary": "Use explicit target_roles_by_evidence for a subject/context distinction; no automatic inference from natural-language condition.",
    }
    report = {
        "status": "OFFLINE_CONFIG_VALIDATED", "api_calls": 0, "cost_cny": 0,
        "case_id": case_id, "protocol": PROTOCOL,
        "requirements": len(compiled["requirements"]), "evidence": len(conditions),
        "fixed_batches_before_runtime_filtering": len(batch["batches"]),
        "measurement_status": dict(Counter(e["status"] for e in measurements["conditions"])),
        "prompt_sha256": light.PROMPT_SHA256, "severity_prompt_sha256": severity.PROMPT_SHA256,
        "measurement_plan_sha256": measurements["plan_sha256"], "batch_plan_sha256": batch["plan_sha256"],
        "source_records": source_records or [], "formal_score": None,
        "boundary": "Preparation validation only; no binding, capture, model output inspection, paid-run success or general acceptance asserted.",
    }
    return {"light_measurement_plan.json": measurements, "light_batch_plan.json": batch,
            "judge_partition_plan.json": partition, "judge_config_template.json": config,
            "light_budget_contract.json": budget, "light_binding_contract.json": binding,
            "light_build_report.json": report}


# render_baseline.known_artifacts of the rules, for the conditions it bears on. It belongs to the whole rule file, not to one condition, so it
# would otherwise not be sent. BORDER_NOTE describes the enlarged pictures, not the requirement.
TRACED_NOTE = "树是描图画法，零星碎片、小镂空和个别竖直的枝条切口不算不满足。"
EDGE_NOTE = "白树贴着纸雕外沿处不到一像素宽的浅色细线是渲染造成的，不算不满足。"
BORDER_NOTE = "放大图上色块边缘一两像素宽的过渡色是渲染造成的，不算描边、渐变或模糊。"
NOTES = {"SR-02.C1": BORDER_NOTE + EDGE_NOTE, "SR-04.C6": BORDER_NOTE, "SR-06.C4": TRACED_NOTE, "SR-07.C3": TRACED_NOTE, "SR-07.C4": TRACED_NOTE, "SR-07.C5": TRACED_NOTE,
         "SR-07.C11": BORDER_NOTE + TRACED_NOTE, "SR-07.C12": EDGE_NOTE, "SR-08.C6": BORDER_NOTE}


def policy_notes(rules):
    known = {r["id"] + "." + c["id"] for r in rules["static_requirements"] for c in r["mandatory_evidence"]}
    notes = dict(NOTES)
    if set(notes) - known:
        raise ValueError("Notes name unknown conditions")
    return notes


RUNTIME_KEYS = {
    "enabled": True, "status": "AUTHORIZED_RUN_WITH_SUBJECT_SPECIFIC_CAP", "budget_cny": 3,
    "credential_profile": "legacy",
    "credential_source_authority": "Same Judge as the other R02 cases: qwen3.8-max via scripts/.env (user-selected legacy profile); generation uses its own profiles",
    "include_capture_pseudo": False, "light_output_token_multiplier": 1.3,
    # De-duplication switches (user 2026-11-24: avoid redundant Judge prompts).
    "light_document_context_only": True, "light_severity_single_reason": True,
    # Neutral page label: says what the other images are, not what must be on them.
    "light_target_labels": {"page": "整页（papercut_view、sky_view、deer_view 是同一页面的局部放大图：整幅纸雕、中间部分、右下部分）"},
    # The still sequence has viewport images only: send the body crop once per state, not the viewport and its crop twice.
    "light_multistate_crop_only": True,
    # Native enlarged views of the papercut for the wide conditions of SR-02 to SR-09 (rules render_baseline.detail_crops).
    "case_detail_views": "detail_views.py",
    # Shared code (evaluation_common/visible_page.py): cut overflow that the page hides from the page image.
    "visible_page": {"state_viewports": {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080},
                                           "narrow": {"width": 500, "height": 800}, "short": {"width": 844, "height": 390}}},
    # 2026-12-01 (as case-217/222): in-band continuous severity (DEC-049/051), graded in the same Judge call (DEC-052).
    "severity_scale": "continuous-band/1.0", "light_inline_severity": "continuous-band/1.0",
    "redundancy_note": ("One full-document image per state (light_document_context_only): no viewport copy, no crops,"
                        " no supplemental scroll views, nothing below the fold lost; plus the native views of the papercut that a requirement needs (case_detail_views);"
                        " raw html/body capture facts not attached (include_capture_pseudo=false); a severity request whose failure fact"
                        " repeats the Judge reason sends that text once (light_severity_single_reason)."),
}


def runtime_config(template, rules):
    """Enabled runtime Judge config: the template, the fixed run keys above and the rules' notes (judge_notes.py)."""
    config = copy.deepcopy(template)
    config.update(copy.deepcopy(RUNTIME_KEYS))
    config["condition_notes"] = judge_notes.condition_notes(rules, policy_notes(rules))
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preparation", type=Path, default=HERE)
    parser.add_argument("--input", type=Path, default=CASE / "input.json")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--partition", type=Path)
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--runtime", type=Path, help="also write judge_config.json and judge_partition_plan.json here")
    args = parser.parse_args()
    preparation = args.preparation.resolve()
    destination = (args.output or preparation / "light_plan").resolve()
    if not destination.is_relative_to(CASE.resolve()):
        raise ValueError("Preparation output must stay inside the current case")
    paths = {name: preparation / (name + ".json") for name in
             ("acquisition_plan", "compiled_eval_rules", "target_registry")}
    data = {name: read(path) for name, path in paths.items()}
    from jsonschema import Draft202012Validator
    schemas = ROOT / "scripts/eval_rules_generation/preparation"
    for name, value in data.items():
        Draft202012Validator(read(schemas / (name + "_schema.json"))).validate(value)
    source_records = [source_record(path) for path in [*paths.values(), args.input]]
    if args.partition:
        source_records.append(source_record(args.partition))
    docs = build_documents(data["acquisition_plan"], data["compiled_eval_rules"],
                           data["target_registry"], read(args.input), destination,
                           source_records, read(args.partition) if args.partition else None)
    for filename, value in docs.items():
        path = destination / filename
        if args.validate_only:
            if read(path) != value:
                raise ValueError("Prepared config changed: " + filename)
        elif path.exists() and read(path) != value:
            raise ValueError("Refuse to overwrite differing prepared config; use a new output directory: " + str(path))
    if not args.validate_only:
        for filename, value in docs.items():
            write(destination / filename, value)
    if args.runtime and not args.validate_only:
        write(args.runtime / "judge_config.json", runtime_config(docs["judge_config_template.json"],
                                                                    read(CASE / "rules_drafts/manual_v1/eval_rules.json")))
        write(args.runtime / "judge_partition_plan.json", docs["judge_partition_plan.json"])
    print(json.dumps(docs["light_build_report.json"], ensure_ascii=False))


if __name__ == "__main__":
    main()
