"""Every case-266 step that needs a browser, in one command (0 API, 0 CNY). Run from any directory:

    python evaluations/R02_20261117_static-v3/cases/case-266-T3/evaluation/preparation/run_browser_steps.py

Builds the preparation stages, tests the program checks, collects GT, writes release_candidate_01.json and runs GT with
the Judge cap at 0, so every Judge request is refused before it is sent. Needs Python with Playwright 1.62.0 and
Chromium 152. On Linux it uses evaluation_policy_cloud.json, elsewhere the round's own policy. It stops at the first
failed step and says which one; nothing is committed or pushed.
"""
import os
import subprocess
import sys
from pathlib import Path

PREP = Path(__file__).resolve().parent
CASE, ROOT = PREP.parents[1], PREP.parents[5]
RUNTIME = CASE / "evaluation/runtime"
RELEASE = RUNTIME / "release_candidate_01.json"
ENV = dict(os.environ, PYTHONUTF8="1")
if not sys.platform.startswith("linux"):
    ENV.setdefault("CASE266_POLICY", "round")


def step(title, *args):
    print("==", title, flush=True)
    done = subprocess.run([sys.executable, *map(str, args)], cwd=ROOT, env=ENV, capture_output=True, text=True, encoding="utf-8")
    print(done.stdout[-6000:], done.stderr[-3000:], flush=True)
    if done.returncode:
        raise SystemExit("STOPPED at: " + title)


if __name__ == "__main__":
    for stage in ("ab", "c", "d"):
        step("build_case " + stage, PREP / "build_case.py", stage)
    step("light plan", PREP / "build_light_plan.py", "--runtime", RUNTIME)
    step("program check tests", PREP / "test_program_proofs.py")
    step("GT acquisition", PREP / "collect_gt.py", "01")
    step("release", "-m", "scripts.eval_rules_generation.runtime.release", "--case", CASE, "--preparation", PREP, "--runtime", RUNTIME, "--out", RELEASE)
    step("GT preflight", PREP / "run_paid_evaluation.py", "--release", RELEASE, "--subject", "GT")
    step("GT run, Judge cap 0", PREP / "run_paid_evaluation.py", "--release", RELEASE, "--subject", "GT", "--execute")
    step("text sent to the Judge", "scripts/case_tools/evaluation_common/judge_notes.py", CASE / "evaluation/paid_runs/GT", CASE / "rules_drafts/manual_v1/eval_rules.json")
    print("ALL STEPS DONE")
