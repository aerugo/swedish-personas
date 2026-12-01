"""Action representation must preserve material and fixed statistical inputs."""
import copy
import unittest

from experiments.archive import rich_action_material as action
import rich_material_references as refs
from experimental.test_rich_life_account import fixed_fixture


def output():
    return {'material': [
        {'id': 'a1', 'kind': 'sequence', 'steps': [
            {'actor': 'Hon', 'action': 'ställer fram maten'},
            {'actor': 'Erik', 'action': 'smakar på såsen.'}],
         'anchor_ids': ['household.members:r1'], 'origin': 'fictional_elaboration',
         'significance': 'supporting', 'entrypoint_candidate': True},
        {'id': 'a2', 'kind': 'note', 'text': 'Hon föredrar stekt strömming framför kokt fisk.',
         'anchor_ids': ['a1'], 'origin': 'fictional_elaboration', 'significance': 'incidental'}],
        'major_attribute_additions': []}


class ActionMaterialTests(unittest.TestCase):
    def setUp(self):
        self.row, self.assignments, self.core, _, _ = fixed_fixture()
        self.catalog = refs.catalog(self.row['base'], self.assignments, self.core)

    def errors(self, raw):
        return action.validate(raw, self.row, self.assignments, self.core,
                               None, self.catalog, action=True)

    def test_compiler_preserves_exact_content_order_and_metadata(self):
        raw, before = output(), output()
        notes, mapping = action.compile_notes(raw)
        self.assertEqual(raw, before)
        self.assertEqual(notes['details'][0]['text'], 'Hon ställer fram maten. Erik smakar på såsen.')
        self.assertEqual(notes['details'][1]['text'], raw['material'][1]['text'])
        self.assertEqual(len(mapping), 2)
        for i, item in enumerate(raw['material']):
            for k in ('id', 'origin', 'anchor_ids', 'significance'):
                self.assertEqual(notes['details'][i][k], item[k])
        self.assertTrue(notes['details'][0]['entrypoint_candidate'])
        self.assertEqual(self.errors(raw), [])

    def test_adapter_logs_compilation_and_only_anchor_repair(self):
        raw = output()
        notes, receipt = action.adapt(raw, self.catalog, action=True)
        self.assertEqual(notes['details'][0]['anchor_ids'], ['r1'])
        self.assertEqual(len(receipt['reference_changes']), 1)
        self.assertEqual(receipt['raw_sha256'], refs.digest(raw))
        self.assertEqual(receipt['normalized_sha256'], refs.digest(notes))
        self.assertEqual(len(receipt['compilation']), 2)

    def test_no_sequence_or_note_quota(self):
        for kind in ('sequence', 'note'):
            raw = output()
            raw['material'] = [u for u in raw['material'] if u['kind'] == kind]
            raw['material'][0]['anchor_ids'] = []
            self.assertEqual(self.errors(raw), [])

    def test_no_core_replacement_or_fiction_promotion(self):
        for change in ({'fixed_core': self.core}, {'details': []}):
            raw = {**output(), **change}
            self.assertTrue(self.errors(raw))
        raw = output()
        raw['material'][0]['origin'] = 'derived'
        self.assertTrue(self.errors(raw))
        raw = output()
        raw['major_attribute_additions'] = [{'attribute': 'ny uppgift', 'value': 'test',
            'origin': 'empirical_assignment', 'component_ids': ['context:fixed_core'], 'reason': 'test'}]
        self.assertTrue(self.errors(raw))

    def test_malformed_shapes_and_unknown_fields_fail(self):
        for raw in (None, [], {}, {'material': [], 'major_attribute_additions': []}):
            self.assertTrue(self.errors(raw))
        for changed in ({'steps': []}, {'steps': None}, {'text': 'must not discard this'},
                        {'why': 'must not discard this'}, {'steps': [{'actor': 'Hon', 'action': ' gör mat'}]},
                        {'steps': [{'actor': 'Hon', 'action': 'gör mat', 'meaning': 'test'}]}):
            raw = output()
            raw['material'][0].update(changed)
            self.assertTrue(self.errors(raw), changed)

    def test_unknown_anchors_duplicates_and_self_reference_still_fail(self):
        for links in (['invented_source'], ['a1']):
            raw = output()
            raw['material'][0]['anchor_ids'] = links
            self.assertTrue(self.errors(raw))
        raw = output()
        raw['material'][1]['id'] = 'a1'
        self.assertTrue(self.errors(raw))

    def test_semantics_are_not_claimed_validated(self):
        raw = output()
        raw['material'][0]['steps'][0]['action'] = 'är en enastående person och har femton barn'
        self.assertEqual(self.errors(raw), [])  # Structural pass is not a quality/fact verdict.


if __name__ == '__main__':
    unittest.main()
