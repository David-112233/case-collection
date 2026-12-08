"""Response headroom cannot change criteria or silently bypass fixed caps."""
import math
import unittest
from unittest.mock import patch
from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light


class OutputHeadroomTests(unittest.TestCase):
    def tasks(self, count):
        return [{'request': {'members': [{'member_id': 'm00001'}]}} for _ in range(count)]

    def test_default_matches_old_transport(self):
        for count in (1, 16, 40):
            tasks = self.tasks(count)
            for cap in (256, 4096, 6000):
                self.assertEqual(light.output_limit(tasks, {'max_output_tokens': cap}),
                                 light.base.output_limit(tasks, {'max_output_tokens': cap}))

    def test_headroom_is_reserved_and_actual_request_still_capped(self):
        tasks = self.tasks(16)
        config = {'max_output_tokens': 6000, 'light_output_token_multiplier': 2}
        self.assertEqual(light.output_limit(tasks, config), 5760)
        with patch.object(light, 'bundle', return_value=({}, [])), \
             patch.object(light, 'response_format_for', return_value={'type': 'json_object'}), \
             patch.object(light, 'request_text', return_value='unchanged'):
            self.assertEqual(light.estimate_batch(tasks, config)['output_tokens'], 5760)
            large = self.tasks(40)
            # Batch-fit must see the uncapped requirement and split it; dispatch
            # can never exceed max_output_tokens even for a malformed caller.
            self.assertGreater(light.estimate_batch(large, config)['output_tokens'], 6000)
            self.assertEqual(light.output_limit(large, config), 6000)

    def test_invalid_or_reduced_headroom_rejected(self):
        for value in (True, '2', None, 0, -1, .5, math.nan, math.inf):
            with self.subTest(value=value), self.assertRaises(ValueError):
                light.output_limit(self.tasks(1), {'light_output_token_multiplier': value})


if __name__ == '__main__':
    unittest.main()
