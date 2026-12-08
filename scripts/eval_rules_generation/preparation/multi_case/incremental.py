"""GT-only incremental acquisition, preserving prior observations and their lineage.

Only selected scenarios execute actions. The existing rehearsal still creates an
isolated page for an unselected scenario, but this module takes no new observation
from it: the returned samples, timestamps, actions and restore result come from
the immutable prior packet. Evidence from different runs never shares a clock.

This is preparation reuse, not formal-score reuse, API judgment or a declaration
that old evidence has become sufficient. Unknown prior gaps remain unresolved.
"""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
from pathlib import Path
from types import FunctionType

from . import rehearsal
from ..acquisition_rehearsal import gt_certificate
from ..compiler import digest
from ..evidence_packet import validate_packet, validate_resolution
from ..policy import read_json
from .storage import save_json


class _UnsafeReuse(BaseException):
    """Escape the existing per-scenario Exception handler on invalid history."""


def _object_sha(value: object) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def _environment_identity(environment: dict) -> dict:
    # Acquisition time is different; actual checks/capabilities must be equal.
    return {k: v for k, v in environment.items() if k != "captured_at_utc"}


def _sample_scenario(sample: dict, plan: dict) -> str:
    states = sample.get("state_templates", [])
    if not states or any(s not in plan["state_templates"] for s in states):
        raise ValueError("prior sample has no auditable declared state ownership")
    names = {plan["state_templates"][s]["scenario"] for s in states}
    if len(names) != 1:
        raise ValueError("cross-scenario sample cannot be partially reused")
    return next(iter(names))


def _state_footprint(plan: dict, scenario: str) -> dict:
    return {s: value for s, value in plan["state_templates"].items()
            if value["scenario"] == scenario}


def validate_reuse(current: dict, previous: dict, packet: dict,
                   changed_scenarios, current_certificate: dict,
                   current_environment: dict, previous_plan_sha256: str) -> dict:
    """Pure validation of the actual evidence footprint; no browser or writes.

    Header fingerprints may change after removing an unsafe deterministic atom.
    All semantic fields and the full Judge criterion stay fixed. Each remaining
    capture atom must occur identically in the prior plan. Additional or changed
    capture demands are rejected, even if a caller thinks old screenshots might
    happen to suffice. Scope/member/projection identity is exact.
    """
    selected = set(changed_scenarios)
    names = set(current["scenarios"])
    if not selected <= names:
        raise ValueError("unknown changed scenario")
    if packet.get("subject", {}).get("subject_kind") != "gt_diagnostic":
        raise ValueError("incremental acquisition accepts only GT diagnostics")
    if packet.get("formal_final_score") is not None:
        raise ValueError("scored packets cannot be reused as preparation evidence")
    if not (current["case_id"] == previous["case_id"] == packet["case_id"]
            == packet["subject"]["case_id"]):
        raise ValueError("case identity differs")
    if packet["plan_sha256"] != previous_plan_sha256:
        raise ValueError("previous plan file does not identify the prior packet")
    if packet["plan_sources"] != previous["sources"]:
        raise ValueError("prior packet and prior plan sources differ")
    for key in ("input_sha256", "manual_sha256", "gt_sha256", "policy_sha256"):
        old, new = previous["sources"].get(key), current["sources"].get(key)
        if not old or old != new:
            raise ValueError("immutable source/policy differs: " + key)
    if (packet["subject"]["input_sha256"] != current["sources"]["input_sha256"]
            or packet["subject"]["output_sha256"] != current["sources"]["gt_sha256"]):
        raise ValueError("prior subject is another input/GT")
    if current.get("policy_id") != previous.get("policy_id"):
        raise ValueError("policy identity differs")
    validate_resolution(previous, packet["resolution"], packet["subject"])
    validate_resolution(current, current_certificate, packet["subject"])
    if packet["resolution"] != current_certificate:
        raise ValueError("candidate/member/projection certificate differs")
    if (current_environment.get("status") != "PASS"
            or packet.get("environment_check", {}).get("status") != "PASS"
            or _environment_identity(current_environment)
            != _environment_identity(packet["environment_check"])):
        raise ValueError("actual environment differs or is not validated")
    # Sampling gaps annotate remaining uncertainty; they do not manufacture data.
    sampling = lambda p: {k: v for k, v in p["sampling"].items() if k != "sampling_gaps"}
    if sampling(current) != sampling(previous):
        raise ValueError("global capture settings differ; select all affected scenarios")
    prior_conditions = {c["evidence_id"]: c for c in previous["conditions"]}
    current_conditions = {c["evidence_id"]: c for c in current["conditions"]}
    if (len(prior_conditions) != len(previous["conditions"])
            or len(current_conditions) != len(current["conditions"])
            or set(prior_conditions) != set(current_conditions)):
        raise ValueError("Evidence identity coverage differs")
    packet_conditions = {c["evidence_id"]: c for c in packet["conditions"]}
    if (len(packet_conditions) != len(packet["conditions"])
            or packet_conditions.keys() != prior_conditions.keys()):
        raise ValueError("prior packet lacks unique complete Evidence records")
    semantic_fields = ("requirement_id", "condition_id", "dimension", "source_check",
                       "source_fields", "applicability", "targets", "context_targets",
                       "required_states", "judge_request_plan")
    route_changes = []
    for eid, new in current_conditions.items():
        old = prior_conditions[eid]
        for key in semantic_fields:
            if old.get(key) != new.get(key):
                raise ValueError("Evidence footprint differs: " + eid + "." + key)
        prior_atoms = {_object_sha(a) for a in old.get("atoms", [])}
        if any(_object_sha(a) not in prior_atoms for a in new.get("atoms", [])):
            raise ValueError("new capture demand not proven by prior raw evidence: " + eid)
        if any(old.get(k) != new.get(k) for k in ("route", "combination", "atoms")):
            route_changes.append({"evidence_id": eid,
                                  "previous_route": old.get("route"), "current_route": new.get("route"),
                                  "previous_combination": old.get("combination"),
                                  "current_combination": new.get("combination"),
                                  "removed_atoms": [a.get("atom_id") for a in old.get("atoms", [])
                                      if _object_sha(a) not in {_object_sha(n) for n in new.get("atoms", [])}]})
    reused = names - selected
    for name in reused:
        if name not in previous["scenarios"] or previous["scenarios"][name] != current["scenarios"][name]:
            raise ValueError("changed scenario was not selected for acquisition: " + name)
        if _state_footprint(previous, name) != _state_footprint(current, name):
            raise ValueError("reused scenario state declarations differ: " + name)
    ownership = {s["sample_id"]: _sample_scenario(s, previous) for s in packet["samples"]}
    differences = {key: {"previous": previous["sources"].get(key), "current": current["sources"].get(key)}
                   for key in previous["sources"].keys() | current["sources"].keys()
                   if previous["sources"].get(key) != current["sources"].get(key)}
    return {"rerun_scenarios": sorted(selected), "reused_scenarios": sorted(reused),
            "source_hash_changes": differences, "condition_route_changes": route_changes,
            "previous_sample_scenarios": ownership,
            "current_condition_footprint_sha256": _object_sha(current_conditions),
            "previous_condition_footprint_sha256": _object_sha(prior_conditions)}


def _remap_references(value, sample_map: dict, asset_map: dict, key: str = ""):
    """Remap named references, never arbitrary strings in observed page content."""
    if isinstance(value, dict):
        # Provenance refers to IDs in an older packet's namespace. Its IDs must
        # stay byte-for-byte meaningful even when a later packet reuses this one.
        return {k: (copy.deepcopy(v) if k in {"capture_origin", "incremental_lineage", "lineage"}
                    else _remap_references(v, sample_map, asset_map, k))
                for k, v in value.items()}
    if isinstance(value, list):
        return [_remap_references(v, sample_map, asset_map, key) for v in value]
    if isinstance(value, str):
        if key == "sample_id" or key.endswith("_sample_id") or key.endswith("sample_ids"):
            return sample_map.get(value, value)
        if key == "asset_id" or key.endswith("_asset_id") or key.endswith("asset_ids"):
            return asset_map.get(value, value)
    return value


def remap_scenario(packet: dict, previous_plan: dict, name: str, sample_offset: int,
                   asset_offset: int, previous_packet_sha256: str) -> dict:
    """Purely copy/remap one scenario; missing samples are deliberately not filled."""
    original_samples = [s for s in packet["samples"] if _sample_scenario(s, previous_plan) == name]
    sample_map = {s["sample_id"]: f"s{sample_offset+i:04d}" for i, s in enumerate(original_samples)}
    required = {a for s in original_samples for a in s["asset_ids"]}
    old_assets = {a["asset_id"]: a for a in packet["assets"]}
    if not required <= old_assets.keys():
        raise ValueError("prior evidence has missing assets; never synthesize them")
    original_assets = [a for a in packet["assets"] if a["asset_id"] in required]
    if any(a.get("sample_id") is not None and a["sample_id"] not in sample_map for a in original_assets):
        raise ValueError("cross-scenario asset ownership cannot be reused ambiguously")
    asset_map = {a["asset_id"]: f"a{asset_offset+i:05d}" for i, a in enumerate(original_assets)}
    samples, assets = [], []
    origin = {"disposition": "REUSED_PRIOR_OBSERVATION", "scenario": name,
              "previous_plan_sha256": packet["plan_sha256"],
              "previous_packet_sha256": previous_packet_sha256,
              "time_boundary": "original timestamps/actions; not this run's clock or a rerun"}
    for old in original_samples:
        sample = _remap_references(copy.deepcopy(old), sample_map, asset_map)
        sample["capture_origin"] = {**origin, "original_sample_id": old["sample_id"],
                                     "original_sample_record_sha256": _object_sha(old)}
        if "capture_origin" in old:
            sample["capture_origin"]["prior_capture_origin"] = copy.deepcopy(old["capture_origin"])
        samples.append(sample)
    for old in original_assets:
        asset = _remap_references(copy.deepcopy(old), sample_map, asset_map)
        suffix = Path(old["path"]).suffix or ".bin"
        asset["path"] = (f"assets/reused-{previous_packet_sha256[:16]}/"
                         f"{asset['asset_id']}-{old['sha256'][:16]}{suffix}")
        asset["capture_origin"] = {**origin, "original_asset_id": old["asset_id"],
                                    "original_asset_path": old["path"],
                                    "original_sha256": old["sha256"]}
        if "capture_origin" in old:
            asset["capture_origin"]["prior_capture_origin"] = copy.deepcopy(old["capture_origin"])
        assets.append(asset)
    matches = [o for o in packet.get("scenario_outcomes", []) if o.get("scenario") == name]
    if len(matches) > 1:
        raise ValueError("duplicate prior scenario outcome")
    outcome = _remap_references(copy.deepcopy(matches[0]), sample_map, asset_map) if matches else {
        "scenario": name, "restore": "UNRESOLVED", "acquisition_error": "MISSING_PRIOR_SCENARIO_OUTCOME"}
    outcome["capture_origin"] = {**origin}
    if matches and "capture_origin" in matches[0]:
        outcome["capture_origin"]["prior_capture_origin"] = copy.deepcopy(matches[0]["capture_origin"])
    return {"samples": samples, "assets": assets, "outcome": outcome,
            "sample_id_map": sample_map, "asset_id_map": asset_map}


def preserve_prior_gaps(conditions: list, previous_packet: dict, previous_plan: dict,
                        reused_scenarios: set, sample_map: dict, asset_map: dict) -> list:
    """Keep reused/uncategorized uncertainty; repaired selected gaps are rederived."""
    old_conditions = {c["evidence_id"]: c for c in previous_packet["conditions"]}
    old_plan_conditions = {c["evidence_id"]: c for c in previous_plan["conditions"]}
    old_sample_owner = {s["sample_id"]: _sample_scenario(s, previous_plan)
                        for s in previous_packet["samples"]}
    result = copy.deepcopy(conditions)
    for condition in result:
        old = old_conditions.get(condition["evidence_id"])
        if not old:
            raise ValueError("prior packet lacks an Evidence record")
        required = old_plan_conditions[condition["evidence_id"]]["required_states"]
        owners = {previous_plan["state_templates"][s]["scenario"] for s in required}
        if not owners.intersection(reused_scenarios):
            continue
        old_gaps = old["capture_gaps"]
        if old["capture_status"] != "CAPTURED" and not old_gaps:
            old_gaps = [{"reason": "PRIOR_INCOMPLETE_WITHOUT_LOCALIZED_GAP"}]
        for gap in old_gaps:
            owner = gap.get("scenario")
            if gap.get("state_template") in previous_plan["state_templates"]:
                owner = previous_plan["state_templates"][gap["state_template"]]["scenario"]
            if gap.get("sample_id") in old_sample_owner:
                owner = old_sample_owner[gap["sample_id"]]
            if owner is not None and owner not in reused_scenarios:
                continue
            carried = _remap_references(copy.deepcopy(gap), sample_map, asset_map)
            carried["reuse_boundary"] = ("original gap retained; unknown attribution cannot be assumed repaired"
                                         if owner is None else "original unchanged-scenario gap retained")
            if carried not in condition["capture_gaps"]:
                condition["capture_gaps"].append(carried)
            condition["capture_status"] = "INCOMPLETE"
    return result


def _copy_asset(asset: dict, previous_out: Path, out: Path) -> None:
    source = (previous_out / asset["capture_origin"]["original_asset_path"]).resolve()
    target = (out / asset["path"]).resolve()
    if not source.is_relative_to(previous_out.resolve()) or not target.is_relative_to(out.resolve()):
        raise ValueError("asset path escapes evidence directory")
    if digest(source) != asset["sha256"]:
        raise ValueError("prior asset changed or is missing")
    if target.exists():
        raise ValueError("reuse asset destination already exists")
    target.parent.mkdir(parents=True, exist_ok=True)
    # Independent bytes avoid a hardlink allowing later writers to change history.
    shutil.copyfile(source, target)
    if digest(target) != asset["sha256"]:
        raise ValueError("copied asset bytes differ")


def incremental_rehearse(case: Path, directory: Path, previous_out: Path,
                        previous_plan: Path, changed_scenarios, out: Path) -> dict:
    """Produce a fresh mixed-lineage GT packet. previous_plan is an immutable JSON path."""
    case, directory, previous_out, previous_plan, out = map(
        lambda p: Path(p).resolve(), (case, directory, previous_out, previous_plan, out))
    if (not directory.is_relative_to(case) or not previous_out.is_relative_to(case)
            or not out.is_relative_to(case) or out.is_relative_to(previous_out)
            or previous_out.is_relative_to(out)):
        raise ValueError("incremental output must be separate and inside the same case")
    if out.exists():
        raise ValueError("use a new output directory; original evidence must not be overwritten")
    current = rehearsal.compile_plan(case, directory, directory / "acquisition_spec.json")
    if current != read_json(directory / "acquisition_plan.json"):
        raise ValueError("current saved acquisition plan is stale")
    prior = read_json(previous_plan)
    prior_path = previous_out / "evidence_packet.json"
    packet = read_json(prior_path)
    prior_packet_sha, prior_plan_sha = digest(prior_path), digest(previous_plan)
    validate_packet(packet, previous_out)
    for key, path in (("input_sha256", case / "input.json"), ("gt_sha256", case / "ground_truth.html")):
        if digest(path) != current["sources"][key]:
            raise ValueError("current immutable subject differs from its plan")
    certificate = gt_certificate(read_json(directory / "target_registry.json"),
                                 read_json(directory / "gt_reference.json"),
                                 current["sources"]["gt_sha256"])
    selection = validate_reuse(current, prior, packet, changed_scenarios, certificate,
                              read_json(directory / "environment_check.json"), prior_plan_sha)
    selected, reused = set(selection["rerun_scenarios"]), set(selection["reused_scenarios"])
    sample_map, asset_map = {}, {}

    def scenario(recorder, name):
        if name in selected:
            start = len(recorder.samples)
            try:
                return rehearsal.run_scenario(recorder, name)
            finally:
                for sample in recorder.samples[start:]:
                    sample["capture_origin"] = {"disposition": "NEW_OBSERVATION", "scenario": name,
                                                "plan_sha256": digest(directory / "acquisition_plan.json")}
        batch = remap_scenario(packet, prior, name, len(recorder.samples),
                               len(recorder.assets), prior_packet_sha)
        for asset in batch["assets"]:
            _copy_asset(asset, previous_out, out)
        recorder.samples.extend(batch["samples"])
        recorder.assets.extend(batch["assets"])
        sample_map.update(batch["sample_id_map"])
        asset_map.update(batch["asset_id_map"])
        return batch["outcome"]

    def checked_environment(policy, config):
        environment = rehearsal.preflight(policy, config)
        if _environment_identity(environment) != _environment_identity(packet["environment_check"]):
            raise ValueError("runtime preflight environment changed; prior evidence cannot be reused")
        return environment

    def linked(plan, samples, resolution):
        result = rehearsal.link_conditions(plan, samples, resolution)
        return preserve_prior_gaps(result, packet, prior, reused, sample_map, asset_map)

    def execute_scenario(recorder, name):
        try:
            return scenario(recorder, name)
        except Exception as exc:
            # Existing rehearsal catches scenario errors. Unsafe reuse must abort,
            # rather than silently turn a missing/changed prior asset into a rerun.
            if name in reused:
                raise _UnsafeReuse(str(exc)) from exc
            raise

    namespace = {**rehearsal.rehearse.__globals__, "run_scenario": execute_scenario,
                 "preflight": checked_environment, "link_conditions": linked}
    entry = FunctionType(rehearsal.rehearse.__code__, namespace,
                         rehearsal.rehearse.__name__, rehearsal.rehearse.__defaults__,
                         rehearsal.rehearse.__closure__)
    try:
        summary = entry(case, directory, out)
    except _UnsafeReuse as exc:
        raise ValueError("unsafe prior evidence reuse: " + str(exc)) from exc
    if digest(prior_path) != prior_packet_sha or digest(previous_plan) != prior_plan_sha:
        raise ValueError("prior packet/plan changed during incremental acquisition")
    final = read_json(out / "evidence_packet.json")
    if set(sample_map) != {s["sample_id"] for s in packet["samples"]
                           if selection["previous_sample_scenarios"][s["sample_id"]] in reused}:
        raise ValueError("incomplete reuse bookkeeping; output is not a validated incremental packet")
    lineage = {"contract_version": "gt-incremental-lineage/1.0", **selection,
               "previous_plan_path": str(previous_plan), "previous_plan_sha256": prior_plan_sha,
               "previous_packet_path": str(prior_path), "previous_packet_sha256": prior_packet_sha,
               "current_plan_sha256": final["plan_sha256"],
               "sample_id_map": sample_map, "asset_id_map": asset_map,
               "copied_asset_bytes_verified": True, "original_evidence_modified": False,
               "implementation_sha256": digest(Path(__file__)),
               "boundary": "raw fixed-GT preparation observations only; reused scenarios were not rerun, missing evidence and prior gaps remain unresolved"}
    final["incremental_lineage"] = lineage
    for outcome in final["scenario_outcomes"]:
        outcome.setdefault("capture_origin", {"disposition": "NEW_SCENARIO_EXECUTION",
                                               "scenario": outcome["scenario"]})
    validate_packet(final, out)
    save_json(out / "evidence_packet.json", final)
    # Rebuild the example so it carries the current packet's explicit origins.
    judge_id = next((c["evidence_id"] for c in current["conditions"] if c["judge_request_plan"]), None)
    if judge_id:
        save_json(out / "judge_input_example.json", rehearsal.judge_handoff(current, final, judge_id, out))
    summary["incremental_lineage"] = lineage
    save_json(out / "acquisition_check.json", summary)
    return summary
