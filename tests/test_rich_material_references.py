"""Finite metadata repair must not rewrite a life or manufacture source evidence."""
import copy
import unittest

from experiments.archive import rich_life_account as life
import rich_material_references as refs
import rich_pipeline as pipeline
from rich_salience import passage_selection
from experimental.test_rich_life_account import fixed_fixture, notes_result


class MaterialReferenceTests(unittest.TestCase):
    def setUp(self):
        self.row, self.assignments, self.core, self.anchors, _ = fixed_fixture()
        self.catalog = refs.catalog(self.row['base'], self.assignments, self.core)

    def errors(self, raw, **kwargs):
        return life.validate_result(raw, self.row, self.assignments, self.core,
                                    'notes', references=True, **kwargs)

    def test_catalog_pointers_resolve_to_exact_typed_inputs(self):
        inputs = {'base': pipeline.base_context(self.row['base'], precise=True),
                  'components': self.assignments, 'fixed_core': self.core, 'established_work': None}
        self.assertEqual(self.catalog['binding_sha256'], refs.digest(inputs))
        for record in self.catalog['records'].values():
            value = inputs
            for part in record['pointer'].split('/')[1:]:
                part = part.replace('~1', '/').replace('~0', '~')
                value = value[int(part)] if isinstance(value, list) else value[part]
            self.assertEqual(refs.digest(value), record['value_sha256'], record['id'])

    def test_binding_changes_with_source_even_if_ids_do_not(self):
        changed = copy.deepcopy(self.core)
        changed['household']['members'][0]['name'] = 'Ett annat namn'
        new = refs.catalog(self.row['base'], self.assignments, changed)
        self.assertEqual(set(new['records']), set(self.catalog['records']))
        self.assertNotEqual(new['binding_sha256'], self.catalog['binding_sha256'])
        self.assertNotEqual(new['catalog_sha256'], self.catalog['catalog_sha256'])

    def test_repairs_only_explicit_paths_and_unambiguous_case(self):
        raw = notes_result()
        source = self.assignments[0]['id']
        raw['details'][0]['anchor_ids'] = ['household.members:r1', 'fixed_core:timeline',
            'fixed_core:household.members.r1', 'fixed_core', source.upper()]
        before = copy.deepcopy(raw)
        normalized, changes = refs.normalize_references(raw, self.catalog)
        self.assertEqual(raw, before)
        self.assertEqual(normalized['details'][0]['anchor_ids'],
                         ['r1', 'context:timeline', 'r1', 'context:fixed_core', source])
        self.assertEqual(len(changes), 5)
        self.assertEqual(self.errors(normalized), [])
        replay = copy.deepcopy(before)
        for change in changes:
            self.assertEqual(change['catalog_sha256'], self.catalog['catalog_sha256'])
            self.assertEqual(change['target'], self.catalog['records'][change['after']])
            i, j = int(change['path'].split('/')[2]), int(change['path'].split('/')[4])
            self.assertEqual(replay['details'][i]['anchor_ids'][j], change['before'])
            replay['details'][i]['anchor_ids'][j] = change['after']
        self.assertEqual(replay, normalized)
        self.assertEqual(refs.normalize_references(normalized, self.catalog), (normalized, []))

    def test_unknown_links_are_not_fuzzily_repaired(self):
        raw = notes_result()
        raw['details'][0]['anchor_ids'] = ['household.members:r99', 'fixed_core:invented',
                                        ' r1 ', 'r-1', 'fixed_core:timeline.0']
        normalized, changes = refs.normalize_references(raw, self.catalog)
        self.assertEqual((normalized, changes), (raw, []))
        self.assertTrue(any('unknown anchors' in e for e in self.errors(normalized)))

    def test_case_collisions_and_dynamic_detail_ids_remain_untouched(self):
        assignments = self.assignments + [{'id': 'ABC'}, {'id': 'Abc'}]
        catalog = refs.catalog(self.row['base'], assignments, self.core)
        raw = notes_result()
        raw['details'][0]['anchor_ids'] = ['abc']
        self.assertEqual(refs.normalize_references(raw, catalog), (raw, []))
        for detail_id, link in [('R1', 'r1'), ('R1', 'household.members:r1'),
                                ('Fixed_core', 'fixed_core'), ('fixed_core', 'fixed_core')]:
            with self.subTest(detail_id=detail_id, link=link):
                raw = notes_result()
                raw['details'].append({**raw['details'][0], 'id': detail_id, 'anchor_ids': []})
                raw['details'][0]['anchor_ids'] = [link]
                self.assertEqual(refs.normalize_references(raw, self.catalog), (raw, []))

    def test_canonical_namespace_collisions_fail(self):
        for ident in ('r1', 'context:timeline', 'fixed_core'):
            with self.subTest(ident=ident):
                with self.assertRaises(ValueError):
                    refs.catalog(self.row['base'], self.assignments + [{'id': ident}], self.core)

    def test_supplied_context_is_opt_in_and_immutable(self):
        raw = notes_result()
        raw['details'][0]['anchor_ids'] = ['context:timeline']
        self.assertEqual(self.errors(raw), [])
        self.assertTrue(life.validate_result(raw, self.row, self.assignments, self.core, 'notes'))
        assembled = life.assemble_life(self.core, raw, 'notes')
        self.assertTrue(pipeline.validate_life(assembled, self.row, self.assignments,
            schema_version=pipeline.LIFE_SCHEMA_VERSION, fixed_context=self.core))
        assembled['timeline'][0]['age'] += 1
        errors = pipeline.validate_life(assembled, self.row, self.assignments,
            schema_version=pipeline.LIFE_SCHEMA_VERSION, context_references=True, fixed_context=self.core)
        self.assertTrue(any('changed fixed context: timeline' in e for e in errors))

    def test_reference_cannot_become_empirical_component(self):
        raw = notes_result()
        raw['major_attribute_additions'] = [{'attribute': 'ett nytt antagande', 'value': 'påhitt',
            'origin': 'model_prior_assignment', 'component_ids': ['context:timeline'], 'reason': 'Fiktion.'}]
        self.assertTrue(any('unknown component id' in e for e in self.errors(raw)))
        raw['major_attribute_additions'][0]['component_ids'] = ['fixed_core:timeline']
        normalized, changes = refs.normalize_references(raw, self.catalog)
        self.assertEqual((normalized, changes), (raw, []))
        self.assertTrue(self.errors(normalized))

    def test_all_catalog_ids_are_accepted_only_in_the_opt_in_contract(self):
        raw = notes_result()
        raw['details'][0]['anchor_ids'] = list(self.catalog['records'])
        self.assertEqual(self.errors(raw), [])
        self.assertTrue(life.validate_result(raw, self.row, self.assignments, self.core, 'notes'))

    def test_work_must_be_supplied_and_validated(self):
        for work in (None, {'status': 'validated', 'work': {'tasks': []}},
                     {'status': 'rejected', 'work': {'tasks': ['unaccepted']}}):
            self.assertNotIn('established_work', refs.catalog(
                self.row['base'], self.assignments, self.core, work)['records'])
        work = {'status': 'validated', 'work': {'tasks': ['canonical supplied task']}}
        catalog = refs.catalog(self.row['base'], self.assignments, self.core, work)
        self.assertIn('established_work', catalog['records'])
        raw = notes_result()
        raw['details'][0]['anchor_ids'] = ['established_work']
        self.assertTrue(self.errors(raw))
        self.assertEqual(self.errors(raw, established_work=work), [])

    def test_context_carries_no_rarity_bonus(self):
        raw = notes_result()
        raw['details'][0]['anchor_ids'] = ['context:timeline']
        assembled = life.assemble_life(self.core, raw, 'notes')
        actual = passage_selection(self.row['id'], assembled, self.anchors, variant_seed=7)['candidates']
        assembled['details'][0]['anchor_ids'] = []
        control = passage_selection(self.row['id'], assembled, self.anchors, variant_seed=7)['candidates']
        a = next(c for c in actual if c['id'] == 'detail:new_note')
        b = next(c for c in control if c['id'] == 'detail:new_note')
        self.assertEqual(a['unresolved_anchor_ids'], ['context:timeline'])
        for key in ('inclusion_probability', 'prevalence', 'selected', 'reasons'):
            self.assertEqual(a[key], b[key])

    def test_prompt_inventory_is_opt_in_and_does_not_duplicate_source_values(self):
        original = life.life_payload(self.row, self.assignments, self.anchors, self.core)
        revised = life.life_payload(self.row, self.assignments, self.anchors, self.core, references=True)
        prompt = revised.pop('reference_catalog')
        self.assertEqual(revised, original)
        self.assertEqual(prompt, refs.prompt_catalog(self.catalog))
        self.assertNotIn('aliases', prompt)
        self.assertTrue(life.life_system('notes', references=True).startswith(life.life_system('notes')))
        with self.assertRaises(ValueError):
            life.life_system('account', references=True)

    def test_corrupt_catalog_fails_and_bad_output_still_fails_validation(self):
        broken = copy.deepcopy(self.catalog)
        broken['aliases']['fixed_core'] = 'r1'
        for value in (broken, None, [], {}):
            with self.assertRaises(ValueError):
                refs.normalize_references(notes_result(), value)
        for raw in (None, [], {}, {'details': [None], 'major_attribute_additions': []},
                    {'details': [{'id': 'x', 'anchor_ids': [None]}], 'major_attribute_additions': []}):
            self.assertEqual(refs.normalize_references(raw, self.catalog), (raw, []))
            self.assertTrue(self.errors(raw))


if __name__ == '__main__':
    unittest.main()
