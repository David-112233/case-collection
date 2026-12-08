import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.eval_rules_generation.preparation.multi_case.storage import save_json
from scripts.eval_rules_generation.preparation.policy import save_json as original_save


class Storage(unittest.TestCase):
    def test_stream_matches_original_bytes_without_eager_dumps(self):
        observed={'case':'115','text':'中文💜','values':[None,True,False,0,-0.0,1.125],
                  'nested':[{'raw':'line\nnext','members':['e00001','e00002']}]}
        with tempfile.TemporaryDirectory() as folder:
            old=Path(folder)/'old.json';new=Path(folder)/'new.json'
            original_save(old,observed)
            with patch.object(json,'dumps',side_effect=AssertionError('eager JSON dump is not permitted')):
                save_json(new,observed)
            self.assertEqual(new.read_bytes(),old.read_bytes())
            self.assertFalse(new.with_name('new.json.writing').exists())


if __name__=='__main__':unittest.main()
