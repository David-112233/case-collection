"""D's preparation-only GT rehearsal of the independent sampling interface.

The collector observes resolved probes. This CLI only reads ground_truth.html;
it cannot receive a tested output and does not run predicates, Judge or scores.
"""
from __future__ import annotations
from scripts.eval_rules_generation.preparation.browser_policy import javascript_enabled, install_resource_observer
from scripts.eval_rules_generation.preparation.policy import resolve_policy

import argparse
import hashlib
import io
import json
import math
import time
from pathlib import Path

from PIL import Image, ImageChops

try:
    from .acquisition_plan import compile_plan
    from .compiler import digest
    from .evidence_packet import link_conditions, validate_packet, validate_resolution, judge_handoff
    from .policy import POLICY_PATH, preflight, read_json, save_json
except ImportError:
    from acquisition_plan import compile_plan
    from compiler import digest
    from evidence_packet import link_conditions, validate_packet, validate_resolution, judge_handoff
    from policy import POLICY_PATH, preflight, read_json, save_json

HERE = Path(__file__).resolve().parent
SNAPSHOT = (HERE / "sample_snapshot.js").read_text(encoding="utf-8")


def gt_certificate(registry: dict, reference: dict, sha: str) -> dict:
    features = {f["ref"]: f for f in reference["features"]}
    groups = {}
    for key, target in registry["targets"].items():
        members = []
        for member in target["gt_binding"]["members"]:
            f = features[member["ref"]]
            p = {"candidate_id": f["ref"], "selector": f["gt_selector"], "kind": f["kind"],
                 "parent_member_id": member.get("parent_member_ref")}
            if f["kind"] == "text_run":
                p["text_node_index"] = f["text_node_index"]
            if f["kind"] == "text_segment":
                p.update({k: f["segment"][k] for k in ("text_node_index", "start_utf16", "end_utf16")})
            members.append(p)
        groups[key] = {"status": "RESOLVED", "scope_complete": True, "members": members,
                       "identity_basis": "fixed GT binding; forbidden for formal model assignment"}
    return {"contract_version": "resolved-probes/1.0", "case_id": registry["case_id"], "subject_sha256": sha,
            "method": "GT_DIRECT_REFERENCE", "actor": "program", "candidate_ids": list(features), "targets": groups}


def snapshot_stable(page, groups: dict, settings: dict) -> tuple[dict, dict]:
    start = time.monotonic()
    previous, same, attempts = None, 0, 0
    while (time.monotonic() - start) * 1000 < settings["timeout_ms"]:
        if attempts:
            page.wait_for_timeout(settings["sample_spacing_ms"])
        captured = page.evaluate(SNAPSHOT, groups)
        comparable = {"targets": captured["targets"], "state": {k: v for k, v in captured["state"].items() if k != "timestamp_performance_ms"}}
        same = same + 1 if comparable == previous else 1
        attempts += 1
        previous = comparable
        if same >= settings["consecutive_equal_samples"]:
            return captured, {"status": "PASS", "samples": attempts, "equal_samples": same,
                              "elapsed_ms": round((time.monotonic() - start) * 1000, 3)}
    raise ValueError("EVAL-MEASURE-UNSTABLE: resolved probe snapshot did not settle")


def popup_pixel_signal(opened: bytes, closed: bytes, control_bottom: float) -> dict:
    """Capability signal below a top-of-page native control, not a content Judge."""
    with Image.open(io.BytesIO(opened)) as a, Image.open(io.BytesIO(closed)) as b:
        if a.size != b.size:
            return {"detected": False, "reason": "viewport differs"}
        top = min(a.height, max(0, math.ceil(control_bottom)))
        diff = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).crop((0, top, a.width, a.height))
        box = diff.getbbox()
        return {"detected": box is not None,
                "changed_box_viewport": None if box is None else [box[0], box[1] + top, box[2], box[3] + top],
                "definition": "opened/closed pixel difference below top-page control; not full popup text/contrast/coverage certification"}


class Recorder:
    def __init__(self, page, plan, certificate, out):
        self.page, self.plan, self.certificate, self.out = page, plan, certificate, out
        self.samples, self.assets, self.actions = [], [], []
        self.root = out / "assets"
        self.root.mkdir(parents=True, exist_ok=True)

    def action(self, name, **observed):
        self.actions.append({"action": name, "timestamp_monotonic_ms": round(time.monotonic() * 1000, 3), **observed})

    def clean(self):
        self.page.keyboard.press("Escape")
        self.page.mouse.move(-10, -10)
        self.page.evaluate("()=>{document.activeElement?.blur();}")

    def asset(self, data, filename, kind, **metadata):
        path = self.root / filename
        path.write_bytes(data)
        entry = {"asset_id": f"a{len(self.assets):05d}", "path": "assets/" + filename,
                 "sha256": hashlib.sha256(data).hexdigest(), "kind": kind, **metadata}
        self.assets.append(entry)
        return entry["asset_id"]

    def record(self, templates, keys, iteration=None, supplemental=False):
        groups = {key: self.certificate["targets"][key]["members"] for key in keys}
        snap, stability = snapshot_stable(self.page, groups, self.plan["sampling"]["layout_stability"])
        sample_id = f"s{len(self.samples):04d}"
        png = self.page.screenshot(scale="css")
        assets = [self.asset(png, sample_id + "-viewport.png", "viewport", sample_id=sample_id)]
        margin = self.plan["sampling"]["context_margin_px"]
        unique = {}
        for key, observations in snap["targets"].items():
            for item in observations:
                if item["status"] != "CAPTURED" or item["is_native_option"] or not item["has_box"] or not item["intersects_viewport"]:
                    continue
                unique.setdefault(item["candidate_id"], {"item": item, "keys": []})["keys"].append(key)
        with Image.open(io.BytesIO(png)) as full:
            for candidate, value in unique.items():
                item = value["item"]
                b = item["box_viewport"]
                box = (max(0, math.floor(b["x"] - margin)), max(0, math.floor(b["y"] - margin)),
                       min(full.width, math.ceil(b["x"] + b["width"] + margin)), min(full.height, math.ceil(b["y"] + b["height"] + margin)))
                if box[2] <= box[0] or box[3] <= box[1]:
                    continue
                buf = io.BytesIO(); full.crop(box).save(buf, format="PNG")
                name = sample_id + "-" + hashlib.sha256(candidate.encode()).hexdigest()[:16] + ".png"
                assets.append(self.asset(buf.getvalue(), name, "target_context", sample_id=sample_id,
                                         candidate_id=candidate, logical_targets=value["keys"], pixel_box_viewport=list(box),
                                         target_fully_in_viewport=b["x"] >= 0 and b["y"] >= 0 and b["x"]+b["width"] <= full.width and b["y"]+b["height"] <= full.height))
        problems = [o for observations in snap["targets"].values() for o in observations if o["status"] != "CAPTURED"]
        sample = {"sample_id": sample_id, "state_templates": templates, "iteration": iteration or {},
                  "supplemental_view": supplemental, "snapshot": snap, "stability": stability,
                  "capture_status": "INCOMPLETE" if problems else "CAPTURED", "asset_ids": assets,
                  "action_log": list(self.actions), "acquisition_errors": problems}
        sample["state_applicability"] = {}
        for template in templates:
            rule = self.plan["state_templates"][template].get("applicability")
            if rule:
                observed = (snap["targets"].get(rule["control_target"]) or [{}])[0].get("control", {}).get("selected_text")
                sample["state_applicability"][template] = {"required_initial_text":rule["captured_initial_selected_text_equals"],"observed_initial_text":observed,
                    "condition_met":observed == rule["captured_initial_selected_text_equals"],"note":"actual initial state retained; downstream scorer classifies verified dependencies"}
        self.samples.append(sample)
        return sample, png

    def unique_control(self, key):
        members = self.certificate["targets"][key]["members"]
        if len(members) != 1:
            raise ValueError("control identity not unique")
        locator = self.page.locator(members[0]["selector"])
        if locator.evaluate("el=>el.tagName") != "SELECT":
            raise ValueError("EVAL-ADAPTER-GAP: custom dropdown adapter is not implemented")
        return locator


def run_scenario(rec: Recorder, name: str) -> dict:
    scenario = rec.plan["scenarios"][name]
    templates = [key for key, state in rec.plan["state_templates"].items() if state["scenario"] == name]
    rec.clean()
    if scenario["driver"] == "capture_initial":
        # Progress-based animations (scroll-driven timelines) reject absolute
        # currentTime; only document-timeline animations can be pinned at zero.
        # Same guard as multi_case/driver.py. Otherwise capture_initial throws
        # before snapshot and every static state is lost.
        rec.page.evaluate("()=>{scrollTo(0,0);for(const a of document.getAnimations()){if(a.timeline===document.timeline){a.pause();a.currentTime=0;}}}")
        rec.action("initial_state", selected_before_any_selection=True)
        rec.record(templates, rec.plan["resolved_target_keys"])
        dimensions = rec.page.evaluate("()=>({width:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight,vw:innerWidth,vh:innerHeight})")
        positions = {(min(x, dimensions["width"]-dimensions["vw"]), min(y, dimensions["height"]-dimensions["vh"]))
                     for x in range(0, max(dimensions["width"], dimensions["vw"]), dimensions["vw"])
                     for y in range(0, max(dimensions["height"], dimensions["vh"]), dimensions["vh"])}
        positions = {(max(0,x),max(0,y)) for x,y in positions}
        if len(positions) > 100:
            raise ValueError("EVAL-CAPTURE-LIMIT: document needs more than 100 tiles")
        for x,y in sorted(positions - {(0,0)}):
            rec.page.evaluate("p=>scrollTo(p.x,p.y)", {"x":x,"y":y})
            rec.action("scroll_view", x=x, y=y)
            static_templates = [key for key in templates if rec.plan["state_templates"][key].get("allow_supplemental_views")]
            rec.record(static_templates, rec.plan["resolved_target_keys"], supplemental=True)
        rec.page.evaluate("()=>scrollTo(0,0)")
        return {"scenario": name, "restore": "PASS", "viewport_tiles": len(positions)}
    if scenario["driver"] == "open_dropdown_and_walk_actual_options":
        control = rec.unique_control(scenario["control"])
        initial = control.evaluate("el=>el.selectedIndex")
        count = control.evaluate("el=>el.options.length")
        keys = scenario["capture_targets"]
        failures = []
        try:
            for index in range(count):
                # The open widget's keyboard highlight is not necessarily the
                # committed DOM selectedIndex; Escape can cancel it. Select a
                # real actual index first, then open and capture that state.
                control.select_option(index=index, timeout=2000)
                control.click()
                actual = control.evaluate("el=>el.selectedIndex")
                rec.action("native_popup_open", requested_actual_index=index, observed_selected_index=actual)
                sample, opened = rec.record(templates, keys, {"actual_option_index":index,"observed_selected_index":actual})
                rec.page.keyboard.press("Escape")
                closed = rec.page.screenshot(scale="css")
                comparison = rec.asset(closed, sample["sample_id"] + "-popup-closed.png", "popup_closed_comparator", sample_id=sample["sample_id"])
                sample["asset_ids"].append(comparison)
                signal = popup_pixel_signal(opened, closed, sample["snapshot"]["targets"][scenario["control"]][0]["owner_box_viewport"]["y"] + sample["snapshot"]["targets"][scenario["control"]][0]["owner_box_viewport"]["height"])
                sample["native_popup"] = {"pixel_signal":signal,"coverage_status":"NOT_JUDGED", "selected_index_confirmed":actual==index}
                if not signal["detected"] or actual != index:
                    sample["capture_status"] = "INCOMPLETE"
                    failures.append({"index":index,"pixel_signal":signal,"actual_index":actual})
        finally:
            rec.page.keyboard.press("Escape")
            if initial >= 0:
                control.select_option(index=initial)
            rec.clean()
        restored = control.evaluate("el=>el.selectedIndex") == initial
        return {"scenario":name,"restore":"PASS" if restored else "UNRESOLVED", "actual_options":count,"popup_probe_failures":failures}
    if scenario["driver"] == "select_each_source_choice_and_close":
        control = rec.unique_control(scenario["control"])
        initial = control.evaluate("el=>el.selectedIndex")
        actual_options = control.evaluate("el=>[...el.options].map((o,i)=>({index:i,text:o.textContent,disabled:o.disabled}))")
        missing = []
        try:
            for choice in scenario["source_choices"]:
                matches = [o for o in actual_options if o["text"] == choice and not o["disabled"]]
                if len(matches) != 1:
                    missing.append({"source_choice":choice,"reason":"option identity/action ambiguous or unavailable; no automatic model FAIL"})
                    continue
                control.select_option(index=matches[0]["index"])
                rec.clean()
                rec.action("native_select_and_close", source_choice=choice, actual_index=matches[0]["index"])
                rec.record(templates, scenario["targets"], {"source_choice":choice,"actual_option_index":matches[0]["index"]})
        finally:
            if initial >= 0:
                control.select_option(index=initial)
            rec.clean()
        return {"scenario":name,"restore":"PASS" if control.evaluate("el=>el.selectedIndex") == initial else "UNRESOLVED", "choice_action_gaps":missing}
    if scenario["driver"] == "hover_then_leave_each":
        keys = scenario["capture_targets"]
        phase_template = {state["phase"]:key for key,state in rec.plan["state_templates"].items() if state["scenario"] == name}
        for member in rec.certificate["targets"][scenario["group"]]["members"]:
            rec.clean()
            iteration = {"member_id":member["candidate_id"],"cycle_id":member["candidate_id"]}
            rec.action("pointer_outside_before", member_id=member["candidate_id"])
            rec.record([phase_template["before"]], keys, iteration)
            locator = rec.page.locator(member["selector"])
            locator.hover()
            rec.action("hover", member_id=member["candidate_id"], actual_hover=locator.evaluate("el=>el.matches(':hover')"))
            rec.record([phase_template["entered"]], keys, iteration)
            rec.clean()
            rec.action("leave", member_id=member["candidate_id"], actual_hover=locator.evaluate("el=>el.matches(':hover')"))
            rec.record([phase_template["left"]], keys, iteration)
        return {"scenario":name,"restore":"PASS","actual_members":len(rec.certificate["targets"][scenario["group"]]["members"])}
    raise ValueError("unsupported scenario driver")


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
              "formal_final_score":None}
    validate_packet(packet,out)
    if compile_plan(case,directory,directory / "acquisition_spec.json") != plan or digest(case / "ground_truth.html") != subject["output_sha256"]:
        raise ValueError("source changed during sampling; diagnostic is not current")
    save_json(out / "evidence_packet.json",packet)
    # Only build a representative API envelope; no API call or self-approval.
    judge_id = next(c["evidence_id"] for c in plan["conditions"] if c["judge_request_plan"] and c["dimension"] == "dynamic")
    save_json(out / "judge_input_example.json",judge_handoff(plan,packet,judge_id,out))
    summary = {"status":packet["collector_status"],"case_id":plan["case_id"],"plan_sha256":packet["plan_sha256"],
               "subject":subject,"counts":{"samples":len(samples),"assets":len(assets),"conditions":len(conditions),
                 "captured_conditions":sum(c["capture_status"] == "CAPTURED" for c in conditions)},
               "scenario_outcomes":outcomes,"incomplete":[{"evidence_id":c["evidence_id"],"gaps":c["capture_gaps"]} for c in conditions if c["capture_status"] != "CAPTURED"],
               "sufficiency":"NOT_JUDGED","API_called":False,"model_output_read":False,"formal_final_score":None}
    save_json(out / "acquisition_check.json",summary)
    return summary


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case",type=Path,required=True)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    result=rehearse(args.case,args.directory,args.out)
    print(json.dumps(result,ensure_ascii=False))
    raise SystemExit(0 if result["status"] == "CAPTURE_COMPLETED" else 1)
