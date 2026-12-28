"""Everything of case-272 that needs a browser, in one command. No API request, 0 CNY.

    python evaluations/R02_20261117_static-v3/cases/case-272-T1/evaluation/preparation/capture_all.py [--round]

Run from anywhere on a machine that may open a browser (Playwright 1.62.0 with its Chromium; no network needed). --round: on the evaluation
round's own computer, use the round policy instead of the cloud one. In order, stopping at the first failure:
  1. preparation files that record the environment (build_case.py ab, c, d) and the Judge plan (build_light_plan.py);
  2. the tests: drawn scenes without a browser, then real pages made from GT;
  3. release_candidate_01.json;
  4. the GT run: captures, gates, program verdicts. The budget is 0 and every Judge request is refused before it is sent;
  5. the GT pictures for the reviewer in agent_judge_gt/views (three page sizes and the ten enlarged views).
Then the reviewer compares the reasons in agent_judge_gt/gt_self_check.py with these pictures and runs that file.
Stops at once when paid_runs/GT exists.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVALUATION, CASE, ROOT = HERE.parent, HERE.parents[1], HERE.parents[5]
RUNTIME, GT_RUN, VIEWS = EVALUATION / "runtime", EVALUATION / "paid_runs/GT", EVALUATION / "agent_judge_gt/views"
RELEASE = RUNTIME / "release_candidate_01.json"


def run(*command):
    print("\n$", " ".join(str(c) for c in command), flush=True)
    code = subprocess.run([sys.executable, *(str(c) for c in command)], cwd=ROOT).returncode
    if code:
        sys.exit("stopped, exit code %d" % code)


def pictures():
    """GT as the reviewer and the Judge see it."""
    sys.path[:0] = [str(HERE), str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common")]
    import judge_images
    import swiftshader_launch
    import case_program_proofs as proofs
    from playwright.sync_api import sync_playwright
    judge_images.SUBJECT_HTML = str(GT_RUN / "original.html")
    response, folder = judge_images.render()
    VIEWS.mkdir(parents=True, exist_ok=True)
    for name, view in response["views"].items():
        shutil.copyfile(folder / view["file"], VIEWS / (name + ".png"))
    swiftshader_launch.install()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        for name, size in proofs.VIEWPORTS.items():
            page = browser.new_page(viewport=size)
            page.goto((GT_RUN / "original.html").as_uri(), wait_until="load")
            page.wait_for_timeout(700)
            page.screenshot(path=VIEWS / ("page_%dx%d.png" % (size["width"], size["height"])))
        browser.close()
    print("pictures:", VIEWS, "| found in the picture:", response["found"])


def main():
    if GT_RUN.exists():
        sys.exit("paid_runs/GT is there already")
    if "--round" in sys.argv[1:]:
        os.environ["CASE272_POLICY"] = "round"
    for stage in ("ab", "c", "d"):
        run(HERE / "build_case.py", stage)
    if (HERE / "light_plan").exists():
        shutil.rmtree(HERE / "light_plan")               # generated; build_light_plan.py refuses to overwrite a differing one
    run(HERE / "build_light_plan.py", "--runtime", RUNTIME)
    run(HERE / "test_program_proofs.py")
    run(HERE / "test_program_proofs.py", "--pages")
    if RELEASE.exists():
        RELEASE.unlink()                                 # generated; no run has used it, paid_runs/GT does not exist
    run("-m", "scripts.eval_rules_generation.runtime.release", "--case", CASE, "--preparation", HERE, "--runtime", RUNTIME, "--out", RELEASE)
    run(HERE / "run_paid_evaluation.py", "--release", RELEASE, "--subject", "GT", "--execute")
    pictures()
    rows = json.loads((GT_RUN / "evidence_verdicts.json").read_text(encoding="utf-8"))
    count = {v: sum(r["verdict"] == v for r in rows) for v in ("PASS", "FAIL", "UNRESOLVED")}
    print("GT:", count, "(UNRESOLVED = for the reviewer: agent_judge_gt/gt_self_check.py)")


if __name__ == "__main__":
    main()
