"""One command for everything of the case-264 GT self-check that needs a browser. No API is called and no model output is made or read.

    python evaluations/R02_20261117_static-v3/cases/case-264-T1/evaluation/preparation/run_gt_capture.py
        --quick        leaves out the variant tests (about half of the time)
        --shots-only   only the screenshots, the enlarged views and the program facts

Needs Python 3.10+, `playwright==1.62.0` with its Chromium (`python -m playwright install chromium`), and
numpy, pillow, jsonschema, tinycss2, httpx, openai (the release records the versions of these packages). The page loads two Google Fonts.
Steps, in order; a failed step is recorded and stops the ones that build on it:
1. environment  the policy of this round with the platform and browser of this machine (evaluation_policy_run.json)
2. shots        agent_judge_gt/shots/: the page at 1280x900, 1920x1080 and 500x800, the two enlarged views, facts.json with the program verdicts
3. tests        test_program_proofs.py: GT variants and the pictures sent to the Judge
4. build        declarations, GT reference, capture plan, Light Judge plan
5. release      runtime/release_candidate_01.json
6. gt_run       paid_runs/GT with a budget of 0: gates, captures, program verdicts; every Judge request stops before it is sent
7. judge_text   what the Judge would be sent, compared with the rules
Result: agent_judge_gt/capture_summary.json. Afterwards commit the whole case folder; the remaining conditions are judged from these files.
Everything it writes lies in this case's evaluation folder. Earlier results of the same steps are replaced.
Status 2026-12-28: written and tried offline with a stand-in for the browser, NOT YET RUN with a real one.
"""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

PREP = Path(__file__).resolve().parent
EVAL, CASE, ROUND, ROOT = PREP.parent, PREP.parents[1], PREP.parents[3], PREP.parents[5]
RT, RUNS, JUDGED = EVAL / "runtime", EVAL / "paid_runs", EVAL / "agent_judge_gt"
RELEASE = RT / "release_candidate_01.json"
ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
COMMON = ROOT / "scripts/case_tools/evaluation_common"
summary = {"case_id": "case-264", "api_calls": 0, "cost_cny": 0, "steps": {}}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def clear(*paths):
    """Remove earlier results of this script; never anything outside this case's evaluation folder."""
    for path in paths:
        if not path.resolve().is_relative_to(EVAL):
            raise ValueError("Outside the case folder: " + str(path))
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()


def python(*arguments, timeout=900):
    done = subprocess.run([sys.executable, *map(str, arguments)], cwd=ROOT, env=ENV, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if done.returncode:
        raise RuntimeError((done.stderr or done.stdout)[-1500:])
    return done.stdout.strip()


def step(name, action):
    print("...", name, flush=True)
    try:
        summary["steps"][name] = {"status": "OK", **(action() or {})}
    except Exception as error:
        summary["steps"][name] = {"status": "FAILED", "error": type(error).__name__ + ": " + str(error)[-1500:]}
    print(name, json.dumps(summary["steps"][name], ensure_ascii=False)[:600], flush=True)
    return summary["steps"][name]["status"] == "OK"


def environment():
    from importlib.metadata import version
    # the shared steps start Python with -I, which does not see packages of the user folder
    python("-I", "-c", "import playwright, numpy, PIL, jsonschema, tinycss2, openai")
    sys.path.insert(0, str(COMMON))
    import swiftshader_launch
    swiftshader_launch.install()
    from playwright.sync_api import sync_playwright
    policy = read(ROUND / "config/evaluation_policy_runtime.json")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=policy["environment"]["browser_channel"], headless=True)
        found = {"host_platform": platform.platform(), "playwright_version": version("playwright"), "browser_version": browser.version}
        browser.close()
    changed = sorted(k for k, v in found.items() if policy["environment"][k] != v)
    today = datetime.now(timezone.utc).date().isoformat()
    policy["environment"].update(found)
    policy["policy_id"] += "-run-" + today.replace("-", "") + "-case264"
    policy["capture_environment_record"] = {
        "derived_from": "evaluations/R02_20261117_static-v3/config/evaluation_policy_runtime.json",
        "changed_fields": ["policy_id", *("environment." + k for k in changed)], "recorded_at": today,
        "reason": "The GT self-check runs on the machine named here; the user said other environments than the local one are fine and results are reviewed locally."
                  " Every browser of this case starts with the SwiftShader software-rendering flags (evaluation_common/swiftshader_launch.py)."}
    write(PREP / "evaluation_policy_run.json", policy)
    return found


def shots():
    clear(JUDGED / "shots")
    out = JUDGED / "shots"
    out.mkdir(parents=True)
    sys.path.insert(0, str(PREP))
    import case_program_proofs as proofs
    from playwright.sync_api import sync_playwright
    html = CASE / "ground_truth.html"
    fonts, sizes = {}, {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chromium", headless=True)
        for name, vp in proofs.VIEWPORTS.items():
            page = browser.new_page(viewport=vp, device_scale_factor=1, locale="zh-CN", timezone_id="America/New_York")
            page.goto(html.as_uri(), wait_until="networkidle")
            page.evaluate("async()=>{await document.fonts.ready;}")
            page.wait_for_timeout(500)
            page.screenshot(path=out / f"{name}_{vp['width']}x{vp['height']}.png")
            sizes[name] = page.evaluate("()=>[document.documentElement.scrollWidth,document.documentElement.scrollHeight]")
            fonts[name] = page.evaluate("()=>[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family.replace(/[\"']/g,'')+' '+f.weight)")
            page.close()
        browser.close()
    with tempfile.TemporaryDirectory(prefix="case264_") as folder:
        work = Path(folder)
        write(work / "views.json", {"html": str(html), "out": str(out)})
        python("-I", PREP / "detail_views.py", work / "views.json", work / "views_out.json")
        write(work / "facts.json", {"html": str(html), "viewports": proofs.VIEWPORTS, "environment": {"locale": "zh-CN", "timezone_id": "America/New_York"}})
        python("-I", PREP / "case_page_facts.py", work / "facts.json", work / "facts_out.json")
        facts, views = read(work / "facts_out.json"), read(work / "views_out.json")
    verdicts = {}
    for eid in sorted(proofs.PROGRAM_IDS):
        row = proofs.decide_row(eid, facts)
        verdicts[eid] = {"verdict": row[0], "reason": row[1], "details": row[2]} if row else {"verdict": "JUDGE"}
    write(out / "facts.json", {"facts": facts, "views": views, "fonts_loaded": fonts, "document_size": sizes, "program_verdicts": verdicts})
    missing = [n for n, f in fonts.items() if not (any("Parkinsans" in x for x in f) and any("Bebas" in x for x in f))]
    if missing:
        raise RuntimeError("Google Fonts were not loaded at: " + ", ".join(missing) + "; the screenshots do not show the real page")
    return {"program_not_pass": {k: v["verdict"] for k, v in verdicts.items() if v["verdict"] != "PASS"}, "files": sorted(p.name for p in out.iterdir())}


def tests():
    clear(PREP / "technical_tests_program_proofs.json")
    try:
        python(PREP / "test_program_proofs.py", timeout=2400)
    finally:
        if (PREP / "technical_tests_program_proofs.json").exists():
            report = read(PREP / "technical_tests_program_proofs.json")
            summary["variant_tests"] = {"variants": len(report["variants"]), "mismatch": {k: v["wrong"] for k, v in report["variants"].items() if not v["match"]},
                                        "judge_images_ok": all(v["match"] for v in report["judge_images"].values()), "all_match": report["all_match"]}
    return summary.get("variant_tests")


def build():
    clear(PREP / "light_plan", PREP / "gt_reference_images", RELEASE)
    python(PREP / "build_case.py", "ab")
    state = read(PREP / "environment_check.json")["status"]
    if state != "PASS":
        raise RuntimeError("environment check: " + state)
    python(PREP / "build_case.py", "c")
    python(PREP / "build_case.py", "d")
    return {"light_plan": json.loads(python(PREP / "build_light_plan.py", "--runtime", RT).splitlines()[-1])["measurement_status"]}


def release():
    clear(RELEASE)
    return {"output": python("-m", "scripts.eval_rules_generation.runtime.release", "--case", CASE, "--preparation", PREP, "--runtime", RT, "--out", RELEASE)}


def gt_run():
    clear(RUNS / "GT", RUNS / "GT_preflight.json", RUNS / "judge_budget_summary.json")
    python(PREP / "run_paid_evaluation.py", "--release", RELEASE, "--subject", "GT", "--execute", timeout=1800)
    rows, gates = read(RUNS / "GT/evidence_verdicts.json"), read(RUNS / "GT/gate_results.json")
    sent = read(RUNS / "GT/api_budget.json")["attempts"]
    if sent:
        raise RuntimeError("the budget file lists requests; expected none")
    count = {}
    for row in rows:
        count[row["verdict"]] = count.get(row["verdict"], 0) + 1
    return {"gates": {g["gate_id"]: g["verdict"] for g in gates}, "verdicts": count, "requests_sent": len(sent),
            "program_fail": [r["evidence_id"] for r in rows if r["verdict"] == "FAIL"], "for_the_agent": [r["evidence_id"] for r in rows if r["verdict"] == "UNRESOLVED"]}


def judge_text():
    sys.path[:0] = [str(ROOT), str(COMMON), str(PREP)]
    import judge_notes
    from build_light_plan import policy_notes
    rules = read(CASE / "rules_drafts/manual_v1/eval_rules.json")
    requests, noted, wrong = judge_notes.check_run(RUNS / "GT", rules, policy_notes(rules))
    if wrong or not requests:
        raise RuntimeError(f"{requests} requests, different from the rules: {wrong}")
    return {"requests": requests, "with_note": noted, "differ_from_rules": wrong}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--shots-only", action="store_true")
    options = parser.parse_args()
    summary["started_at"] = datetime.now(timezone.utc).isoformat()
    ok = step("environment", environment) and step("shots", shots)
    if ok and not options.shots_only:
        if not options.quick:
            step("tests", tests)                     # a mismatch is reported; the captures are still useful
        ok = step("build", build) and step("release", release) and step("gt_run", gt_run) and step("judge_text", judge_text)
    summary["finished_at"] = datetime.now(timezone.utc).isoformat()
    summary["status"] = "COMPLETE" if ok and all(s["status"] == "OK" for s in summary["steps"].values()) else "INCOMPLETE"
    write(JUDGED / "capture_summary.json", summary)
    for cache in EVAL.rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)
    print(summary["status"], "->", (JUDGED / "capture_summary.json").relative_to(ROOT).as_posix())
    sys.exit(0 if summary["status"] == "COMPLETE" else 1)
