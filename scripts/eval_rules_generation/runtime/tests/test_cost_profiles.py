"""Mock-only profile routing: never read a repository credential or call an API."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from scripts.eval_rules_generation.runtime.cost_control import CostClient


def config(**changes):
    return {'model':'qwen3.8-max','accepted_response_models':['qwen3.8-max'],
            'enabled':True,'budget_cny':3,'max_output_tokens':500,'timeout_seconds':3,**changes}


def fake_api():
    api=MagicMock()
    api.chat.completions.create.return_value=SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content='{}'),finish_reason='stop')],
        model='qwen3.8-max',id='synthetic-only',
        usage=SimpleNamespace(model_dump=lambda:{'prompt_tokens':10,'completion_tokens':2}))
    factory=MagicMock();factory.return_value.__enter__.return_value=api
    return factory,api


class CredentialProfileTests(unittest.TestCase):
    def test_default_and_qwen_read_only_exact_selected_mock_path(self):
        for profile,relative in [(None,'scripts/.env'),('qwen','scripts/.env.qwen')]:
            with self.subTest(profile=profile),tempfile.TemporaryDirectory() as folder:
                root=Path(folder);ledger=root/'ledger.json';seen=[]
                settings=config(**({'credential_profile':profile} if profile else {}))
                client=CostClient(settings,ledger)
                factory,api=fake_api()
                def fake_read(path,*args,**kwargs):
                    seen.append(path)
                    self.assertEqual(path,root/relative)
                    return 'LLM_API_KEY=SYNTHETIC_ONLY\nLLM_BASE_URL=https://fixture.invalid/v1\nLLM_MODEL_NAME=qwen3.8-max\n'
                try:
                    with patch('openai.OpenAI',factory),patch('httpx.Client'),patch('scripts.eval_rules_generation.runtime.cost_control.ROOT',root),patch.object(Path,'read_text',fake_read):
                        client('test',[])
                    self.assertEqual(seen,[root/relative])
                    self.assertEqual(api.chat.completions.create.call_args.kwargs['model'],'qwen3.8-max')
                    stored=json.loads(ledger.read_text(encoding='utf8'))
                    self.assertEqual(stored['credential_profile_path'],relative)
                    self.assertNotIn('SYNTHETIC_ONLY',ledger.read_text(encoding='utf8'))
                    self.assertNotIn('fixture.invalid',ledger.read_text(encoding='utf8'))
                finally:client.close()

    def test_qwen_wrong_declared_model_stops_before_dispatch(self):
        with tempfile.TemporaryDirectory() as folder:
            client=CostClient(config(credential_profile='qwen'),Path(folder)/'ledger.json')
            try:
                with patch('openai.OpenAI') as api,patch.object(Path,'read_text',return_value='LLM_API_KEY=SYNTHETIC_ONLY\nLLM_BASE_URL=https://fixture.invalid/v1\nLLM_MODEL_NAME=another-model'):
                    with self.assertRaisesRegex(ValueError,'profile model does not match'):
                        client('test',[])
                    api.assert_not_called()
                self.assertEqual(client.state['attempts'][0]['status'],'NOT_SENT')
                self.assertEqual(client.state['unknown_reserved_cny'],0)
            finally:client.close()

    def test_unknown_profile_rejected_before_file_read_or_ledger_creation(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(Path,'read_text',side_effect=AssertionError('must not read')):
            ledger=Path(folder)/'ledger.json'
            with self.assertRaisesRegex(ValueError,'Unknown credential profile'):
                CostClient(config(credential_profile='../arbitrary'),ledger)
            self.assertFalse(ledger.exists())

    def test_missing_qwen_profile_never_falls_back_to_legacy(self):
        with tempfile.TemporaryDirectory() as folder:
            client=CostClient(config(credential_profile='qwen'),Path(folder)/'ledger.json')
            try:
                with patch('openai.OpenAI') as api,patch.object(Path,'read_text',side_effect=FileNotFoundError) as reader:
                    with self.assertRaises(FileNotFoundError):client('test',[])
                    self.assertEqual(reader.call_count,1)
                    api.assert_not_called()
                self.assertEqual(client.state['attempts'][0]['status'],'NOT_SENT')
            finally:client.close()

    def test_kimi_profile_routes_model_disables_thinking_and_uses_kimi_prices(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); ledger=root/'ledger.json'; seen=[]
            client=CostClient(config(model='kimi-k3',accepted_response_models=['kimi-k3'],
                                     credential_profile='judge_kimi_k3'),ledger)
            factory,api=fake_api()
            api.chat.completions.create.return_value.model='kimi-k3'
            def fake_read(path,*args,**kwargs):
                seen.append(path)
                return 'LLM_API_KEY=SYNTHETIC_ONLY\nLLM_BASE_URL=https://fixture.invalid/v1\nLLM_MODEL_NAME=kimi-k3\n'
            try:
                with patch('openai.OpenAI',factory),patch('httpx.Client'),patch('scripts.eval_rules_generation.runtime.cost_control.ROOT',root),patch.object(Path,'read_text',fake_read):
                    client('test',[])
                self.assertEqual(seen,[root/'scripts/.env.judge-kimi-k3'])
                kwargs=api.chat.completions.create.call_args.kwargs
                self.assertEqual(kwargs['model'],'kimi-k3')
                self.assertEqual(kwargs['extra_body'],{'enable_thinking':False})
                self.assertEqual(client.state['pricing_cny_per_million'],{'input':20,'cached_input':2,'output':100})
                self.assertAlmostEqual(client.state['settled_cny'],0.0004)
            finally:client.close()

    def test_kimi_rejects_wrong_file_model_before_dispatch(self):
        with tempfile.TemporaryDirectory() as folder:
            client=CostClient(config(model='kimi-k3',accepted_response_models=['kimi-k3'],
                                     credential_profile='judge_kimi_k3'),Path(folder)/'ledger.json')
            try:
                with patch('openai.OpenAI') as api,patch.object(Path,'read_text',return_value='LLM_MODEL_NAME=another-model'):
                    with self.assertRaisesRegex(ValueError,'profile model does not match'):
                        client('test',[])
                    api.assert_not_called()
                self.assertEqual(client.state['attempts'][0]['status'],'NOT_SENT')
            finally:client.close()

    def test_qwen_thinking_is_explicit_and_does_not_change_default(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            client=CostClient(config(credential_profile='qwen',enable_thinking=True,thinking_budget=256),root/'ledger.json')
            factory,api=fake_api()
            try:
                with patch('openai.OpenAI',factory),patch('httpx.Client'),patch.object(Path,'read_text',return_value='LLM_API_KEY=synthetic\nLLM_BASE_URL=https://fixture.invalid/v1\nLLM_MODEL_NAME=qwen3.8-max'):
                    client('test',[])
                self.assertEqual(api.chat.completions.create.call_args.kwargs['extra_body'],
                                 {'enable_thinking':True,'thinking_budget':256})
            finally:client.close()


if __name__=='__main__':unittest.main()
