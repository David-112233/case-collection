"""Execution-wrapper dependencies are opt-in, source-bound and repository-local."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.eval_rules_generation.runtime import release
from scripts.eval_rules_generation.runtime.common import sha


class ExecutionSupportRelease(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name).resolve()
        self.support=self.root/'wrapper.py'
        self.support.write_text('# synthetic executor v1\n',encoding='utf8')
        patcher=patch.object(release,'ROOT',self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_legacy_default_and_explicit_empty_are_unchanged(self):
        self.assertEqual(release.execution_support_files({}),[])
        self.assertEqual(release.execution_support_files({'execution_support_paths':[]}),[])

    def test_invalid_types_escaping_paths_extensions_and_duplicates_rejected(self):
        bad_values=(None,'wrapper.py',{},[False],[''],['../outside.py'],[str(self.support)],
                    ['wrapper.py','./wrapper.py'],['missing.py'],['bad.html'],['.'])
        (self.root/'bad.html').write_text('synthetic',encoding='utf8')
        for value in bad_values:
            with self.subTest(value=value),self.assertRaises(ValueError):
                release.execution_support_files({'execution_support_paths':value})

    def test_bundle_includes_exact_support_hash_and_detects_source_change(self):
        case=self.root/'case';prep=case/'preparation';runtime=case/'runtime'
        here=self.root/'shared'/'runtime'
        for directory in (prep,runtime,here,here.parent/'preparation'):
            directory.mkdir(parents=True,exist_ok=True)
        documents={prep/'evaluation_config.json':{},runtime/'runtime_config.json':{},
                   runtime/'judge_config.json':{}}
        def synthetic_sha(path):
            return sha(path) if path.is_file() else 'f'*64
        with patch.object(release,'HERE',here),patch.object(release,'manual_rules_path',return_value='rules.json'), \
             patch.object(release,'resolve_policy',return_value=self.root/'policy.json'), \
             patch.object(release,'read',side_effect=lambda p:documents[p]), \
             patch.object(release,'sha',side_effect=synthetic_sha):
            legacy=release.bundle_files(case,prep,runtime)
            documents[runtime/'runtime_config.json']['execution_support_paths']=['wrapper.py']
            bound=release.bundle_files(case,prep,runtime)
            self.assertNotIn('wrapper.py',legacy)
            self.assertEqual(bound['wrapper.py'],sha(self.support))
            self.assertEqual(set(bound)-set(legacy),{'wrapper.py'})
            self.support.write_text('# synthetic executor v2\n',encoding='utf8')
            changed=release.bundle_files(case,prep,runtime)
            self.assertNotEqual(bound['wrapper.py'],changed['wrapper.py'])


if __name__=='__main__':unittest.main()
