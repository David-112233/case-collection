#!/usr/bin/env python3
"""Generate HTML with Muse Wonder using an isolated OpenRouter config and ledger."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

GEN = Path(__file__).resolve().parent
SCRIPTS = GEN.parent
ROOT = SCRIPTS.parent
MODEL = "meta/muse-wonder"
MODEL_SLUG = MODEL.replace("/", "-")
ENV = SCRIPTS / f".env.{MODEL_SLUG}"
USAGE_DIR = GEN / "usage_records_muse_wonder"
sys.path.insert(0, str(SCRIPTS))
from common.llm_client import LLMSettings, OpenAICompatibleChatClient  # noqa: E402
from generation_common import (  # noqa: E402
    build_prompt, expand_case_specs, infer_case_id, load_input_json,
    normalize_html_response, output_name_for_template, read_model_env, resolve_case_dir,
)
from bailian_generation import is_complete_html  # noqa: E402


def write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_usage(record: dict) -> None:
    USAGE_DIR.mkdir(parents=True, exist_ok=True)
    details = USAGE_DIR / "call_details.jsonl"
    with details.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    fields = ["case_id", "model", "prompt_tokens", "completion_tokens", "total_tokens",
              "provider_reported_cost_usd", "created_at_utc", "response_id", "output", "artifacts"]
    csv_path = USAGE_DIR / "per_case_tokens.csv"
    new_file = not csv_path.exists()
    with csv_path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        if new_file:
            writer.writeheader()
        writer.writerow({key: record[key] for key in fields})
    records = [json.loads(line) for line in details.read_text(encoding="utf-8").splitlines() if line.strip()]
    known_costs = [Decimal(str(row["provider_reported_cost_usd"])) for row in records
                   if row["provider_reported_cost_usd"] is not None]
    summary = {
        "model": MODEL, "successful_call_count": len(records),
        "total_prompt_tokens": sum(row["prompt_tokens"] for row in records),
        "total_completion_tokens": sum(row["completion_tokens"] for row in records),
        "total_tokens": sum(row["total_tokens"] for row in records),
        "provider_reported_cost_usd_known_total": str(sum(known_costs, Decimal(0))),
        "calls_with_unknown_cost": len(records) - len(known_costs),
        "cost_source": "OpenRouter response usage.cost; absent cost remains unknown",
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    temporary = USAGE_DIR / "usage_summary.json.tmp"
    write_json(temporary, summary)
    temporary.replace(USAGE_DIR / "usage_summary.json")


def generate(case: Path, template: str, args, client) -> None:
    case_id = infer_case_id(case)
    output = case / output_name_for_template(args.output_name, case_id)
    if output.exists():
        print(f"SKIP {output.name}: existing output preserved", flush=True)
        return
    data = load_input_json(case, case_id)
    prompt = build_prompt(template, data)
    if args.dry_run:
        print(f"DRY {case.name}: input.json -> {output.name}", flush=True)
        return
    artifacts = USAGE_DIR / "responses" / f"{case_id}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid4().hex[:8]}"
    artifacts.mkdir(parents=True)
    input_bytes = (case / "input.json").read_bytes()
    # Snapshot the exact input associated with the prompt, before making a paid call.
    if load_input_json(case, case_id) != data:
        raise RuntimeError("Input changed while preparing the request")
    (artifacts / "input.json").write_bytes(input_bytes)
    (artifacts / "effective_prompt.txt").write_text(prompt, encoding="utf-8")
    write_json(artifacts / "request.json", {
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "env_file": str(args.env_file.resolve().relative_to(ROOT)),
        "base_url": client.settings.base_url, "requested_model": client.settings.model_name,
        "provider_pinned": client.settings.provider, "temperature": client.settings.temperature,
        "max_tokens": args.max_tokens, "timeout_seconds": args.timeout, "max_retries": 0,
        "input_sha256": hashlib.sha256(input_bytes).hexdigest(),
        "effective_prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "output": str(output.relative_to(ROOT)),
    })
    print(f"REQUEST {MODEL}: {client.settings.base_url}; key hidden", flush=True)
    try:
        result = client.complete_with_usage(prompt, request_overrides={"max_tokens": args.max_tokens})
    except Exception as exc:
        write_json(artifacts / "failure.json", {
            "finished_at_utc": datetime.now(timezone.utc).isoformat(),
            "error_type": type(exc).__name__, "http_status": getattr(exc, "status_code", None),
            "message": str(exc).replace(client.settings.api_key, "[REDACTED]"),
        })
        raise
    (artifacts / "raw_response.json").write_text(result.raw_response, encoding="utf-8")
    (artifacts / "response_content.txt").write_text(result.content, encoding="utf-8")
    raw = json.loads(result.raw_response)
    write_json(artifacts / "result.json", {
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "model": result.model, "provider_reported": raw.get("provider"),
        "response_id": result.response_id, "request_id": result.request_id,
        "status_code": result.status_code, "finish_reason": result.finish_reason,
        "usage": result.usage, "request_parameters": result.request_parameters,
    })
    if result.model != MODEL or not result.usage:
        raise RuntimeError("Response model mismatch or missing usage; original response preserved")
    record = {
        "case_id": case_id, "model": result.model, "requested_model": MODEL,
        "response_id": result.response_id, "request_id": result.request_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "finish_reason": result.finish_reason, "base_url": client.settings.base_url,
        "provider_reported": raw.get("provider"),
        "prompt_tokens": int(result.usage.get("prompt_tokens") or 0),
        "completion_tokens": int(result.usage.get("completion_tokens") or 0),
        "total_tokens": int(result.usage.get("total_tokens") or 0),
        "provider_reported_cost_usd": result.usage.get("cost"),
        "cost_source": "OpenRouter response usage.cost; no Claude pricing reused",
        "output": str(output.relative_to(ROOT)), "artifacts": str(artifacts.relative_to(ROOT)),
    }
    write_usage(record)
    html = normalize_html_response(result.content)
    output.write_text(html, encoding="utf-8")
    if not is_complete_html(result.finish_reason, html):
        raise RuntimeError("Incomplete HTML; original output and usage preserved; retry with a new name")
    print(f"OK {output.name}: {record['total_tokens']} tokens; finish={result.finish_reason}", flush=True)
    print(f"ARTIFACTS: {artifacts.relative_to(ROOT)}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate HTML with OpenRouter meta/muse-wonder")
    parser.add_argument("cases", nargs="+")
    parser.add_argument("--cases-dir", type=Path, default=ROOT / "cases")
    parser.add_argument("--env-file", type=Path, default=ENV)
    parser.add_argument("--prompt", type=Path, default=GEN / "output_prompt_v2.txt")
    parser.add_argument("--output-name", default=f"case-{{case_num}}-{MODEL_SLUG}.html")
    parser.add_argument("--max-tokens", type=int, default=32768)
    parser.add_argument("--timeout", type=float, default=600)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    cases = [resolve_case_dir(args.cases_dir.resolve(), item) for item in expand_case_specs(args.cases)]
    template = args.prompt.resolve().read_text(encoding="utf-8")
    client = None
    if not args.dry_run:
        values = read_model_env(args.env_file.resolve())
        if values.get("LLM_MODEL_NAME") != MODEL:
            raise ValueError("Muse Wonder entry requires LLM_MODEL_NAME=meta/muse-wonder")
        client = OpenAICompatibleChatClient(LLMSettings(
            model_name=MODEL, base_url=values["LLM_BASE_URL"].rstrip("/"), api_key=values["LLM_API_KEY"],
            provider=values.get("LLM_PROVIDER", "").strip() or None,
            timeout_seconds=args.timeout, max_retries=0, json_mode=False,
        ))
    failures = 0
    for case in cases:
        try:
            generate(case, template, args, client)
        except Exception as exc:
            failures += 1
            # Keep provider error text in the sanitized attempt artifact, not console output.
            print(f"FAIL {case.name}: {type(exc).__name__}; see attempt artifacts", file=sys.stderr)
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
