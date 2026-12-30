"""One command for every case-270 step that opens a browser, up to the GT run. No API request, no model output.

    python evaluations/R02_20261117_static-v3/cases/case-270-T3/evaluation/preparation/capture_gt.py [--policy round] [--only STEP ...]

It needs a computer where Playwright 1.62.0 with Chromium 152 is already installed; it installs nothing. On the round's
own machine add `--policy round`, so the round policy is used instead of the cloud one. Steps, in this order:
  build     declarations, environment check, GT binding, capture plan, Judge plan
  tests     program checks on GT and the changed pages (test_program_proofs.py), must all match
  captures  local GT captures (gt_local_NN, always a new directory)
  release   runtime/release_candidate_01.json (rebuilt; no browser)
  gt        paid_runs/GT: gates, captures, 3x images, program verdicts; Judge cap 0, every request refused before sending
  text      the text the Judge would get equals the rules (judge_notes.py; no browser)
Afterwards the conditions the program leaves open are judged by the agent in evaluation/agent_judge_gt/.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

PREP = Path(__file__).resolve().parent
CASE = PREP.parents[1]
ROOT = Path(__file__).resolve().parents[6]
RT, RUN = CASE / "evaluation/runtime", CASE / "evaluation/paid_runs"
RELEASE = RT / "release_candidate_01.json"
STEPS = ("build", "tests", "captures", "release", "gt", "text")


def call(*args):
    print("+", *[str(a) for a in args], flush=True)
    subprocess.run([sys.executable, "-B", *map(str, args)], cwd=ROOT, check=True)


def build():
    call(PREP / "build_case.py", "ab"); call(PREP / "build_case.py", "c"); call(PREP / "build_case.py", "d")
    shutil.rmtree(PREP / "light_plan", ignore_errors=True)          # generated; the builder refuses to overwrite a differing one
    call(PREP / "build_light_plan.py", "--runtime", RT)


def tests():
    call(PREP / "test_program_proofs.py")


def captures():
    number = max([int(p.name.rsplit("_", 1)[1]) for p in PREP.glob("gt_local_[0-9][0-9]")], default=0) + 1
    call(PREP / "collect_gt.py", "%02d" % number)


def release():
    RELEASE.unlink(missing_ok=True)
    call("-m", "scripts.eval_rules_generation.runtime.release", "--case", CASE, "--preparation", PREP, "--runtime", RT, "--out", RELEASE)


def gt():
    if (RUN / "GT").exists():
        raise SystemExit("paid_runs/GT exists already; look at it and move it away before a new run")
    call(PREP / "run_paid_evaluation.py", "--release", RELEASE, "--subject", "GT", "--execute")


def text():
    call(ROOT / "scripts/case_tools/evaluation_common/judge_notes.py", RUN / "GT", CASE / "rules_drafts/manual_v1/eval_rules.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--policy", choices=("cloud", "round"), default="cloud")
    parser.add_argument("--only", nargs="+", choices=STEPS)
    options = parser.parse_args()
    if options.policy == "round":
        os.environ["CASE270_POLICY"] = "round"
    for step in STEPS:
        if not options.only or step in options.only:
            globals()[step]()
