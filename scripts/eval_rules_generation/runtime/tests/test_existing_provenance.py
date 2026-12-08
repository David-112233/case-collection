"""Offline adversarial provenance tests; synthetic records only, no API calls."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from datetime import datetime, timezone
from scripts.eval_rules_generation.runtime import provenance as p
from scripts.eval_rules_generation.runtime.common import read, write, sha


class ExistingProvenance(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        patcher = patch.object(p, 'ROOT', self.root)
        patcher.start(); self.addCleanup(patcher.stop)
        self.case = self.root / 'cases/case-004-T2'
        self.prep = self.case / 'preparation'
        self.prep.mkdir(parents=True)
        self.manual = 'rules_drafts/manual_v2/eval_rules.json'
        write(self.case/'input.json', {'case_id':'case-004','business_background':'TEST ONLY'})
        write(self.case/self.manual, {'conditions':['synthetic frozen condition']})
        (self.case/'ground_truth.html').write_text('<html>GT TEST</html>', encoding='utf8')
        write(self.prep/'evidence_spec.json', {'manual_path':self.manual})
        self.paths = {k:self.root/(k+'.json') for k in ['freeze','batch_manifest','input_snapshot','rules_snapshot','raw_response','selection']}
        self.paths['prompt_template'] = self.root/'template.txt'
        self.paths['prompt_template'].write_text('{business_background}',encoding='utf8')
        self.paths['input_snapshot'].write_bytes((self.case/'input.json').read_bytes())
        self.paths['rules_snapshot'].write_bytes((self.case/self.manual).read_bytes())
        self.prompt = self.root/'prompt.txt'; self.prompt.write_text('TEST ONLY',encoding='utf8')
        self.output = self.case/'output.html'
        content = '<!doctype html><html>MODEL TEST</html>'
        self.output.write_text(p.normalize_html_response(content),encoding='utf8')
        self.generated = datetime(2026,10,20,tzinfo=timezone.utc)
        raw = {'case':self.case.name,'requested_model':'model-test','response_model':'model-test','response_id':'response-test','created':int(self.generated.timestamp()),'prompt_sha256':sha(self.prompt),'content':content}
        raw['raw_response'] = json.dumps({'id':raw['response_id'],'created':raw['created'],'model':raw['response_model'],'choices':[{'message':{'content':content}}]})
        write(self.paths['raw_response'],raw)
        write(self.paths['freeze'],{'case_id':'case-004','status':'FROZEN_BY_USER','frozen_at':'2026-10-18','frozen_files':{x:sha(self.case/x) for x in ['input.json',self.manual,'ground_truth.html']},'generation_prompt':{'sha256':sha(self.paths['prompt_template'])}})
        write(self.paths['batch_manifest'],{'created_at_utc':'2026-10-19T00:00:00+00:00','prompt_template_sha256':sha(self.paths['prompt_template']),'cases':[{'case':self.case.name,'input_sha256':sha(self.case/'input.json'),'manual_sha256':sha(self.case/self.manual)}]})
        chosen = {'raw_response_file':'raw_response.json','response_id':'response-test','output_file':self.output.relative_to(self.root).as_posix(),'output_sha256':sha(self.output)}
        write(self.paths['selection'],{'cases':[{'case':self.case.name,'models':{'model-test':chosen}}]})
        self.release = {'case_id':'case-004','bundle_id':'new-executable-bundle','frozen_at':'2026-10-21T00:00:00+00:00','paths':{'preparation':self.prep.relative_to(self.root).as_posix()},'files':{(self.case/x).relative_to(self.root).as_posix():sha(self.case/x) for x in ['input.json',self.manual]}}
        self.manifest = {'model_id':'model-test','response_model':'model-test','generation_response_id':'response-test','generation_prompt_path':str(self.prompt),'generation_prompt_sha256':sha(self.prompt),'output_path':str(self.output),'generated_at':self.generated.isoformat(),'evaluation_bundle_id':self.release['bundle_id'],'generation_provenance':{'mode':p.MODE,'sources':{k:p.ref(v) for k,v in self.paths.items()},'semantic_frozen_at':'2026-10-18','executable_frozen_at':self.release['frozen_at']}}

    def validate(self):
        return p.validate_existing(self.release,self.case,self.manifest)

    def edit_record(self,key,edit):
        record = read(self.paths[key]); edit(record); write(self.paths[key],record)
        self.manifest['generation_provenance']['sources'][key] = p.ref(self.paths[key])

    def test_valid_later_executable_does_not_require_backdating(self):
        self.assertEqual(self.validate(),self.output)
        self.assertGreater(self.release['frozen_at'],self.manifest['generated_at'])

    def test_changed_output_is_rejected(self):
        self.output.write_text('REPAIRED OUTPUT',encoding='utf8')
        with self.assertRaisesRegex(ValueError,'selected output changed'): self.validate()

    def test_changed_rule_is_rejected_even_if_release_updated(self):
        write(self.case/self.manual,{'conditions':['different']})
        self.release['files'][(self.case/self.manual).relative_to(self.root).as_posix()] = sha(self.case/self.manual)
        with self.assertRaisesRegex(ValueError,'frozen input/rules'): self.validate()

    def test_changed_raw_record_hash_is_rejected(self):
        write(self.paths['raw_response'],{})
        with self.assertRaisesRegex(ValueError,'provenance source changed'): self.validate()

    def test_rehashed_raw_content_still_must_match_original_output(self):
        self.edit_record('raw_response',lambda r:r.update(content='different'))
        with self.assertRaisesRegex(ValueError,'original normalized response'): self.validate()

    def test_response_metadata_must_match(self):
        self.edit_record('raw_response',lambda r:r.update(raw_response=json.dumps({'id':'other','created':r['created'],'model':r['response_model']})))
        with self.assertRaisesRegex(ValueError,'raw response metadata'): self.validate()

    def test_generation_timestamp_cannot_be_relabelled(self):
        self.manifest['generated_at']='2026-10-22T00:00:00+00:00'
        with self.assertRaisesRegex(ValueError,'generation timestamp changed'): self.validate()

    def test_generation_must_follow_semantic_freeze(self):
        self.edit_record('freeze',lambda r:r.update(frozen_at='2026-10-21'))
        self.manifest['generation_provenance']['semantic_frozen_at']='2026-10-21'
        with self.assertRaisesRegex(ValueError,'predates provable semantic freeze'): self.validate()

    def test_reported_freeze_timestamp_must_match(self):
        self.manifest['generation_provenance']['executable_frozen_at']='2026-10-17T00:00:00+00:00'
        with self.assertRaisesRegex(ValueError,'reported freeze timestamps'): self.validate()

    def test_prompt_snapshot_cannot_be_changed(self):
        self.prompt.write_text('different',encoding='utf8')
        with self.assertRaisesRegex(ValueError,'reconstructed prompt'): self.validate()

    def test_selection_cannot_switch_response(self):
        self.edit_record('selection',lambda r:r['cases'][0]['models']['model-test'].update(response_id='other'))
        with self.assertRaisesRegex(ValueError,'generation response ID'): self.validate()

    def test_evaluation_bundle_must_match(self):
        self.manifest['evaluation_bundle_id']='other'
        with self.assertRaisesRegex(ValueError,'evaluation bundle mismatch'): self.validate()

    def test_unfrozen_rules_rejected(self):
        self.edit_record('freeze',lambda r:r.update(status='DRAFT'))
        with self.assertRaisesRegex(ValueError,'semantic rules not frozen'): self.validate()

    def test_source_inventory_must_be_complete(self):
        del self.manifest['generation_provenance']['sources']['selection']
        with self.assertRaisesRegex(ValueError,'incomplete generation provenance'): self.validate()

    def test_same_day_date_only_freeze_does_not_claim_ordering(self):
        self.edit_record('freeze',lambda r:r.update(frozen_at='2026-10-20'))
        self.manifest['generation_provenance']['semantic_frozen_at']='2026-10-20'
        with self.assertRaisesRegex(ValueError,'predates provable semantic freeze'): self.validate()

    def test_naive_freeze_timestamp_rejected(self):
        with self.assertRaisesRegex(ValueError,'ambiguous semantic freeze time'): p.freeze_upper_bound('2026-10-18T12:00:00')

    def use_expanded_prompt(self, pinned='PINNED PROMPT ONLY'):
        (self.case/'frozen_prompt.txt').write_text(pinned,encoding='utf8')
        self.edit_record('raw_response',lambda r:r.update(prompt_sha256=sha(self.case/'frozen_prompt.txt')))
        self.prompt.write_text(pinned,encoding='utf8')
        self.manifest['generation_prompt_sha256']=sha(self.prompt)
        self.edit_record('batch_manifest',lambda r:r['cases'][0].update(prompt_mode='expanded',prompt_file='frozen_prompt.txt'))
        self.edit_record('freeze',lambda r:r.__setitem__('generation_prompt',{'sha256':sha(self.case/'frozen_prompt.txt')}))

    def test_expanded_prompt_mode_binds_the_pinned_prompt(self):
        self.use_expanded_prompt()
        self.assertNotEqual(sha(self.prompt),sha(self.paths['prompt_template']))
        self.assertEqual(self.validate(),self.output)

    def test_expanded_mode_rejects_changed_pinned_prompt(self):
        self.use_expanded_prompt()
        (self.case/'frozen_prompt.txt').write_text('CHANGED',encoding='utf8')
        with self.assertRaisesRegex(ValueError,'pinned generation prompt differs'): self.validate()

    def test_expanded_mode_requires_frozen_prompt_binding(self):
        self.use_expanded_prompt()
        self.edit_record('freeze',lambda r:r['generation_prompt'].update(sha256='0'*64))
        with self.assertRaisesRegex(ValueError,'pinned generation prompt differs'): self.validate()

    def add_ordering_evidence(self,value,conflict=None):
        data = {'freeze_sha256':sha(self.paths['freeze']),'semantic_frozen_at':value}
        if conflict: data['recorded_time_conflict']=conflict
        path = self.root/'ordering.json'; write(path,data)
        self.manifest['generation_provenance']['ordering_evidence']=p.ref(path)
        self.manifest['generation_provenance']['semantic_frozen_at']=value

    def test_ordering_evidence_proves_same_day_order(self):
        self.edit_record('freeze',lambda r:r.update(frozen_at='2026-10-20'))
        self.add_ordering_evidence('2026-10-20T00:00:00+00:00')
        self.assertEqual(self.validate(),self.output)

    def test_ordering_evidence_outside_date_needs_declared_conflict(self):
        self.add_ordering_evidence('2026-10-20T00:00:00+00:00')
        with self.assertRaisesRegex(ValueError,'outside the recorded freeze date'): self.validate()

    def test_ordering_evidence_conflict_is_explicit_and_bound(self):
        self.add_ordering_evidence('2026-10-20T00:00:00+00:00',{'observed_at':'2026-10-20T00:00:00+00:00','basis':'file rewritten after the recorded date'})
        self.assertEqual(self.validate(),self.output)
        self.edit_record('freeze',lambda r:r.update(frozen_at='2026-10-19'))
        with self.assertRaisesRegex(ValueError,'does not bind the freeze record'): self.validate()

    def test_ordering_evidence_binds_the_freeze_file(self):
        self.add_ordering_evidence('2026-10-20T00:00:00+00:00')
        self.manifest['generation_provenance']['ordering_evidence'] = p.ref(self.paths['freeze'])
        with self.assertRaisesRegex(ValueError,'does not bind the freeze record'): self.validate()




class ProvenanceManifestSchema(unittest.TestCase):
    def setUp(self):
        self.base = {'case_id':'case-test','subject_kind':'model_output','output_path':'test.html','output_sha256':'a'*64,'input_sha256':'b'*64,'model_id':'test-model','generation_prompt_sha256':'c'*64,'generation_prompt_path':'prompt.txt','generated_at':'2026-10-20T00:00:00+00:00'}

    def validate(self, manifest):
        from scripts.eval_rules_generation.runtime.common import validate_contract
        validate_contract('subject_manifest', manifest)

    def modern(self):
        return {**self.base,'evaluation_bundle_id':'d'*64,'response_model':'test-model','generation_response_id':'test-response','generation_provenance':{'mode':p.MODE,'sources':{}}}

    def test_legacy_manifest_schema_remains_valid(self):
        self.validate({**self.base,'rules_bundle_id':'d'*64})

    def test_explicit_existing_output_schema_valid(self):
        self.validate(self.modern())

    def test_both_provenance_modes_rejected(self):
        from jsonschema import ValidationError
        with self.assertRaises(ValidationError): self.validate({**self.modern(),'rules_bundle_id':'d'*64})

    def test_neither_provenance_mode_rejected(self):
        from jsonschema import ValidationError
        with self.assertRaises(ValidationError): self.validate(self.base)

    def test_existing_output_missing_response_identity_rejected(self):
        from jsonschema import ValidationError
        for field in ['response_model','generation_response_id','evaluation_bundle_id']:
            manifest=self.modern(); del manifest[field]
            with self.subTest(field=field), self.assertRaises(ValidationError): self.validate(manifest)

    def test_wrong_existing_output_mode_rejected(self):
        from jsonschema import ValidationError
        manifest=self.modern();manifest['generation_provenance']['mode']='legacy-shortcut'
        with self.assertRaises(ValidationError):self.validate(manifest)


class ManualRulesPath(unittest.TestCase):
    def test_config_spec_disagreement_rejected(self):
        from scripts.eval_rules_generation.runtime.common import manual_rules_path
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            write(path/'evidence_spec.json',{'manual_path':'rules/v1.json'})
            write(path/'evaluation_config.json',{'manual_rules_path':'rules/v2.json'})
            with self.assertRaisesRegex(ValueError,'conflicting manual'):manual_rules_path(path)

    def test_parent_escape_rejected(self):
        from scripts.eval_rules_generation.runtime.common import manual_rules_path
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            write(path/'evidence_spec.json',{'manual_path':'../outside.json'})
            with self.assertRaisesRegex(ValueError,'invalid manual'):manual_rules_path(path)

    def test_multicase_config_path_is_supported(self):
        from scripts.eval_rules_generation.runtime.common import manual_rules_path
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            write(path/'evidence_spec.json',{})
            write(path/'evaluation_config.json',{'manual_rules_path':'rules_drafts/manual_v2/eval_rules.json'})
            self.assertEqual(manual_rules_path(path),'rules_drafts/manual_v2/eval_rules.json')


if __name__=='__main__': unittest.main()
