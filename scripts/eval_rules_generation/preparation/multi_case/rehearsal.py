from scripts.eval_rules_generation.preparation.browser_policy import javascript_enabled, install_resource_observer
from scripts.eval_rules_generation.preparation.policy import resolve_policy
"""Multi-case GT rehearsal using the unchanged independent-evidence-packet/1.0 contract."""
from pathlib import Path
from .plan import compile_plan
from .driver import Recorder, run_scenario
from ..acquisition_rehearsal import gt_certificate
from ..compiler import digest
from ..policy import POLICY_PATH, read_json, preflight
from .storage import save_json
from ..evidence_packet import link_conditions, validate_packet, validate_resolution
from .handoff import judge_handoff
from .coverage import audit_steps

def rehearse(case: Path, directory: Path, out: Path) -> dict:
    from playwright.sync_api import sync_playwright
    if not out.resolve().is_relative_to(case.resolve()):
        raise ValueError("GT diagnostic output must stay in case")
    plan = compile_plan(case, directory, directory / "acquisition_spec.json")
    if plan != read_json(directory / "acquisition_plan.json"):
        raise ValueError("stale saved plan")
    subject = {"case_id":plan["case_id"], "subject_kind":"gt_diagnostic", "output_sha256":digest(case / "ground_truth.html"), "input_sha256":plan["sources"]["input_sha256"]}
    certificate = gt_certificate(read_json(directory / "target_registry.json"), read_json(directory / "gt_reference.json"), subject["output_sha256"])
    validate_resolution(plan, certificate, subject)
    policy = read_json(resolve_policy(read_json(directory / "evaluation_config.json")))
    baseline = policy["environment"]
    env = preflight(policy, read_json(directory / "evaluation_config.json"))
    if env["status"] != "PASS":
        raise ValueError("environment preflight failed")
    samples, assets, outcomes = [], [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=baseline["browser_channel"], headless=True)
        try:
            context = browser.new_context(viewport=baseline["viewport"],device_scale_factor=baseline["device_scale_factor"],locale=baseline["locale"],timezone_id=baseline["timezone_id"],reduced_motion=baseline["reduced_motion"],java_script_enabled=javascript_enabled(policy))
            try:
                requests = []
                install_resource_observer(context, case / "ground_truth.html", policy, requests)
                for name in plan["scenarios"]:
                    page = context.new_page()
                    page.goto((case / "ground_truth.html").resolve().as_uri())
                    page.evaluate("async()=>{await document.fonts.ready;}")
                    page.screenshot(scale="css")
                    recorder = Recorder(page,plan,certificate,out)
                    recorder.samples, recorder.assets = samples, assets
                    try:
                        outcomes.append(run_scenario(recorder,name))
                    except Exception as exc:
                        outcomes.append({"scenario":name,"restore":"UNRESOLVED","acquisition_error":str(exc)})
                    finally:
                        page.close()
            finally:
                context.close()
        finally:
            browser.close()
    conditions = link_conditions(plan,samples,certificate)
    complete = all(c["capture_status"] == "CAPTURED" for c in conditions) and all(o["restore"] == "PASS" for o in outcomes)
    packet = {"contract_version":"independent-evidence-packet/1.0", "case_id":plan["case_id"],
              "subject":subject,"input_fields":read_json(case / "input.json"),"plan_sha256":digest(directory / "acquisition_plan.json"),
              "plan_sources":plan["sources"],
              "resolution":certificate,"environment_check":env,"samples":samples,"assets":assets,"conditions":conditions,
              "scenario_outcomes":outcomes,"collector_status":"CAPTURE_COMPLETED" if complete else "INCOMPLETE",
              "measurement_boundary":"raw observations only; no certified painted facts, predicate verdicts, Judge verdicts or GT compliance conclusion",
              "dependency_policy_boundary":"evaluator failure remains unresolved; confirmed model blockage is classified by downstream approved policy, never inferred here",
              "known_sampling_limits":plan["sampling"].get("sampling_gaps", []),
              "formal_final_score":None}
    audit_steps(plan,packet)
    validate_packet(packet,out)
    if compile_plan(case,directory,directory / "acquisition_spec.json") != plan or digest(case / "ground_truth.html") != subject["output_sha256"]:
        raise ValueError("source changed during sampling; diagnostic is not current")
    save_json(out / "evidence_packet.json",packet)
    # Only build a representative API envelope; no API call or self-approval.
    judge_id = next((c["evidence_id"] for c in plan["conditions"] if c["judge_request_plan"]), None)
    save_json(out / "judge_input_example.json",judge_handoff(plan,packet,judge_id,out) if judge_id else {"status":"NO_JUDGE_ROUTE", "formal_final_score":None})
    summary = {"status":packet["collector_status"],"case_id":plan["case_id"],"plan_sha256":packet["plan_sha256"],
               "subject":subject,"counts":{"samples":len(samples),"assets":len(assets),"conditions":len(conditions),
                 "captured_conditions":sum(c["capture_status"] == "CAPTURED" for c in conditions)},
               "scenario_outcomes":outcomes,"incomplete":[{"evidence_id":c["evidence_id"],"gaps":c["capture_gaps"]} for c in conditions if c["capture_status"] != "CAPTURED"],
               "known_sampling_limits":packet["known_sampling_limits"],
               "execution_coverage_audit":packet["execution_coverage_audit"],
               "technical_status_boundary":"CAPTURE_COMPLETED only means declared sample/member links exist; does not certify temporal/visual adequacy",
               "sufficiency":"NOT_JUDGED","API_called":False,"model_output_read":False,"formal_final_score":None}
    save_json(out / "acquisition_check.json",summary)
    return summary

