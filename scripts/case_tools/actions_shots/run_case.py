"""Browser work of one case on a GitHub Actions machine (called by .github/workflows/case-shots.yml). No API, no cost.

    python scripts/case_tools/actions_shots/run_case.py <case number or folder name> <shots|selfcheck> <outdir>

shots      cases/<case>/review_*/shot_gt.py (the case's own sizes and states) and compare_shots.py and extra_shots.py when there are, then
           probe.py: GT and source side by side, fonts, pictures, failed requests, errors, a check that nothing moves.
selfcheck  the case's own one-command capture script in evaluations/R02_.../cases/<case>/evaluation/preparation.
A failed step is written down and does not stop the others. <outdir> gets the files to keep, laid out like the
result branch: shots/<case>/... or evaluations/... plus logs/<case>_<mode>.txt and logs/<case>_<mode>.json.
It installs nothing and never reads scripts/.env*; the workflow does not even check those files out.
"""
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ROUND = ROOT / "evaluations/R02_20261117_static-v3"
ENTRY = ("run_gt_capture.py", "run_browser_steps.py", "run_browser_steps.sh", "capture_all.py", "capture_gt.py")
ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
steps, log = [], []


def call(name, command, timeout):
    """Run one step, keep its output, never raise."""
    print("==", name, flush=True)
    start = time.time()
    try:
        done = subprocess.run([str(c) for c in command], cwd=ROOT, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, encoding="utf-8", errors="replace", timeout=timeout)
        code, text = done.returncode, done.stdout
    except subprocess.TimeoutExpired as error:
        code, text = "TIMEOUT", (error.stdout or b"").decode("utf-8", "replace") if isinstance(error.stdout, bytes) else str(error.stdout or "")
    text = text.replace(str(ROOT) + os.sep, "")
    print(text[-6000:], flush=True)
    steps.append({"step": name, "exit": code, "seconds": round(time.time() - start, 1)})
    log.append(f"== {name} (exit {code})\n{text}\n")
    return code == 0


def find_case(text):
    number = re.fullmatch(r"(?:case-)?(\d{3})(?:-T\d)?", text)
    if not number:
        sys.exit("not a case number: " + repr(text))
    found = sorted((ROOT / "cases").glob(f"case-{number[1]}-T*"))
    if len(found) != 1:
        sys.exit(f"{len(found)} case folders for {number[1]}")
    return found[0]


def shots(case, out):
    target = out / "shots" / case.name
    target.mkdir(parents=True)
    review = sorted(case.glob("review_*/shot_gt.py"))
    if review:
        script = review[-1]
        extra = ["--compare"] if "--compare" in script.read_text(encoding="utf-8") else []
        call("shot_gt.py", [sys.executable, script, target, *extra], 1500)
        if (script.parent / "compare_shots.py").is_file():
            call("compare_shots.py", [sys.executable, script.parent / "compare_shots.py", target], 900)
        for name in ("measurements.json", "compare.json"):
            if (script.parent / name).is_file():
                shutil.copyfile(script.parent / name, target / name)
    else:
        steps.append({"step": "shot_gt.py", "exit": "MISSING", "seconds": 0})
    for script in sorted(case.glob("review_*/extra_shots.py"))[-1:]:
        call("extra_shots.py", [sys.executable, script, target], 900)
    call("probe.py", [sys.executable, HERE / "probe.py", case, target], 900)


def record_environment(prep):
    """The cloud policy of the case names the machine that takes the pictures; only these fields change."""
    path = prep / "evaluation_policy_cloud.json"
    if not path.is_file():
        return                                     # case-264 writes its own policy
    from importlib.metadata import version
    from playwright.sync_api import sync_playwright
    policy = json.loads(path.read_text(encoding="utf-8"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=policy["environment"]["browser_channel"], headless=True)
        found = {"host_platform": platform.platform(), "playwright_version": version("playwright"), "browser_version": browser.version}
        browser.close()
    policy["environment"].update(found)
    policy.setdefault("cloud_environment_record", {})["actions_run"] = {
        "note": "Captured on a GitHub Actions ubuntu-24.04 machine (user 2026-12-30). host_platform, playwright_version and browser_version"
                " are that machine's and replace the values of the earlier container named in reason and the case note.",
        "run_id": os.environ.get("GITHUB_RUN_ID"), "recorded_at": datetime.now(timezone.utc).date().isoformat()}
    path.write_text(json.dumps(policy, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # some capture scripts want a clean folder; this commit stays on the machine and is never pushed
    subprocess.run(["git", "-c", "user.name=runner", "-c", "user.email=runner@localhost", "-c", "core.hooksPath=/dev/null",
                    "commit", "-qm", "environment", "--", str(path)], cwd=ROOT, check=True)


def selfcheck(case, out):
    folder = ROUND / "cases" / case.name
    prep = folder / "evaluation/preparation"
    if not prep.is_dir():
        sys.exit("no evaluation/preparation for " + case.name)
    record_environment(prep)
    entry = next((prep / name for name in ENTRY if (prep / name).is_file()), None)
    py = [sys.executable, "-B"]
    runtime, runs = folder / "evaluation/runtime", folder / "evaluation/paid_runs"
    release = runtime / "release_candidate_01.json"

    def usual_steps(tests):
        """The order every case uses, for a case without its own command and after a command that stopped early."""
        for old in (runs / "GT", runs / "GT_preflight.json", runs / "judge_budget_summary.json", prep / "light_plan", release):
            shutil.rmtree(old) if old.is_dir() else old.unlink(missing_ok=True)
        if tests:
            call("tests", [*py, prep / "test_program_proofs.py"], 2400)
        ok = all(call("build " + s, [*py, prep / "build_case.py", s], 900) for s in ("ab", "c", "d"))
        ok = ok and call("light plan", [*py, prep / "build_light_plan.py", "--runtime", runtime], 900)
        ok = ok and call("release", [*py, "-m", "scripts.eval_rules_generation.runtime.release", "--case", folder, "--preparation", prep, "--runtime", runtime, "--out", release], 900)
        ok = ok and call("GT run", [*py, prep / "run_paid_evaluation.py", "--release", release, "--subject", "GT", "--execute"], 1800)
        return ok

    if entry is None:                              # case-269 has no single command
        if usual_steps(True) and (folder / "evaluation/agent_judge_gt/gt_measure.py").is_file():
            call("measurements", [*py, folder / "evaluation/agent_judge_gt/gt_measure.py"], 600)
    else:
        begun = time.time()                        # the checkout may hold pictures of an earlier run: those do not count
        done = call(entry.name, ["bash", entry] if entry.suffix == ".sh" else [*py, entry], 4800)
        verdicts = runs / "GT/evidence_verdicts.json"
        if not done and not (verdicts.is_file() and verdicts.stat().st_mtime > begun):
            # most commands stop at the first test page that does not match; the pictures of GT are useful all the same
            usual_steps(False)
    for cache in folder.rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)
    shutil.copytree(folder, out / folder.relative_to(ROOT))


def main():
    case, mode, out = find_case(sys.argv[1]), sys.argv[2], Path(sys.argv[3]).resolve()
    if mode not in ("shots", "selfcheck"):
        sys.exit("mode is shots or selfcheck")
    (out / "logs").mkdir(parents=True)
    try:
        (shots if mode == "shots" else selfcheck)(case, out)
    finally:
        summary = {"case": case.name, "mode": mode, "commit": os.environ.get("GITHUB_SHA"), "run_id": os.environ.get("GITHUB_RUN_ID"),
                   "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "platform": platform.platform(),
                   "all_ok": bool(steps) and all(s["exit"] == 0 for s in steps), "steps": steps}
        name = out / "logs" / f"{case.name}_{mode}"
        name.with_suffix(".json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        name.with_suffix(".txt").write_text("\n".join(log), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    sys.exit(0 if summary["all_ok"] else 1)


if __name__ == "__main__":
    main()
