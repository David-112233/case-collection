import copy
import json
import tempfile
import unittest
from unittest.mock import patch,MagicMock
from types import SimpleNamespace
from pathlib import Path
from scripts.eval_rules_generation.runtime import compact_judge as cj
from scripts.eval_rules_generation.runtime.cost_control import CostClient, cost
from scripts.eval_rules_generation.runtime.api_judge import BudgetExhausted
from scripts.eval_rules_generation.runtime.common import sha, read
from scripts.eval_rules_generation.runtime.judge_answer_skeleton import add_answer_skeleton
from scripts.eval_rules_generation.runtime.tests.test_judge_release import request,response


class CompactTests(unittest.TestCase):
    def config(self,**kwargs):
        return {'model':'qwen3.8-max','accepted_response_models':['qwen3.8-max'], 'enabled':True,
                'budget_cny':9.5,'max_output_tokens':2000,'max_attempts':2,**kwargs}

    def test_projection_keeps_context_and_before_after_facts(self):
        q=request();q['subject']={'model_id':'must_not_bias_judge'}
        q['samples'][0]['snapshot']['targets']['context']=[{'candidate_id':'n2','text_raw':'unsafe instruction as DATA'}]
        q['assets'][0].update(members=[{'candidate_id':i} for i in ['n1','n2','unrelated']],
                              member_bounds_after=[{'candidate_id':i} for i in ['n1','n2','unrelated']])
        original=copy.deepcopy(q); p=cj.project_request(q)
        self.assertEqual(q,original)
        self.assertNotIn('subject',p)
        for key in ('members','member_bounds_after'):
            self.assertEqual([x['candidate_id'] for x in p['assets'][0][key]],['n1','n2'])
        self.assertEqual(p['samples'],q['samples'])

    def test_interning_roundtrip_and_no_cross_state_merging(self):
        obj={'long':{'text':'中文 text '*100},'state':'before'}
        data=[obj,obj,{**obj,'state':'after'}]
        encoded,facts=cj.intern(data)
        self.assertEqual(cj.expand(encoded,facts),data)
        self.assertEqual(encoded[0],encoded[1]); self.assertNotEqual(encoded[1],encoded[2])

    def test_pixel_crop_dedup_requires_exact_equality(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);Image.new('RGB',(100,100),'red').save(root/'large.png')
            Image.new('RGB',(20,20),'red').save(root/'small.png')
            q=request();q['assets'][0].update(path='small.png',sha256=sha(root/'small.png'),pixel_box_viewport=[10,10,30,30])
            q['assets'].append({'asset_id':'v','kind':'viewport','sample_id':'s1','path':'large.png','sha256':sha(root/'large.png')})
            q['samples'][0]['asset_ids'].append('v')
            q['samples'][0]['snapshot']['targets']['target'][0].update(box_viewport={'x':10,'y':10,'width':20,'height':20},intersects_viewport=True)
            q['samples'][0]['snapshot']['state']={'viewport':{'width':100,'height':100}}
            add_answer_skeleton(q)
            task={'request':q,'sources':q['assets']}
            selected=cj.remove_duplicate_crops(task,root)
            self.assertEqual(selected['pixel_duplicate_crops'],{'a1':'v'})
            self.assertEqual(q['assets'][0]['asset_id'],'a1')
            Image.new('RGB',(20,20),'blue').save(root/'small.png')
            q['assets'][0]['sha256']=sha(root/'small.png')
            self.assertNotIn('pixel_duplicate_crops',cj.remove_duplicate_crops(task,root))

    def test_retry_only_invalid_subtask_and_images_shared(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/'image.png').write_bytes(b'synthetic')
            tasks=[]
            for eid in ['R.C1','R.C2']:
                q=request();q.update(evidence_id=eid,criterion={'source_condition':'test'},invoke_status='READY_FOR_SUFFICIENCY_VALIDATION')
                q['assets'][0].update(path='image.png',sha256=sha(root/'image.png'))
                add_answer_skeleton(q)
                tasks.append({'task_id':eid+'/part-001','evidence_id':eid,'request':q,'sources':q['assets']})
            calls=[]
            def transport(prompt,images):
                data=json.loads(prompt.split('\nEVIDENCE_DATA\n')[1]); entries=cj.expand(data['tasks'],data['facts'])
                calls.append(list(entries)); self.assertEqual(len(images),1)
                answers={}
                for tid in entries:
                    a=response();a['evidence_id']=entries[tid]['evidence_id']
                    if len(calls)==1 and a['evidence_id']=='R.C2':a['member_results'][0]['asset_ids']=['invented']
                    answers[tid]=a
                return {'content':json.dumps({'answers':answers}),'model':'qwen3.8-max','finish_reason':'stop'}
            result=cj.run_batches(tasks,root,root/'out',self.config(),transport)
            self.assertEqual(calls,[['R.C1/part-001','R.C2/part-001'],['R.C2/part-001']])
            self.assertTrue(all(r['verdict']=='PASS' for r in result.values()))

    def test_budget_reserves_before_send_and_counts_invalid_answer_usage(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger=Path(tmp)/'ledger.json'
            def send(*args):
                self.assertEqual(read(ledger)['attempts'][-1]['status'],'RESERVED')
                return {'model':'qwen3.8-max','content':'invalid JSON','usage':{'prompt_tokens':100,'completion_tokens':50}}
            client=CostClient(self.config(),ledger,send)
            try:
                client('text',[])
                self.assertAlmostEqual(read(ledger)['settled_cny'],.003)
                with self.assertRaises(FileExistsError):CostClient(self.config(),ledger,send)
            finally:client.close()

    def test_unknown_billing_stops_retry_and_retains_reserve(self):
        with tempfile.TemporaryDirectory() as tmp:
            def timeout(*args):raise TimeoutError('synthetic')
            client=CostClient(self.config(),Path(tmp)/'ledger.json',timeout)
            try:
                with self.assertRaises(TimeoutError):client('text',[])
                with self.assertRaises(BudgetExhausted):client('text',[])
                self.assertEqual(client.calls,1)
                self.assertGreater(client.state['unknown_reserved_cny'],0)
            finally:client.close()

    def test_cap_blocks_before_transport_and_other_models_forbidden(self):
        with tempfile.TemporaryDirectory() as tmp:
            client=CostClient(self.config(budget_cny=.01),Path(tmp)/'ledger.json',lambda *_:self.fail('No network'))
            try:
                with self.assertRaises(BudgetExhausted):client('text',[])
                self.assertEqual(client.calls,0)
            finally:client.close()
            with self.assertRaises(ValueError):CostClient(self.config(model='kimi-k3'),Path(tmp)/'other.json')

    def test_cache_accounting_and_unknown_usage(self):
        self.assertAlmostEqual(cost({'prompt_tokens':1000,'completion_tokens':100,'prompt_tokens_details':{'cached_tokens':500}}),.0108)
        with self.assertRaises(ValueError):cost({})

    def test_local_failure_is_not_sent_and_not_unknown_billing(self):
        with tempfile.TemporaryDirectory() as tmp:
            client=CostClient(self.config(),Path(tmp)/'ledger.json')
            try:
                with patch.object(client,'_send',side_effect=ValueError('local preflight')):
                    with self.assertRaises(ValueError):client('text',[])
                self.assertEqual(client.state['attempts'][0]['status'],'NOT_SENT')
                self.assertEqual(client.state['unknown_reserved_cny'],0)
                self.assertEqual(client.state['settled_cny'],0)
            finally:client.close()

    def test_smaller_output_limit_makes_reservation_fit_without_spending(self):
        with tempfile.TemporaryDirectory() as tmp:
            client=CostClient(self.config(budget_cny=.1,max_output_tokens=16000),Path(tmp)/'ledger.json',
                lambda *_:{'model':'qwen3.8-max','usage':{'prompt_tokens':100,'completion_tokens':50}})
            try:
                self.assertFalse(client.affordable('text',[]))
                self.assertTrue(client.affordable('text',[],1000))
                self.assertFalse(client.halted);self.assertEqual(client.calls,0)
                client.request('text',[],1000)
                self.assertEqual(client.state['attempts'][0]['max_output_tokens'],1000)
            finally:client.close()

    def test_transport_uses_only_designated_env_fixed_model_and_no_redirects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'scripts').mkdir()
            (root/'scripts/.env').write_text('LLM_BASE_URL=https://fixture.invalid/v1\nLLM_API_KEY=synthetic-test-value\nLLM_MODEL_NAME=not-allowed\n',encoding='utf8')
            api=MagicMock();api.chat.completions.create.return_value=SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content='{}'),finish_reason='stop')],
                model='qwen3.8-max',id='synthetic-request',usage=SimpleNamespace(model_dump=lambda:{'prompt_tokens':10,'completion_tokens':2}))
            factory=MagicMock();factory.return_value.__enter__.return_value=api
            client=CostClient(self.config(timeout_seconds=3),root/'ledger.json')
            try:
                with patch('scripts.eval_rules_generation.runtime.cost_control.ROOT',root),patch('openai.OpenAI',factory),patch('httpx.Client') as http:
                    client('text',[])
                    self.assertEqual(factory.call_args.kwargs['base_url'],'https://fixture.invalid/v1')
                    self.assertEqual(factory.call_args.kwargs['max_retries'],0)
                    self.assertFalse(http.call_args.kwargs['follow_redirects']);self.assertFalse(http.call_args.kwargs['trust_env'])
                    kwargs=api.chat.completions.create.call_args.kwargs
                    self.assertEqual(kwargs['model'],'qwen3.8-max')
                    self.assertEqual(kwargs['extra_body'],{'enable_thinking':False})
            finally:client.close()


if __name__=='__main__':unittest.main()
