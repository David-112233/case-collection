#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared HTML generator for models served by an Alibaba Cloud Model Studio (百炼) workspace.

Each entry script supplies a profile (model, config file, ledger, output name, pricing).
Every successful call is written to call_details.jsonl, usage_summary.json and
per_case_tokens.csv before the HTML file, priced in CNY from the profile.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable


SCRIPT_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = SCRIPT_DIR.parent
REPO_ROOT = SCRIPTS_DIR.parent
CASES_DIR = REPO_ROOT / "cases"
DEFAULT_PROMPT = SCRIPT_DIR / "output_prompt_v2.txt"
BEIJING = timezone(timedelta(hours=8))
PER_CASE_FIELDS = [
    "case_id",
    "model",
    "prompt_tokens",
    "completion_tokens",
    "reasoning_tokens",
    "total_tokens",
    "cost_cny",
    "created_at_utc",
    "response_id",
]

sys.path.insert(0, str(SCRIPTS_DIR))
sys.path.insert(0, str(SCRIPT_DIR))

# Importing profiles for offline budget/freeze checks must not load credentials.
# The client is imported only when a live run is requested (annotations are deferred).
from generation_common import (  # noqa: E402
    average_tokens,
    build_prompt,
    expand_case_specs,
    infer_case_id,
    load_input_json,
    normalize_html_response,
    output_name_for_template,
    read_model_env,
    resolve_case_dir,
    usage_int,
    utc_datetime,
)


# Prices: CNY per 1,000,000 tokens, keys input / cached_input / output.
PriceRule = Callable[[datetime, int], tuple[str, dict[str, Decimal]]]


@dataclass(frozen=True)
class BailianProfile:
    label: str
    env_path: Path
    usage_dir_name: str
    default_output_name: str
    price_rule: PriceRule
    pricing_version: str
    pricing_source: str
    default_max_tokens: int
    extra_body: dict[str, Any] = field(default_factory=dict)
    response_model_aliases: tuple[str, ...] = ()

    @property
    def usage_dir(self) -> Path:
        return SCRIPT_DIR / self.usage_dir_name


def prices(input_price: str, output_price: str) -> dict[str, Decimal]:
    """Implicit cache hits on 百炼 are billed at 20% of the input price."""
    value = Decimal(input_price)
    return {"input": value, "cached_input": value * Decimal("0.2"), "output": Decimal(output_price)}


def required(config: dict[str, str], key: str, env_path: Path) -> str:
    value = config.get(key, "").strip()
    if not value:
        raise ValueError(f"请在 {env_path} 中填写 {key}")
    return value


def is_complete_html(finish_reason: str, html: str) -> bool:
    """Check normal termination/document envelope, not functional correctness."""
    return (finish_reason == "stop"
            and re.search(r"<html(?:\s|>)", html, re.I) is not None
            and re.search(r"<body(?:\s|>)", html, re.I) is not None
            and re.search(r"</body\s*>", html, re.I) is not None
            and re.search(r"</html\s*>\s*$", html, re.I) is not None)


def parse_args(profile: BailianProfile) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=f"Generate {profile.default_output_name} with {profile.label} on 百炼."
    )
    parser.add_argument("cases", nargs="+", help="Examples: 001, case-001-T2, 1-6")
    parser.add_argument("--cases-dir", type=Path, default=CASES_DIR)
    parser.add_argument(
        "--round",
        type=Path,
        help="evaluations/<round>: read the round's input snapshots and prompt, write outputs, "
        "subject manifests, usage and raw responses inside the round; requires a frozen release per case.",
    )
    parser.add_argument("--prompt", type=Path, default=None, help=f"Default: {DEFAULT_PROMPT.name}; fixed by --round.")
    parser.add_argument("--env-file", type=Path, default=profile.env_path)
    parser.add_argument("--timeout", type=float, default=600.0)
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=profile.default_max_tokens,
        help=f"Output token cap per request (default: {profile.default_max_tokens}).",
    )
    parser.add_argument(
        "--output-name",
        default=None,
        help="Output filename template. Supports {case_id} and {case_num}. "
        f"Default: {profile.default_output_name}; with --round: {round_output_name(profile)}.",
    )
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def cached_prompt_tokens(usage: dict[str, Any]) -> int:
    details = usage.get("prompt_tokens_details")
    if isinstance(details, dict):
        return usage_int(details, "cached_tokens")
    return 0


def reasoning_tokens(usage: dict[str, Any]) -> int:
    details = usage.get("completion_tokens_details")
    if isinstance(details, dict):
        return usage_int(details, "reasoning_tokens")
    return 0


def build_usage_record(
    profile: BailianProfile, case_id: str, result: CompletionResult, requested_model: str
) -> dict[str, Any]:
    if not result.usage:
        raise RuntimeError(f"{case_id}: API 响应缺少 usage，未写入 HTML")
    # Some provider-prefixed request IDs return an unprefixed response ID.
    # Accept only explicitly verified aliases for this exact profile/request.
    verified_alias = (
        requested_model == profile.label and result.model in profile.response_model_aliases
    )
    if not result.model.startswith(requested_model) and not verified_alias:
        raise RuntimeError(
            f"{case_id}: 响应模型为 {result.model!r}，预期 {requested_model!r}；"
            "为避免串账，未写入 HTML 或计费记录"
        )
    prompt_tokens = usage_int(result.usage, "prompt_tokens")
    cached_tokens = min(cached_prompt_tokens(result.usage), prompt_tokens)
    uncached_tokens = prompt_tokens - cached_tokens
    completion_tokens = usage_int(result.usage, "completion_tokens")
    total_tokens = usage_int(result.usage, "total_tokens", prompt_tokens + completion_tokens)
    timestamp = utc_datetime(result.created)
    tier, unit = profile.price_rule(timestamp, prompt_tokens)
    cost = (
        Decimal(uncached_tokens) * unit["input"]
        + Decimal(cached_tokens) * unit["cached_input"]
        + Decimal(completion_tokens) * unit["output"]
    ) / Decimal(1_000_000)
    return {
        "case_id": case_id,
        "model": result.model,
        "requested_model": requested_model,
        "response_id": result.response_id,
        "finish_reason": result.finish_reason,
        "created_at_utc": timestamp.isoformat(),
        "prompt_tokens": prompt_tokens,
        "prompt_cached_tokens": cached_tokens,
        "prompt_uncached_tokens": uncached_tokens,
        "completion_tokens": completion_tokens,
        "reasoning_tokens": reasoning_tokens(result.usage),
        "total_tokens": total_tokens,
        "pricing_tier": tier,
        "prices_cny_per_million_tokens": {key: str(value) for key, value in unit.items()},
        "cost_cny": str(cost.quantize(Decimal("0.000000000001"))),
        "pricing_version": profile.pricing_version,
        "pricing_source": profile.pricing_source,
    }


def read_usage_records(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    records: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: JSON 无效") from exc
    return records


def round_output_name(profile: BailianProfile) -> str:
    """Inside a round the case is the folder, so the file is named by the model alone."""
    return profile.default_output_name.removeprefix("case-{case_num}-")


@dataclass(frozen=True)
class RoundContext:
    """One evaluation round (see evaluations/README.md); outputs bind to each case's frozen release."""

    root: Path
    manifest: dict[str, Any]

    @classmethod
    def load(cls, path: Path) -> "RoundContext":
        root = path.resolve()
        manifest = json.loads((root / "round.json").read_text(encoding="utf-8"))
        if manifest.get("contract_version") != "evaluation-round/1.0":
            raise ValueError(f"{root}: not an evaluation round")
        return cls(root, manifest)

    @property
    def prompt(self) -> Path:
        return self.root / self.manifest["prompt"]["path"]

    def usage_dir(self, profile: BailianProfile) -> Path:
        return self.root / "generation" / "usage" / profile.usage_dir_name

    def check_model(self, profile: BailianProfile) -> None:
        names = {profile.label, profile.label.split("/")[-1].lower(), round_output_name(profile).removesuffix(".html")}
        if not names & set(self.manifest.get("models", [])):
            raise ValueError(f"{profile.label} is not listed in round.json models")

    def release(self, case_dir: Path) -> dict[str, Any]:
        entry = self.manifest["cases"].get(case_dir.name)
        if not entry or not entry.get("release"):
            raise RuntimeError(f"{case_dir.name}: no frozen release registered in round.json; freeze before generating")
        path = case_dir / "evaluation" / "runtime" / "releases" / f"{entry['release']}.json"
        release = json.loads(path.read_text(encoding="utf-8"))
        return {"path": path, "bundle_id": release["bundle_id"], "frozen_at": release["frozen_at"], "case_id": release["case_id"]}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_round_records(
    round_ctx: RoundContext,
    profile: BailianProfile,
    case_dir: Path,
    output_path: Path,
    prompt_text: str,
    result: CompletionResult,
    record: dict[str, Any],
    release: dict[str, Any],
) -> None:
    """Raw response under generation/responses/, subject manifest beside the output."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw_path = round_ctx.root / "generation" / "responses" / profile.usage_dir_name / f"{case_dir.name}-{stamp}.json"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw = {
        "case": case_dir.name,
        "content": result.content,
        "model": result.model,
        "response_id": result.response_id,
        "request_id": result.request_id,
        "finish_reason": result.finish_reason,
        "created": result.created,
        "usage": result.usage,
        "request_parameters": result.request_parameters,
        "prompt_sha256": hashlib.sha256(prompt_text.encode("utf-8")).hexdigest(),
    }
    raw_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest = {
        "case_id": release["case_id"],
        "subject_kind": "model_output",
        "output_path": str(output_path.resolve()),
        "output_sha256": sha256_file(output_path),
        "input_sha256": sha256_file(case_dir / "input.json"),
        "model_id": record["model"],
        "generation_prompt_path": str(round_ctx.prompt.resolve()),
        "generation_prompt_sha256": sha256_file(round_ctx.prompt),
        "generated_at": record["created_at_utc"],
        "rules_bundle_id": release["bundle_id"],
        "round": round_ctx.manifest["id"],
        "raw_response_path": raw_path.resolve().relative_to(REPO_ROOT).as_posix(),
        "finish_reason": record["finish_reason"],
    }
    subject_path = output_path.with_name(output_path.name.removesuffix(".html") + ".subject.json")
    subject_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_usage_record(profile: BailianProfile, record: dict[str, Any], usage_dir: Path | None = None) -> None:
    usage_dir = usage_dir or profile.usage_dir
    usage_dir.mkdir(parents=True, exist_ok=True)
    details_path = usage_dir / "call_details.jsonl"
    per_case_path = usage_dir / "per_case_tokens.csv"
    summary_path = usage_dir / "usage_summary.json"

    with details_path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    new_file = not per_case_path.exists()
    with per_case_path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=PER_CASE_FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow({key: record[key] for key in PER_CASE_FIELDS})

    records = read_usage_records(details_path)
    total_cost = sum((Decimal(row["cost_cny"]) for row in records), Decimal("0"))
    count = len(records)
    models = sorted({str(row["model"]) for row in records})
    summary = {
        "model": models[0] if len(models) == 1 else models,
        "successful_call_count": count,
        "total_prompt_tokens": sum(int(row["prompt_tokens"]) for row in records),
        "total_prompt_cached_tokens": sum(int(row["prompt_cached_tokens"]) for row in records),
        "total_prompt_uncached_tokens": sum(int(row["prompt_uncached_tokens"]) for row in records),
        "total_completion_tokens": sum(int(row["completion_tokens"]) for row in records),
        "total_reasoning_tokens": sum(int(row["reasoning_tokens"]) for row in records),
        "total_tokens": sum(int(row["total_tokens"]) for row in records),
        "total_cost_cny": str(total_cost.quantize(Decimal("0.000000000001"))),
        "average_cost_cny_per_call": str(
            (total_cost / count if count else Decimal("0")).quantize(Decimal("0.000000000001"))
        ),
        "average_prompt_tokens_per_call": average_tokens(records, "prompt_tokens"),
        "average_completion_tokens_per_call": average_tokens(records, "completion_tokens"),
        "average_total_tokens_per_call": average_tokens(records, "total_tokens"),
        "pricing_version": records[-1]["pricing_version"],
        "pricing_source": records[-1]["pricing_source"],
        "per_case_tokens_file": per_case_path.name,
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    temporary = summary_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(summary_path)


def generate_one(
    *,
    profile: BailianProfile,
    case_dir: Path,
    prompt_template: str,
    output_name_template: str,
    client: OpenAICompatibleChatClient | None,
    max_tokens: int,
    overwrite: bool,
    dry_run: bool,
    round_ctx: RoundContext | None = None,
) -> str:
    case_id = infer_case_id(case_dir)
    output_name = output_name_for_template(output_name_template, case_id)
    output_path = (case_dir / "outputs" if round_ctx else case_dir) / output_name
    release = round_ctx.release(case_dir) if round_ctx else None
    if release and release["case_id"] != case_id:
        raise RuntimeError(f"{case_dir.name}: release belongs to {release['case_id']}")
    if output_path.exists() and not overwrite:
        if profile.label in {"glm-5.2", "glm-5.3"} and not is_complete_html(
                "stop", output_path.read_text(encoding="utf-8")):
            raise RuntimeError(
                "Existing GLM output is incomplete; preserved without a new API call. "
                "Use a NEW output name for a recorded retry."
            )
        return f"SKIP {case_dir.name}: {output_name} already exists"
    input_data = load_input_json(case_dir, case_id)
    if dry_run:
        return f"DRY  {case_dir.name}: input.json -> {output_name}"
    if client is None:
        raise RuntimeError("client is required unless dry-run is enabled")

    overrides: dict[str, Any] = {"max_tokens": max_tokens}
    if profile.extra_body:
        overrides["extra_body"] = dict(profile.extra_body)
    prompt_text = build_prompt(prompt_template, input_data)
    result = client.complete_with_usage(prompt_text, request_overrides=overrides)
    record = build_usage_record(profile, case_id, result, client.settings.model_name)
    html = normalize_html_response(result.content)
    write_usage_record(profile, record, round_ctx.usage_dir(profile) if round_ctx else None)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    if round_ctx and release:
        write_round_records(round_ctx, profile, case_dir, output_path, prompt_text, result, record, release)
    if profile.label in {"glm-5.2", "glm-5.3"} and not is_complete_html(result.finish_reason, html):
        raise RuntimeError(
            f"Incomplete GLM response (finish={result.finish_reason}); original output and usage preserved. "
            "Retry under a NEW output name; do not overwrite the saved response."
        )
    return (
        f"OK   {case_dir.name}: wrote {output_name} "
        f"({record['total_tokens']} tokens, ¥{record['cost_cny']}, finish={record['finish_reason']})"
    )


def run(profile: BailianProfile) -> int:
    args = parse_args(profile)
    round_ctx: RoundContext | None = None
    if args.round:
        if args.prompt or args.cases_dir != CASES_DIR:
            print("CONFIG FAILED: --round fixes the prompt and cases; drop --prompt/--cases-dir", file=sys.stderr)
            return 2
        round_ctx = RoundContext.load(args.round)
        round_ctx.check_model(profile)
        cases_dir, prompt_path = round_ctx.root / "cases", round_ctx.prompt
        output_name = args.output_name or round_output_name(profile)
    else:
        cases_dir, prompt_path = args.cases_dir.resolve(), (args.prompt or DEFAULT_PROMPT).resolve()
        output_name = args.output_name or profile.default_output_name
    case_dirs = [resolve_case_dir(cases_dir, spec) for spec in expand_case_specs(args.cases)]
    prompt_template = prompt_path.read_text(encoding="utf-8")
    client: OpenAICompatibleChatClient | None = None
    if not args.dry_run:
        from common.llm_client import LLMSettings, OpenAICompatibleChatClient
        env_path = args.env_file.resolve()
        try:
            config = read_model_env(env_path)
            settings = LLMSettings(
                model_name=required(config, "LLM_MODEL_NAME", env_path),
                base_url=required(config, "LLM_BASE_URL", env_path).rstrip("/"),
                api_key=required(config, "LLM_API_KEY", env_path),
                timeout_seconds=args.timeout,
                json_mode=False,
            )
        except (FileNotFoundError, ValueError) as exc:
            print(f"CONFIG FAILED: {exc}", file=sys.stderr)
            return 2
        client = OpenAICompatibleChatClient(settings)

    failures = 0
    for case_dir in case_dirs:
        try:
            print(
                generate_one(
                    profile=profile,
                    case_dir=case_dir,
                    prompt_template=prompt_template,
                    output_name_template=output_name,
                    client=client,
                    max_tokens=args.max_tokens,
                    overwrite=args.overwrite,
                    dry_run=args.dry_run,
                    round_ctx=round_ctx,
                )
            )
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"FAIL {case_dir.name}: {exc}", file=sys.stderr)
    return 1 if failures else 0
