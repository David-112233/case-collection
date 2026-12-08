#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Provider-independent helpers shared by the model HTML generators."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any


REQUIRED_INPUT_FIELDS = {
    "business_background",
    "functional_requirements",
    "layout_constraints",
}


def read_model_env(path: Path) -> dict[str, str]:
    if not path.exists():
        raise FileNotFoundError(f"缺少配置文件 {path}")
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def expand_case_specs(specs: list[str]) -> list[str]:
    expanded: list[str] = []
    for spec in specs:
        text = spec.strip()
        match = re.fullmatch(r"(?:case-)?(\d{1,3})\s*-\s*(?:case-)?(\d{1,3})", text)
        if match:
            start = int(match.group(1))
            end = int(match.group(2))
            step = 1 if start <= end else -1
            expanded.extend(f"{number:03d}" for number in range(start, end + step, step))
        else:
            expanded.append(text)
    return list(dict.fromkeys(expanded))


def normalize_case_number(spec: str) -> str | None:
    match = re.fullmatch(r"(?:case-)?(\d{1,3})(?:-T[1-6])?", spec, flags=re.IGNORECASE)
    if not match:
        return None
    return f"{int(match.group(1)):03d}"


def resolve_case_dir(cases_dir: Path, spec: str) -> Path:
    direct = cases_dir / spec
    if direct.is_dir():
        return direct

    number = normalize_case_number(spec)
    if number is None:
        raise FileNotFoundError(f"Cannot parse case spec: {spec}")

    exact = cases_dir / f"case-{number}"
    if exact.is_dir():
        return exact

    matches = sorted(cases_dir.glob(f"case-{number}-T[1-6]"))
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise FileNotFoundError(f"No directory found for case-{number}")
    names = ", ".join(path.name for path in matches)
    raise RuntimeError(f"Ambiguous case-{number}: {names}")


def infer_case_id(case_dir: Path) -> str:
    match = re.match(r"^(case-\d{3})(?:-T[1-6])?$", case_dir.name)
    if not match:
        raise ValueError(f"Cannot infer case_id from directory name: {case_dir.name}")
    return match.group(1)


def output_name_for_template(template: str, case_id: str) -> str:
    case_num = case_id.removeprefix("case-")
    return template.format(case_id=case_id, case_num=case_num)


def load_input_json(case_dir: Path, expected_case_id: str) -> dict[str, Any]:
    input_path = case_dir / "input.json"
    if not input_path.exists():
        raise FileNotFoundError(f"{case_dir.name}: missing input.json")
    data = json.loads(input_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{input_path} must contain a JSON object")

    missing = REQUIRED_INPUT_FIELDS - set(data)
    if missing:
        raise ValueError(f"{input_path} missing fields: {', '.join(sorted(missing))}")

    data.setdefault("motion_constraints", "")
    data.setdefault("forbidden", [])
    if not isinstance(data["forbidden"], list):
        raise ValueError(f"{input_path}: forbidden must be an array")
    if data.get("case_id") != expected_case_id:
        data["case_id"] = expected_case_id
    return data


def format_forbidden(items: list[Any]) -> str:
    strings = [str(item).strip() for item in items if str(item).strip()]
    if not strings:
        return "无"
    return "\n".join(f"- {item}" for item in strings)


def build_prompt(template: str, input_data: dict[str, Any]) -> str:
    return template.format(
        business_background=input_data.get("business_background", ""),
        functional_requirements=input_data.get("functional_requirements", ""),
        layout_constraints=input_data.get("layout_constraints", ""),
        motion_constraints=input_data.get("motion_constraints", ""),
        forbidden_list=format_forbidden(input_data.get("forbidden", [])),
    )


def normalize_html_response(raw: str) -> str:
    text = raw.strip()
    fenced = re.fullmatch(r"```(?:html)?\s*(.*?)\s*```", text, flags=re.DOTALL)
    if fenced:
        text = fenced.group(1).strip()

    doctype_index = text.lower().find("<!doctype html")
    html_end = text.lower().rfind("</html>")
    if doctype_index >= 0 and html_end >= doctype_index:
        text = text[doctype_index : html_end + len("</html>")]
    return text.rstrip() + "\n"


def utc_datetime(created: int | None) -> datetime:
    if created is None:
        return datetime.now(timezone.utc)
    return datetime.fromtimestamp(created, tz=timezone.utc)


def usage_int(usage: dict[str, Any], key: str, default: int = 0) -> int:
    value = usage.get(key, default)
    return int(value) if value is not None else default


def average_tokens(records: list[dict[str, Any]], key: str) -> str:
    """Mean tokens per successful call, rounded to 2 decimals, as a string."""
    if not records:
        return "0.00"
    total = sum(Decimal(int(row[key])) for row in records)
    return str((total / len(records)).quantize(Decimal("0.01")))
