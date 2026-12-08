"""D-only contract counterexamples and a synthetic native-control driver test."""
import copy
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(MODULE))
from acquisition_rehearsal import Recorder, run_scenario, popup_pixel_signal
from capture_profiles import recipe
from evidence_packet import link_conditions, validate_resolution


def hover_fixture():
    templates = {"hover_"+phase+"[*]":{"iterate":"all_actual_group_members","targets":["items"],"scenario":"hover","phase":phase}
                 for phase in ["before","entered","left"]}
    plan = {"case_id":"synthetic", "state_templates":templates, "scenarios":{}, "resolved_target_keys":["items"],
            "conditions":[{"evidence_id":"DR-1.C1","required_states":list(templates),"targets":["items"],"applicability":{},"judge_request_plan":None}]}
    certificate = {"contract_version":"resolved-probes/1.0","case_id":"synthetic","subject_sha256":"sha","actor":"program","method":"semantic_assignment",
                   "candidate_ids":["a","b"],"targets":{"items":{"status":"RESOLVED","scope_complete":True,"members":[{"candidate_id":"a"},{"candidate_id":"b"}]}}}
    samples = [{"sample_id":f"s{phase}{member}","state_templates":["hover_"+phase+"[*]"],"iteration":{"member_id":member,"cycle_id":member},
                "capture_status":"CAPTURED","snapshot":{"targets":{"items":[]}}}
               for member in ["a","b"] for phase in ["before","entered","left"]]
    return plan,certificate,samples


class AcquisitionCounterexamples(unittest.TestCase):
    def test_unknown_property_does_not_get_a_keyword_or_half_check_recipe(self):
        with self.assertRaisesRegex(ValueError,"PROFILE-GAP"):
            recipe("height and all subjective properties. one measurable half")

    def test_missing_leave_of_one_member_is_incomplete_without_fail_verdict(self):
        plan,cert,samples=hover_fixture()
        result=link_conditions(plan,[s for s in samples if s["sample_id"]!="sleftb"],cert)[0]
        self.assertEqual(result["capture_status"],"INCOMPLETE")
        self.assertTrue(any(g.get("member_id")=="b" for g in result["capture_gaps"]))
        self.assertIsNone(result["verdict"])

    def test_cross_member_cycle_is_not_a_complete_hover_sequence(self):
        plan,cert,samples=hover_fixture()
        samples[-1]["iteration"]["cycle_id"]="a"
        self.assertTrue(any(g["reason"]=="CROSS_MEMBER_CYCLE" for g in link_conditions(plan,samples,cert)[0]["capture_gaps"]))

    def test_extra_actual_member_is_not_dropped_by_expected_count(self):
        plan,cert,samples=hover_fixture()
        cert["targets"]["items"]["members"].append({"candidate_id":"extra"})
        result=link_conditions(plan,samples,cert)[0]
        self.assertEqual(result["capture_status"],"INCOMPLETE")
        self.assertTrue(any(g.get("member_id")=="extra" for g in result["capture_gaps"]))

    def test_empty_resolved_scope_cannot_be_certified(self):
        plan,cert,_=hover_fixture();cert["targets"]["items"]["members"]=[]
        with self.assertRaisesRegex(ValueError,"empty or uncertified"):
            validate_resolution(plan,cert,{"output_sha256":"sha","subject_kind":"model_output"},formal=True)

    def test_gt_reference_cannot_be_a_formal_model_probe(self):
        plan,cert,_=hover_fixture();cert["method"]="GT_DIRECT_REFERENCE"
        with self.assertRaisesRegex(ValueError,"GT probes"):
            validate_resolution(plan,cert,{"output_sha256":"sha","subject_kind":"model_output"},formal=True)

    def test_codex_runtime_actor_and_unknown_candidates_are_rejected(self):
        plan,cert,_=hover_fixture();subject={"output_sha256":"sha","subject_kind":"model_output"}
        cert["actor"]="Codex"
        with self.assertRaisesRegex(ValueError,"runtime participation"):
            validate_resolution(plan,cert,subject)
        cert["actor"]="api_validated_by_program";cert["targets"]["items"]["members"][0]["candidate_id"]="hallucinated"
        with self.assertRaisesRegex(ValueError,"invalid member"):
            validate_resolution(plan,cert,subject)

    def test_popup_signal_does_not_mistake_a_header_hover_change_for_a_menu(self):
        image=Image.new("RGB",(200,150),"white");buf=io.BytesIO();image.save(buf,format="PNG");closed=buf.getvalue()
        ImageDraw.Draw(image).rectangle((0,0,100,20),fill="black");buf=io.BytesIO();image.save(buf,format="PNG")
        self.assertFalse(popup_pixel_signal(buf.getvalue(),closed,40)["detected"])


class NativeControlRegression(unittest.TestCase):
    def test_initial_selection_and_every_committed_open_state_are_distinct(self):
        with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            context=browser.new_context(viewport={"width":800,"height":600},java_script_enabled=False)
            page=context.new_page();page.set_content("<body><select><option>A</option><option selected>B</option></select></body>")
            control={"candidate_id":"control","selector":"select","kind":"element"}
            options=[{"candidate_id":"o"+str(i),"selector":"option:nth-of-type("+str(i+1)+")","kind":"element"} for i in range(2)]
            cert={"targets":{k:{"members":v} for k,v in {"filter":[control],"filter.options":options,"contrast":[control]}.items()}}
            plan={"state_templates":{"category_options_expanded":{"scenario":"popup","phase":"opened","iterate":"all_actual_options"}},
                  "scenarios":{"popup":{"driver":"open_dropdown_and_walk_actual_options","control":"filter","options":"filter.options","capture_targets":["filter","filter.options","contrast"]}},
                  "sampling":{"context_margin_px":16,"layout_stability":{"timeout_ms":5000,"consecutive_equal_samples":3,"sample_spacing_ms":50}}}
            recorder=Recorder(page,plan,cert,Path(temp))
            first,_=recorder.record([],list(cert["targets"]))
            self.assertEqual(first["snapshot"]["targets"]["filter"][0]["control"]["selected_index"],1)
            outcome=run_scenario(recorder,"popup")
            self.assertFalse(outcome["popup_probe_failures"])
            records=recorder.samples[1:]
            self.assertEqual([s["snapshot"]["targets"]["filter"][0]["control"]["selected_index"] for s in records],[0,1])
            self.assertTrue(all(s["native_popup"]["selected_index_confirmed"] for s in records))
            self.assertEqual(page.locator("select").evaluate("el=>el.selectedIndex"),1)
            context.close();browser.close()


if __name__=="__main__":
    unittest.main()
