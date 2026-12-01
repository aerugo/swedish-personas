import copy
import json
import unittest

from build_material_examples import build, OUTPUT, A, E
from experiments.archive.rich_material_examples import KEY, augment, select, validate_library


class MaterialExamplesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.library = build()

    def test_reviewed_library_rebuilds_from_sources_and_authored_edits(self):
        self.assertEqual(self.library, json.loads(OUTPUT.read_text()))
        examples = validate_library(self.library)
        self.assertEqual(len(examples), 15)
        self.assertEqual(sum(e['form'] == 'short' for e in examples), 2)
        self.assertTrue(all(e['evidence']['linked_source_rows'] for e in examples if e['subject_id'] not in (A, E)))

    def test_reordering_preserves_selection_and_target_person_is_excluded(self):
        for person, age in ((A, 65), ('new-child', 11), ('new-person', 39)):
            first = select(self.library, person, age, 42)
            changed = copy.deepcopy(self.library)
            changed['examples'].reverse()
            second = select(changed, person, age, 42)
            self.assertEqual(first['selected_ids'], second['selected_ids'])
            self.assertEqual(first['block'], second['block'])
            self.assertNotIn(person, first['source_subject_ids'])

    def test_child_pool_cannot_supply_own_person_or_adult_examples(self):
        with self.assertRaises(ValueError):
            select(self.library, E, 11)
        selected = select(self.library, 'new-child', 11)
        self.assertEqual(set(selected['source_subject_ids']), {E})

    def test_counts_and_order_vary_without_duplicate_scenarios(self):
        counts, orders = set(), set()
        mapping = {e['id']: e for e in self.library['examples']}
        for seed in range(30):
            selection = select(self.library, 'new-person', 39, seed)
            ids = selection['selected_ids']
            self.assertEqual(len(ids), len({mapping[i]['scenario_id'] for i in ids}))
            counts.add(len(ids)); orders.add(tuple(ids))
        self.assertEqual(counts, {2, 3})
        self.assertGreater(len(orders), 2)

    def test_augmentation_changes_only_new_block_and_preserves_inputs(self):
        payload = {'base': {'age': 39}, 'components': [{'id': 'rare', 'value': True}],
                   'fixed_core': {'household': {'members': [{'name': 'A'}]}}}
        original = copy.deepcopy(payload)
        selection = select(self.library, 'new-person', 39)
        result = augment(payload, selection)
        self.assertEqual({k: v for k, v in result.items() if k != KEY}, payload)
        result['fixed_core']['household']['members'][0]['name'] = 'B'
        result[KEY]['exempel'][0]['anteckning'] = 'Changed'
        self.assertEqual(payload, original)
        self.assertNotEqual(selection['block']['exempel'][0]['anteckning'], 'Changed')
        with self.assertRaises(ValueError): augment(result, selection)

    def test_changed_projection_or_invalid_selection_inputs_fail(self):
        changed = copy.deepcopy(self.library)
        changed['examples'][0]['prompt']['statistik'].append('A newly invented prevalence.')
        with self.assertRaises(ValueError): validate_library(changed)
        for age, seed, maximum in ((True, 0, 3), (39, True, 3), (39, 0, 2.0), (-1, 0, 3)):
            with self.assertRaises(ValueError): select(self.library, 'target', age, seed, maximum)


if __name__ == '__main__': unittest.main()
