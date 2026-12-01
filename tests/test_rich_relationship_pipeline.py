"""Source distinctions reach life and the unchanged writer without another stage."""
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
import rich_styleguide as sg
import rich_relationships as relations
from test_rich_integrated_pipeline import IntegratedClient
from test_rich_styleguide import fixture


def inputs():
    row, _, life, _, _ = fixture()
    row['components']['assignments'] += [
        {'id': 'young_adult_relationship_status', 'label_sv': 'Självbeskriven relationsstatus',
         'value': 'single', 'value_sv': 'singel', 'origin': 'empirical_assignment',
         'unit': 'person', 'reference_period': 'current self-report', 'source_ids': ['fhm_ungkab23']},
        {'id': 'household_person_position', 'label_sv': 'Registrerad hushållsställning',
         'value': {'household_type': 'SBUB', 'position': 'Bsamm'},
         'value_sv': {'household_type': 'sammanboende utan barn', 'position': 'personer i samboförhållande'},
         'origin': 'empirical_assignment', 'unit': 'person', 'reference_period': '31 December 2025',
         'source_ids': ['scb_household_position']}]
    # Existing relatives remain; add a co-resident without manufacturing romance.
    life['household']['members'].append({'id': 'r_context', 'name': 'Kim', 'relation': 'medboende',
        'age': 30, 'co_resident': True, 'registered_own_child': False, 'household_child_position': False})
    life['relationship_interpretation'] = {'member_id': 'r_context', 'interpretation': 'unresolved', 'context': ''}
    return row, life


class RelationshipPipelineTests(unittest.TestCase):
    def test_optional_context_reaches_both_stages_without_source_or_detail_edits(self):
        row, life = inputs(); original = copy.deepcopy((row, life))
        client = IntegratedClient(life, None)
        with tempfile.TemporaryDirectory() as tmp:
            profile = rp.run_person(row, tmp, client, editor=False, writer_style=sg.STYLE,
                life_material='concrete-notes', relationship_context=True)
            context = relations.build_context(row['base'], row['components']['assignments'])
            self.assertEqual(profile['relationship_context'], context)
            self.assertEqual(profile['life_record'], life)
            self.assertEqual(profile['selected_components'], row['components']['assignments'])
            self.assertEqual(profile['generation_contract']['relationship_context'], relations.VERSION)
            payloads = [json.loads(call['messages'][1]['content']) for _, call in client.calls]
            self.assertEqual(payloads[0]['relationship_context'], relations.prompt_context(context))
            self.assertEqual(payloads[1]['relationssammanhang'], relations.writer_context(life, context))
            self.assertNotIn('description', payloads[1]['givna_forhallanden']['liv']['household'])
            self.assertEqual(client.calls[-1][1]['messages'][0]['content'], sg.SYSTEM)
            self.assertEqual(json.loads((Path(tmp)/'stages'/row['id']/'relationship_context.json').read_text()), context)
            self.assertEqual(rp.run_person(row, tmp, client, editor=False, writer_style=sg.STYLE,
                life_material='concrete-notes', relationship_context=True), profile)
        self.assertEqual([stage for stage, _ in client.calls], ['life', 'prose'])
        self.assertEqual((row, life), original)

    def test_inactive_case_preserves_exact_life_and_writer_requests(self):
        row, _, life, _, _ = fixture(); calls = []
        for enabled in (False, True):
            client = IntegratedClient(life, None)
            with tempfile.TemporaryDirectory() as tmp:
                profile = rp.run_person(row, tmp, client, editor=False, writer_style=sg.STYLE,
                    life_material='concrete-notes', relationship_context=enabled)
            calls.append(client.calls)
            if enabled:
                self.assertFalse(profile['relationship_context']['applicable'])
        self.assertEqual(calls[0], calls[1])

    def test_old_ambiguous_member_label_is_rejected_before_writer(self):
        row, life = inputs(); life['household']['members'][-1]['relation'] = 'sambo'
        client = IntegratedClient(life, None)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                rp.write_person_prose(row, row['components']['assignments'], life, tmp, client,
                    relationship_context=True)
        self.assertEqual(client.calls, [])

    def test_mode_restrictions_fail_before_sampling_or_inference(self):
        row, life = inputs(); client = IntegratedClient(life, None)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'full Swedish guide'):
                rp.run_person(row, tmp, client, relationship_context=True)
        self.assertEqual(client.calls, [])
        with self.assertRaises(ValueError):
            rp.generation_contract(sg.STYLE, relationship_context=True, recipe='rich-swedish-development-0.20')
        with self.assertRaises(ValueError):
            rp.generation_contract(sg.STYLE, relationship_context=True, writer_brief='canonical')
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, 'sample_rich') as sampling:
            with patch.object(sys, 'argv', ['rich_generate', '--output', tmp, '--relationship-context']):
                with self.assertRaises(SystemExit): cli.main()
            sampling.assert_not_called()

    def test_cli_freezes_explicit_context_mode(self):
        row, _ = inputs()
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, 'sample_rich', return_value=([row], {})):
            with patch.object(sys, 'argv', ['rich_generate', '--output', tmp, '--size', '1',
                    '--writer-style', sg.STYLE, '--relationship-context', '--sample-only']):
                cli.main()
            manifest = json.loads((Path(tmp)/'manifest.json').read_text())
            self.assertEqual(manifest['generation_contract']['relationship_context'], relations.VERSION)
            self.assertIn('src/rich_relationships.py', manifest['source_code_hashes'])

if __name__ == '__main__': unittest.main()
