"""Bounded case267 runner; default is offline preflight, --execute opts in.

Same runner as the other R02 cases (runtime path: fresh gates/binding/acquisition, program proofs, Light Judge 1.2.2, inline per-FAIL
severity) with one CostClient per subject run. Differences:
- GT never reaches the Judge API (user 2026-12-27: "GT自检不需要调用接口，而是直接由你来评分即可"): its cap is 0 and every
  request is refused before dispatch, so the run gives the gates, captures and program verdicts and leaves the other
  conditions UNRESOLVED for the agent (evaluation/agent_judge_gt/).
- Each output's Judge run is capped at 3 CNY (user 2026-12-22: "每份输出评测额度3元，不是生成额度"); no total cap.
- Unknown holds use cost_control.held_reserved_cny (EVALUATION_FILE_MAP section 7).
- No generation batch yet (user 2026-12-27: "进行到获取被测模型输出时停止，我暂时没有额度进行这一步"); set GENERATION
  when there is one. Model subjects are refused until then.
Every Chromium launch in this process carries the SwiftShader flags (swiftshader_launch.py).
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
from scripts.eval_rules_generation.runtime.cost_control import CostClient, held_reserved_cny, reservation
from scripts.eval_rules_generation.runtime.api_judge import BudgetExhausted
from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime.experiment import light_severity_v1_2_2 as severity
from scripts.eval_rules_generation.runtime.light_batching import load_plan

CASE = Path(__file__).resolve().parents[2]
RUNS = CASE / "evaluation/paid_runs"
SUBJECT_CAPS = {"GT": 0, "kimi-k3": 3, "deepseek-v4-pro-0813": 3, "qwen3.8-max": 3}
EARLIER_CAPS = {}
ACTIVE_SUBJECTS = tuple(SUBJECT_CAPS)
TOTAL_CAP = None   # user 2026-12-22 08:55Z: "现在开始没有总额，只有GT自测和单份输出评测花费" (the earlier 20 CNY total no longer applies)
# Supplementary runs (user 08:58Z: "不要整份重跑，只跑还没有判完的条件"): --evidence-file lists the conditions
# the earlier run of that subject never got a Judge answer for; every other condition is left out of the API run.
GENERATION = None   # no quota for generation yet (user 2026-12-27)
GENERATION_BY_SUBJECT = {}
RULES_WRITTEN_UTC = "2026-12-28T03:44:45+00:00"   # freeze commit 8a45bea5 (rules manual_v1 frozen by the user's words)
CLARIFIED_UTC = None                               # no Judge-visible wording clarified so far
# Chronology: rules never enter the generation prompt; the check below requires generation dispatch after the rules were written.


def generation_cost():
    """Every ledger under the shared cap except this case's Judge runs: all generation batches since
    2026-12-08 (this case's included) and the other cases' Judge runs."""
    rounds = CASE.parents[1]
    total = Decimal(0)
    for path in sorted((rounds / "generation").glob("*/budget.json")):
        if path.parent.name.startswith("case-230_"):
            continue
        budget = read(path)
        total += sum((Decimal(str(a.get("cost_cny", "0"))) for a in budget["attempts"]), Decimal(0))
        total += sum((Decimal(str(a["reservation_cny"])) for a in budget["attempts"] if a["status"] == "SENT"), Decimal(0))
    for path in sorted((rounds / "cases").glob("*/evaluation/paid_runs/judge_budget_summary.json")):
        if "case-230" in path.as_posix() or path.resolve().is_relative_to(CASE.resolve()):
            continue
        summary = read(path)
        total += Decimal(str(summary["settled_cny"])) + Decimal(str(summary["unknown_reserved_cny"]))
    return total


def case_cap():
    return None if TOTAL_CAP is None else float(TOTAL_CAP - generation_cost())


def budget_summary(directory=RUNS):
    subjects = {}
    for ledger in sorted(Path(directory).glob("*/api_budget.json")):
        run_name = ledger.parent.name
        subject = next((name for name in SUBJECT_CAPS
                        if run_name == name or re.fullmatch(re.escape(name) + r"_retry\d{2}", run_name)), None)
        if subject is None:
            raise ValueError("Unknown Judge ledger: " + str(ledger))
        state = read(ledger)
        if state.get("budget_cny") != SUBJECT_CAPS[subject] and state.get("budget_cny") not in EARLIER_CAPS.get(subject, set()):
            raise ValueError("Subject ledger allocation changed: " + subject)
        attempts = state["attempts"]
        settled = sum(row.get("cost_cny", 0) for row in attempts)
        unknown = held_reserved_cny(attempts)
        entry = subjects.setdefault(subject, {"cap_cny": SUBJECT_CAPS[subject], "settled_cny": 0,
                                              "unknown_reserved_cny": 0, "attempts": 0, "runs": []})
        entry["settled_cny"] += settled
        entry["unknown_reserved_cny"] += unknown
        entry["attempts"] += len(attempts)
        entry["runs"].append({"run": run_name, "attempts": len(attempts),
                              "settled_cny": settled, "unknown_reserved_cny": unknown})
    settled = sum(s["settled_cny"] for s in subjects.values())
    unknown = sum(s["unknown_reserved_cny"] for s in subjects.values())
    return {"subjects": subjects, "case_cap_cny": case_cap(), "total_cap_cny": None if TOTAL_CAP is None else float(TOTAL_CAP),
            "generation_cost_cny": float(generation_cost()), "settled_cny": settled,
            "unknown_reserved_cny": unknown, "occupied_cny": settled + unknown,
            "generation_cost_included": "reported only; the shared total cap was removed by the user at 08:55Z (per-subject caps remain)",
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
        if self.allocation_subject == "GT":
            self.halted = True   # agent-judged self-check: nothing is ever dispatched
            raise BudgetExhausted()
        self.verifier()
        summary = budget_summary(self.directory)
        output_limit = min(max_output_tokens or self.config["max_output_tokens"], self.config["max_output_tokens"])
        amount = reservation(kwargs.get("reservation_text") or prompt, images,
                             {**self.config, "max_output_tokens": output_limit})
        subject = summary["subjects"].get(self.allocation_subject, {})
        occupied = subject.get("settled_cny", 0) + subject.get("unknown_reserved_cny", 0)
        if (Decimal(str(summary["unknown_reserved_cny"])) > self.unknown_baseline
                or occupied + amount >= SUBJECT_CAPS[self.allocation_subject]
                or (case_cap() is not None and summary["occupied_cny"] + amount >= case_cap())):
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


def no_api(*args, **kwargs):
    """GT self-check never reaches the endpoint, even if the zero cap were changed by mistake."""
    raise RuntimeError("GT self-check must not call the Judge API")


def subject_output(subject):
    """Check generation chronology and input identity, then return the output path."""
    from datetime import datetime
    generation = GENERATION_BY_SUBJECT.get(subject, GENERATION)
    if generation is None:
        raise ValueError("No case-267 generation batch yet: only the GT subject can run")
    status = read(generation / subject / "status.json")
    if status.get("status") != "COMPLETE" or status.get("model") != subject or status.get("response_model") != subject:
        raise ValueError("Generation not complete or model identity mismatch: " + subject)
    request = read(generation / subject / "request.json")
    if request["input"]["sha256"] != sha(CASE / "input.json"):
        raise ValueError("Generation input differs from case input")
    if datetime.fromisoformat(status["started_at"]) <= datetime.fromisoformat(RULES_WRITTEN_UTC):
        raise ValueError("Generation dispatched before rules were written")
    output = (ROOT / status["output"]["path"]).resolve()
    if sha(output) != status["output"]["sha256"]:
        raise ValueError("Output changed after generation")
    return output, {"generation_status": str((generation / subject / "status.json").relative_to(ROOT)),
                    "generation_started_at": status["started_at"], "generation_finished_at": status["finished_at"],
                    "rules_written_at": RULES_WRITTEN_UTC, "judge_wording_clarified_at": CLARIFIED_UTC,
                    "chronology_note": "rules written before dispatch; rules not in prompt",
                    "input_sha256": request["input"]["sha256"], "output_sha256": status["output"]["sha256"]}


def preflight(release_path, subject):
    from scripts.eval_rules_generation.runtime import release as releases
    from scripts.eval_rules_generation.runtime import evaluate
    import inspect
    if "cost_client_factory" not in inspect.signature(evaluate.run).parameters:
        raise ValueError("Runtime requires explicit cost_client_factory support")
    release = releases.validate(release_path)
    if (ROOT / release["paths"]["case"]).resolve() != CASE.resolve() or release["case_id"] != "case-267":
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
    if case_cap() is not None and summary["occupied_cny"] >= case_cap():
        raise ValueError("Case budget exhausted")
    occupied = summary["subjects"].get(subject, {})
    if subject != "GT" and occupied.get("settled_cny", 0) + occupied.get("unknown_reserved_cny", 0) >= SUBJECT_CAPS[subject]:
        raise ValueError("Subject budget exhausted")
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


def load_evidence_subset(path, subject):
    """Conditions of an earlier run of this subject that never got a Judge answer (budget halt or batch never sent)."""
    if path is None:
        return None
    data = read(path)
    if data.get("subject") != subject or data.get("case_id") != "case-267":
        raise ValueError("Evidence subset belongs to another subject or case")
    ids = data["evidence_ids"]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Empty or duplicate evidence subset")
    return set(ids)


def restrict_light_judge(subset):
    """Keep only the listed conditions in the API Judge request set; batches stay the frozen plan's batches."""
    original = light.prepare

    def prepare(plan, packet, rows, packet_dir, config, max_evidence=None):
        tasks, groups = original(plan, packet, rows, packet_dir, config, max_evidence)
        groups = [g for g in groups if g["envelope"]["evidence_id"] in subset]
        tasks = [t for g in groups for t in g["tasks"]]
        missing = subset - {g["envelope"]["evidence_id"] for g in groups}
        if missing:
            raise ValueError("Subset conditions are not Judge requests: " + ", ".join(sorted(missing)))
        return tasks, groups
    light.prepare = prepare


def run(release_path, subject, *, execute=False, evidence_file=None):
    check = preflight(release_path, subject)
    subset = load_evidence_subset(evidence_file, subject)
    out = select_run_directory(subject)
    check.update(run_directory=str(out))
    if subset is not None:
        check.update(evidence_subset=str(evidence_file), evidence_subset_sha256=sha(evidence_file),
                     evidence_subset_count=len(subset))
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
                                       unknown_baseline=check["unknown_baseline_cny"],
                                       transport=no_api if subject == "GT" else None)
            clients.append(client)
            return client
        write(RUNS / (out.name + "_preflight.json"), check)
        # Case-local enlarged views (judge_images.py): active only when the frozen Judge config opts in.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        sys.path.insert(0, str(ROOT / "scripts/case_tools/evaluation_common"))
        import swiftshader_launch
        swiftshader_launch.install()
        import case_actions
        case_actions.install()
        import judge_images
        subject_html = CASE / "ground_truth.html" if subject == "GT" else subject_output(subject)[0]
        judge_config = read(ROOT / read(release_path)["paths"]["runtime"] / "judge_config.json")
        judge_images.install(judge_config, subject_html)
        import judge_notes
        judge_notes.install(judge_config)   # the rules' notes go to the Judge with the condition text
        if subset is not None:
            restrict_light_judge(subset)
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
    parser.add_argument("--evidence-file", type=Path, default=None)
    args = parser.parse_args()
    result = run(args.release, args.subject, execute=args.execute, evidence_file=args.evidence_file)
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(1 if result.get("result", {}).get("runtime_error") else 0)
