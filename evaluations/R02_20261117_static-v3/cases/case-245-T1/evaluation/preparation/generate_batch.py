"""Case-245 generation batch: one request per model, records laid out like case-230's batch.

Copied from case-245's generate_batch.py (shared generator pieces unchanged: profiles, prompt builder,
client, usage pricing, HTML normalisation); batch generation/case-245_3models_non_thinking_20261222_01.

Rules frozen first (registry stage frozen, user's words 2026-12-22 08:53Z "可以，请你继续进行完整的自动化评测流程……");
the rules never enter the prompt. Thinking off for all three models (profile extra_body).
Budget: the user removed the shared 20 CNY total on 2026-12-22 08:55Z ("现在开始没有总额，只有GT自测和单份输出评测花费");
generation itself has no user cap, so this batch keeps a case-local safety cap of 3 CNY on its own
reservations (worst case about 1 CNY). Failed attempts are kept, never overwritten.

    python generate_batch.py            # dry plan only, no API call
    python generate_batch.py --execute  # send the three requests (in parallel)
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import sys
import threading
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE = HERE.parents[1]
ROUND = CASE.parents[1]
ROOT = ROUND.parents[1]
GEN_SCRIPTS = ROOT / "scripts/model_output_generation"
sys.path[:0] = [str(GEN_SCRIPTS), str(ROOT / "scripts")]
import bailian_generation as bg  # noqa: E402
from generation_common import build_prompt, normalize_html_response, read_model_env  # noqa: E402

CASE_ID = "case-245"
BATCH = ROUND / "generation/case-245_3models_non_thinking_20261222_01"
ALL_BATCHES = ("case-245_3models_non_thinking_20261222_01",)
OUTPUT_SUFFIX = ""
TEMPLATE = ROUND / "generation/prompt.txt"
MODULES = {"kimi-k3": "generate_kimi_k3_output", "qwen3.8-max": "generate_qwen_output",
           "deepseek-v4-pro-0813": "generate_deepseek_output"}
MAX_TOKENS = 16384
TOTAL_CAP_CNY = Decimal("3")           # case-local safety cap on this batch only (no user total since 08:55Z)
TOKENS_PER_CHAR_UPPER = Decimal("1")   # prompt token upper bound: one token per character


def rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def profile(model):
    return importlib.import_module(MODULES[model]).PROFILE


def worst_case(model, prompt):
    _, unit = profile(model).price_rule(datetime.now(timezone.utc), 0)
    tokens_in = Decimal(len(prompt)) * TOKENS_PER_CHAR_UPPER
    return (tokens_in * Decimal(unit["input"]) + Decimal(MAX_TOKENS) * Decimal(unit["output"])) / Decimal(1_000_000)


def other_batches_cost():
    """No shared total since 2026-12-22 08:55Z (user); only this batch's own ledger counts."""
    return Decimal(0)


def _former_shared_cost():  # kept for reference: the shared 20 CNY ledger sum used before the user removed it
    total = Decimal(0)
    for path in sorted((ROUND / "generation").glob("*/budget.json")):
        if path.parent.name == BATCH.name or path.parent.name.startswith("case-230_"):
            continue
        budget = read(path)
        total += settled(budget) + held(budget)
    for path in sorted((ROUND / "cases").glob("*/evaluation/paid_runs/judge_budget_summary.json")):
        if "case-230" in path.as_posix():
            continue
        summary = read(path)
        total += Decimal(str(summary["settled_cny"])) + Decimal(str(summary["unknown_reserved_cny"]))
    return total


def prepare(models):
    stage = next(line for line in (ROOT / "cases/registry.csv").read_text(encoding="utf-8").splitlines()
                 if line.startswith("case-245-T1,"))
    if ",frozen," not in stage and ",generated," not in stage:
        raise SystemExit("Rules are not frozen in the ledger; refusing to generate")
    source = CASE / "input.json"
    if sha(source) != sha(ROOT / "cases/case-245-T1/input.json"):
        raise SystemExit("Round input copy differs from the case input")
    BATCH.mkdir(parents=True, exist_ok=True)
    snapshot, prompt_path = BATCH / "input.json", BATCH / "prompt.txt"
    prompt = build_prompt(TEMPLATE.read_text(encoding="utf-8"), json.loads(source.read_text(encoding="utf-8")))
    for path, data in ((snapshot, source.read_bytes()), (prompt_path, prompt.encode("utf-8"))):
        if path.exists() and path.read_bytes() != data:
            raise SystemExit("Batch snapshot already exists and differs: " + str(path))
        path.write_bytes(data)
    plans = [{"model": m, "enable_thinking": profile(m).extra_body.get("enable_thinking"), "max_tokens": MAX_TOKENS,
              "configuration_path": rel(profile(m).env_path), "reservation_cny": str(worst_case(m, prompt).quantize(Decimal("0.00001"))),
              "output": rel(CASE / "outputs" / (m + OUTPUT_SUFFIX + ".html"))} for m in models]
    plan = {"status": "PREPARED", "purpose": "case-245 generation after rules freeze", "prepared_at": now(),
            "case_id": CASE_ID, "source_input": {"path": rel(source), "sha256": sha(source)},
            "input_snapshot": {"path": rel(snapshot), "sha256": sha(snapshot)},
            "prompt_template": {"path": rel(TEMPLATE), "sha256": sha(TEMPLATE)},
            "prompt": {"path": rel(prompt_path), "sha256": sha(prompt_path)},
            "plans": plans, "total_cap_cny": str(TOTAL_CAP_CNY),
            "budget_source": "User 2026-12-22 08:55Z removed the shared total (only GT self-test 1 CNY and 3 CNY per output for the Judge); generation uses a case-local safety cap of 3 CNY.",
            "generator": rel(__file__)}
    plan_path = BATCH / "plan.json"
    if not plan_path.exists():
        write(plan_path, plan)
    return read(plan_path), prompt


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


LOCK = threading.Lock()


def settled(budget):
    return sum((Decimal(a.get("cost_cny", "0")) for a in budget["attempts"]), Decimal(0))


def held(budget):
    return sum((Decimal(a["reservation_cny"]) for a in budget["attempts"] if a["status"] == "SENT"), Decimal(0))


def generate(model, plan, prompt):
    from common.llm_client import LLMSettings, OpenAICompatibleChatClient
    prof = profile(model)
    entry = next(p for p in plan["plans"] if p["model"] == model)
    folder = BATCH / model
    attempt_no = len(list(folder.glob("attempt_*"))) + 1 if folder.exists() else 1
    if (folder / "status.json").exists() and read(folder / "status.json").get("status") == "COMPLETE":
        return model + ": already COMPLETE"
    budget_path = BATCH / "budget.json"
    with LOCK:
        budget = read(budget_path) if budget_path.exists() else {
            "total_cap_cny": str(TOTAL_CAP_CNY), "plan": {"path": rel(BATCH / "plan.json"), "sha256": sha(BATCH / "plan.json")},
            "attempts": []}
        reservation = Decimal(entry["reservation_cny"])
        if other_batches_cost() + settled(budget) + held(budget) + reservation >= TOTAL_CAP_CNY:
            raise SystemExit(model + ": reservation would pass the case-local 3 CNY generation safety cap")
        started = now()
        row = {"model": model, "attempt": attempt_no, "status": "SENT", "reservation_cny": entry["reservation_cny"],
               "started_at": started}
        budget["attempts"].append(row)
        write(budget_path, budget)
    config = read_model_env(prof.env_path)
    settings = LLMSettings(model_name=bg.required(config, "LLM_MODEL_NAME", prof.env_path),
                           base_url=bg.required(config, "LLM_BASE_URL", prof.env_path).rstrip("/"),
                           api_key=bg.required(config, "LLM_API_KEY", prof.env_path),
                           timeout_seconds=900, json_mode=False, max_retries=0)
    overrides = {"max_tokens": MAX_TOKENS, "extra_body": dict(prof.extra_body)}
    request = {"model": model, "attempt": attempt_no,
               "input": {"path": rel(BATCH / "input.json"), "sha256": sha(BATCH / "input.json")},
               "prompt": {"path": rel(BATCH / "prompt.txt"), "sha256": sha(BATCH / "prompt.txt")},
               "request_overrides": overrides, "configuration_path": rel(prof.env_path), "sdk_max_retries": 0,
               "started_at": started}
    write(folder / "request.json", request)
    status = {"model": model, "attempt": attempt_no, "status": "FAILED", "started_at": started}
    try:
        result = OpenAICompatibleChatClient(settings).complete_with_usage(prompt, request_overrides=overrides)
        record = bg.build_usage_record(prof, CASE_ID, result, settings.model_name)
        (folder / "provider_response.txt").write_text(result.raw_response or "", encoding="utf-8")
        write(folder / "response.json", {"model": result.model, "finish_reason": result.finish_reason,
                                         "response_id": result.response_id, "usage": result.usage})
        write(folder / "usage.json", record)
        html = normalize_html_response(result.content)
        (folder / "original.html").write_text(html, encoding="utf-8")
        complete = result.finish_reason == "stop" and "</html>" in html.lower()
        status.update(status="COMPLETE" if complete else "INCOMPLETE", response_model=result.model,
                      finish_reason=result.finish_reason, cost_cny=record["cost_cny"],
                      reasoning_tokens=record["reasoning_tokens"], finished_at=now(),
                      raw_output={"path": rel(folder / "original.html"), "sha256": sha(folder / "original.html")})
        if complete:
            out = CASE / "outputs" / (model + OUTPUT_SUFFIX + ".html")
            out.parent.mkdir(parents=True, exist_ok=True)
            if out.exists():
                raise RuntimeError("Published output already exists: " + str(out))
            out.write_text(html, encoding="utf-8")
            status["output"] = {"path": rel(out), "sha256": sha(out)}
        row.update(status="SETTLED", cost_cny=record["cost_cny"], finish_reason=result.finish_reason,
                   response_model=result.model, finished_at=status["finished_at"])
    except Exception as exc:  # noqa: BLE001 - kept as a failed attempt
        status.update(error=type(exc).__name__ + ": " + str(exc)[:500], finished_at=now())
        # Unknown billing: keep the reservation held (status stays SENT) unless nothing was sent.
        row.update(error=status["error"])
    finally:
        write(folder / "status.json", status)
        attempt_dir = folder / f"attempt_{attempt_no:03d}"
        attempt_dir.mkdir(parents=True, exist_ok=True)
        for name in ("request.json", "response.json", "usage.json", "status.json", "provider_response.txt", "original.html"):
            if (folder / name).exists():
                (attempt_dir / name).write_bytes((folder / name).read_bytes())
        with LOCK:
            budget = read(budget_path)
            budget["attempts"] = [row if (a["model"], a["attempt"]) == (model, attempt_no) else a for a in budget["attempts"]]
            budget["settled_cny"] = str(settled(budget))
            budget["held_unknown_cny"] = str(held(budget))
            write(budget_path, budget)
    return f"{model}: {status['status']} finish={status.get('finish_reason')} cost={status.get('cost_cny')}"


def main():
    global BATCH, OUTPUT_SUFFIX
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--models", nargs="*", default=list(MODULES))
    parser.add_argument("--batch", choices=ALL_BATCHES, default=BATCH.name)
    parser.add_argument("--output-suffix", default="")
    args = parser.parse_args()
    BATCH, OUTPUT_SUFFIX = ROUND / "generation" / args.batch, args.output_suffix
    plan, prompt = prepare(args.models)
    if not args.execute:
        print(json.dumps({"status": "PLAN_ONLY", "api_calls": 0, "plans": plan["plans"]}, ensure_ascii=False))
        return
    results = {}
    threads = [threading.Thread(target=lambda m=m: results.__setitem__(m, generate(m, plan, prompt))) for m in args.models]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    for m in args.models:
        print(results.get(m, m + ": no result (see status.json)"))


if __name__ == "__main__":
    main()
