"""Every case-267 step that needs a browser, in one command: 0 API requests, 0 CNY.

    python evaluations/R02_20261117_static-v3/cases/case-267-T2/evaluation/preparation/run_browser_steps.py

Order: variant tests, build ab/c/d, light plan, release candidate, GT run (Judge cap 0, its transport refuses to send).
Stops at the first failure. Installs nothing: Playwright 1.62.0 and its Chromium must already be there. The agent may not
start or install a browser from a shell in the cloud, so this is run where the user allows it. Windows uses the round
policy unchanged (the round's own machine); any other system writes its real platform and Chromium version into
evaluation_policy_cloud.json, the only two fields that change.
It judges nothing: afterwards look at the pictures and run agent_judge_gt/gt_self_check.py.
  --plan        prints the steps, needs no browser and changes nothing
  --skip-tests  leaves out the variant tests (58 pages, several minutes)
"""
import json
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

PREP = Path(__file__).resolve().parent
CASE, EVAL, ROOT = PREP.parents[1], PREP.parent, PREP.parents[5]
RUNTIME, RELEASE, PARTS = EVAL / "runtime", EVAL / "runtime/release_candidate_01.json", 2


def steps():
    py, build = [sys.executable], str(PREP / "build_case.py")
    return [("build " + s, py + [build, s]) for s in ("ab", "c", "d")] + [
        ("light plan", py + [str(PREP / "build_light_plan.py"), "--runtime", str(RUNTIME)]),
        ("release", py + ["-m", "scripts.eval_rules_generation.runtime.release", "--case", str(CASE), "--preparation", str(PREP), "--runtime", str(RUNTIME), "--out", str(RELEASE)]),
        ("GT run, Judge cap 0", py + [str(PREP / "run_paid_evaluation.py"), "--release", str(RELEASE), "--subject", "GT", "--execute"])]


def variant_tests(env):
    for i in range(1, PARTS + 1):
        Path(tempfile.gettempdir(), "c267_part_%d.json" % i).unlink(missing_ok=True)
    parts = [subprocess.Popen([sys.executable, str(PREP / "test_program_proofs.py"), "--part=%d/%d" % (i, PARTS)], cwd=ROOT, env=env) for i in range(1, PARTS + 1)]
    if any([p.wait() for p in parts]):
        sys.exit("variant tests: not every page gave the expected result (see the lines marked MISMATCH)")


def record_environment():
    from playwright.sync_api import sync_playwright
    path = PREP / "evaluation_policy_cloud.json"
    policy = json.loads(path.read_text(encoding="utf-8"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=policy["environment"]["browser_channel"], headless=True)
        policy["environment"].update(host_platform=platform.platform(), browser_version=browser.version)
        browser.close()
    path.write_text(json.dumps(policy, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    for needed in ("ground_truth.html", "input.json", "rules_drafts/manual_v1/eval_rules.json"):
        assert (CASE / needed).is_file(), needed
    if "--plan" in sys.argv:
        print("variant tests:", PARTS, "parts at the same time")
        for name, command in steps():
            print(name + ":", " ".join(command[1:]).replace(str(ROOT) + os.sep, ""))
        return
    if (EVAL / "paid_runs/GT").exists() or (PREP / "light_plan").exists():
        sys.exit("a run is already here (paid_runs/GT or preparation/light_plan); put it away first, this command replaces nothing")
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    if platform.system() == "Windows":
        env["CASE267_POLICY"] = "round"
    else:
        record_environment()
    if "--skip-tests" not in sys.argv:
        variant_tests(env)
    for name, command in steps():
        print("==", name, flush=True)
        subprocess.run(command, cwd=ROOT, env=env, check=True)
    print("done, 0 API requests. Next: look at the pictures under", EVAL / "paid_runs/GT", "and run agent_judge_gt/gt_self_check.py")


if __name__ == "__main__":
    main()
