"""Preserve explicit acquisition limits in a condition-specific Judge envelope.

This preparation adapter extends the existing handoff after its source, probe,
asset and sample validation. Limits are evidence-sufficiency information, not
predicate verdicts, model-failure findings or newly introduced requirements.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

from ..evidence_packet import judge_handoff as original_judge_handoff
from .coverage import audit_steps
from .environment_review import environment_gaps


def condition_sampling_limits(plan: dict, packet: dict, evidence_id: str) -> list:
    """Select exact Evidence scopes; preserve unscoped global limits.

    Current authored cases use ``affected_evidence`` or ``conditions``. Both
    fields, when present, contribute explicit Evidence ids. Unknown scope
    shapes are rejected instead of silently discarding a potential gap.
    """
    if not any(c["evidence_id"] == evidence_id for c in plan["conditions"]):
        raise ValueError("sampling-limit scope refers to unknown Evidence")
    sources = (
        packet.get("known_sampling_limits", []),
        plan.get("sampling", {}).get("sampling_gaps", []),
    )
    selected, seen = [], set()
    for limits in sources:
        if not isinstance(limits, list):
            raise ValueError("known sampling limits must be an explicit list")
        for limit in limits:
            if not isinstance(limit, dict):
                raise ValueError("sampling limit must be an explicit object")
            scoped = False
            ids = set()
            for key in ("affected_evidence", "conditions"):
                if key not in limit:
                    continue
                scoped = True
                values = limit[key]
                if not isinstance(values, list) or not all(
                    isinstance(value, str) and value for value in values
                ):
                    raise ValueError("sampling-limit Evidence scope must be a list of ids")
                ids.update(values)
            if scoped and evidence_id not in ids:
                continue
            fingerprint = json.dumps(limit, ensure_ascii=False, sort_keys=True)
            if fingerprint not in seen:
                seen.add(fingerprint)
                selected.append(copy.deepcopy(limit))
    return selected


def judge_handoff(
    plan: dict, packet: dict, evidence_id: str, directory: Path | None = None
) -> dict:
    """Add relevant known limits without changing existing readiness checks."""
    audited_packet = {**packet, "conditions":copy.deepcopy(packet["conditions"])}
    audit = audit_steps(plan, audited_packet)
    envelope = original_judge_handoff(plan, audited_packet, evidence_id, directory)
    envelope["known_sampling_limits"] = condition_sampling_limits(
        plan, packet, evidence_id
    )
    envelope["sampling_limits_boundary"] = (
        "Explicit preparation limits must be considered during evidence-sufficiency "
        "validation. Declared sample links do not certify full member, generation, "
        "branch or temporal coverage. These limits are not model FAIL verdicts "
        "and do not change the original criterion or scoring policy."
    )
    captured = next(c for c in audited_packet["conditions"] if c["evidence_id"] == evidence_id)
    envelope["execution_coverage_status"] = captured["execution_coverage_status"]
    envelope["semantic_iteration_coverage"] = captured["semantic_iteration_coverage"]
    selected = {s["sample_id"] for s in envelope["samples"]}
    envelope["observed_pointer_misses"] = [item for item in audit["observed_pointer_misses"] if item["sample_id"] in selected]
    gaps = [g for g in environment_gaps(plan, packet, directory) if evidence_id in g['affected_evidence']]
    envelope['evaluator_environment_gaps'] = gaps
    if gaps:
        envelope['invoke_status'] = 'BLOCKED_EVALUATOR_ENVIRONMENT'
        envelope['environment_boundary'] = 'Evaluator environment prevents valid checking of this Evidence; retain UNRESOLVED, never infer model FAIL.'
    return envelope
