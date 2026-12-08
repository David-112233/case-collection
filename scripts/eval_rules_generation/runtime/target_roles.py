"""Explicit Judge subjects and relationship context, without semantic inference.

The case table is bound to the exact frozen condition. It only changes which
participants receive member verdicts; the original facts, images and capture
gaps are retained. Required context is validated by the coverage layer.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from ..preparation.evidence_packet import judge_handoff
from .coverage_policy import attach_coverage_policy


VERSION = "judge-target-roles/1.0"
UNITS = {"whole_group", "per_subject", "paired"}
ASSOCIATIONS = {"shared_scope", "parent_member_id"}


def _targets(value, label, *, nonempty=False):
    if not isinstance(value, list) or any(not isinstance(x, str) or not x for x in value):
        raise ValueError("role targets must be explicit string lists: " + label)
    if len(set(value)) != len(value) or nonempty and not value:
        raise ValueError("role targets duplicated or empty: " + label)
    return value


def _declaration(condition, atom, role):
    if not isinstance(role, dict):
        raise ValueError("invalid explicit target-role declaration")
    criterion = condition["judge_request_plan"]
    source = criterion["source_condition"]
    if role.get("source_condition") != source or condition.get("source_check") != source:
        raise ValueError("target-role source_condition is stale or differs from frozen condition")
    original = _targets(atom["targets"], "original Judge targets", nonempty=True)
    subjects = _targets(role.get("subject_targets"), "subjects", nonempty=True)
    contexts = _targets(role.get("context_targets"), "context")
    if set(subjects) & set(contexts):
        raise ValueError("a logical target cannot be both subject and context")
    if set(subjects + contexts) != set(original):
        raise ValueError("target roles contain unknown targets or do not cover all original Judge targets")
    if not set(original) <= set(condition["context_targets"]):
        raise ValueError("original Judge target lies outside declared acquisition context")
    relationship = role.get("relationship")
    if not isinstance(relationship, dict) or relationship.get("evaluation_unit") not in UNITS:
        raise ValueError("relationship requires an explicit supported evaluation unit")
    if relationship.get("context_association") not in ASSOCIATIONS:
        raise ValueError("relationship context association is not declared")
    if not isinstance(relationship.get("description"), str) or not relationship["description"].strip():
        raise ValueError("relationship meaning must be declared, never inferred from source prose")
    if relationship["evaluation_unit"] == "paired" and len(subjects) != 2:
        raise ValueError("paired relationship requires exactly two declared subject targets")
    if relationship["context_association"] == "parent_member_id":
        if relationship["evaluation_unit"] != "per_subject" or subjects != [relationship.get("parent_target")] or not contexts:
            raise ValueError("parent association requires one declared parent target and child context")
    elif "parent_target" in relationship:
        raise ValueError("parent_target is only valid for parent_member_id association")
    return subjects, contexts, relationship


def prepare_envelope(plan, packet, evidence_id, directory: Path | None, config):
    """Shared entry for live Judge calls and calibration envelope reconstruction.

    ``config['partition_plan']['target_roles_by_evidence']`` is optional. With
    no declaration the existing Judge-target behavior is preserved. This
    function does not turn unresolved context/association into PASS or FAIL.
    """
    conditions = [c for c in plan["conditions"] if c["evidence_id"] == evidence_id]
    if len(conditions) != 1:
        raise ValueError("Judge condition identity is missing or duplicated")
    condition = conditions[0]
    atoms = [a for a in condition["atoms"] if a["predicate"] == "api_judge"]
    if len(atoms) != 1:
        raise ValueError("exactly one declared Judge atom is required")
    atom = atoms[0]
    partition_plan = config.get("partition_plan", {})
    if not isinstance(partition_plan, dict):
        raise ValueError("partition plan must be an object")
    table = partition_plan.get("target_roles_by_evidence", {})
    if not isinstance(table, dict):
        raise ValueError("target_roles_by_evidence must be an object")
    if table and partition_plan.get("case_id") != plan["case_id"]:
        raise ValueError("target-role table belongs to another case")
    if set(table) - {c["evidence_id"] for c in plan["conditions"]}:
        raise ValueError("target-role table names an unknown Evidence")
    role = table.get(evidence_id)
    declaration = _declaration(condition, atom, role) if evidence_id in table else None
    envelope = deepcopy(judge_handoff(plan, packet, evidence_id, directory))
    original = _targets(atom["targets"], "original Judge targets", nonempty=True)
    if not set(original) <= envelope["resolution"].keys():
        raise ValueError("original Judge target missing from handoff resolution")
    envelope["resolution"] = {key: envelope["resolution"][key] for key in original}
    if declaration is None:
        return attach_coverage_policy(envelope, plan, evidence_id, partition_plan)
    subjects, contexts, relationship = declaration
    required_states = _targets(condition["required_states"], "required states", nonempty=True)
    if set(required_states) != set(atom["states"]):
        raise ValueError("Judge role state contract differs from frozen atom states")
    full_resolution = packet["resolution"]["targets"]
    extra_context = [key for key in condition["context_targets"] if key not in subjects]
    if any(key not in full_resolution for key in extra_context):
        raise ValueError("declared context is missing from the resolution inventory")
    envelope["resolution"] = {key: envelope["resolution"][key] for key in subjects}
    envelope["context_resolution"] = {key: deepcopy(full_resolution[key]) for key in extra_context}
    envelope["criterion"]["relationship"] = deepcopy(relationship)
    envelope["required_states"] = list(required_states)
    envelope["role_contract"] = {
        "contract_version": VERSION,
        "evidence_id": evidence_id,
        "source_condition": role["source_condition"],
        "subject_targets": list(subjects),
        "required_context_targets": list(contexts),
        "required_states": list(required_states),
        "evaluation_unit": relationship["evaluation_unit"],
        "context_association": relationship["context_association"],
    }
    if "parent_target" in relationship:
        envelope["role_contract"]["parent_target"] = relationship["parent_target"]
    return attach_coverage_policy(envelope, plan, evidence_id, partition_plan)
