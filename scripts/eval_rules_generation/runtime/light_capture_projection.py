"""Opt-in, identity-bound raw capture facts for Light Judge 1.2.2.

No CSS content parsing, Unicode normalization, text truncation or visibility
judgment occurs here. The complete raw observations remain local as before.
"""
from __future__ import annotations

import copy

CONTRACT = {
    "version": "light-raw-capture-facts/1.0",
    "boundary": "text_raw is the full captured projection text, not a visibility proof. "
                "pseudo_raw_css contains unparsed computed CSS from the projection's owner element; "
                "counter()/attr() values are not resolved rendered characters, and pseudo fontSize is not glyph geometry.",
}


def enabled(config):
    value = config.get("include_capture_pseudo", False)
    if type(value) is not bool:
        raise ValueError("include_capture_pseudo must be an explicit boolean")
    return value


def _capture(node):
    value = {"status": node.get("status", "UNRESOLVED")}
    if value["status"] != "CAPTURED":
        return value  # Do not transmit stale values from a failed observation.
    if isinstance(node.get("kind"), str):
        value["projection_kind"] = node["kind"]
    if "text_raw" in node:
        if not isinstance(node["text_raw"], str):
            raise ValueError("Captured text_raw must remain a string")
        value["text_raw"] = node["text_raw"]
    if "pseudo" in node:
        if not isinstance(node["pseudo"], dict):
            raise ValueError("Captured pseudo observations must be an object")
        pseudo = {}
        for side in ("before", "after"):
            if side not in node["pseudo"]:
                continue
            source = node["pseudo"][side]
            if not isinstance(source, dict):
                raise ValueError("Captured pseudo side must be an object")
            selected = {}
            for key in ("content", "fontSize"):
                if key in source:
                    if not isinstance(source[key], str):
                        raise ValueError("Raw pseudo CSS values must remain strings")
                    selected[key] = source[key]
            pseudo[side] = selected
        value["pseudo_raw_css"] = pseudo
    if "document_surface" in node:
        surface=node['document_surface']
        if not isinstance(surface,dict) or surface.get('status')!='CAPTURED' or surface.get('bound_element')!='body':
            raise ValueError('Document-surface capture must identify the actual body and root layers')
        value['document_surface']=copy.deepcopy(surface)
    return value


def enrich_projection(projected, request):
    """Attach facts only to exact (sample_id, logical target, candidate_id).

    Aliases of the same page-global candidate may share identical facts; they
    cannot overwrite conflicting observations. Out-of-roster objects never
    enter the payload. Missing observations remain absent, not empty content.
    """
    value = copy.deepcopy(projected)
    roster = value.get("members", []) + value.get("context", [])
    pairs = [(m.get("target"), m.get("member_id")) for m in roster]
    if any(not isinstance(t, str) or not t or not isinstance(cid, str) or not cid
           for t, cid in pairs) or len(pairs) != len(set(pairs)):
        raise ValueError("Raw capture projection needs unique explicit target/member identities")
    allowed = set(pairs)
    samples = request.get("samples", [])
    ids = [s.get("sample_id") for s in samples]
    if any(not isinstance(sid, str) or not sid for sid in ids) or len(ids) != len(set(ids)):
        raise ValueError("Raw capture projection needs unique actual sample identities")
    states = value.get("states", [])
    if [s.get("sample_id") for s in states] != ids:
        raise ValueError("Raw capture state/sample alignment changed")
    for state, sample in zip(states, samples):
        if state.get("state") != list(sample.get("state_templates", [])):
            raise ValueError("Raw capture state declaration differs from its sample")
        observations = {}
        seen_pairs = set()
        for target, nodes in sample.get("snapshot", {}).get("targets", {}).items():
            for node in nodes:
                pair = (target, node.get("candidate_id"))
                if pair not in allowed:
                    continue
                if pair in seen_pairs:
                    raise ValueError("Duplicate raw capture for one sample/target/member")
                seen_pairs.add(pair)
                captured = _capture(node)
                cid = pair[1]
                if cid in observations and observations[cid] != captured:
                    raise ValueError("Conflicting raw capture aliases for one sample/member")
                observations[cid] = captured
        measurements = state.setdefault("measurements", [])
        existing = {}
        for measurement in measurements:
            existing.setdefault(measurement["member"], []).append(measurement)
        for cid, captured in observations.items():
            if cid not in existing:
                measurement = {"member": cid}
                measurements.append(measurement)
                existing[cid] = [measurement]
            for measurement in existing[cid]:
                if "capture" in measurement and measurement["capture"] != captured:
                    raise ValueError("Raw capture would overwrite conflicting projected facts")
                measurement["capture"] = copy.deepcopy(captured)
    return value
