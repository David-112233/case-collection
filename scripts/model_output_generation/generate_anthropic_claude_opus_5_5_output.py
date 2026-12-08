#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate Claude HTML outputs with an isolated config, usage ledger and per-case token log."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = SCRIPT_DIR.parent
REPO_ROOT = SCRIPTS_DIR.parent
CASES_DIR = REPO_ROOT / "cases"
DEFAULT_ENV = SCRIPTS_DIR / ".env.anthropic-claude-opus-5.5"
DEFAULT_PROMPT = SCRIPT_DIR / "output_prompt_v2.txt"
USAGE_DIR = SCRIPT_DIR / "usage_records_claude"
DETAILS_PATH = USAGE_DIR / "call_details.jsonl"
SUMMARY_PATH = USAGE_DIR / "usage_summary.json"
PER_CASE_TOKENS_PATH = USAGE_DIR / "per_case_tokens.csv"
PER_CASE_FIELDS = [
    "case_id",
    "model",
    "prompt_tokens",
    "completion_tokens",
    "total_tokens",
    "created_at_utc",
    "response_id",
]

sys.path.insert(0, str(SCRIPTS_DIR))
sys.path.insert(0, str(SCRIPT_DIR))

from common.llm_client import CompletionResult, LLMSettings, OpenAICompatibleChatClient  # noqa: E402
from generation_common import (  # noqa: E402
    average_tokens,
    build_prompt,
    expand_case_specs,
    infer_case_id,
    load_input_json,
    normalize_html_response,
    output_name_for_template,
    resolve_case_dir,
    usage_int,
    utc_datetime,
)


def read_env_file(path: Path) -> dict[str, str]:
    if not path.exists():
        raise FileNotFoundError(
            f"缺少 Claude 配置文件 {path}；请新建并填写该文件"
        )
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def required(config: dict[str, str], key: str) -> str:
    value = config.get(key, "").strip()
    if not value:
        raise ValueError(f"请在 scripts/.env.anthropic-claude-opus-5.5 中填写 {key}")
    return value


def decimal_config(config: dict[str, str], key: str) -> Decimal:
    raw = required(config, key)
    try:
        value = Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(f"{key} 必须是数字，当前为 {raw!r}") from exc
    if value < 0:
        raise ValueError(f"{key} 不能为负数")
    return value


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate case-XXX-anthropic-claude-opus-5.5.html from benchmark input.json files."
    )
    parser.add_argument("cases", nargs="+", help="Examples: 001, case-001-T2, 1-6")
    parser.add_argument("--cases-dir", type=Path, default=CASES_DIR)
    parser.add_argument("--prompt", type=Path, default=DEFAULT_PROMPT)
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV)
    parser.add_argument("--model", help="Override LLM_MODEL_NAME in .env.anthropic-claude-opus-5.5")
    parser.add_argument("--base-url", help="Override LLM_BASE_URL in .env.anthropic-claude-opus-5.5")
    parser.add_argument(
        "--timeout",
        type=float,
        default=300.0,
        help="Per-request timeout in seconds (default: 300).",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=32768,
        help="Output token cap per request, including reasoning tokens (default: 32768).",
    )
    parser.add_argument(
        "--output-name",
        default="case-{case_num}-anthropic-claude-opus-5.5.html",
        help="Output filename template. Supports {case_id} and {case_num}.",
    )
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def cached_prompt_tokens(usage: dict[str, Any]) -> int:
    details = usage.get("prompt_tokens_details")
    if isinstance(details, dict):
        return usage_int(details, "cached_tokens")
    return usage_int(usage, "prompt_cache_hit_tokens")


def build_usage_record(
    case_id: str, result: CompletionResult, config: dict[str, str]
) -> dict[str, Any]:
    if not result.usage:
        raise RuntimeError(f"{case_id}: API 响应缺少 usage，未写入 HTML")

    input_price = decimal_config(config, "CLAUDE_INPUT_PRICE_USD_PER_MILLION")
    cached_price = decimal_config(config, "CLAUDE_CACHED_INPUT_PRICE_USD_PER_MILLION")
    output_price = decimal_config(config, "CLAUDE_OUTPUT_PRICE_USD_PER_MILLION")
    prompt_tokens = usage_int(result.usage, "prompt_tokens")
    cached_tokens = min(cached_prompt_tokens(result.usage), prompt_tokens)
    uncached_tokens = prompt_tokens - cached_tokens
    completion_tokens = usage_int(result.usage, "completion_tokens")
    total_tokens = usage_int(
        result.usage, "total_tokens", prompt_tokens + completion_tokens
    )
    cost = (
        Decimal(uncached_tokens) * input_price
        + Decimal(cached_tokens) * cached_price
        + Decimal(completion_tokens) * output_price
    ) / Decimal(1_000_000)
    timestamp = utc_datetime(result.created)

    return {
        "case_id": case_id,
        "model": result.model,
        "provider_pinned": config.get("LLM_PROVIDER", "").strip() or None,
        "response_id": result.response_id,
        "created_at_utc": timestamp.isoformat(),
        "prompt_tokens": prompt_tokens,
        "prompt_cached_tokens": cached_tokens,
        "prompt_uncached_tokens": uncached_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "prices_usd_per_million_tokens": {
            "input": str(input_price),
            "cached_input": str(cached_price),
            "output": str(output_price),
        },
        "cost_usd": str(cost.quantize(Decimal("0.000000000001"))),
        "pricing_version": required(config, "CLAUDE_PRICING_VERSION"),
        "pricing_source": required(config, "CLAUDE_PRICING_SOURCE"),
    }


def read_usage_records() -> list[dict[str, Any]]:
    if not DETAILS_PATH.exists():
        return []
    records: list[dict[str, Any]] = []
    for line_number, line in enumerate(
        DETAILS_PATH.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{DETAILS_PATH}:{line_number}: JSON 无效") from exc
    return records


def append_per_case_tokens(record: dict[str, Any]) -> None:
    """One row per successful call: case_id, model, and token counts for that case."""
    new_file = not PER_CASE_TOKENS_PATH.exists()
    with PER_CASE_TOKENS_PATH.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=PER_CASE_FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow({key: record[key] for key in PER_CASE_FIELDS})


def write_usage_record(record: dict[str, Any]) -> None:
    USAGE_DIR.mkdir(parents=True, exist_ok=True)
    with DETAILS_PATH.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    append_per_case_tokens(record)

    records = read_usage_records()
    total_cost = sum((Decimal(row["cost_usd"]) for row in records), Decimal("0"))
    count = len(records)
    models = sorted({str(row["model"]) for row in records})
    summary = {
        "model": models[0] if len(models) == 1 else models,
        "successful_call_count": count,
        "total_prompt_tokens": sum(int(row["prompt_tokens"]) for row in records),
        "total_prompt_cached_tokens": sum(
            int(row["prompt_cached_tokens"]) for row in records
        ),
        "total_prompt_uncached_tokens": sum(
            int(row["prompt_uncached_tokens"]) for row in records
        ),
        "total_completion_tokens": sum(
            int(row["completion_tokens"]) for row in records
        ),
        "total_tokens": sum(int(row["total_tokens"]) for row in records),
        "total_cost_usd": str(total_cost.quantize(Decimal("0.000000000001"))),
        "average_cost_usd_per_call": str(
            (total_cost / count if count else Decimal("0")).quantize(
                Decimal("0.000000000001")
            )
        ),
        "average_prompt_tokens_per_call": average_tokens(records, "prompt_tokens"),
        "average_completion_tokens_per_call": average_tokens(
            records, "completion_tokens"
        ),
        "average_total_tokens_per_call": average_tokens(records, "total_tokens"),
        "pricing_version": records[-1]["pricing_version"],
        "pricing_source": records[-1]["pricing_source"],
        "per_case_tokens_file": PER_CASE_TOKENS_PATH.name,
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    temporary = SUMMARY_PATH.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    temporary.replace(SUMMARY_PATH)


def generate_one(
    *,
    case_dir: Path,
    prompt_template: str,
    output_name_template: str,
    client: OpenAICompatibleChatClient | None,
    config: dict[str, str],
    max_tokens: int,
    overwrite: bool,
    dry_run: bool,
) -> str:
    case_id = infer_case_id(case_dir)
    output_name = output_name_for_template(output_name_template, case_id)
    output_path = case_dir / output_name
    if output_path.exists() and not overwrite:
        return f"SKIP {case_dir.name}: {output_name} already exists"
    input_data = load_input_json(case_dir, case_id)
    if dry_run:
        return f"DRY  {case_dir.name}: input.json -> {output_name}"
    if client is None:
        raise RuntimeError("client is required unless dry-run is enabled")

    result = client.complete_with_usage(
        build_prompt(prompt_template, input_data),
        request_overrides={"max_tokens": max_tokens},
    )
    usage_record = build_usage_record(case_id, result, config)
    html = normalize_html_response(result.content)
    write_usage_record(usage_record)
    output_path.write_text(html, encoding="utf-8")
    total = usage_record["total_tokens"]
    return f"OK   {case_dir.name}: wrote {output_name} ({total} tokens)"


def main() -> int:
    args = parse_args()
    cases_dir = args.cases_dir.resolve()
    case_dirs = [
        resolve_case_dir(cases_dir, spec) for spec in expand_case_specs(args.cases)
    ]
    prompt_template = args.prompt.resolve().read_text(encoding="utf-8")
    config: dict[str, str] = {}
    client: OpenAICompatibleChatClient | None = None
    if not args.dry_run:
        config = read_env_file(args.env_file.resolve())
        settings = LLMSettings(
            model_name=args.model or required(config, "LLM_MODEL_NAME"),
            base_url=(args.base_url or required(config, "LLM_BASE_URL")).rstrip("/"),
            api_key=required(config, "LLM_API_KEY"),
            timeout_seconds=args.timeout,
            json_mode=False,
            provider=config.get("LLM_PROVIDER", "").strip() or None,
        )
        # Validate prices and pricing metadata before the first paid request.
        decimal_config(config, "CLAUDE_INPUT_PRICE_USD_PER_MILLION")
        decimal_config(config, "CLAUDE_CACHED_INPUT_PRICE_USD_PER_MILLION")
        decimal_config(config, "CLAUDE_OUTPUT_PRICE_USD_PER_MILLION")
        required(config, "CLAUDE_PRICING_VERSION")
        required(config, "CLAUDE_PRICING_SOURCE")
        client = OpenAICompatibleChatClient(settings)

    failures = 0
    for case_dir in case_dirs:
        try:
            print(
                generate_one(
                    case_dir=case_dir,
                    prompt_template=prompt_template,
                    output_name_template=args.output_name,
                    client=client,
                    config=config,
                    max_tokens=args.max_tokens,
                    overwrite=args.overwrite,
                    dry_run=args.dry_run,
                )
            )
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"FAIL {case_dir.name}: {exc}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
