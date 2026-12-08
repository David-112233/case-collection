"""Bind explicit logical targets to a fixed GT and save reference observations.

This entry only accepts a case directory, not a subject/model HTML. It does not
judge GT compliance, resolve model targets, collect subject Evidence or score.
"""
from __future__ import annotations
from scripts.eval_rules_generation.preparation.browser_policy import javascript_enabled, install_resource_observer
from scripts.eval_rules_generation.preparation.policy import resolve_policy

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

try:
    from .compiler import compile_bundle, digest
    from .policy import POLICY_PATH, preflight, read_json, save_json
except ImportError:
    from compiler import compile_bundle, digest
    from policy import POLICY_PATH, preflight, read_json, save_json

HERE = Path(__file__).resolve().parent
RESOLUTION_POLICY = HERE / "target_resolution_policy.json"
SNAPSHOT_SCRIPT = HERE / "reference_snapshot.js"
STABILITY_SCRIPT = """() => {
  return [...document.body.querySelectorAll('*')].map(e=> {
    const r=e.getBoundingClientRect(), c=getComputedStyle(e);
    return [e.tagName, ...[r.x,r.y,r.width,r.height].map(x=>Math.round(x*10000)/10000),
      c.display,c.visibility,c.opacity,c.color,c.backgroundColor,c.fontFamily,c.fontSize,
      c.borderTopWidth,c.borderTopColor,c.transform,c.boxShadow];
  });
}"""


def validate_schema(name: str, value: dict[str, Any]) -> None:
    Draft202012Validator(read_json(HERE / name)).validate(value)


def require_inside(path: Path, root: Path) -> None:
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("preparation output/input path must stay inside the case: " + str(path))


def source_identity(case: Path, directory: Path, manifest_path: Path) -> dict[str, str]:
    """Fresh B compilation rejects stale source/spec/policy before any GT binding."""
    for path in (directory, manifest_path):
        require_inside(path, case)
    compiled_path = directory / "compiled_eval_rules.json"
    compiled = read_json(compiled_path)
    fresh = compile_bundle(case, directory / "evidence_spec.json", directory / "evaluation_config.json")
    if fresh != compiled:
        raise ValueError("compiled A/B artifact is stale; review/recompile B first")
    manifest = read_json(manifest_path)
    identity = {**{k: v for k, v in compiled["sources"].items() if k.endswith("_sha256")},
                "gt_sha256": digest(case / "ground_truth.html"),
                "compiled_sha256": digest(compiled_path),
                "gt_binding_spec_sha256": digest(manifest_path),
                "resolution_policy_sha256": digest(RESOLUTION_POLICY),
                "reference_snapshot_script_sha256": digest(SNAPSHOT_SCRIPT),
                "reference_binder_sha256": digest(Path(__file__))}
    for key in ("input_sha256", "manual_sha256", "gt_sha256", "compiled_sha256"):
        if manifest["sources"].get(key) != identity[key]:
            raise ValueError("GT binding source changed; review manifest: " + key)
    if manifest["case_id"] != compiled["case_id"]:
        raise ValueError("case identity mismatch")
    if set(manifest["targets"]) != set(compiled["logical_targets"]):
        raise ValueError("logical target coverage mismatch")
    for key, spec in manifest["targets"].items():
        if spec["kind"] not in {"single", "group", "union", "inventory", "per_parent"}:
            raise ValueError("unsupported binding kind: " + key)
        expected = compiled["logical_targets"][key]["cardinality"]
        if (expected == "single") != (spec["kind"] == "single"):
            raise ValueError("single binding cardinality mismatch: " + key)
        if (expected == "per_card") != (spec["kind"] == "per_parent"):
            raise ValueError("per-parent binding cardinality mismatch: " + key)
        if spec["kind"] == "per_parent" and spec["parent_target"] not in manifest["targets"]:
            raise ValueError("unknown parent target: " + key)
    return identity


def wait_stable(page: Any, timeout_seconds: float = 5.0, consecutive: int = 3) -> dict[str, Any]:
    start = time.monotonic()
    previous, same, samples = None, 0, 0
    while time.monotonic() - start < timeout_seconds:
        if samples:
            # Page-authored rAF is unavailable with JavaScript disabled. The
            # driver supplies time spacing; equality of measured samples is
            # the stability test, not this delay by itself.
            page.wait_for_timeout(50)
        observed = page.evaluate(STABILITY_SCRIPT)
        samples += 1
        same = same + 1 if observed == previous else 1
        previous = observed
        if same >= consecutive:
            return {"status": "PASS", "samples": samples, "equal_consecutive_samples": same,
                    "elapsed_seconds": round(time.monotonic() - start, 4),
                    "layout_style_sha256": hashlib.sha256(json.dumps(observed).encode()).hexdigest(),
                    "scope": "all GT descendant boxes and selected styles; not all possible visual changes"}
    raise ValueError("GT layout/style stability timed out; reference acquisition UNRESOLVED")


def capture_reference(case: Path, manifest: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    from playwright.sync_api import sync_playwright

    baseline = policy["environment"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=baseline["browser_channel"], headless=True)
        try:
            if browser.version != baseline["browser_version"]:
                raise ValueError("GT rendering browser differs from approved baseline")
            context = browser.new_context(
                viewport=baseline["viewport"], device_scale_factor=baseline["device_scale_factor"],
                reduced_motion=baseline["reduced_motion"], locale=baseline["locale"],
                timezone_id=baseline["timezone_id"], java_script_enabled=javascript_enabled(policy))
            try:
                requests = []
                install_resource_observer(context, case / "ground_truth.html", policy, requests)
                page = context.new_page()
                page.goto((case / "ground_truth.html").resolve().as_uri(), wait_until="load")
                page.mouse.move(-10, -10)
                page.evaluate("async()=>{await document.fonts.ready; for(const a of document.getAnimations()){a.pause();a.currentTime=0;} }")
                stability = wait_stable(page)
                snap = page.evaluate(SNAPSHOT_SCRIPT.read_text(encoding="utf-8"), manifest["targets"])
                before = page.evaluate("()=>({x:scrollX,y:scrollY,focus:document.activeElement.tagName})")
                png = page.screenshot(full_page=True, scale=baseline["screenshot_scale"])
                after = page.evaluate("()=>({x:scrollX,y:scrollY,focus:document.activeElement.tagName})")
                final_stability = wait_stable(page)
                if before != after or stability["layout_style_sha256"] != final_stability["layout_style_sha256"]:
                    raise ValueError("reference capture changed initial state/layout")
                snap["capture"] = {"browser_version": browser.version, "stability": stability,
                                   "after_capture_stability": final_stability,
                                   "external_requests_blocked": [r["url"] for r in requests if r["blocked"]],
                                   "resource_requests": requests,
                                   "state_preserved_after_screenshot": True}
                blocked = [r for r in requests if r["blocked"]]
                if blocked:
                    snap["errors"].append({"reason": "GT_RESOURCE_BLOCKED", "count": len(blocked)})
                snap["png_bytes"] = png
                return snap
            finally:
                context.close()
        finally:
            browser.close()


def write_reference_images(directory: Path, snapshot: dict[str, Any], manifest: dict[str, Any]) -> list[dict[str, Any]]:
    """Full document and explicit reference crops, never subject Evidence."""
    import io
    import math
    from PIL import Image

    png = snapshot.pop("png_bytes")
    full_path = directory / "gt_reference_images" / "full_page.png"
    full_path.parent.mkdir(parents=True, exist_ok=True)
    full_path.write_bytes(png)
    artifacts = [{"path": "gt_reference_images/full_page.png", "sha256": digest(full_path),
                  "kind": "full_document", "state": snapshot["state"]["name"],
                  "use": "reference_identity_only"}]
    features = {f["ref"]: f for f in snapshot["features"]}
    with Image.open(io.BytesIO(png)) as full:
        for key in manifest.get("reference_crop_targets", []):
            binding = snapshot["bindings"][key]
            for member in binding["members"]:
                f = features[member["ref"]]
                if not f["rendered"]:
                    continue
                b = f["box_document"]
                box = (max(0, math.floor(b["x"])), max(0, math.floor(b["y"])),
                       min(full.width, math.ceil(b["x"] + b["width"])),
                       min(full.height, math.ceil(b["y"] + b["height"])))
                if box[2] <= box[0] or box[3] <= box[1]:
                    continue
                name = f"{key.replace('.', '_')}-{member['observed_index']:02d}.png"
                path = full_path.parent / name
                full.crop(box).save(path)
                artifacts.append({"path": "gt_reference_images/" + name, "sha256": digest(path),
                                  "kind": "document_crop", "target": key, "ref": member["ref"],
                                  "pixel_box_document": list(box), "state": snapshot["state"]["name"],
                                  "use": "reference_identity_only; crop is not native popup evidence"})
    return artifacts


def assemble_registry(compiled: dict[str, Any], manifest: dict[str, Any], snapshot: dict[str, Any],
                      sources: dict[str, str]) -> dict[str, Any]:
    features = {f["ref"]: f for f in snapshot["features"]}
    aliases: dict[str, list[str]] = {}
    native_states: dict[str, str] = {}
    for name, binding in snapshot["bindings"].items():
        if compiled["logical_targets"][name]["cardinality"] == "single":
            for member in binding["members"]:
                aliases.setdefault(member["ref"], []).append(name)
        for member in binding["members"]:
            if features[member["ref"]]["native_option"] and manifest["targets"][name].get("availability", "").endswith("_options_expanded"):
                native_states[member["ref"]] = manifest["targets"][name]["availability"]
    targets = {}
    for key, logical in compiled["logical_targets"].items():
        spec, binding = manifest["targets"][key], snapshot["bindings"][key]
        state = spec.get("availability", "static_initial_or_scroll_into_view")
        members = []
        for member in binding["members"]:
            f = features[member["ref"]]
            members.append({**member, "reference_kind": f["kind"], "owner_ref": f["owner_ref"],
                            "logical_roles": aliases.get(member["ref"], []),
                            "rendered_in_reference_state": f["rendered"],
                            "in_reference_viewport": f["in_viewport"],
                            "required_acquisition_state": native_states.get(member["ref"], "native_options_expanded") if f["native_option"] else state})
        targets[key] = {"description": logical["description"], "cardinality": logical["cardinality"],
                        "gt_binding": {**binding, "members": members},
                        "model_identity_plan": {
                            "semantic_role": logical["description"],
                            "semantic_parent": spec.get("semantic_parent", spec.get("parent_target")),
                            "role_projection": spec.get("role_projection", "semantic_object_or_group"),
                            "group_scope": spec.get("scope", "actual semantic objects; not expected-value-filtered"),
                            "reference_features": "gt_reference.json:features via member ref",
                            "reference_selector_use": "GT_ONLY",
                            "reference_text_geometry_use": "soft identity hints; correctness assessed separately",
                            "methods_policy": "scripts/eval_rules_generation/preparation/target_resolution_policy.json",
                            "runtime_resolution": "NOT_IMPLEMENTED"}}
    return {"contract_version": "target-registry/1.0", "case_id": compiled["case_id"],
            "status": "PREPARATION_ONLY", "sources": sources,
            "reference_state": snapshot["state"]["name"],
            "resolution_policy_id": read_json(RESOLUTION_POLICY)["policy_id"],
            "targets": targets, "formal_final_score": None}


def check_bindings(compiled: dict[str, Any], registry: dict[str, Any], reference: dict[str, Any]) -> dict[str, Any]:
    """Cross-reference and semantic ownership checks, not Requirement verdicts."""
    errors = list(reference.get("binding_errors", []))
    features = {f["ref"]: f for f in reference["features"]}
    if len(features) != len(reference["features"]):
        errors.append({"reason": "DUPLICATE_FEATURE_REF"})
    targets = registry["targets"]
    if set(targets) != set(compiled["logical_targets"]):
        errors.append({"reason": "TARGET_SET_MISMATCH"})
    for key, target in targets.items():
        binding = target["gt_binding"]
        refs = [m["ref"] for m in binding["members"]]
        if binding["status"] != "BOUND" or not refs or len(refs) != len(set(refs)):
            errors.append({"target": key, "reason": "NOT_UNIQUELY_BOUND"})
        if target["cardinality"] == "single" and len(refs) != 1:
            errors.append({"target": key, "reason": "SINGLE_CARDINALITY_MISMATCH"})
        for member in binding["members"]:
            if member["ref"] not in features:
                errors.append({"target": key, "reason": "DANGLING_REFERENCE"})
            if target["cardinality"] == "per_card":
                parent_key = target["model_identity_plan"]["semantic_parent"]
                parents = {m["ref"] for m in targets[parent_key]["gt_binding"]["members"]}
                parent = member.get("parent_member_ref")
                f = features.get(member["ref"], {})
                ancestor = f.get("parent_ref")
                while ancestor and ancestor != parent:
                    ancestor = features.get(ancestor, {}).get("parent_ref")
                if parent not in parents or ancestor != parent:
                    errors.append({"target": key, "reason": "BROKEN_PARENT_OWNERSHIP"})
        if target["cardinality"] == "per_card":
            parent_key = target["model_identity_plan"]["semantic_parent"]
            actual = [m.get("parent_member_ref") for m in binding["members"]]
            expected = [m["ref"] for m in targets[parent_key]["gt_binding"]["members"]]
            if actual != expected:
                errors.append({"target": key, "reason": "PARENT_MEMBER_COVERAGE_MISMATCH"})
    uses = []
    for requirement in compiled["requirements"]:
        for condition in requirement["conditions"]:
            roles = set(condition["targets"])
            for atom in [*condition["assertions"], *([condition["judge"]] if condition["judge"] else [])]:
                roles.update(atom["targets"])
                for value in atom.get("target_roles", {}).values():
                    roles.update(value if isinstance(value, list) else [value])
            missing = sorted(roles - targets.keys())
            if missing:
                errors.append({"reason": "EVIDENCE_TARGET_UNBOUND", "targets": missing})
            uses.append({"requirement_id": requirement["id"], "condition_id": condition["id"],
                         "targets": sorted(roles), "reference_binding": "COMPLETE" if not missing else "INCOMPLETE",
                         "subject_acquisition": "NOT_IMPLEMENTED"})
    return {"contract_version": "target-binding-check/1.0", "case_id": compiled["case_id"],
            "status": "PASS" if not errors else "UNRESOLVED", "errors": errors,
            "sources": registry["sources"],
            "counts": {"logical_targets": len(targets),
                       "bound_targets": sum(t["gt_binding"]["status"] == "BOUND" for t in targets.values()),
                       "reference_features": len(features), "evidence_conditions": len(uses),
                       "native_options": sum(f["native_option"] and f["kind"] == "element" for f in features.values()),
                       "rendered_below_viewport": sum(f["rendered"] and not f["in_viewport"] for f in features.values())},
            "evidence_target_links": uses,
            "remaining": ["D full acquisition plan and native popup capture",
                          "subject candidate enumeration, global assignment and fallbacks",
                          "complete predicates/gates and GT rule self-test",
                          "API Judge and human consistency; DEC-029 dependency classification/aggregation integration"],
            "scope": "GT target uniqueness, full group/member reference linkage and ownership only; not GT compliance or scoring reliability",
            "formal_final_score": None}


def build(case: Path, directory: Path, manifest_path: Path) -> dict[str, Any]:
    for path in (directory, manifest_path):
        require_inside(path, case)
    sources = source_identity(case, directory, manifest_path)
    compiled = read_json(directory / "compiled_eval_rules.json")
    manifest = read_json(manifest_path)
    policy = read_json(resolve_policy(read_json(directory / "evaluation_config.json")))
    environment = preflight(policy, read_json(directory / "evaluation_config.json"))
    if environment["status"] != "PASS":
        raise ValueError("environment preflight failed; no reference binding published")
    snapshot = capture_reference(case, manifest, policy)
    if source_identity(case, directory, manifest_path) != sources:
        raise ValueError("source changed during reference capture; rerun after reviewing")
    registry = assemble_registry(compiled, manifest, snapshot, sources)
    reference = {"contract_version": "gt-reference/1.0", "case_id": compiled["case_id"],
                 "status": "REFERENCE_ONLY", "captured_at_utc": datetime.now(timezone.utc).isoformat(),
                 "sources": sources, "environment": policy["environment"], "environment_check": environment,
                 "state": snapshot["state"], "document": snapshot["document"],
                 "capture": snapshot["capture"], "features": snapshot["features"],
                 "binding_errors": snapshot["errors"], "images": write_reference_images(directory, snapshot, manifest),
                 "measurement_use": "identity hints only; no expectations or tolerances derived from observations",
                 "visibility_definition": "rendered means nonzero box and visible display/visibility/opacity ancestry; not certification of occlusion, clipping or native popup pixels",
                 "native_popup_paint": "NOT_CAPTURED; options are bound semantic DOM contents only",
                 "formal_final_score": None}
    validate_schema("target_registry_schema.json", registry)
    validate_schema("gt_reference_schema.json", reference)
    check = check_bindings(compiled, registry, reference)
    save_json(directory / "gt_reference.json", reference)
    save_json(directory / "target_registry.json", registry)
    check["artifacts"] = {name: digest(directory / name) for name in ("gt_reference.json", "target_registry.json")}
    save_json(directory / "target_binding_check.json", check)
    return check


def validate_saved(case: Path, directory: Path, manifest_path: Path) -> dict[str, Any]:
    sources = source_identity(case, directory, manifest_path)
    reference = read_json(directory / "gt_reference.json")
    registry = read_json(directory / "target_registry.json")
    saved_check = read_json(directory / "target_binding_check.json")
    for artifact in (reference, registry, saved_check):
        if artifact["sources"] != sources:
            raise ValueError("reference/registry/check is stale; review and regenerate C")
    validate_schema("target_registry_schema.json", registry)
    validate_schema("gt_reference_schema.json", reference)
    for name, sha in saved_check["artifacts"].items():
        path = directory / name
        require_inside(path, directory)
        if digest(path) != sha:
            raise ValueError("reference artifact changed: " + name)
    for image in reference["images"]:
        path = directory / image["path"]
        require_inside(path, directory)
        if digest(path) != image["sha256"]:
            raise ValueError("reference image changed: " + image["path"])
    actual = check_bindings(read_json(directory / "compiled_eval_rules.json"), registry, reference)
    if any(saved_check.get(k) != v for k, v in actual.items()):
        raise ValueError("saved binding check no longer matches reference data")
    return actual


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    try:
        operation = validate_saved if args.validate_only else build
        check = operation(args.case.resolve(), args.directory.resolve(), args.manifest.resolve())
        print(json.dumps({"status": check["status"], "counts": check["counts"],
                          "errors": check["errors"], "formal_final_score": None}, ensure_ascii=False))
        return 0 if check["status"] == "PASS" else 1
    except Exception as exc:
        print(json.dumps({"status": "UNRESOLVED", "error": str(exc), "formal_final_score": None}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
