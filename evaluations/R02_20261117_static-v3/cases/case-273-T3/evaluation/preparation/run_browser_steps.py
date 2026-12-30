"""Case-273: every step that needs a browser, in one command. Calls no API and costs nothing.

    python evaluations/R02_20261117_static-v3/cases/case-273-T3/evaluation/preparation/run_browser_steps.py

Run it from the repository, on a machine where Playwright 1.62.0 and its Chromium are already installed; it installs
nothing. Steps, in order, each stopping the run when it fails (start again at a step with --from <name>):
  offline  checks without a browser (test_offline.py)
  tests    the changed-page tests with real clicks (test_program_proofs.py, 28 pages, about 12 minutes)
  prepare  environment check, target binding, acquisition plan, one local capture of GT (gt_local_01)
  release  Judge plan and runtime/release_candidate_01.json
  gt       the GT run: gates, all page and enlarged screenshots, program verdicts. The Judge cap of GT is 0, so every
           request is refused before it is sent
  texts    the condition texts that would be sent equal the frozen rules (judge_notes.py)
  images   every state of every prepared request comes with a whole page picture, none with a mere strip of it
Screenshots afterwards: evaluation/paid_runs/GT (collection-01: page screenshots per state; detail-*.png: enlarged
chests). Next: the conditions left UNRESOLVED there are judged by the agent from these pictures (agent_judge_gt/).
The environment policy follows the machine: the cloud copy in the cloud container, the round's own one elsewhere.
"""
import argparse
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE = HERE.parents[1]
ROOT = HERE.parents[5]
RUNTIME, RUNS = CASE / "evaluation/runtime", CASE / "evaluation/paid_runs"
RELEASE = RUNTIME / "release_candidate_01.json"
CLOUD = json.loads((HERE / "evaluation_policy_cloud.json").read_text(encoding="utf-8"))["environment"]["host_platform"]


def python(*args):
    env = dict(os.environ)
    if platform.platform() != CLOUD:
        env["CASE273_POLICY"] = "round"
    print("+", " ".join(str(a) for a in args), flush=True)
    subprocess.run([sys.executable, *map(str, args)], cwd=ROOT, env=env, check=True)


def fresh(path):
    if path.exists():
        raise SystemExit("already there, not overwritten: " + str(path.relative_to(ROOT)))


def prepare():
    fresh(HERE / "gt_local_01")
    for stage in ("ab", "c", "d"):
        python(HERE / "build_case.py", stage)
    for name, key in (("environment_check.json", "status"), ("target_binding_check.json", "status")):
        status = json.loads((HERE / name).read_text(encoding="utf-8")).get(key)
        if status != "PASS":
            raise SystemExit(name + ": " + str(status))
    python(HERE / "collect_gt.py")


def release():
    fresh(RELEASE)
    python(HERE / "build_light_plan.py", "--runtime", RUNTIME)
    python("-B", "-m", "scripts.eval_rules_generation.runtime.release", "--case", CASE, "--preparation", HERE, "--runtime", RUNTIME, "--out", RELEASE)


def gt():
    fresh(RUNS / "GT")
    python(HERE / "run_paid_evaluation.py", "--release", RELEASE, "--subject", "GT", "--execute")
    if json.loads((RUNS / "GT/api_budget.json").read_text(encoding="utf-8"))["attempts"]:
        raise SystemExit("the GT run must not send any request")


def images():
    """The first GT run cut the interaction pictures to the page body, which is 0 px high in GT (light_content_zoom.py)."""
    small, requests = [], sorted((RUNS / "GT/judge").glob("*/request.json"))
    for path in requests:
        request = json.loads(path.read_text(encoding="utf-8"))
        by_id = {a["asset_id"]: a for a in request["assets"]}
        for sample in request["samples"]:
            whole = [a for a in (by_id[i] for i in sample["asset_ids"]) if a["kind"] in ("viewport", "document_context") and a["height"] >= 600]
            if not whole:
                small.append(path.parent.name + " " + ",".join(sample["state_templates"]))
    print(json.dumps({"requests": len(requests), "states_without_a_whole_picture": small}))
    if small or not requests:
        raise SystemExit("a request lacks a whole page picture")


STEPS = {
    "offline": lambda: python(HERE / "test_offline.py"),
    "tests": lambda: python(HERE / "test_program_proofs.py"),
    "prepare": prepare, "release": release, "gt": gt,
    "texts": lambda: python("scripts/case_tools/evaluation_common/judge_notes.py", RUNS / "GT", CASE / "rules_drafts/manual_v1/eval_rules.json"),
    "images": images,
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="first", choices=list(STEPS), default="offline")
    first = parser.parse_args().first
    for name in list(STEPS)[list(STEPS).index(first):]:
        print("==", name, flush=True)
        STEPS[name]()
    print("done; screenshots in", (RUNS / "GT").relative_to(ROOT))
