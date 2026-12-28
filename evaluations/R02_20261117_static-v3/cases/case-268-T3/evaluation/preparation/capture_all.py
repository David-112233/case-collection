"""One command for everything of case-268 that needs a browser, up to the GT self-check. No API, 0 CNY.

    python evaluations/R02_20261117_static-v3/cases/case-268-T3/evaluation/preparation/capture_all.py [--round]

Needs Playwright 1.62.0 with its Chromium and network access (web font). --round: run on the round's own machine
(round policy instead of the cloud policy). Steps, stopping at the first failure:
1. rebuild the preparation (build_case.py ab, c, d; build_light_plan.py), because the environment is part of it;
2. program-check tests: GT and 13 broken pages, in two parts, then merged;
3. a fresh release_candidate_01.json;
4. the GT run: captures, gates and program verdicts; every Judge request is refused before it is sent (cap 0);
5. the text that would reach the Judge compared with the rules.
Afterwards the agent looks at paid_runs/GT and runs agent_judge_gt/gt_self_check.py. Refuses to start when paid_runs/GT
exists. About ten minutes on four cores.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

PREP = Path(__file__).resolve().parent
EVAL, CASE, ROOT = PREP.parent, PREP.parents[1], PREP.parents[5]
RUN, RELEASE = EVAL / "paid_runs/GT", EVAL / "runtime/release_candidate_01.json"


def step(title, *arguments):
    print("==", title, flush=True)
    done = subprocess.run([sys.executable, *map(str, arguments)], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    print(done.stdout[-3000:], flush=True)
    if done.returncode:
        sys.exit("Stopped at: " + title)
    return done.stdout


if RUN.exists():
    sys.exit("paid_runs/GT exists already: nothing to do")
os.environ["PYTHONIOENCODING"] = "utf-8"
if "--round" in sys.argv:
    os.environ["CASE268_POLICY"] = "round"
for stage in ("ab", "c", "d"):
    step("preparation " + stage, PREP / "build_case.py", stage)
shutil.rmtree(PREP / "light_plan", ignore_errors=True)          # generated below from the rebuilt plan
step("light plan", PREP / "build_light_plan.py", "--runtime", EVAL / "runtime")
for part in ("0/2", "1/2"):
    step("tests " + part, PREP / "test_program_proofs.py", part)
step("tests merged", PREP / "test_program_proofs.py", "merge")
RELEASE.unlink(missing_ok=True)                                 # no run used it: paid_runs/GT does not exist
step("release", "-m", "scripts.eval_rules_generation.runtime.release", "--case", CASE, "--preparation", PREP, "--runtime", EVAL / "runtime", "--out", RELEASE)
step("GT run", PREP / "run_paid_evaluation.py", "--release", RELEASE, "--subject", "GT", "--execute")
step("Judge text", ROOT / "scripts/case_tools/evaluation_common/judge_notes.py", RUN, CASE / "rules_drafts/manual_v1/eval_rules.json")
rows = json.loads((RUN / "evidence_verdicts.json").read_text(encoding="utf-8"))
print("conditions", len(rows), {v: sum(r["verdict"] == v for r in rows) for v in sorted({r["verdict"] for r in rows})})
