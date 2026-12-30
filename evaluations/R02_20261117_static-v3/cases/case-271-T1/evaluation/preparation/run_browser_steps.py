"""Every case-271 step that needs Chromium, in one command: 0 API requests, 0 CNY.

    python evaluations/R02_20261117_static-v3/cases/case-271-T1/evaluation/preparation/run_browser_steps.py

Order: variant tests, build ab/c/d, light plan, release candidate, GT run (Judge cap 0, its transport refuses to send), measurements on
the enlarged view, then a comparison with the run that was there before. Stops at the first failure. Installs nothing: Playwright 1.62.0
and its Chromium must already be there. Environment: Windows uses the round policy unchanged (the round's own machine); any other system
writes its real platform and Chromium version into evaluation_policy_cloud.json, the only two fields that change.
It runs on GitHub Actions (workflow case-shots, mode selfcheck; first full run 52716787849 on 2026-12-30). The run of 2026-12-28 (main 6e6ba31d)
used a Chromium started from a shell in the cloud container, which the app does not allow, and does not count.
It does not judge: afterwards look at the new screenshots for the 30 open conditions, then run agent_judge_gt/gt_self_check.py.
--plan prints the steps and checks the files, without a browser and without changing anything.
"""
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PREP = Path(__file__).resolve().parent
CASE, EVAL, ROOT = PREP.parents[1], PREP.parent, PREP.parents[5]
RUNTIME, RUN, RELEASE = EVAL / "runtime", EVAL / "paid_runs/GT", EVAL / "runtime/release_candidate_01.json"
REPLACED = [RUN, EVAL / "paid_runs/GT_preflight.json", EVAL / "paid_runs/judge_budget_summary.json", PREP / "light_plan", RELEASE]
SELF_CHECK = EVAL / "agent_judge_gt/gt_self_check.py"
TEST_PARTS = 4


def steps():
    py, build = [sys.executable], str(PREP / "build_case.py")
    return [("build " + s, py + [build, s]) for s in ("ab", "c", "d")] + [
        ("light plan", py + [str(PREP / "build_light_plan.py"), "--runtime", str(RUNTIME)]),
        ("release", py + ["-m", "scripts.eval_rules_generation.runtime.release", "--case", str(CASE), "--preparation", str(PREP), "--runtime", str(RUNTIME), "--out", str(RELEASE)]),
        ("GT run, Judge cap 0", py + [str(PREP / "run_paid_evaluation.py"), "--release", str(RELEASE), "--subject", "GT", "--execute"]),
        ("measure the enlarged view", py + [str(SELF_CHECK), "measure"])]


def variant_tests(env):
    folder = Path(tempfile.mkdtemp(prefix="c271_parts_"))
    test = [sys.executable, str(PREP / "test_program_proofs.py")]
    parts = [subprocess.Popen(test + ["part", str(i), str(TEST_PARTS), str(folder)], cwd=ROOT, env=env) for i in range(TEST_PARTS)]
    if any([p.wait() for p in parts]):
        sys.exit("a part of the variant tests failed")
    subprocess.run(test + ["join", str(folder)], cwd=ROOT, env=env, check=True)
    if not json.loads((PREP / "technical_tests_program_proofs.json").read_text(encoding="utf-8"))["all_match"]:
        sys.exit("variant tests: not every page gave the expected result")


def record_environment():
    from playwright.sync_api import sync_playwright
    path = PREP / "evaluation_policy_cloud.json"
    policy = json.loads(path.read_text(encoding="utf-8"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=policy["environment"]["browser_channel"], headless=True)
        policy["environment"].update(host_platform=platform.platform(), browser_version=browser.version)
        browser.close()
    path.write_text(json.dumps(policy, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def compare(old, new):
    """Verdicts and screenshots of the run before against this one."""
    from PIL import Image, ImageChops
    verdicts = [{r["evidence_id"]: r["verdict"] for r in json.loads((d / "evidence_verdicts.json").read_text(encoding="utf-8"))} for d in (old, new)]
    print("verdicts that changed:", {k: [v.get(k) for v in verdicts] for k in sorted({*verdicts[0], *verdicts[1]}) if verdicts[0].get(k) != verdicts[1].get(k)} or "none")
    names = [{p.relative_to(d).as_posix() for p in d.rglob("*.png")} for d in (old, new)]
    print("screenshots only before / only now:", sorted(names[0] - names[1]), sorted(names[1] - names[0]))
    for name in sorted(names[0] & names[1]):
        a, b = (Image.open(d / name).convert("RGB") for d in (old, new))
        if a.size != b.size:
            print(name, "size", a.size, b.size)
            continue
        top = [max(p) for p in zip(*(ImageChops.difference(a, b).getdata()))]
        print(name, "identical" if not any(top) else f"largest difference per channel {top}")


def main():
    for needed in (CASE / "ground_truth.html", CASE / "input.json", CASE / "rules_drafts/manual_v1/eval_rules.json", SELF_CHECK, PREP / "build_light_plan.py"):
        assert needed.is_file(), needed
    if sys.argv[1:] == ["--plan"]:
        print("variant tests:", TEST_PARTS, "parts, then join")
        for name, command in steps():
            print(name + ":", " ".join(command[1:]).replace(str(ROOT) + os.sep, ""))
        print("replaced:", [p.relative_to(EVAL).as_posix() for p in REPLACED if p.exists()])
        return
    if subprocess.run(["git", "status", "--porcelain", "--", str(CASE)], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip():
        sys.exit("commit or put away the changes under " + str(CASE) + " first: this command replaces the last run")
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    if platform.system() == "Windows":
        env["CASE271_POLICY"] = "round"
    else:
        record_environment()
    variant_tests(env)
    before = Path(tempfile.mkdtemp(prefix="c271_before_"))
    for path in REPLACED:
        if path.exists():
            shutil.move(str(path), str(before / path.name))
    for name, command in steps():
        print("==", name, flush=True)
        subprocess.run(command, cwd=ROOT, env=env, check=True)
    if (before / "GT").is_dir():
        compare(before / "GT", RUN)
    print("done, 0 API requests. The run before is in", before, "and in git.")


if __name__ == "__main__":
    main()
