import json,tempfile,unittest
from pathlib import Path
from scripts.eval_rules_generation.runtime.experiment.large_packet import read_packet,read_packet_ancestry

class StreamingPacketTests(unittest.TestCase):
    def test_ancestry_retains_exact_metadata_without_sample_values(self):
        value={'subject':{'model':'x','nested':{'v':True}},'samples':[{'many':[1,2,3],'subject':'unrelated'}],
               'supplement_provenance':{'parent':'same','chain':[{'sha':'abc'}]}}
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'packet.json';path.write_text(json.dumps(value),encoding='utf8')
            self.assertEqual(read_packet_ancestry(path),{k:value[k] for k in ('subject','supplement_provenance')})
    def test_all_values_and_numeric_types_match_standard_json(self):
        value={'unicode':'完整原文😃','samples':[{'null':None,'boolean':True,'int':42,'large_int':9007199254740991,'float':42.0,'decimal':0.125,'negative':-0.0}],'empty':[]}
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'packet.json';path.write_text(json.dumps(value,ensure_ascii=False),encoding='utf8')
            actual=read_packet(path,threshold_bytes=0)
            self.assertEqual(json.dumps(actual,ensure_ascii=False,sort_keys=True),json.dumps(value,ensure_ascii=False,sort_keys=True))
            path.write_text('{"samples":[]} trailing',encoding='utf8')
            with self.assertRaises(Exception):read_packet(path,threshold_bytes=0)

if __name__=='__main__':unittest.main()
