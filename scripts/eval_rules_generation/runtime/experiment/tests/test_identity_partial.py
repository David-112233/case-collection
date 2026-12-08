import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts.eval_rules_generation.runtime.experiment.resolve_api import fallback


class PartialIdentityTests(unittest.TestCase):
    def run_fallback(self, answers):
        candidates=[{'candidate_id':'a','selector':'#actual','kind':'element','document_order':0,'tag':'div'}]
        certificate={'case_id':'synthetic','inventory':{'candidates':candidates,'viewport':{'width':1280,'height':900}},'targets':{k:{'status':'UNRESOLVED','members':[]} for k in ('panel','group')}}
        registry={'targets':{k:{'description':k,'cardinality':card,'model_identity_plan':{}} for k,card in [('panel','single'),('group','group')]}}
        prompts=[]
        def call(prompt, images):
            prompts.append(prompt)
            answer=answers[min(len(prompts)-1,len(answers)-1)]
            return SimpleNamespace(content=json.dumps({'targets':answer}),model='test',usage={},request_id=f'test-{len(prompts)}')
        with tempfile.TemporaryDirectory() as tmp,patch('scripts.eval_rules_generation.runtime.experiment.resolve_api.Client',return_value=call):
            result=fallback(SimpleNamespace(screenshot=lambda **kw:b'fixture'),certificate,registry,{'accepted_response_models':['test']},Path(tmp)/'run')
            saved=json.loads((Path(tmp)/'run/result.json').read_text(encoding='utf-8'))
        return result,saved,prompts

    def test_valid_target_survives_other_target_retries(self):
        valid={'status':'RESOLVED','candidate_ids':['a'],'scope_complete':True,'reason':'identity'}
        bad={**valid,'scope_complete':False}
        result,saved,prompts=self.run_fallback([{'panel':valid,'group':bad},{'group':bad}])
        self.assertEqual(result['targets']['panel']['status'],'RESOLVED')
        self.assertEqual(result['targets']['group']['status'],'UNRESOLVED')
        self.assertEqual(saved['status'],'PARTIAL')
        self.assertEqual(len(prompts),4)
        for prompt in prompts[1:]:
            payload=json.JSONDecoder().raw_decode(prompt.split('\n',1)[1])[0]
            self.assertEqual(set(payload['targets']),{'group'})
            self.assertEqual(payload['known_targets']['panel'],['a'])

    def test_repair_only_invalid_target(self):
        valid={'status':'RESOLVED','candidate_ids':['a'],'scope_complete':True,'reason':'identity'}
        result,saved,prompts=self.run_fallback([{'panel':valid,'group':{**valid,'candidate_ids':['invented']}},{'group':valid}])
        self.assertEqual(len(prompts),2)
        self.assertTrue(all(t['status']=='RESOLVED' for t in result['targets'].values()))
        self.assertEqual(saved['status'],'COMPLETED')

    def test_valid_uncertainty_is_not_retried_into_a_match(self):
        uncertain={'status':'UNRESOLVED','candidate_ids':[],'scope_complete':False,'reason':'ambiguous'}
        result,saved,prompts=self.run_fallback([{'panel':uncertain,'group':uncertain}])
        self.assertEqual(len(prompts),1)
        self.assertTrue(all(t['status']=='UNRESOLVED' for t in result['targets'].values()))


if __name__=='__main__':unittest.main()
