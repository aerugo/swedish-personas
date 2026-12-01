"""Offline proposal checks only; no production mutation or inference client."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(HERE))
import rich_pipeline as rp
import proposal_helpers as p

RUN = ROOT / 'artifacts/rich/gemma_family23_check'
ROBIN = 'deb8a3d9d1e218e2903a58faac7b08dc'
ELLEN = '5e6796c4314fd859f227f284093c52db'


class FakeClient:
    model = 'offline-proposal-fixture'

    def __init__(self, text):
        self.text, self.calls = text, 0

    def chat(self, messages, **kwargs):
        self.calls += 1
        return {'text': self.text, 'request': {'model': self.model,
                'messages': copy.deepcopy(messages), **kwargs, 'stream': False}}


class ProposalChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.robin = json.loads((RUN / 'profiles' / (ROBIN + '.json')).read_text())
        cls.editor_payload = json.loads(json.loads((RUN / 'stages' / ELLEN /
                            'editor.budget1.json').read_text())['request']['messages'][1]['content'])
        cls.ellen_row = next(row for row in json.loads((RUN / 'sampled.json').read_text())
                             if row['id'] == ELLEN)
        cls.ellen_receipts = [json.loads((RUN / 'stages' / ELLEN /
                              f'editor.attempt{i}.json').read_text()) for i in (1, 2, 3)]

    def test_exact_prompt_replacements_leave_historical_constant_unchanged(self):
        old = rp.LIFE_SYSTEM
        changed = p.proposed_life_system(old)
        self.assertEqual(rp.LIFE_SYSTEM, old)
        self.assertNotIn('base:-id', changed)
        for before, after in p.ANCHOR_REPLACEMENTS:
            self.assertIn(before, old)
            self.assertIn(after, changed)
        self.assertIn('fictional_elaboration', changed)
        self.assertIn('base:kommun', changed)

    def test_actual_robin_provenance_gap_and_nonmutating_narrow_correction(self):
        profile = self.robin
        life, selected = profile['life_record'], profile['selected_components']
        before = copy.deepcopy(profile)
        self.assertEqual(rp.validate_life(life, profile, selected,
            schema_version=profile['life_schema_version'], context_references=True,
            require_timeline_shape=True), [])
        errors = p.empirical_origin_errors(life, selected)
        self.assertEqual(len(errors), 1)
        self.assertIn('child_registered_family_type', errors[0])
        corrected = copy.deepcopy(life)
        corrected['major_attributes'][0]['origin'] = 'model_prior_assignment'
        self.assertEqual(p.empirical_origin_errors(corrected, selected), [])
        self.assertEqual(corrected['details'], life['details'])
        self.assertEqual(corrected['household'], life['household'])
        self.assertEqual(profile, before)

    def test_ordinary_invented_actions_and_significant_modeled_addition_allowed(self):
        profile = self.robin
        life = copy.deepcopy(profile['life_record'])
        life['major_attributes'][0]['origin'] = 'model_prior_assignment'
        life['details'].append({'id': 'ordinary_new_detail',
            'text': 'Robin tappar ena vanten på vägen hem och går tillbaka för att leta.',
            'origin': 'fictional_elaboration', 'anchor_ids': [], 'significance': 'supporting'})
        life['major_attributes'].append({'attribute': 'new_modeled_fact', 'value': 'example',
             'origin': 'model_prior_assignment', 'component_ids': [], 'reason': 'Explicit model prior'})
        self.assertEqual(p.empirical_origin_errors(life, profile['selected_components']), [])
        self.assertEqual(rp.validate_life(life, profile, profile['selected_components'],
            schema_version=profile['life_schema_version'], context_references=True,
            require_timeline_shape=True), [])

    def test_mixed_support_does_not_launder_model_prior_into_empirical(self):
        inputs = [{'id': 'observed', 'origin': 'empirical_assignment'},
                  {'id': 'modeled', 'origin': 'model_prior_assignment'}]
        item = {'attribute': 'fact', 'origin': 'empirical_assignment', 'component_ids': ['observed']}
        self.assertEqual(p.empirical_origin_errors({'major_attributes': [item]}, inputs), [])
        item['component_ids'].append('modeled')
        self.assertEqual(len(p.empirical_origin_errors({'major_attributes': [item]}, inputs)), 1)
        for origin in ('model_prior_assignment', 'derived'):
            item['origin'] = origin
            self.assertEqual(p.empirical_origin_errors({'major_attributes': [item]}, inputs), [])

    def test_actual_three_ellen_attempts_identify_same_fixed_base_problem(self):
        base, components = self.editor_payload['base'], self.ellen_row['components']['assignments']
        for saved in self.ellen_receipts:
            proposal = rp.parse_json(saved['receipt']['text'])
            original = copy.deepcopy(proposal)
            outcome = p.fixed_base_conflict(proposal, base, components)
            self.assertEqual(outcome['assessment_type'], 'model_judgment_not_fact')
            self.assertFalse(outcome['original_facts_changed'])
            self.assertFalse(outcome['downstream_generation_allowed'])
            self.assertTrue(all(c['ids'][0] in {'base:occupation', 'base:occupation_code'}
                                for c in outcome['conflicts']))
            self.assertEqual(proposal, original)
        self.assertNotEqual(self.ellen_receipts[0]['receipt']['text'],
                            self.ellen_receipts[1]['receipt']['text'])

    def test_explicit_unresolved_and_nonterminal_controls(self):
        base = self.editor_payload['base']
        proposal = {'edits': [], 'unresolved_fixed_conflicts': [
            {'ids': ['base:age', 'base:occupation'], 'reason': 'Model judgment only'}]}
        self.assertEqual(p.fixed_base_conflict(proposal, base, [])['status'],
                         'unresolved_fixed_base_conflict')
        self.assertIsNone(p.fixed_base_conflict({'edits': []}, base, []))
        self.assertIsNone(p.fixed_base_conflict({'edits': [{'id': 'unknown_component'}]}, base, []))
        self.assertIsNone(p.fixed_base_conflict({'edits': [{'id': 'editable_component'}]}, base,
                                              [{'id': 'editable_component'}]))
        with self.assertRaises(ValueError):
            p.fixed_base_conflict({'unresolved_fixed_conflicts': [{'ids': ['base:invented'],
                                                                  'reason': 'invalid reference'}]}, base, [])

    def test_current_stage_runner_stops_once_and_reuses_untouched_receipt_on_resume(self):
        text = self.ellen_receipts[0]['receipt']['text']
        client = FakeClient(text)
        with tempfile.TemporaryDirectory() as tmp:
            runner = rp.StageRunner(tmp, client)
            folder = Path(tmp) / 'stages' / ELLEN

            def check(value):
                diagnostic = p.fixed_base_conflict(value, self.editor_payload['base'],
                                                   self.ellen_row['components']['assignments'])
                if diagnostic:
                    rp.write_fixed_json(folder / 'editor_conflict.json', diagnostic)
                    raise p.FixedBaseConflict(diagnostic)
                return []

            for _ in range(2):
                with self.assertRaisesRegex(p.FixedBaseConflict, 'model judgment, not a proven contradiction'):
                    runner.run(ELLEN, 'editor', rp.EDITOR_SYSTEM + '\n\n' + p.EDITOR_INSTRUCTION,
                               self.editor_payload, check, temperature=.3, max_attempts=3)
            self.assertEqual(client.calls, 1)
            self.assertEqual(len(list(folder.glob('editor.attempt*.json'))), 1)
            self.assertFalse((folder / 'editor.json').exists())
            self.assertFalse((folder / 'life.json').exists())
            self.assertEqual(json.loads((folder / 'editor.attempt1.json').read_text())['receipt']['text'], text)

    def test_actual_bad_anchor_remains_invalid_not_auto_repaired(self):
        ident = '9a6d5a5b0ca0b63a72a004fccdac1211'
        run = ROOT / 'artifacts/rich/gemma_child_health22_check'
        profile = json.loads((run / 'profiles' / (ident + '.json')).read_text())
        raw = json.loads((run / 'stages' / ident / 'life.attempt1.json').read_text())
        first = rp.parse_json(raw['receipt']['text'])
        before = copy.deepcopy(first)
        errors = rp.validate_life(first, profile, profile['selected_components'],
            schema_version=profile['life_schema_version'], context_references=True,
            require_timeline_shape=True)
        self.assertTrue(any('base:-id' in e and 'unknown' in e for e in errors))
        self.assertEqual(first, before)


if __name__ == '__main__':
    unittest.main()
