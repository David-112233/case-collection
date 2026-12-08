import tempfile
import unittest
import base64,io
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from scripts.eval_rules_generation.runtime.common import write,fingerprint
from scripts.eval_rules_generation.runtime.experiment.judge_case004 import ReuseValidatedCalls


class ResumeCallTests(unittest.TestCase):
    def test_enlargement_is_exact_pixel_replication_with_lineage(self):
        from PIL import Image
        source=Image.new('RGB',(3,2),(0,0,0));source.putpixel((1,0),(255,255,255))
        buffer=io.BytesIO();source.save(buffer,format='PNG')
        with tempfile.TemporaryDirectory() as tmp,patch('scripts.eval_rules_generation.runtime.experiment.judge_case004.BudgetedClient') as factory:
            factory.return_value.return_value=SimpleNamespace(content='{}',model='m',request_id='new',usage={},finish_reason='stop')
            client=ReuseValidatedCalls({'accepted_response_models':['m'],'presentation_enlargement':4},out=Path(tmp))
            response=client('same criterion',['data:image/png;base64,'+base64.b64encode(buffer.getvalue()).decode()])
            sent=factory.return_value.call_args.args[1][0]
            enlarged=Image.open(io.BytesIO(base64.b64decode(sent.split(',',1)[1])))
            self.assertEqual(enlarged.size,(12,8))
            self.assertTrue(all(enlarged.getpixel((x,y))==source.getpixel((x//4,y//4)) for x in range(12) for y in range(8)))
            self.assertEqual(response['presentation_views'][0]['original_size'],[3,2])
            self.assertTrue(response['actual_wire_prompt_sha256'])

    def test_only_exact_validated_prompt_is_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp)
            write(parent/'judge/E1/part-001/attempt-01.json',{'validation':'PASS','prompt_sha256':fingerprint('same request'),'model':'m','content':'{}','request_id':'original'})
            with patch('scripts.eval_rules_generation.runtime.experiment.judge_case004.BudgetedClient') as factory:
                client=ReuseValidatedCalls({'accepted_response_models':['m']},parent)
                result=client('same request',[])
                self.assertEqual(result['request_id'],'original')
                factory.return_value.assert_not_called()
                client('different criterion',[])
                factory.return_value.assert_called_once()

    def test_rejected_response_is_never_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp)
            write(parent/'judge/E1/part-001/attempt-01.json',{'validation':'UNRESOLVED','prompt_sha256':fingerprint('same request'),'model':'m','content':'bad'})
            with patch('scripts.eval_rules_generation.runtime.experiment.judge_case004.BudgetedClient') as factory:
                client=ReuseValidatedCalls({'accepted_response_models':['m']},parent)
                client('same request',[])
                factory.return_value.assert_called_once()
                self.assertEqual(client.reused,[])


if __name__=='__main__':unittest.main()
