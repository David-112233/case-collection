"""Create one evaluation round: a folder under evaluations/ holding everything that round uses.

Each case gets a copy of its current input, GT and reviewed rules from cases/, plus preparation
authoring files and runtime configs from an earlier round (--from-round) with paths re-rooted to the
new round.  Nothing under cases/ or the source round is modified.  A round folder stays editable;
open a new round only when you want a separate comparison point.

Example (repository root):
  .\\.venv\\Scripts\\python.exe -B -m scripts.evaluation_rounds.make_round --id R02_20261110_rerun ^
      --from-round R01_20261020_48x8 --cases 004 009 ^
      --models deepseek-v4-pro-0813 qwen3.8-max ^
      --config-from evaluations/R01_20261020_48x8/cases/case-021-T5/evaluation/runtime ^
      --purpose "自动化流程优化后重新评测"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVALUATIONS = ROOT / "evaluations"
DEFAULT_PROMPT = ROOT / "scripts/model_output_generation/output_prompt_v2.txt"
POLICY = ROOT / "scripts/eval_rules_generation/preparation/evaluation_policy_v2.json"
RUNTIME_FILES = ("resolver_config.json", "judge_config.json", "runtime_config.json",
                 "dependency_plan.json", "judge_partition_plan.json")
SKIP_PREP = {"gt_reference_images"}
ROUND_ID = re.compile(r"^R\d{2}_\d{8}_[A-Za-z0-9-]+$")
COMMON_CONFIG_KEYS = {
    'runtime_config.json': {'contract_version', 'max_collection_attempts',
                           'api_collection_assistance', 'enable_api_identity_fallback'},
    'judge_config.json': {'contract_version', 'model', 'accepted_response_models', 'provider',
                         'temperature', 'timeout_seconds', 'max_attempts', 'max_output_tokens',
                         'max_images', 'max_request_characters', 'max_calls_per_run',
                         'parallel_evidence_workers', 'retry_transient_image_url_error',
                         'judge_protocol', 'transport_protocol'},
}


def round_config_template(name: str, source: dict) -> tuple[dict, list[str]]:
    """Only shared knobs may enter config/; targets, Gates and bindings stay per case."""
    allowed = COMMON_CONFIG_KEYS[name]
    result = {key: value for key, value in source.items() if key in allowed}
    if name == 'judge_config.json':
        result.update(enabled=False, status='PREPARING')
    return result, sorted(set(source) - allowed)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def case_dir(spec: str) -> Path:
    number = re.fullmatch(r"(?:case-)?(\d{1,3})(?:-T[1-6])?", spec)
    if not number:
        raise ValueError(f"cannot parse case: {spec}")
    matches = sorted((ROOT / "cases").glob(f"case-{int(number.group(1)):03d}-T[1-6]"))
    if len(matches) != 1:
        raise ValueError(f"case-{number.group(1)}: expected one directory, found {len(matches)}")
    return matches[0]


def manual_rules_path(prep: Path | None, case: Path) -> str:
    # Current case rules own the version. An older round's preparation must
    # never override that choice (even when its old path still exists).
    versions = sorted(case.glob("rules_drafts/manual_v*/eval_rules.json"),
                      key=lambda p: int(re.sub(r"\D", "", p.parent.name) or 0))
    if not versions:
        raise ValueError(f"{case.name}: no rules_drafts/manual_vN/eval_rules.json")
    latest = versions[-1]
    expected = read_json(latest).get("input_sha256")
    if expected and expected != sha(case / "input.json"):
        raise ValueError(f"{case.name}: latest rules refer to another input; review before building a round")
    return latest.relative_to(case).as_posix()


def rewrite(text: str, case_name: str, round_rel: str) -> str:
    """Re-root the path constants of a copied preparation script.

    Sources are cases/<case>/evaluation_preparation/<v>/ (old layout, depth 4) or
    evaluations/<round>/cases/<case>/evaluation/preparation/ (round layout, depth 6, already re-rooted).
    """
    text = re.sub(r"(Path\(__file__\)\.resolve\(\)\.parents)\[4\]", r"\1[6]", text)
    text = re.sub(r"\b((?:HERE|DIR)\.parents)\[3\]", r"\1[5]", text)
    # Another case's runtime directory was only ever used as the shared Judge/runtime template.
    runtime = r"evaluation(?:_runtime\w*|/runtime\w*)"
    text = re.sub(rf"\bC\.parent\s*/\s*(['\"])case-\d{{3}}-T\d/{runtime}\1", r"C.parents[1]/\1config\1", text)
    text = re.sub(rf"(?:evaluations/[^/'\"]+/)?cases/(?!{case_name}/)case-\d{{3}}-T\d/{runtime}", f"{round_rel}/config", text)
    text = re.sub(rf"(?:evaluations/[^/'\"]+/)?cases/{case_name}(?=['\"/])", f"{round_rel}/cases/{case_name}", text)
    text = re.sub(r"evaluation_runtime\w*|evaluation/runtime__\w+", "evaluation/runtime", text)
    return text


def leftovers(text: str) -> list[str]:
    """Path joins the rewrite could not re-root (prose mentions are ignored)."""
    hits = re.findall(r"[^\n]*(?:/\s*['\"](?:cases/|[^'\"\n]*evaluation_preparation/)|C\.parent\s*/"
                      r"|\.parents\[[34]\])[^\n]*", text)
    return [h.strip()[:160] for h in hits]


def snapshot_case(case: Path, target: Path, prep: Path | None, runtime: Path | None, round_rel: str) -> dict:
    manual = manual_rules_path(prep, case)
    target.mkdir(parents=True)
    current_input, current_gt, current_rules = sha(case / 'input.json'), sha(case / 'ground_truth.html'), sha(case / manual)
    freezes = [p.name for p in sorted(case.glob('FREEZE*.json'))
               if (read_json(p).get('input_sha256') == current_input
                   and read_json(p).get('ground_truth_sha256') == current_gt
                   and read_json(p).get('eval_rules_sha256') == current_rules)]
    files = ["input.json", "ground_truth.html", manual, *freezes]
    for name in files:
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(case / name, target / name)
    record = {"source_case": rel(case), "manual_rules_path": manual,
              "preparation_from": rel(prep) if prep else None, "runtime_from": rel(runtime) if runtime else None,
              "manual_fix_needed": [], "warnings": []}
    rules = read_json(target / manual)
    if not freezes:
        record['warnings'].append('current input/GT/rules have no matching freeze; semantic draft only')
    if prep:
        old_case = prep.parents[1]
        compatible = all((old_case / name).is_file() and sha(old_case / name) == sha(case / name)
                         for name in ('input.json', 'ground_truth.html', manual))
        if not compatible:
            record['warnings'].append('source version changed: old case preparation/runtime not copied; rebuild targets, bindings and plans')
            prep = runtime = None
            record['preparation_from'] = record['runtime_from'] = None
    if rules.get("input_sha256") and rules["input_sha256"] != sha(target / "input.json"):
        record["warnings"].append("reviewed rules refer to another input version")
    prep_out, runtime_out = target / "evaluation/preparation", target / "evaluation/runtime"
    prep_out.mkdir(parents=True)
    (runtime_out / "releases").mkdir(parents=True)
    (runtime_out / "runs").mkdir()
    (target / "outputs/_attempts").mkdir(parents=True)
    if prep:
        for source in sorted(prep.iterdir()):
            if source.name in SKIP_PREP or source.suffix == ".log":
                continue
            if source.is_dir():
                shutil.copytree(source, prep_out / source.name)
            elif source.suffix == ".py":
                text = rewrite(source.read_text(encoding="utf-8"), case.name, round_rel)
                (prep_out / source.name).write_text(text, encoding="utf-8", newline="")
                record["manual_fix_needed"] += [f"{source.name}: {h}" for h in leftovers(text)]
            else:
                shutil.copy2(source, prep_out / source.name)
    else:
        record["warnings"].append("no preparation source: author evaluation/preparation from scratch")
    if runtime:
        for name in RUNTIME_FILES:
            if (runtime / name).exists():
                shutil.copy2(runtime / name, runtime_out / name)
        if (runtime_out / "judge_config.json").exists():
            record["judge_model"] = read_json(runtime_out / "judge_config.json").get("model")
    return record


def git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


ROUND_MD = """# {id}

- 目的：{purpose}
- 创建：{created}（`make_round`，代码 `{commit}`）
- 范围：{n_cases} 个案例 × {n_models} 个模型
- 相对上一轮的改动：（填写）
- 状态：PREPARING

## 本轮步骤

1. 在每个 `cases/<case>/evaluation/preparation/` 重建准备产物（先处理 `round.json` 的 `manual_fix_needed`）。
2. 冻结发布包到 `cases/<case>/evaluation/runtime/releases/`，并在 `round.json` 的 `cases.<case>.release` 登记。
3. 生成：生成脚本加 `--round evaluations/{id}`，输出写入 `cases/<case>/outputs/`。
4. 评分：每次运行一个新目录 `cases/<case>/evaluation/runtime/runs/<model>_NN/`。
5. 汇总写入 `results/`。
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--id", required=True, help="R<两位序号>_<YYYYMMDD>_<简称>")
    parser.add_argument("--cases", nargs="+", required=True)
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--purpose", required=True)
    parser.add_argument("--from-round", help="earlier round whose evaluation/preparation and evaluation/runtime are copied")
    parser.add_argument("--config-from", type=Path, help="dir holding the round-wide judge/runtime templates (default: <from-round>/config)")
    parser.add_argument("--prompt", type=Path, default=DEFAULT_PROMPT)
    parser.add_argument("--outputs-from", help="earlier round whose outputs this round reuses (rules-only change)")
    args = parser.parse_args()

    if not ROUND_ID.match(args.id):
        raise SystemExit("round id must look like R03_20261110_rerun48")
    out = EVALUATIONS / args.id
    if out.exists():
        raise SystemExit(f"{rel(out)} already exists; edit it directly instead of recreating it")
    source_round = EVALUATIONS / args.from_round if args.from_round else None
    if source_round and not source_round.is_dir():
        raise SystemExit(f"no such round: {args.from_round}")
    config_from = ROOT / args.config_from if args.config_from else (source_round / "config" if source_round else None)
    if not config_from or not (config_from / "judge_config.json").exists():
        raise SystemExit("give --config-from (the source round has no config/judge_config.json)")
    cases = [case_dir(spec) for spec in dict.fromkeys(args.cases)]
    round_rel = rel(EVALUATIONS) + "/" + args.id

    (out / "config").mkdir(parents=True)
    shutil.copy2(POLICY, out / 'config/evaluation_policy.json')
    contract_path = ROOT / 'scripts/eval_rules_generation/preparation/output_contract_v2.json'
    shutil.copy2(contract_path, out / 'config/output_contract.json')
    omitted_config_fields = {}
    for name in ("judge_config.json", "runtime_config.json"):
        template, omitted = round_config_template(name, read_json(config_from / name))
        write_json(out / "config" / name, template)
        omitted_config_fields[name] = omitted
    (out / "generation").mkdir()
    shutil.copy2(args.prompt, out / "generation/prompt.txt")
    (out / "results").mkdir()

    records = {}
    for case in cases:
        source = source_round / "cases" / case.name / "evaluation" if source_round else None
        prep = source / "preparation" if source and (source / "preparation").is_dir() else None
        runtime = source / "runtime" if source and (source / "runtime").is_dir() else None
        records[case.name] = snapshot_case(case, out / "cases" / case.name, prep, runtime, round_rel)
        records[case.name]["release"] = None

    judge_models = sorted({r.get("judge_model") for r in records.values() if r.get("judge_model")})
    config_judge = read_json(out / "config/judge_config.json").get("model")
    created = datetime.now(timezone.utc).isoformat()
    commit = git_commit()
    manifest = {
        "contract_version": "evaluation-round/1.0", "id": args.id, "purpose": args.purpose,
        "created_at": created, "code_commit": commit, "status": "PREPARING",
        "scoring_policy": {"path": rel(out / 'config/evaluation_policy.json'), "source": rel(POLICY), "version": read_json(POLICY).get("scoring_policy", {}).get("version")},
        "output_contract": {"path": 'config/output_contract.json', "version": 'frontend-output/2.0', "runtime_status": 'PREPARATION_REQUIRED'},
        "prompt": {"path": "generation/prompt.txt", "source": rel(args.prompt)},
        "config": {"source": rel(config_from), "judge_model": config_judge,
                   "omitted_case_or_unclassified_fields": omitted_config_fields}, "from_round": args.from_round,
        "judge_models_in_copied_runtime": judge_models,
        "models": list(dict.fromkeys(args.models)), "outputs_from": args.outputs_from,
        "cases": records,
    }
    write_json(out / "round.json", manifest)
    (out / "ROUND.md").write_text(ROUND_MD.format(id=args.id, purpose=args.purpose, created=created[:10],
                                                  commit=(commit or "?")[:9], n_cases=len(cases),
                                                  n_models=len(manifest["models"])), encoding="utf-8")
    fixes = {c: r["manual_fix_needed"] for c, r in records.items() if r["manual_fix_needed"]}
    warnings = {c: r["warnings"] for c, r in records.items() if r["warnings"]}
    print(json.dumps({"round": round_rel, "cases": len(cases), "judge_models": judge_models,
                      "config_judge": config_judge, "manual_fix_needed": fixes, "warnings": warnings},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
