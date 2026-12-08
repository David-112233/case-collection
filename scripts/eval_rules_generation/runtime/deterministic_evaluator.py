"""Finite predicates over captured evidence, with no HTML interpretation or Judge.

The resolver certifies identity/scope. The collector records states and facts.
Neither an expected label nor an expected dimension is used to find observations.
Unsupported render representations remain UNRESOLVED for the declared fallback.
"""
from __future__ import annotations

import math
import re
from typing import Any

from ..preparation.predicates import evaluate as primitive


class FactGap(ValueError):
    """A missing/ambiguous measurement is an evaluator gap, never model FAIL."""


def combine(values: list[str]) -> str:
    if "FAIL" in values:
        return "FAIL"
    return "PASS" if values and all(v == "PASS" for v in values) else "UNRESOLVED"


def number(value: Any) -> float:
    if isinstance(value, bool):
        raise FactGap("boolean is not a measurement")
    if isinstance(value, str):
        if not re.fullmatch(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:px)?", value):
            raise FactGap("non-pixel or compound measurement: " + value)
        value = value.removesuffix("px")
    try:
        result = float(value)
    except (ValueError, TypeError) as exc:
        raise FactGap("numeric measurement missing") from exc
    if not math.isfinite(result):
        raise FactGap("nonfinite measurement")
    return result


def rect(node: dict) -> dict:
    box = node.get("box_document")
    if not isinstance(box, dict):
        raise FactGap("document-coordinate rectangle missing")
    out = {k: number(box.get(k)) for k in ("x", "y", "width", "height")}
    if out["width"] <= 0 or out["height"] <= 0:
        raise FactGap("positive rendered rectangle unavailable")
    return out


def epsilon(assertion: dict, reference: float) -> float:
    tol = assertion.get("tolerance")
    if not tol or "absolute_px" not in tol or "relative_fraction" not in tol:
        raise FactGap("compiled measurement tolerance missing; no runtime default invented")
    return max(number(tol["absolute_px"]), number(tol["relative_fraction"]) * abs(reference))


def trace(state: str, reason: str, observed: Any = None, *, node: dict | None = None,
          sample: dict | None = None, refs: list[str] | None = None) -> dict:
    result = {"verdict": state, "reason": reason, "observed": observed,
              "evidence_refs": list(refs or [])}
    if node:
        result.update(candidate_id=node.get("candidate_id"), parent_member_id=node.get("parent_member_id"))
    if sample:
        result["sample_id"] = sample["sample_id"]
        result["evidence_refs"].append("sample:" + sample["sample_id"])
        result["evidence_refs"].extend("asset:" + x for x in sample.get("asset_ids", []))
    return result


def answer(passed: bool, reason: str, observed: Any = None, **kwargs: Any) -> dict:
    return trace("PASS" if passed else "FAIL", reason, observed, **kwargs)


def visible(node: dict) -> None:
    if node.get("status") != "CAPTURED":
        raise FactGap("probe was not captured")
    status = node.get("runtime_visibility", {}).get("visible")
    if status is False:
        raise FactGap("target not observably visible; preserve visibility evidence for presence judgment")
    if status is None:
        if not node.get("has_box"):
            raise FactGap("visible target box missing")
        for item in node.get("ancestry", []):
            if item.get("display") == "none" or item.get("visibility") in {"hidden", "collapse"} or number(item.get("opacity", "1")) == 0:
                raise FactGap("target hidden by captured ancestor")


def simple_paint(node: dict) -> dict:
    """A computed property is not automatically the visible painted fact."""
    visible(node)
    proof = node.get("paint_validation", {})
    if proof.get("direct_style_reliable") is not True:
        raise FactGap("direct painted-property reliability unproven: " + proof.get("reason", "no paint certificate"))
    style = node.get("computed_style", {})
    if style.get("backgroundImage", "none") != "none":
        raise FactGap("background image/layers require paint evidence")
    if any(number(x.get("opacity", "1")) != 1 for x in node.get("ancestry", [])):
        raise FactGap("ancestor opacity requires composited paint evidence")
    for pseudo in node.get("pseudo", {}).values():
        if pseudo.get("content") not in {None, "none", "normal"}:
            raise FactGap("generated painted content requires representation-aware evidence")
    return style


def border(node: dict) -> tuple[list[float], list[str], list[str]]:
    style = simple_paint(node)
    if style.get("boxShadow", "none") != "none" or style.get("outlineStyle", "none") != "none":
        raise FactGap("outline/shadow can represent outer edge; direct border is insufficient")
    sides = ("Top", "Right", "Bottom", "Left")
    return ([number(style.get("border" + x + "Width")) for x in sides],
            [style.get("border" + x + "Style") for x in sides],
            [style.get("border" + x + "Color") for x in sides])


class Facts:
    def __init__(self, compiled: dict, plan: dict, packet: dict):
        self.compiled, self.plan, self.packet = compiled, plan, packet
        self.resolution = packet.get("resolution", {})
        self.targets = self.resolution.get("targets", {})
        self.samples = {s["sample_id"]: s for s in packet.get("samples", [])}
        self.conditions = {c["evidence_id"]: c for c in packet.get("conditions", [])}
        self.gt = self.resolution.get("method") == "GT_DIRECT_REFERENCE"

    def scope(self, key: str, allow_empty: bool = False) -> dict:
        target = self.targets.get(key, {})
        if target.get("status") != "RESOLVED" or target.get("scope_complete") is not True:
            raise FactGap("target identity or complete scope unresolved: " + key)
        if not target.get("members") and not allow_empty:
            raise FactGap("empty applicable group cannot prove PASS: " + key)
        return target

    def nodes(self, sample: dict, key: str, allow_empty: bool = False) -> list[dict]:
        target = self.scope(key, allow_empty)
        nodes = sample.get("snapshot", {}).get("targets", {}).get(key)
        if not isinstance(nodes, list):
            raise FactGap("sample target facts missing: " + key)
        expected = [m["candidate_id"] for m in target.get("members", [])]
        actual = [m.get("candidate_id") for m in nodes]
        if actual != expected or len(set(actual)) != len(actual):
            raise FactGap("sample member inventory differs from resolver certificate: " + key)
        return nodes

    def one(self, sample: dict, key: str) -> dict:
        nodes = self.nodes(sample, key)
        if len(nodes) != 1:
            raise FactGap("single logical target has ambiguous member count: " + key)
        return nodes[0]

    def selected_samples(self, evidence_id: str, assertion: dict) -> tuple[list[dict], list[dict]]:
        linked = self.conditions.get(evidence_id)
        if not linked:
            return [], [trace("UNRESOLVED", "condition packet link missing")]
        available = [self.samples[sid] for sid in linked.get("sample_ids", []) if sid in self.samples]
        selected, errors = [], []
        for state in assertion["states"]:
            records = [s for s in available if state in s.get("state_templates", [])]
            if not records:
                errors.append(trace("UNRESOLVED", "required state missing: " + state))
            definition = self.plan.get("state_templates", {}).get(state, {})
            iteration = definition.get("iterate")
            scenario = self.plan.get("scenarios", {}).get(definition.get("scenario"), {})
            if iteration == "each_source_choice":
                for choice in scenario.get("source_choices", []):
                    if not any(s.get("iteration", {}).get("source_choice") == choice for s in records):
                        errors.append(trace("UNRESOLVED", "required source-choice state missing", {"state": state, "source_choice": choice}))
            elif iteration == "all_actual_group_members":
                target_key = (definition.get("targets") or [None])[0]
                for member in self.targets.get(target_key, {}).get("members", []):
                    valid = [s for s in records if s.get("iteration", {}).get("member_id") == member["candidate_id"] and s.get("iteration", {}).get("cycle_id") == member["candidate_id"]]
                    if not valid:
                        errors.append(trace("UNRESOLVED", "required member phase or cycle missing", {"state": state}, node=member))
            elif iteration == "all_actual_options":
                members = self.targets.get(scenario.get("options"), {}).get("members", [])
                for index in range(len(members)):
                    if not any(s.get("iteration", {}).get("actual_option_index") == index for s in records):
                        errors.append(trace("UNRESOLVED", "required actual-option state missing", {"state": state, "actual_option_index": index}))
            for sample in records:
                conditional = sample.get("state_applicability", {}).get(state)
                if conditional and conditional.get("condition_met") is not True:
                    errors.append(trace("UNRESOLVED", "state applicability not established: " + state, conditional, sample=sample))
                    continue
                if sample.get("capture_status") != "CAPTURED" or sample.get("stability", {}).get("status") != "PASS":
                    errors.append(trace("UNRESOLVED", "capture or layout stability unresolved", sample=sample))
                    continue
                if sample not in selected:
                    selected.append(sample)
        return selected, errors

    def identity_index(self, key: str, node: dict) -> int:
        members = self.scope(key)["members"]
        match = next((m for m in members if m["candidate_id"] == node["candidate_id"]), {})
        index = match.get("source_member_index")
        if index is None and self.gt:
            index = members.index(match)  # fixed GT manifest identity, diagnostic only
        if not isinstance(index, int) or isinstance(index, bool) or index < 0:
            raise FactGap("semantic member identity unavailable; actual order/text cannot stand in for identity")
        return index

    def text_excluding_icon(self, sample: dict, key: str, node: dict) -> str:
        text = node.get("text_normalized")
        icon_key = key + ".icon"
        if icon_key not in self.targets or node.get("kind") in {"text_run", "text_segment"}:
            return text
        # Only subtract an independently bound icon on the same owner. Never strip
        # arbitrary symbols or search for the expected answer in mixed content.
        icon = self.one(sample, icon_key)
        own_probe = next(m for m in self.scope(key)["members"] if m["candidate_id"] == node["candidate_id"])
        icon_probe = self.scope(icon_key)["members"][0]
        fragment = icon.get("text_normalized")
        if icon_probe.get("selector") == own_probe.get("selector"):
            if icon_probe.get("kind") != "text_segment" or not fragment or not isinstance(text, str) or text.count(fragment) != 1:
                raise FactGap("shared icon/text owner lacks a unique independently captured projection")
            text = " ".join(text.replace(fragment, "", 1).split())
        return text


def scalar(facts: Facts, assertion: dict, sample: dict, node: dict) -> dict:
    predicate, prop = assertion["predicate"], assertion["property"]
    expected, actual, context = assertion.get("expected"), None, {}
    style = node.get("computed_style", {})
    control = node.get("control", {})
    try:
        visible(node)
        if predicate == "object_exists":
            return answer(True, "resolved semantic member has a visible rendered object", True, node=node, sample=sample)
        if predicate == "control_available":
            role, tag = node.get("attributes", {}).get("role"), node.get("tag")
            disabled = control.get("effective_disabled", control.get("disabled") if facts.gt else None)
            if prop == "text_entry_role":
                if disabled is True or control.get("read_only") is True:
                    return answer(False, "resolved text input is disabled/read-only", control, node=node, sample=sample)
                if tag not in {"input", "textarea"}:
                    raise FactGap("custom text input behavior requires action evidence")
                input_type = node.get("attributes", {}).get("type", "text")
                if tag == "input" and input_type not in {"text", "search", "email", "url", "tel", "password", "number"}:
                    raise FactGap("unsupported native input role")
                if disabled is None or ("read_only" not in control and not facts.gt):
                    raise FactGap("effective enabled/editable facts missing")
            elif prop == "button_role":
                if not (tag == "button" or role == "button" or tag == "input" and node.get("attributes", {}).get("type") in {"submit", "button", "image"}):
                    raise FactGap("alternate visual button requires role/behavior evidence")
            elif prop in {"link_role", "All_entry_role"}:
                if tag != "a" and role != "link":
                    raise FactGap("alternate visible link/entry requires semantic evidence")
            else:
                raise FactGap("unsupported control property: " + prop)
            return answer(True, "captured finite native/explicit role", {"tag": tag, "role": role}, node=node, sample=sample)
        if prop in {"rect.width_px", "closed_control.rect.width_px"}:
            actual = rect(node)["width"]
        elif prop == "rect.height_px":
            actual = rect(node)["height"]
        elif prop == "computed_font_family_stack":
            raw = style.get("fontFamily")
            if not isinstance(raw, str):
                raise FactGap("font stack missing")
            actual = [x.strip().strip("\"'") for x in raw.split(",")]
        elif prop == "computed_font_size_px":
            actual = number(style.get("fontSize"))
            context["root_font_px"] = sample["snapshot"]["state"].get("root_font_px")
        elif prop == "visible_text_segment_excluding_separate_icon":
            actual = facts.text_excluding_icon(sample, assertion["targets"][0], node)
        elif prop == "visible_text":
            actual = node.get("text_normalized")
        elif prop == "visible_placeholder":
            if control.get("value") not in {None, ""}:
                raise FactGap("placeholder is not rendered while input has a value")
            actual = node.get("attributes", {}).get("placeholder")
            if actual is None:
                raise FactGap("alternate placeholder representation requires Judge")
        elif prop == "initial_selected_text":
            if not any(a.get("selected_before_any_selection") is True for a in sample.get("action_log", [])):
                raise FactGap("initial-before-selection provenance missing")
            actual = control.get("selected_text")
        elif prop == "paint.background_color":
            actual = simple_paint(node).get("backgroundColor")
        elif prop == "paint.text_color":
            actual = simple_paint(node).get("color")
        elif prop == "paint.placeholder_background_color":
            if node.get("tag") in {"img", "svg", "canvas", "video", "picture"}:
                raise FactGap("replaced-element image pixels not certified by computed background")
            actual = simple_paint(node).get("backgroundColor")
        elif prop == "paint.overall_corner_radius_px":
            actual = number(simple_paint(node).get("borderRadius"))
        elif prop == "own_border_widths_px":
            widths, _, _ = border(node)
            actual = widths
        elif prop in {"paint.continuous_outer_edge", "paint.outer_edge_thickness_px", "paint.outer_edge_color"}:
            widths, styles, colors = border(node)
            if predicate == "border_visible":
                if any(s not in {"solid", "none", "hidden"} for s in styles):
                    raise FactGap("non-solid edge requires continuity assessment")
                from ..preparation.colors import srgb
                parsed = [srgb(c) for c in colors]
                if any(c is None or c[3] not in {0, 1} for c in parsed):
                    raise FactGap("translucent edge requires compositing")
                return answer(all(w > 0 and s == "solid" and c[3] == 1 for w, s, c in zip(widths, styles, parsed)),
                              "continuous directly painted opaque CSS border", {"widths": widths, "styles": styles, "colors": colors}, node=node, sample=sample)
            if prop == "paint.outer_edge_thickness_px":
                # Positive edge is checked separately: a 0px edge never proves existence.
                if len(set(widths)) != 1:
                    results = [primitive(predicate, x, expected, tolerance=assertion.get("tolerance")) for x in widths]
                    return trace(combine([r["verdict"] for r in results]), "all four edge thicknesses", results, node=node, sample=sample)
                actual = widths[0]
            else:
                if not all(w > 0 and s not in {"none", "hidden"} for w, s in zip(widths, styles)):
                    raise FactGap("edge color unobservable without edge; explicit dependency required")
                results = [primitive(predicate, c, expected, tolerance=assertion.get("tolerance")) for c in colors]
                return trace(combine([r["verdict"] for r in results]), "all four painted edge colors", results, node=node, sample=sample)
        else:
            raise FactGap("unsupported captured property: " + prop)
        result = primitive(predicate, actual, expected, tolerance=assertion.get("tolerance"), context=context)
        return trace(result["verdict"], result["reason"], result.get("observed"), node=node, sample=sample)
    except (FactGap, KeyError, TypeError, ValueError) as exc:
        return trace("UNRESOLVED", str(exc), node=node, sample=sample)


def rows_of(nodes: list[dict], tolerance: float) -> list[list[dict]]:
    rows: list[list[dict]] = []
    for node in sorted(nodes, key=lambda n: (rect(n)["y"], rect(n)["x"])):
        if not rows or abs(rect(node)["y"] - rect(rows[-1][0])["y"]) > tolerance:
            rows.append([node])
        else:
            rows[-1].append(node)
    return [sorted(row, key=lambda n: rect(n)["x"]) for row in rows]


def relational(facts: Facts, assertion: dict, sample: dict) -> list[dict]:
    predicate, roles = assertion["predicate"], assertion.get("target_roles", {})
    nodes = facts.nodes(sample, assertion["targets"][0], allow_empty=predicate == "count_equal")
    expected, tolerance = assertion.get("expected"), assertion.get("tolerance")
    try:
        for target in assertion["targets"]:
            facts.scope(target, allow_empty=predicate == "count_equal")
            if any(n.get("status") != "CAPTURED" for n in facts.nodes(sample, target, allow_empty=predicate == "count_equal")):
                raise FactGap("group relation contains an uncaptured member: " + target)
        if predicate == "count_equal":
            result = primitive(predicate, len(nodes), expected)
            return [trace(result["verdict"], result["reason"], result["observed"], sample=sample)]
        if predicate in {"multiset_equal", "sequence_equal"}:
            if assertion["property"] in {"complete_option_text_multiset", "actual_presented_option_sequence"}:
                # All native options retain browser enumeration order, not expected order.
                if not all(n.get("is_native_option") for n in nodes):
                    if predicate == "sequence_equal":
                        raise FactGap("custom popup presented sequence needs geometry/visual evidence")
                if predicate == "sequence_equal" and any(n.get("control", {}).get("hidden") is True or n.get("control", {}).get("display_none") is True for n in nodes):
                    raise FactGap("hidden option DOM order does not certify presented sequence")
                actual = [n.get("text_normalized") for n in nodes]
                if any(n.get("control", {}).get("disabled") is True for n in nodes):
                    # Selectability is scored by control_available, never hidden here.
                    pass
            else:
                for node in nodes:
                    visible(node)
                actual = [n.get("text_normalized") for n in nodes]
            result = primitive(predicate, actual, expected)
            return [trace(result["verdict"], result["reason"], result["observed"], sample=sample)]
        if predicate == "member_texts_equal":
            result = []
            for node in nodes:
                try:
                    visible(node)
                    index = facts.identity_index(assertion["targets"][0], node)
                    if index >= len(expected):
                        raise FactGap("member does not map to a required source identity")
                    value = primitive("text_exact", node.get("text_normalized"), expected[index])
                    result.append(trace(value["verdict"], "source semantic member index " + str(index), value["observed"], node=node, sample=sample))
                except FactGap as exc:
                    result.append(trace("UNRESOLVED", str(exc), node=node, sample=sample))
            return result
        if predicate == "visual_order":
            key = assertion["targets"][0]
            if assertion["property"] == "actual_row_major_semantic_sequence":
                # Identity can survive a typo; neither DOM order nor current label is identity.
                ordered = sorted(nodes, key=lambda n: (rect(n)["y"], rect(n)["x"]))
            else:
                ordered = sorted(nodes, key=lambda n: rect(n)["x"])
            indexes = [facts.identity_index(key, node) for node in ordered]
            return [answer(indexes == list(range(len(expected))), "rendered order of certified semantic identities", indexes, sample=sample)]
        if predicate == "same_row":
            boxes = [rect(n) for n in nodes]
            centers = [b["y"] + b["height"] / 2 for b in boxes]
            error = epsilon(assertion, max(b["height"] for b in boxes))
            return [answer(max(centers) - min(centers) <= error, "member vertical-center spread", {"centers": centers, "tolerance_px": error}, sample=sample)]
        if predicate == "vertical_center":
            container = rect(facts.one(sample, roles["container"]))
            center = container["y"] + container["height"] / 2
            return [answer(abs(rect(n)["y"] + rect(n)["height"] / 2 - center) <= epsilon(assertion, container["height"]),
                           "member vertical center relative to container", {"member": rect(n), "container": container}, node=n, sample=sample)
                    for n in facts.nodes(sample, roles["members"])]
        if predicate in {"leftmost", "rightmost"}:
            subject = facts.one(sample, roles["subject"])
            peers = [n for key in roles["peers"] for n in facts.nodes(sample, key)]
            box = rect(subject)
            if predicate == "leftmost":
                passed = all(box["x"] + box["width"] <= rect(n)["x"] for n in peers)
            else:
                passed = all(box["x"] >= rect(n)["x"] + rect(n)["width"] for n in peers)
            return [answer(passed, "required horizontal component ordering", {"subject": box, "peers": [rect(n) for n in peers]}, node=subject, sample=sample)]
        if predicate == "between":
            left, middle, right = [rect(facts.one(sample, roles[k])) for k in ("left", "subject", "right")]
            return [answer(left["x"] + left["width"] <= middle["x"] and middle["x"] + middle["width"] <= right["x"],
                           "middle component between specified peers", [left, middle, right], sample=sample)]
        if predicate == "ratio_close":
            subject, reference = facts.one(sample, roles["subject"]), facts.one(sample, roles["reference"])
            value = primitive(predicate, rect(subject)["width"], expected, tolerance=tolerance,
                              context={"reference_extent_px": rect(reference)["width"]})
            return [trace(value["verdict"], value["reason"], value["observed"], node=subject, sample=sample)]
        if predicate == "fills_remaining":
            results = []
            containers = facts.nodes(sample, roles["container"])
            for subject in facts.nodes(sample, roles["subject"]):
                matches = [n for n in containers if n["candidate_id"] == subject.get("parent_member_id")] if assertion["quantifier"] == "per_member_relation" else containers
                if len(matches) != 1:
                    raise FactGap("unique same-member container relation missing")
                container = matches[0]
                box, style = rect(container), container.get("computed_style", {})
                content = box["width"] - sum(number(style.get(k)) for k in ("borderLeftWidth", "borderRightWidth", "paddingLeft", "paddingRight"))
                peers = [n for key in roles.get("peers", []) for n in facts.nodes(sample, key)]
                if peers:
                    raw_gap = style.get("columnGap", style.get("gap"))
                    gap = 0 if raw_gap == "normal" else number(raw_gap)
                    content -= sum(rect(n)["width"] for n in peers) + gap * len(peers)
                actual = rect(subject)["width"]
                results.append(answer(abs(actual - content) <= epsilon(assertion, content), "actual remaining content width", {"actual": actual, "remaining": content}, node=subject, sample=sample))
            return results
        if predicate in {"grid_shape", "equal_columns", "gap_close"}:
            boxes = [rect(n) for n in nodes]
            grouped = rows_of(nodes, epsilon(assertion, max(b["height"] for b in boxes)))
            if predicate == "grid_shape":
                shape = [len(row) for row in grouped]
                return [answer(len(grouped) == expected["rows"] and all(n == expected["columns"] for n in shape), "observed rendered grid row sizes", shape, sample=sample)]
            if len({len(row) for row in grouped}) != 1:
                raise FactGap("irregular grid cannot establish corresponding columns")
            if predicate == "equal_columns":
                widths = [b["width"] for b in boxes]
                columns = list(zip(*grouped))
                aligned = all(max(rect(n)["x"] for n in col) - min(rect(n)["x"] for n in col) <= epsilon(assertion, max(rect(n)["width"] for n in col)) for col in columns)
                return [answer(aligned and max(widths) - min(widths) <= epsilon(assertion, max(widths)), "corresponding columns align and widths agree", widths, sample=sample)]
            horizontal = [rect(b)["x"] - rect(a)["x"] - rect(a)["width"] for row in grouped for a, b in zip(row, row[1:])]
            vertical = [rect(b)["y"] - rect(a)["y"] - rect(a)["height"] for row1, row2 in zip(grouped, grouped[1:]) for a, b in zip(row1, row2)]
            if not horizontal or not vertical:
                raise FactGap("both horizontal and vertical neighbors required")
            return [answer(all(abs(v - expected) <= epsilon(assertion, expected) for v in horizontal + vertical),
                           "all actual horizontal and vertical neighbor gaps", {"horizontal": horizontal, "vertical": vertical}, sample=sample)]
        if predicate == "above":
            uppers, lowers = facts.nodes(sample, roles["upper"]), facts.nodes(sample, roles["lower"])
            results = []
            for upper in uppers:
                matches = [n for n in lowers if n.get("parent_member_id") == upper.get("parent_member_id") and upper.get("parent_member_id") is not None]
                if len(matches) != 1:
                    results.append(trace("UNRESOLVED", "unique same-card relation missing", node=upper, sample=sample))
                    continue
                top, bottom = rect(upper), rect(matches[0])
                results.append(answer(top["y"] + top["height"] <= bottom["y"], "same-member vertical precedence", [top, bottom], node=upper, sample=sample))
            return results
        raise FactGap("relational predicate unsupported: " + predicate)
    except (FactGap, KeyError, TypeError, ValueError) as exc:
        return [trace("UNRESOLVED", str(exc), sample=sample)]


def dropdown(facts: Facts, assertion: dict, samples: list[dict]) -> list[dict]:
    key, option_key = assertion["targets"]
    results = []
    opened = [s for s in samples if any("options_expanded" in state for state in s["state_templates"])]
    try:
        facts.scope(option_key)
        available = opened or samples
        if not available:
            raise FactGap("dropdown initial/open observations missing")
        baseline = available[0]
        control = facts.one(baseline, key)
        if control.get("tag") != "select":
            raise FactGap("custom dropdown requires explicit runtime behavior adapter")
        options = control.get("control", {}).get("options")
        if not isinstance(options, list) or not options:
            raise FactGap("native option inventory empty/unavailable")
        if len(options) != len(facts.scope(option_key)["members"]):
            raise FactGap("native control inventory and resolved option scope disagree")
        disabled = control["control"].get("effective_disabled", control["control"].get("disabled") if facts.gt else None)
        if disabled is True:
            return [answer(False, "resolved native dropdown is disabled", control["control"], node=control, sample=baseline)]
        if disabled is None:
            raise FactGap("effective native control disabled state unavailable")
        for index, option in enumerate(options):
            disabled = option.get("effective_disabled", option.get("disabled") if facts.gt else None)
            if disabled is True or option.get("hidden") is True or option.get("display_none") is True:
                results.append(answer(False, "native option cannot be selected/presented", option, sample=baseline))
                continue
            if disabled is None:
                results.append(trace("UNRESOLVED", "effective option enabled state missing", option, sample=baseline))
                continue
            trials = [s for s in opened if s.get("iteration", {}).get("actual_option_index") == index]
            confirmed = [s for s in trials if s.get("native_popup", {}).get("selected_index_confirmed") is True
                         and s.get("native_popup", {}).get("pixel_signal", {}).get("detected") is True
                         and facts.one(s, key).get("control", {}).get("selected_index") == index]
            if not confirmed:
                results.append(trace("UNRESOLVED", "native option lacks confirmed selection/open transaction", option, sample=trials[0] if trials else baseline))
            else:
                results.append(answer(True, "native option observed selected with actual popup opening", option, sample=confirmed[0]))
        return results
    except (FactGap, KeyError, TypeError, ValueError) as exc:
        return results + [trace("UNRESOLVED", str(exc))]


def width_changes(facts: Facts, assertion: dict, samples: list[dict]) -> list[dict]:
    try:
        initial = [s for s in samples if "initial_category_selection" in s["state_templates"] and not s.get("supplemental_view")]
        if len(initial) != 1:
            raise FactGap("unique untouched initial selection missing")
        node = facts.one(initial[0], assertion["targets"][0])
        baseline = assertion["expected"]["baseline"]
        if node["control"].get("selected_text") != baseline:
            raise FactGap("declared initial baseline not observed; explicit dependency must handle it")
        base = rect(node)["width"]
        trials = []
        for sample in samples:
            if "category_selected_closed[*]" not in sample["state_templates"]:
                continue
            current = facts.one(sample, assertion["targets"][0])
            choice = sample.get("iteration", {}).get("source_choice")
            if not isinstance(choice, str) or current["control"].get("selected_text") != choice:
                raise FactGap("closed selection not confirmed as requested source choice")
            if len(choice) > len(baseline):
                width = rect(current)["width"]
                trials.append({"choice": choice, "width": width, "changed": abs(width - base) > epsilon(assertion, base), "sample_id": sample["sample_id"]})
        if not trials:
            raise FactGap("no valid longer source-label closed state")
        return [answer(any(t["changed"] for t in trials), "at least one longer source selection changes closed width beyond measurement error", {"baseline_width": base, "trials": trials}, sample=initial[0], refs=["sample:" + t["sample_id"] for t in trials])]
    except (FactGap, KeyError, TypeError, ValueError) as exc:
        return [trace("UNRESOLVED", str(exc))]


RELATIONAL = {"count_equal", "multiset_equal", "sequence_equal", "member_texts_equal", "visual_order", "same_row", "vertical_center", "leftmost", "rightmost", "between", "ratio_close", "fills_remaining", "grid_shape", "equal_columns", "gap_close", "above"}


def evaluate(compiled: dict, plan: dict, packet: dict) -> list[dict]:
    """Return complete per-Evidence rows. Formal publication is a separate layer."""
    facts = Facts(compiled, plan, packet)
    rows = []
    source_error = None
    if compiled.get("case_id") != packet.get("case_id") or plan.get("case_id") != packet.get("case_id"):
        source_error = "case identity mismatch"
    elif compiled.get("sources", {}).get("input_sha256") != packet.get("subject", {}).get("input_sha256"):
        source_error = "input source identity mismatch"
    for requirement in compiled.get("requirements", []):
        for condition in requirement.get("conditions", []):
            evidence_id = requirement["id"] + "." + condition["id"]
            atoms = []
            for assertion in condition.get("assertions", []):
                samples, observations = facts.selected_samples(evidence_id, assertion)
                if source_error:
                    observations, samples = [trace("UNRESOLVED", source_error)], []
                predicate = assertion["predicate"]
                if predicate == "width_changes":
                    observations.extend(width_changes(facts, assertion, samples))
                elif predicate == "control_available" and assertion["property"] == "dropdown_role_open_action_and_scoped_options":
                    observations.extend(dropdown(facts, assertion, samples))
                else:
                    for sample in samples:
                        try:
                            if predicate in RELATIONAL:
                                observations.extend(relational(facts, assertion, sample))
                            else:
                                for target in assertion["targets"]:
                                    for node in facts.nodes(sample, target):
                                        observations.append(scalar(facts, assertion, sample, node))
                        except (FactGap, KeyError, TypeError, ValueError) as exc:
                            observations.append(trace("UNRESOLVED", str(exc), sample=sample))
                atom = {"atom_id": assertion["id"], "predicate": predicate, "property": assertion["property"],
                        "verdict": combine([o["verdict"] for o in observations]),
                        "reason": "all declared states and actual applicable members; independent gaps retained",
                        "members": observations, "evidence_refs": sorted({ref for o in observations for ref in o["evidence_refs"]})}
                atoms.append(atom)
            judge = condition.get("judge")
            direct_failure = any(a["verdict"] == "FAIL" or any(m["verdict"] == "FAIL" for m in a["members"]) for a in atoms)
            need_judge = bool(judge and (judge.get("mode") == "mandatory" or not direct_failure and any(a["verdict"] == "UNRESOLVED" or any(m["verdict"] == "UNRESOLVED" for m in a["members"]) for a in atoms)))
            if judge and judge.get("mode") == "mandatory":
                atoms.append({"atom_id": "J1", "predicate": "api_judge", "property": judge["property"], "verdict": "UNRESOLVED",
                              "reason": "declared API Judge condition awaits validated response", "members": [], "evidence_refs": []})
            unresolved = [a["atom_id"] for a in atoms if a["verdict"] == "UNRESOLVED" or any(m["verdict"] == "UNRESOLVED" for m in a["members"])]
            rows.append({"evidence_id": evidence_id, "requirement_id": requirement["id"], "condition_id": condition["id"],
                         "mandatory": condition.get("mandatory", True), "verdict": combine([a["verdict"] for a in atoms]),
                         "reason": "finite captured-fact evaluation; Judge and independent acquisition gaps remain explicit",
                         "atoms": atoms, "unresolved_atoms": unresolved, "judge_required": need_judge,
                         "judge_mode": judge.get("mode") if judge else None,
                         "evidence_refs": sorted({ref for a in atoms for ref in a["evidence_refs"]})})
    return rows
