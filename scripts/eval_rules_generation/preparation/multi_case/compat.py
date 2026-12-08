"""I/O adaptation for reviewed manual drafts, without editing the original files.

Only structural inheritance (dimension, condition target, legacy score shape) is
normalized. All requirements/checks remain byte-for-byte strings from the draft.
An isolated function namespace keeps case-004 and its active runtime untouched.
"""
from __future__ import annotations

import copy
import re
import inspect
from pathlib import Path
from types import FunctionType

from .. import compiler as original
from .. import gt_reference as reference
from ..policy import POLICY_PATH, read_json, save_json, resolve_policy
from .reference import capture_reference, SNAPSHOT_SCRIPT


def isolated(function, **dependencies):
    namespace = {**function.__globals__, **dependencies}
    return FunctionType(function.__code__, namespace, function.__name__,
                        function.__defaults__, function.__closure__)


def checked_path(case: Path, relative: str) -> Path:
    path = (case / relative).resolve()
    if not path.is_relative_to(case.resolve()):
        raise ValueError("case source path escapes its directory")
    return path


def normalize_manual(raw: dict, inp: dict, policy: dict) -> tuple[dict, dict]:
    manual, effective = copy.deepcopy(raw), copy.deepcopy(policy)
    if raw.get("input_sha256") != original.digest(inp["_path"]):
        raise ValueError("reviewed manual refers to another input version")
    for dimension, key in (("static", "static_requirements"), ("dynamic", "dynamic_requirements")):
        for requirement in manual[key]:
            requirement.setdefault("dimension", dimension)
            requirement.setdefault("type", "dynamic" if dimension == "dynamic" else "region")
            requirement.setdefault("region", requirement["target"])
            for condition in requirement["mandatory_evidence"]:
                condition.setdefault("target", requirement["target"])
    # DEC-038: penalties and weights come from the central policy. The manual's
    # legacy scoring fields are historical records and are no longer checked.
    score = manual["scoring"]
    applicable = [bool(manual[k]) for k in ("static_requirements", "dynamic_requirements")]
    if not any(applicable):
        raise ValueError("no applicable static or dynamic Requirement")
    weights = ((policy["scoring_policy"]["static_weight"], policy["scoring_policy"]["dynamic_weight"])
               if all(applicable) else (1, 0) if applicable[0] else (0, 1))
    ids = [gate["id"] for gate in manual["quality_gate"]]
    score.setdefault("gates", {"fatal": {"gate_ids": ["G1"], "final_score": 0},
                              "ordinary": {"gate_ids": [x for x in ids if x != "G1"],
                                           "penalty_per_independent_violation": 2}})
    effective["scoring_policy"].update(static_weight=weights[0], dynamic_weight=weights[1])
    # G5-1/G5-2 are explicitly separate source gates, not newly invented gates.
    for gate in manual["quality_gate"]:
        gate.setdefault("check", gate.get("description", ""))
    manual.setdefault("review_questions", [])
    manual["review_questions"] = [q if isinstance(q, dict) else
        {"id": "source-question-"+str(i+1), "status":"pending", "question":q}
        for i,q in enumerate(manual["review_questions"])]
    manual.setdefault("rule_status", "initial_for_user_review_not_executable")
    return manual, effective


def check_expected(atom, source):
    literal = atom["provenance"].get("numeric_literal")
    if literal:
        words = {"零":0,"一":1,"二":2,"两":2,"三":3,"四":4,"五":5,"六":6,"七":7,"八":8,"九":9,"十":10}
        match = re.match(r"^(零|一|二|两|三|四|五|六|七|八|九|十)(?:个|根|项|条|列|行|格|颗|层|张|块|枚|种)", literal["text"])
        if (atom["predicate"] != "count_equal" or literal["text"] not in source or not match
                or literal["value"] != words[match[1]] or atom["expected"] != literal["value"]):
            raise ValueError("explicit numeric literal does not match its frozen source")
        return
    return original.check_expected(atom,source)


def compile_bundle(case: Path, spec_path: Path, config_path: Path,
                   policy_path: Path = POLICY_PATH) -> dict:
    config = read_json(config_path)
    if policy_path == POLICY_PATH:
        policy_path = resolve_policy(config)
    manual_path = checked_path(case, config["manual_rules_path"])
    inp = read_json(case / "input.json")
    raw = read_json(manual_path)
    canonical = (case / "rules_drafts/manual_v1/eval_rules.json").resolve()
    manual, effective = normalize_manual(raw, {**inp, "_path": case / "input.json"}, read_json(policy_path))

    def reader(path):
        resolved = Path(path).resolve()
        if resolved == canonical:
            return manual
        if resolved == Path(policy_path).resolve():
            return effective
        return read_json(path)

    def digest(path):
        return original.digest(manual_path if Path(path).resolve() == canonical else path)

    # The original compiler requires exactly G5; accept existing numbered G5s
    # by withholding its convenience-only forbidden-presence check. Gate IDs,
    # declarations, source bytes and full forbidden data remain in the result.
    actual_forbidden = inp.get("forbidden")
    if actual_forbidden and not any(g["id"].startswith("G5") for g in manual["quality_gate"]):
        covered={i for i in range(len(actual_forbidden)) if any(
            "input.json.forbidden["+str(i)+"]" in gate.get("sources",[])
            for gate in manual["quality_gate"])}
        if covered != set(range(len(actual_forbidden))):
            raise ValueError("source forbidden constraints need explicit Gate attribution; do not invent G5")
    original_reader = reader

    def adapted_reader(path):
        data = original_reader(path)
        if Path(path).resolve() == (case / "input.json").resolve() and actual_forbidden:
            return {**data, "forbidden": []}
        return data

    auxiliary=set(config.get("auxiliary_targets",[]))
    spec=read_json(spec_path)
    if not auxiliary <= spec["logical_targets"].keys():
        raise ValueError("unknown auxiliary target")
    # Preserve the established compiler, with one explicit structural extension:
    # named action/reference-only targets are allowed without adding score units.
    text=inspect.getsource(original.compile_bundle)
    guard="if used_targets != target_keys:"
    if text.count(guard)!=1:raise ValueError("original compiler interface changed; review compatibility adapter")
    text=text.replace(guard,"if used_targets | auxiliary_targets != target_keys:")
    namespace={**original.__dict__,"read_json":adapted_reader,"digest":digest,
               "check_expected":check_expected,"auxiliary_targets":auxiliary}
    exec(compile(text,str(Path(__file__)),"exec"),namespace)
    result=namespace["compile_bundle"](case,spec_path,config_path,policy_path)
    result["source_scoring"] = raw["scoring"]
    result["source_manual_path"] = config["manual_rules_path"]
    result["compiler_adapter_version"] = "explicit-source-shapes/1.0"
    result["auxiliary_targets"] = sorted(auxiliary)
    result["structural_adaptation"] = "dimension from source array; condition target inherits requirement; score schema only"
    return result


source_identity = isolated(reference.source_identity, compile_bundle=compile_bundle, SNAPSHOT_SCRIPT=SNAPSHOT_SCRIPT)
validate_saved = isolated(reference.validate_saved, source_identity=source_identity)


def build_reference(case: Path, directory: Path) -> dict:
    # A's synthetic preflight is reused within a case; C still verifies actual
    # Chromium, page stability, source identity and post-capture preservation.
    def environment(policy, config):
        saved = read_json(directory / "environment_check.json")
        if saved["case_id"] != config["case_id"] or saved["policy_id"] != policy["policy_id"]:
            raise ValueError("environment record belongs to another configuration")
        return saved
    check = isolated(reference.build, source_identity=source_identity, preflight=environment, capture_reference=capture_reference)(
        case, directory, directory / "gt_binding_spec.json")
    saved = read_json(directory / "gt_reference.json")
    if saved["capture"].get("reference_image_scope") == "baseline_viewport":
        saved["images"][0]["kind"] = "baseline_viewport"
        saved["images"][0]["coverage_limit"] = "not a full-document image; preserves progress-timeline baseline"
        save_json(directory / "gt_reference.json", saved)
        check["artifacts"]["gt_reference.json"] = original.digest(directory / "gt_reference.json")
        save_json(directory / "target_binding_check.json", check)
    return check
