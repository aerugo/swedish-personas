"""Optional procedural knowledge enters life construction, never trait sampling."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import rich_generate as cli
import rich_pipeline as rp
import rich_practices as practices
import rich_styleguide as sg
from test_rich_integrated_pipeline import IntegratedClient
from test_rich_styleguide import fixture


class PracticePipelineTests(unittest.TestCase):
    def _exercise_mode(self, interactions):
        row, _, life, _, _ = fixture()
        row['components']['assignments'].append({
            'id': 'som_crafts', 'value': 'at_least_weekly',
            'label_sv': 'Hantverk', 'value_sv': 'minst varje vecka',
            'origin': 'empirical_assignment', 'source_ids': ['som_culture_2025'],
            'unit': 'person', 'reference_period': 'past 12 months'})
        original = copy.deepcopy(row)
        library = practices.load_library()
        client = IntegratedClient(life, None)
        with tempfile.TemporaryDirectory() as tmp:
            result = rp.run_person(row, tmp, client, editor=False, writer_style=sg.STYLE,
                                   life_material='concrete-notes', practice_library=library,
                                   practice_interactions=interactions)
            plan = practices.choose_practices(row['base'], row['components']['assignments'],
                                             row['id'], 0, library, interactions=interactions)
            self.assertEqual(result['practice_selection'], plan)
            self.assertEqual(json.loads((Path(tmp) / 'stages' / row['id'] /
                                         'practice_selection.json').read_text()), plan)
            life_input = json.loads(client.calls[0][1]['messages'][1]['content'])
            self.assertEqual(life_input['everyday_practices'], practices.prompt_practices(plan))
            writer_input = json.loads(client.calls[1][1]['messages'][1]['content'])
            self.assertNotIn('everyday_practices', writer_input)
            self.assertEqual(client.calls[1][1]['messages'][0]['content'], sg.SYSTEM)
            self.assertEqual(result['generation_contract']['everyday_practices'],
                             practices.INTERACTIONS_VERSION if interactions else practices.VERSION)
            self.assertTrue(plan['selected'])
            for card in life_input['everyday_practices']['cards']:
                self.assertEqual('optional_interaction' in card, interactions)
                if interactions:
                    self.assertEqual(card['optional_interaction']['origin'],
                                     'fictional_possibility_not_source_observation')
            self.assertEqual(result['selected_components'], row['components']['assignments'])
            replay = rp.run_person(row, tmp, client, editor=False, writer_style=sg.STYLE,
                                   life_material='concrete-notes', practice_library=library,
                                   practice_interactions=interactions)
            self.assertEqual(replay, result)
        self.assertEqual(row, original)
        self.assertEqual([stage for stage, _ in client.calls], ['life', 'prose'])

    def test_references_enter_only_life_without_new_calls_or_changed_facts(self):
        self._exercise_mode(False)

    def test_interactions_enter_only_life_preserving_writer_and_sampled_facts(self):
        self._exercise_mode(True)

    def test_disabled_mode_has_no_practice_payload_or_metadata(self):
        row, _, life, _, _ = fixture()
        client = IntegratedClient(life, None)
        with tempfile.TemporaryDirectory() as tmp:
            result = rp.run_person(row, tmp, client, editor=False, writer_style=sg.STYLE,
                                   life_material='concrete-notes')
            self.assertNotIn('practice_selection', result)
            self.assertNotIn('everyday_practices', result['generation_contract'])
            self.assertFalse((Path(tmp) / 'stages' / row['id'] / 'practice_selection.json').exists())
            self.assertNotIn('everyday_practices', json.loads(client.calls[0][1]['messages'][1]['content']))

    def test_wrong_life_mode_rejected_before_inference(self):
        row, _, life, _, _ = fixture()
        client = IntegratedClient(life, None)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'concrete life notes'):
                rp.run_person(row, tmp, client, practice_library=practices.load_library())
        self.assertEqual(client.calls, [])

    def test_cli_freezes_exact_library_and_declares_contract(self):
        row, _, _, _, _ = fixture()
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, 'sample_rich', return_value=([row], {})):
            with patch.object(sys, 'argv', ['rich_generate', '--output', tmp, '--size', '1',
                    '--writer-style', sg.STYLE, '--life-material', 'concrete-notes',
                    '--everyday-practices', '--sample-only']):
                cli.main()
            manifest = json.loads((Path(tmp) / 'manifest.json').read_text())
            library = practices.load_frozen_library(tmp, manifest['everyday_practices'])
            self.assertEqual(manifest['everyday_practices'], practices.library_contract(library))
            self.assertEqual((Path(tmp) / 'inputs/practice_library.json').read_bytes(),
                             (ROOT / 'research/rich_personas/everyday/practice_library_pilot.json').read_bytes())
            self.assertEqual(manifest['generation_contract']['everyday_practices'], practices.VERSION)

    def test_interaction_cli_freezes_the_declared_mode(self):
        row, _, _, _, _ = fixture()
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, 'sample_rich', return_value=([row], {})):
            with patch.object(sys, 'argv', ['rich_generate', '--output', tmp, '--size', '1',
                    '--writer-style', sg.STYLE, '--life-material', 'concrete-notes',
                    '--everyday-practices', '--practice-interactions', '--sample-only']):
                cli.main()
            manifest = json.loads((Path(tmp) / 'manifest.json').read_text())
            library = practices.load_frozen_library(tmp, manifest['everyday_practices'])
            self.assertEqual(manifest['generation_contract']['everyday_practices'], practices.INTERACTIONS_VERSION)
            self.assertEqual(manifest['everyday_practices'], practices.library_contract(library, interactions=True))

    def test_missing_library_or_old_recipe_rejects_interactions_before_calls(self):
        row, _, life, _, _ = fixture()
        client = IntegratedClient(life, None)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'require an everyday-practice library'):
                rp.run_person(row, tmp, client, life_material='concrete-notes', practice_interactions=True)
        self.assertEqual(client.calls, [])
        for recipe, enabled in [('rich-swedish-development-0.19', True),
                                ('rich-swedish-development-0.20', False)]:
            with self.assertRaises(ValueError):
                rp.generation_contract(sg.STYLE, recipe=recipe, editorial_material=True,
                                       everyday_practices=enabled, practice_interactions=True)
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, 'sample_rich') as sampling:
            with patch.object(sys, 'argv', ['rich_generate', '--output', tmp, '--practice-interactions']):
                with self.assertRaises(SystemExit):
                    cli.main()
            sampling.assert_not_called()

    def test_historical_contract_cannot_claim_practices(self):
        with self.assertRaises(ValueError):
            rp.generation_contract(sg.STYLE, editorial_material=True,
                                   everyday_practices=True, recipe='rich-swedish-development-0.18')


if __name__ == '__main__':
    unittest.main()
