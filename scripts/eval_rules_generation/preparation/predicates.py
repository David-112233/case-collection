"""Finite primitives on already captured facts. No target finding, HTML reading or score aggregation."""
from __future__ import annotations

import math
from collections import Counter
from typing import Any


def verdict(state: str, observed: Any, reason: str) -> dict[str, Any]:
    return {"verdict": state, "observed": observed, "reason": reason}


def evaluate(predicate: str, actual: Any, expected: Any, *, tolerance: dict[str, Any] | None = None,
             context: dict[str, Any] | None = None) -> dict[str, Any]:
    """Call only after Collector certifies target/scope/state completeness.

    Missing facts return UNRESOLVED. Empty group coverage never becomes vacuous PASS.
    This is not an evaluator entry point and does not interpret dependencies.
    """
    context = context or {}
    if actual is None:
        return verdict("UNRESOLVED", actual, "required captured fact missing")
    try:
        if predicate in {"text_exact", "selection_equal"}:
            if not isinstance(actual, str):
                raise ValueError("text fact must be a string")
            passed = actual == expected
        elif predicate in {"sequence_equal", "multiset_equal", "font_stack_prefix"}:
            if not isinstance(actual, list) or not actual or not isinstance(expected, list):
                raise ValueError("complete nonempty group facts required")
            if predicate == "sequence_equal":
                passed = actual == expected
            elif predicate == "multiset_equal":
                passed = Counter(actual) == Counter(expected)
            else:
                if not all(isinstance(x, str) for x in actual + expected):
                    raise ValueError("font family facts must be strings")
                passed = [x.lower() for x in actual[:len(expected)]] == [x.lower() for x in expected]
        elif predicate == "count_equal":
            if not isinstance(actual, int) or isinstance(actual, bool) or actual < 0:
                raise ValueError("count requires a complete nonnegative integer")
            passed = actual == expected
        elif predicate == "color_close":
            if not isinstance(actual, str) or not isinstance(expected, str):
                raise ValueError("color facts must be strings")
            try:
                from .colors import srgb, lab, ciede2000
            except ImportError:
                from colors import srgb, lab, ciede2000
            first, second = srgb(actual), srgb(expected)
            if first is None or second is None or first[3] != 1 or second[3] != 1:
                raise ValueError("opaque reliable color required; alpha/compositing requires other evidence")
            if tolerance is None:
                raise ValueError("color tolerance missing")
            difference = ciede2000(lab(first), lab(second))
            return verdict("PASS" if difference <= tolerance["maximum_delta_e00"] else "FAIL",
                           {"actual": actual, "delta_e00": difference}, predicate)
        elif predicate == "zero_sides":
            if (not isinstance(actual, list) or len(actual) != 4 or
                    not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in actual)):
                raise ValueError("four finite measured sides required")
            passed = all(x == 0 for x in actual)
        elif predicate in {"number_close", "ratio_close", "rem_close"}:
            if tolerance is None:
                raise ValueError("measurement tolerance missing")
            absolute, relative = tolerance["absolute_px"], tolerance["relative_fraction"]
            wanted = float(expected)
            if predicate == "ratio_close":
                reference = float(context["reference_extent_px"])
                if not math.isfinite(reference) or reference <= 0:
                    raise ValueError("reference extent is unavailable")
                wanted *= reference
            elif predicate == "rem_close":
                root = float(context["root_font_px"])
                if not math.isfinite(root) or root <= 0:
                    raise ValueError("captured root font unavailable")
                wanted *= root
            values = [actual]
            if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in values):
                raise ValueError("finite numeric observations required")
            passed = all(abs(x - wanted) <= max(absolute, relative * abs(wanted)) for x in values)
        else:
            return verdict("UNRESOLVED", actual, "predicate runtime not implemented: " + predicate)
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        return verdict("UNRESOLVED", actual, str(exc))
    return verdict("PASS" if passed else "FAIL", actual, predicate)
