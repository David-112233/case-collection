"""Prepare case-255 Light Judge 1.2.2 declarations without reading submissions.

Copied from case-243 (same structure). Differences: case-255 identities, a case-255 page label, the
enlarged detail images by region (light_content_zoom.py, detail_render.py), the interaction sequences of
build_case.py, light_output_token_multiplier 1.3 (user 2026-12-27) and the case-255 budget (GT self-check without
any API, judged by Claude; each model output judged by the Judge API with at most 3 CNY; generation separate).

This is a case preparation helper, not an API runner. Inputs are frozen source and standard
preparation artifacts. No verdicts, source HTML or prior scores participate in field selection or
fixed batching.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / "scripts/eval_rules_generation/runtime/light_batching.py").is_file())
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common")]
import judge_notes  # noqa: E402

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
    """Whole-page target only: page-level CSS facts say nothing about the parts, so no
    style/geometry facts are selected; the Judge reads the full-page screenshot and the
    enlarged detail image. Numeric tokens in case-255 conditions are shown texts, counts,
    viewport sizes or proportions read from the picture."""
    overrides, exceptions = {}, {}
    for condition in acquisition["conditions"]:
        eid, text = condition["evidence_id"], condition["source_check"]
        selected = light._measurement_fields({"criterion": {"source_condition": text}})
        fields = light._validated_fields({"style": [], "geometry": False})
        if fields != selected:
            overrides[eid] = fields
        if light._numeric_tokens(text):
            exceptions[eid] = "Digits are shown texts, counts, viewport sizes or proportions seen in the picture, not CSS measurements; the Judge judges visually."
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
    if case_id != "case-255" or compiled["case_id"] != case_id or registry["case_id"] != case_id:
        raise ValueError("This case helper requires case-255 source identities")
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
    # Static viewport states share a capture location; each DR state set comes from one
    # declared action sequence and stays one exact state set.
    # Any other driver is rejected rather than silently grouped under this policy.
    def driver(state):
        return acquisition["scenarios"][acquisition["state_templates"][state]["scenario"]]["driver"]
    families = {}
    for states in groups:
        drivers = {driver(s) for s in states}
        if drivers == {"capture_initial"}:
            families[states] = ("same_region_initial_static", "Stable declared static capture states; no output or verdict selection.")
        elif drivers == {"action_sequence"}:
            families[states] = ("exact_declared_state_set", "One declared action sequence; no output or verdict selection.")
        else:
            raise ValueError("Case255 builder only groups initial static or one declared action sequence: " + ",".join(states))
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
        raise ValueError("Custom partition modes require a separate case255 review")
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
        "contract_version": "case255-cost-allocation/1.0", "round_id": "R02_20261117_static-v3",
        "case_cap_cny": None, "gt_cap_cny": 0, "model_cap_cny": 3, "model_count": 3,
        "subject_caps_cny": {"GT": 0, "kimi-k3": 3, "deepseek-v4-pro-0813": 3, "qwen3.8-max": 3},
        "budget_source": "User 2026-12-27 09:39Z: the GT self-check uses no API and is judged by Claude; user 2026-12-22 09:16Z: each model output judged by the Judge API with at most 3 CNY, generation separate; no total cap (user 2026-12-22 08:55Z).",
        "client": "scripts.eval_rules_generation.runtime.cost_control.CostClient",
        "judge_entry": "scripts.eval_rules_generation.runtime.light_judge_v1_2_2.execute",
        "severity_entry": "scripts.eval_rules_generation.runtime.experiment.light_severity_v1_2_2.grade_failed_evidence",
        "requirements": [
            "Judge verdict, format/member retries and severity share the same subject CostClient and ledger.",
            "Reserve before sending; SETTLED adds usage-priced cost; UNKNOWN retains reservation and halts calls.",
            "Each subject's occupied cost is the sum of its settled amounts and unknown reservations, never only successful calls.",
        ],
    }
    binding = {
        "contract_version": "case255-light-binding-contract/1.0", "case_id": case_id,
        "binding_validation": "binding-types/1.2.2-r2",
        "required_member_fields": ["candidate_id"],
        "required_resolution_fields": ["status", "scope_complete", "members"],
        "candidate_identity": "Page-global candidate_id including text-run suffix; stable across tasks/states, never renumbered per Evidence.",
        "visual_order": "Single whole-page target; its parts are located visually by the Judge from the full-page image and the enlarged detail image.",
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


RUNTIME_KEYS = {
    "enabled": True, "status": "AUTHORIZED_RUN_WITH_SUBJECT_SPECIFIC_CAP", "budget_cny": 3,
    "credential_profile": "legacy",
    "credential_source_authority": "Same Judge as the other R02 cases: qwen3.8-max via scripts/.env (user-selected legacy profile); generation uses its own profiles",
    "include_capture_pseudo": False, "light_output_token_multiplier": 1.3,
    # De-duplication switches (user 2026-11-24, repeated 2026-12-22: avoid redundant Judge prompts).
    "light_document_context_only": True, "light_severity_single_reason": True,
    # Neutral page label.
    "light_target_labels": {"page": "整页（左边设置栏，右边社交信息流）"},
    # Interaction states have viewport images only: send the body crop (the whole
    # viewport) once per state, not the viewport and its crop twice.
    "light_multistate_crop_only": True,
    # Rules render_baseline.detail_crops: one enlarged image of the region a condition is about, rendered at a higher
    # device scale (detail_render.py). Fractions of the 1280x900 viewport from where the input puts the parts.
    "visible_page": {"state_viewports": {"wide": {"width": 1280, "height": 900}, "xwide": {"width": 1920, "height": 1080},
                                         "short": {"width": 1280, "height": 640}, "narrow": {"width": 500, "height": 800}}},
    "case_detail_render": {
        "viewport": {"width": 1280, "height": 900},
        "regions": {"panel": {"fraction": [0, 0, 0.3, 0.75], "scale": 3}, "feed": {"fraction": [0.36, 0, 0.92, 1], "scale": 2},
                    "fold": {"fraction": [0.4, 0.1, 0.88, 0.56], "scale": 3}, "button": {"fraction": [0, 0, 0.2, 0.25], "scale": 3}},
        "states": {"wide": [], "dr_open_default": [], "dr_hover": ["hover_open"], "dr_left": ["hover_open", "leave"],
                   "dr_pressed": ["press_open"], "dr_released": ["press_open", "release_away"]},
        "evidence_regions": {**{"SR-01.C%d" % i: "panel" for i in (4, 5, 6, 7)}, "SR-02": "panel", "SR-03": "panel", "SR-04": "panel",
                             "SR-05": "panel", "SR-06": "feed", "SR-07": "feed", "SR-08": "feed", "SR-09": "feed", "SR-10": "fold",
                             "SR-11": "fold", "SR-12": "fold", "SR-13": "fold", "SR-14": "fold", "SR-15": "fold", "DR-02": "button"}},
    # In-band continuous severity (DEC-049/051), graded in the same Judge call (DEC-052).
    "severity_scale": "continuous-band/1.0", "light_inline_severity": "continuous-band/1.0",
    "redundancy_note": ("One full-document image per static state (light_document_context_only): no viewport copy, no crops,"
                        " no supplemental scroll views; plus the enlarged image of the region the batch is about"
                        " (case_detail_render); raw html/body capture facts not attached (include_capture_pseudo=false);"
                        " interaction states have no document image and send one viewport crop each (light_multistate_crop_only);"
                        " conditions with the same state set share requests of up to 16 (light_output_token_multiplier 1.3)."),
}


def runtime_config(template):
    """Enabled runtime Judge config: the template plus the fixed run keys above."""
    config = copy.deepcopy(template)
    config.update(copy.deepcopy(RUNTIME_KEYS))
    config["condition_notes"] = judge_notes.condition_notes(read(CASE / "rules_drafts/manual_v1/eval_rules.json"))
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
        write(args.runtime / "judge_config.json", runtime_config(docs["judge_config_template.json"]))
        write(args.runtime / "judge_partition_plan.json", docs["judge_partition_plan.json"])
    print(json.dumps(docs["light_build_report.json"], ensure_ascii=False))


if __name__ == "__main__":
    main()
