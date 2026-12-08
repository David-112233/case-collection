"""Bounded case237 runner; default is offline preflight, --execute opts in.

Adapted from the case-236 runner. Same runtime path as case221/case222 (fresh gates/binding/acquisition, program proofs,
Light Judge 1.2.2, per-FAIL severity) with one CostClient per subject run.
Budget: the R02 per-case allocation the user set on 2026-11-17 (20 CNY per case,
GT 4, each model 5.3); generation is accounted by its own ledgers.
Model outputs are admitted as existing files (DEC-030 subject identity); their
chronology and input hash are checked here against the generation status files.
The generation batch is generation/case-237_3models_non_thinking_20261208_01
(generate_batch.py). On the user's instruction ("开始构建eval_rules，并同步开始获取3个被测模型的输出")
it was dispatched while the rules were being drafted; the rules never enter the
generation prompt (the prompt is the input only), so the chronology is recorded,
not required to be "rules first".
Budget (user 2026-12-08, "调用费用上限设为20元"): all calls of this run, generation
included, stay under 20 CNY, so the Judge case cap is 20 minus the generation batch's
settled and held cost, read from its budget.json at every check.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from decimal import Decimal
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / "scripts/eval_rules_generation/runtime/evaluate.py").is_file())
sys.path.insert(0, str(ROOT))
from scripts.eval_rules_generation.runtime.common import read, write, sha, now
from scripts.eval_rules_generation.runtime.cost_control import CostClient, reservation
from scripts.eval_rules_generation.runtime.api_judge import BudgetExhausted
from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime.experiment import light_severity_v1_2_2 as severity
from scripts.eval_rules_generation.runtime.light_batching import load_plan

CASE = Path(__file__).resolve().parents[2]
RUNS = CASE / "evaluation/paid_runs"
SUBJECT_CAPS = {"GT": 4, "kimi-k3": 5.3, "deepseek-v4-pro-0813": 5.3, "qwen3.8-max": 5.3}
ACTIVE_SUBJECTS = tuple(SUBJECT_CAPS)
TOTAL_CAP = Decimal("20")                          # user 2026-12-08: generation and Judge together
GENERATION = CASE.parents[1] / "generation/case-237_3models_non_thinking_20261208_01"
GENERATION_BY_SUBJECT = {}
RULES_WRITTEN_UTC = "2026-12-08T08:53:22+00:00"   # commit of the Judge-visible check text (3dd455f); later only score caps changed
FROZEN_UTC = "2026-12-08"                          # user: "冻结，开始GT自测和评分"
CLARIFIED_UTC = None                               # no Judge-visible wording clarified so far
# Chronology: rules never enter the generation prompt; generation ran in parallel with drafting on the user's instruction.


def generation_cost():
    budget = read(GENERATION / "budget.json")
    return Decimal(budget["settled_cny"]) + Decimal(budget["held_unknown_cny"])


def case_cap():
    return float(TOTAL_CAP - generation_cost())


def budget_summary(directory=RUNS):
    subjects = {}
    for ledger in sorted(Path(directory).glob("*/api_budget.json")):
        run_name = ledger.parent.name
        subject = next((name for name in SUBJECT_CAPS
                        if run_name == name or re.fullmatch(re.escape(name) + r"_retry\d{2}", run_name)), None)
        if subject is None:
            raise ValueError("Unknown Judge ledger: " + str(ledger))
        state = read(ledger)
        if state.get("budget_cny") != SUBJECT_CAPS[subject]:
            raise ValueError("Subject ledger allocation changed: " + subject)
        attempts = state["attempts"]
        settled = sum(row.get("cost_cny", 0) for row in attempts)
        unknown = sum(row["reserved_cny"] for row in attempts
                      if row["status"] not in {"SETTLED", "NOT_SENT"})
        entry = subjects.setdefault(subject, {"cap_cny": SUBJECT_CAPS[subject], "settled_cny": 0,
                                              "unknown_reserved_cny": 0, "attempts": 0, "runs": []})
        entry["settled_cny"] += settled
        entry["unknown_reserved_cny"] += unknown
        entry["attempts"] += len(attempts)
        entry["runs"].append({"run": run_name, "attempts": len(attempts),
                              "settled_cny": settled, "unknown_reserved_cny": unknown})
    settled = sum(s["settled_cny"] for s in subjects.values())
    unknown = sum(s["unknown_reserved_cny"] for s in subjects.values())
    return {"subjects": subjects, "case_cap_cny": case_cap(), "total_cap_cny": float(TOTAL_CAP),
            "generation_cost_cny": float(generation_cost()), "settled_cny": settled,
            "unknown_reserved_cny": unknown, "occupied_cny": settled + unknown,
            "generation_cost_included": "subtracted from the case cap (total cap covers generation and Judge)",
            "cost_basis": "Provider usage times repository local prices; not invoice. Unknown holds remain occupied."}


class SubjectCostClient(CostClient):
    """One subject ledger, all its verdict/retry/severity requests."""
    def __init__(self, config, ledger, *, subject_id, verifier, directory=RUNS, transport=None, run_name=None,
                 unknown_baseline=0):
        if subject_id not in ACTIVE_SUBJECTS:
            raise ValueError("Unapproved subject allocation")
        self.allocation_subject = subject_id
        self.stage = "initialization"
        self.verifier = verifier
        self.directory = Path(directory)
        self.unknown_baseline = Decimal(str(unknown_baseline))
        run_name = run_name or subject_id
        expected = self.directory / run_name / "api_budget.json"
        if Path(ledger).resolve() != expected.resolve():
            raise ValueError("Subject ledger must use its unique case location")
        effective = {**config, "enabled": True, "budget_cny": SUBJECT_CAPS[subject_id]}
        super().__init__(effective, ledger, transport=transport)

    @property
    def subject_id(self):
        return self.allocation_subject

    @subject_id.setter
    def subject_id(self, value):
        if value != self.allocation_subject:
            raise ValueError("Runtime subject differs from its fixed budget allocation")

    def _request(self, prompt, images, max_output_tokens, send, **kwargs):
        self.verifier()
        summary = budget_summary(self.directory)
        output_limit = min(max_output_tokens or self.config["max_output_tokens"], self.config["max_output_tokens"])
        amount = reservation(kwargs.get("reservation_text") or prompt, images,
                             {**self.config, "max_output_tokens": output_limit})
        subject = summary["subjects"].get(self.allocation_subject, {})
        occupied = subject.get("settled_cny", 0) + subject.get("unknown_reserved_cny", 0)
        if (Decimal(str(summary["unknown_reserved_cny"])) > self.unknown_baseline
                or occupied + amount >= SUBJECT_CAPS[self.allocation_subject]
                or summary["occupied_cny"] + amount >= case_cap()):
            self.halted = True
            raise BudgetExhausted()
        before = len(self.state["attempts"])
        try:
            return super()._request(prompt, images, max_output_tokens, send, **kwargs)
        finally:
            for attempt in self.state["attempts"][before:]:
                attempt.update(subject=self.allocation_subject, stage=self.stage)
            self.save()
            write(self.directory / "judge_budget_summary.json", budget_summary(self.directory))


def subject_output(subject):
    """Check generation chronology and input identity, then return the output path."""
    from datetime import datetime
    generation = GENERATION_BY_SUBJECT.get(subject, GENERATION)
    if generation is None:
        raise ValueError("No case-237 generation batch yet: only the GT subject can run")
    status = read(generation / subject / "status.json")
    if status.get("status") != "COMPLETE" or status.get("model") != subject or status.get("response_model") != subject:
        raise ValueError("Generation not complete or model identity mismatch: " + subject)
    request = read(generation / subject / "request.json")
    if request["input"]["sha256"] != sha(CASE / "input.json"):
        raise ValueError("Generation input differs from case input")
    prompt = (generation / "prompt.txt").read_text(encoding="utf-8")
    if "eval_rules" in prompt or "mandatory_evidence" in prompt:
        raise ValueError("Generation prompt mentions the rules")
    datetime.fromisoformat(status["started_at"])
    output = (ROOT / status["output"]["path"]).resolve()
    if sha(output) != status["output"]["sha256"]:
        raise ValueError("Output changed after generation")
    return output, {"generation_status": str((generation / subject / "status.json").relative_to(ROOT)),
                    "generation_started_at": status["started_at"], "generation_finished_at": status["finished_at"],
                    "rules_written_at": RULES_WRITTEN_UTC, "judge_wording_clarified_at": CLARIFIED_UTC,
                    "chronology_note": "generation dispatched in parallel with rule drafting on the user's instruction; rules not in prompt; frozen after generation",
                    "input_sha256": request["input"]["sha256"], "output_sha256": status["output"]["sha256"]}


def preflight(release_path, subject):
    from scripts.eval_rules_generation.runtime import release as releases
    from scripts.eval_rules_generation.runtime import evaluate
    import inspect
    if "cost_client_factory" not in inspect.signature(evaluate.run).parameters:
        raise ValueError("Runtime requires explicit cost_client_factory support")
    release = releases.validate(release_path)
    if (ROOT / release["paths"]["case"]).resolve() != CASE.resolve() or release["case_id"] != "case-237":
        raise ValueError("Release must belong to this round and case")
    runtime = ROOT / release["paths"]["runtime"]
    preparation = ROOT / release["paths"]["preparation"]
    config = read(runtime / "judge_config.json")
    if config.get("judge_protocol") != light.PROTOCOL or config.get("transport_protocol") != light.PROTOCOL:
        raise ValueError("This runner requires Light Judge 1.2.2")
    if config.get("model") != "qwen3.8-max" or config.get("accepted_response_models") != ["qwen3.8-max"]:
        raise ValueError("All subjects must use the same configured Judge")
    if config.get("credential_profile") != "legacy":
        raise ValueError("Judge requires explicit legacy profile (scripts/.env)")
    if config.get("enabled") is not True:
        raise ValueError("Freeze an enabled Judge config before execution")
    load_plan(config)
    light.load_measurement_plan(config, read(preparation / "acquisition_plan.json"))
    if read(runtime / "judge_partition_plan.json") != config.get("partition_plan"):
        raise ValueError("Runtime partition differs from Judge config")
    provenance = None
    if subject != "GT":
        _, provenance = subject_output(subject)
    summary = budget_summary()
    if summary["occupied_cny"] >= case_cap():
        raise ValueError("Case budget exhausted")
    return {"status": "PREFLIGHT_VALID", "external_api_calls": 0, "subject": subject,
            "subject_cap_cny": SUBJECT_CAPS[subject], "case_cap_cny": case_cap(),
            "release_sha256": sha(release_path), "prompt_sha256": light.PROMPT_SHA256,
            "severity_prompt_sha256": severity.PROMPT_SHA256, "budget": summary,
            "subject_provenance": provenance, "unknown_baseline_cny": summary["unknown_reserved_cny"]}


def select_run_directory(subject, directory=RUNS):
    directory = Path(directory)
    if not (directory / subject).exists():
        return directory / subject
    indices = [int(p.name.rsplit("retry", 1)[1]) for p in directory.glob(subject + "_retry*")
               if p.is_dir() and re.fullmatch(re.escape(subject) + r"_retry\d{2}", p.name)]
    return directory / (subject + "_retry" + str(max(indices, default=1) + 1).zfill(2))


def run(release_path, subject, *, execute=False):
    check = preflight(release_path, subject)
    out = select_run_directory(subject)
    check.update(run_directory=str(out))
    if not execute:
        return check
    from scripts.eval_rules_generation.runtime import evaluate, release as releases
    RUNS.mkdir(parents=True, exist_ok=True)
    lock_path = RUNS / ".judge_execution.lock"
    handle = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        def verify():
            if sha(release_path) != check["release_sha256"]:
                raise ValueError("Release changed during execution")
            releases.validate(release_path)
        clients = []

        def factory(config, ledger):
            client = SubjectCostClient(config, ledger, subject_id=subject, verifier=verify, run_name=out.name,
                                       unknown_baseline=check["unknown_baseline_cny"])
            clients.append(client)
            return client
        write(RUNS / (out.name + "_preflight.json"), check)
        # Case-local content zoom (light_content_zoom.py): active only when the frozen Judge config opts in.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import light_content_zoom
        light_content_zoom.install(read(ROOT / read(release_path)["paths"]["runtime"] / "judge_config.json"))
        if subject == "GT":
            result = evaluate.run(release_path, out, cost_client_factory=factory)
        else:
            output, _ = subject_output(subject)
            result = evaluate.run(release_path, out, existing_output=output, model_id=subject,
                                  cost_client_factory=factory)
        if len(clients) != 1:
            raise ValueError("Runtime did not use exactly one subject CostClient")
        summary = budget_summary()
        write(RUNS / "judge_budget_summary.json", {**summary, "updated_at": now()})
        compact = {key: result.get(key) for key in ("publication_status", "formal_score", "runtime_error")}
        return {"subject": subject, "run_directory": str(out), "result": compact, "budget": summary}
    finally:
        os.close(handle)
        lock_path.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, required=True)
    parser.add_argument("--subject", choices=list(ACTIVE_SUBJECTS), required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    result = run(args.release, args.subject, execute=args.execute)
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(1 if result.get("result", {}).get("runtime_error") else 0)
