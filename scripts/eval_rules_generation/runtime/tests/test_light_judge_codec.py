"""Lossless scope and value regressions for light-judge/1.2; no API calls."""
import copy
import json
import unittest

from scripts.eval_rules_generation.runtime import light_judge_codec as codec


def border(width='0px', line='none', color='rgb(0, 0, 0)'):
    return {'border' + side + kind: value for side in codec.SIDES
            for kind, value in zip(('Width', 'Style', 'Color'), (width, line, color))}


def task(mid='m00045', observations=None):
    if observations is None:
        observations = [('sample-1', {'member': mid, 'style': {'color': 'rgb(0, 0, 0)',
                          'backgroundColor': 'rgb(204, 204, 204)', 'fontSize': '16px'},
                          'box': {'x': 1, 'y': 2, 'width': 300, 'height': 40}})]
    return {'condition': '冻结条件', 'members': [{'member_id': mid, 'label': 'Member', 'target': 'target'}],
            'context': [], 'required_states': ['hover'],
            'states': [{'sample_id': sid, 'state': ['hover'], 'images': [index + 1],
                        'measurements': [copy.deepcopy(value)]}
                       for index, (sid, value) in enumerate(observations)],
            'images': [{'image': 1, 'kind': 'viewport'}]}


class BorderCodecTests(unittest.TestCase):
    def assert_exact(self, left, right):
        self.assertEqual(json.dumps(left, sort_keys=True), json.dumps(right, sort_keys=True))

    def test_absent_vs_default_border_and_background_preserved(self):
        base = {'color': 'rgb(0, 0, 0)'}
        complete = {**base, **border(), 'backgroundImage': 'none'}
        encoded = codec.encode_style(complete)
        self.assertEqual(encoded, {**base, '$d': 3})
        self.assert_exact(codec.decode_style(encoded), complete)
        self.assert_exact(codec.decode_style(codec.encode_style(base)), base)
        self.assertNotIn('backgroundImage', codec.decode_style(codec.encode_style(base)))

    def test_nonpainting_borders_keep_actual_nondefault_values(self):
        for width, line, color in [('3px', 'none', 'red'), ('0px', 'hidden', 'blue'),
                                   ('0px', 'none', 'transparent'), (0, 'none', 'red')]:
            with self.subTest(width=width, line=line, color=color):
                original = {'color': 'black', **border(width, line, color)}
                encoded = codec.encode_style(original)
                self.assertNotIn('$d', encoded)
                self.assertEqual(encoded['border'], [width, line, color])
                self.assert_exact(codec.decode_style(encoded), original)

    def test_different_and_partial_sides_not_normalized(self):
        different = {**border(), 'borderRightColor': 'red', 'backgroundImage': 'none'}
        encoded = codec.encode_style(different)
        self.assertNotIn('border', encoded)
        self.assertEqual(encoded['borderRightColor'], 'red')
        self.assert_exact(codec.decode_style(encoded), different)
        partial = {'borderTopWidth': '0px', 'backgroundImage': None}
        self.assert_exact(codec.decode_style(codec.encode_style(partial)), partial)

    def test_existing_string_shorthand_and_numeric_types_roundtrip(self):
        original = {'border': 'none', 'opacity': 0.0, 'custom': False, 'backgroundImage': 'NONE', **border()}
        self.assert_exact(codec.decode_style(codec.encode_style(original)), original)

    def test_invalid_mask_and_conflicting_default_rejected(self):
        for value in ({'$d': 4}, {'$d': True}, {'$d': 2},
                      {'$d': 1, 'backgroundImage': 'url(x)'},
                      {'$d': 2, 'color': 'red', 'borderTopWidth': '0px'}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                codec.decode_style(value)


class ObservationCodecTests(unittest.TestCase):
    def assert_roundtrip(self, tasks, encoded=None):
        encoded = codec.encode_tasks(tasks) if encoded is None else encoded
        self.assertEqual(json.dumps(codec.decode_tasks(encoded), sort_keys=True),
                         json.dumps(tasks, sort_keys=True))
        return encoded

    def test_shared_fact_has_one_element_and_actual_sample_identity(self):
        tasks = {'SR-30.C4': task(), 'SR-31.C3': task()}
        before = copy.deepcopy(tasks)
        encoded = self.assert_roundtrip(tasks)
        a, b = (encoded['tasks'][eid]['states'][0]['measurements'][0] for eid in tasks)
        self.assertEqual(a, b)
        self.assertEqual(set(a), {'$ref'})
        self.assertEqual(encoded['facts'][a['$ref']]['member'], 'm00045')
        self.assertEqual(tasks, before)

    def test_same_hover_label_different_actual_samples_never_share_fact(self):
        tasks = {'A': task(), 'B': task()}
        tasks['B']['states'][0]['sample_id'] = 'sample-2'
        encoded = self.assert_roundtrip(tasks)
        self.assertNotIn('facts', encoded)
        # CSS may share because its complete values are equal; this does not
        # identify observations or remove their distinct sample/image labels.
        self.assertIn('styles', encoded)

    def test_different_elements_cannot_share_fact_even_with_identical_values(self):
        tasks = {'A': task('m00045'), 'B': task('m00046')}
        encoded = self.assert_roundtrip(tasks)
        self.assertNotIn('facts', encoded)
        self.assertEqual(encoded['tasks']['A']['states'][0]['measurements'][0]['member'], 'm00045')
        self.assertEqual(encoded['tasks']['B']['states'][0]['measurements'][0]['member'], 'm00046')

    def test_conflicting_value_under_same_sample_element_rejected(self):
        tasks = {'A': task(), 'B': task()}
        tasks['B']['states'][0]['measurements'][0]['style']['color'] = 'red'
        with self.assertRaisesRegex(ValueError, 'Conflicting facts'):
            codec.encode_tasks(tasks)

    def test_selected_field_subsets_are_consistent_without_becoming_equal(self):
        tasks = {'A': task(), 'B': task()}
        del tasks['B']['states'][0]['measurements'][0]['style']['fontSize']
        del tasks['B']['states'][0]['measurements'][0]['box']
        encoded = self.assert_roundtrip(tasks)
        self.assertNotIn('facts', encoded)

    def test_unchanged_member_uses_previous_state_without_losing_images(self):
        first = task()['states'][0]['measurements'][0]
        changed = copy.deepcopy(first); changed['box']['width'] = 20
        tasks = {'A': task(observations=[('s1', first), ('s2', first), ('s3', changed),
                                        ('s4', first), ('s5', first)])}
        encoded = self.assert_roundtrip(tasks)
        states = encoded['tasks']['A']['states']
        self.assertEqual(states[1]['measurements'][0], {'member': 'm00045', 'same_as': 0})
        self.assertNotIn('same_as', states[3]['measurements'][0])
        self.assertEqual(states[4]['measurements'][0], {'member': 'm00045', 'same_as': 3})
        self.assertEqual([s['images'] for s in states], [[1], [2], [3], [4], [5]])
        self.assertEqual([s['sample_id'] for s in states], ['s1', 's2', 's3', 's4', 's5'])

    def test_no_sample_identity_disables_cross_task_fact_sharing(self):
        tasks = {'A': task(), 'B': task()}
        for value in tasks.values():
            del value['states'][0]['sample_id']
        self.assertNotIn('facts', self.assert_roundtrip(tasks))

    def test_member_outside_own_roster_rejected(self):
        tasks = {'A': task()}
        tasks['A']['states'][0]['measurements'][0]['member'] = 'm99999'
        with self.assertRaisesRegex(ValueError, 'outside the task roster'):
            codec.encode_tasks(tasks)

    def test_duplicate_member_rows_are_kept_without_ambiguous_repeat(self):
        value = task()
        value['states'][0]['measurements'] *= 2
        value['states'].append(copy.deepcopy(value['states'][0]))
        value['states'][1]['sample_id'] = 'sample-2'
        encoded = self.assert_roundtrip({'A': value})
        self.assertNotIn('same_as', json.dumps(encoded))

    def test_repeat_forward_or_wrong_member_rejected(self):
        for repeat in ({'member': 'm00045', 'same_as': 0},
                       {'member': 'm00045', 'same_as': True}):
            value = task(); value['states'][0]['measurements'] = [repeat]
            with self.subTest(repeat=repeat), self.assertRaises(ValueError):
                codec.decode_tasks({'tasks': {'A': value}})

    def test_each_attribution_stage_roundtrips_and_reports_exact_size(self):
        value = task()
        value['states'][0]['measurements'][0]['style'].update(border())
        value['states'][0]['measurements'][0]['style']['backgroundImage'] = 'none'
        value['states'].append(copy.deepcopy(value['states'][0]))
        value['states'][1]['sample_id'] = 'sample-2'
        tasks = {'A': value, 'B': copy.deepcopy(value)}
        rows = codec.stage_sizes(tasks)
        self.assertEqual([r['stage'] for r in rows], ['projected'] + list(codec.STAGES))
        for count, row in enumerate(rows):
            encoded = codec.encode_tasks(tasks, stages=codec.STAGES[:count])
            self.assert_roundtrip(tasks, encoded)
            self.assertEqual(row['characters'], len(json.dumps(encoded, ensure_ascii=False, separators=(',', ':'))))
        self.assertLess(rows[-1]['characters'], rows[0]['characters'])


if __name__ == '__main__':
    unittest.main()
