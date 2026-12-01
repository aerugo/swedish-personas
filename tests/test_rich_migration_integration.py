"""Real preparation, frozen replay and eleven-field export; no live inference."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pyarrow.parquet as pq

import rich_pipeline as rp
import rich_export as ex
import rich_styleguide as guide
from rich_households import HouseholdSampler
from rich_migration_integration import (KEY, REGISTRY_KEY, IDS, VERSION,
    reconstruct, validate_row, carry_to_profile)
from rich_run_inputs import freeze_hashes, request_policy
from test_rich_recondition_integration import OfflineClient, SOURCE

ROOT = Path(__file__).resolve().parents[1]


class MigrationIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.registry = rp.sample_rich(12, 20261129104,
            recipe=rp.RELIGIOUS_PRACTICE_RECIPE, persist_joint_state=True,
            migration_scenario='reference', name_model='independent')
        cls.baseline, cls.old_registry = rp.sample_rich(12, 20261129104,
            recipe=rp.RELIGIOUS_PRACTICE_RECIPE, persist_joint_state=True, name_model='independent')
        cls.households = HouseholdSampler(migration_scenario='reference')
        cls.foreign = cls.rows[1]

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.run = Path(temporary.name)/'run'
        self.run.mkdir()

    @staticmethod
    def profile(row):
        result = {'id': row['id'], 'initial_components': copy.deepcopy(row['components']['assignments']),
                  'selected_components': copy.deepcopy(row['components']['assignments'])}
        carry_to_profile(row, result)
        return result

    def freeze(self, rows=None):
        rows = rows or [self.foreign]
        inputs = dict(self.registry['input_hashes'])
        inputs.update(ex.read_json(ROOT/'data/grounded_sources/manifest.json')['files'])
        inputs['data/grounded_sources/manifest.json'] = ex.file_hash(ROOT/'data/grounded_sources/manifest.json')
        self.manifest = {'recipe': rp.RELIGIOUS_PRACTICE_RECIPE, 'migration_scenario': 'reference',
            'seed': rows[0]['seed'], 'n': len(rows), 'editor': 'off', 'cohort_role': 'development',
            'model': OfflineClient.model, 'review_model': None, 'narrative_seed': 0,
            'request_policy': request_policy(OfflineClient.model), 'source_code_hashes': rp.source_code_hashes(),
            'source_input_hashes': inputs, 'sample_sha256': rp.digest(rows),
            'registry_sha256': rp.digest(self.registry), 'writer_style': guide.STYLE,
            'writer_contract': rp.writer_contract(guide.STYLE, integrated=True),
            'generation_contract': rp.generation_contract(guide.STYLE, recipe=rp.RELIGIOUS_PRACTICE_RECIPE,
                editorial_material=True, persist_joint_state=True, migration_scenario='reference')}
        for name, value in (('manifest', self.manifest), ('registry', self.registry),
                            ('sampled', rows), ('failures', [])):
            ex.write_json(self.run/(name+'.json'), value)
        freeze_hashes(ROOT, self.run/'source_inputs', inputs)
        freeze_hashes(ROOT, self.run/'code_snapshot', self.manifest['source_code_hashes'])
        return reconstruct(self.run, self.manifest, self.registry)

    def test_preparation_preserves_all_unrelated_draws_and_links_exact_fits(self):
        self.assertEqual(len(self.registry[REGISTRY_KEY]['fits']), 42)
        changed_values = 0
        for row, old in zip(self.rows, self.baseline):
            self.assertEqual(row['base'], old['base'])
            self.assertEqual(row['personality_joint_state'], old['personality_joint_state'])
            a = {v['id']: v for v in row['components']['assignments']}
            b = {v['id']: v for v in old['components']['assignments']}
            self.assertEqual(set(a), set(b))
            self.assertEqual({k:v for k,v in a.items() if k not in IDS},
                             {k:v for k,v in b.items() if k not in IDS})
            self.assertEqual({k:v for k,v in row['components'].items() if k != 'assignments'},
                             {k:v for k,v in old['components'].items() if k != 'assignments'})
            if 'foreign_birth_country' in a:
                for key in ('value', 'distribution', 'draw'):
                    self.assertEqual(a['foreign_birth_country'][key], b['foreign_birth_country'][key])
                changed_values += a['migration_residence_history']['value'] != b['migration_residence_history']['value']
                fit = self.registry[REGISTRY_KEY]['fits'][
                    a['migration_residence_history']['conditioning']['age_band']+'/'+
                    a['migration_residence_history']['conditioning']['registered_sex']]
                self.assertEqual(row[KEY]['fit_sha256'], fit['fit_sha256'])
            self.assertEqual(row['registry_sha256'], rp.digest(self.registry))
            validate_row(json.loads(json.dumps(row)), self.profile(row), self.households)
        self.assertGreater(changed_values, 0)

    def test_frozen_sources_reconstruct_every_row_and_tampering_is_rejected(self):
        sampler = self.freeze(self.rows)
        for row in self.rows:
            validate_row(row, self.profile(row), sampler)
        altered = copy.deepcopy(self.registry)
        fit = altered[REGISTRY_KEY]['fits']['45-49/1']
        fit['joint'][0][0] += .001
        fit['fit_sha256'] = rp.digest({k:v for k,v in fit.items() if k != 'fit_sha256'})
        altered[REGISTRY_KEY]['fits_sha256'] = rp.digest(altered[REGISTRY_KEY]['fits'])
        with self.assertRaisesRegex(ValueError, 'fits or policy differ'):
            reconstruct(self.run, self.manifest, altered)
        for field in ('draw', 'origin', 'conditioning', 'distribution'):
            row = copy.deepcopy(self.foreign)
            item = next(a for a in row['components']['assignments'] if a['id'] == 'migration_residence_history')
            item[field] = None
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'draw or fixed'):
                validate_row(row, self.profile(row), sampler)
        profile = self.profile(self.foreign)
        profile[KEY]['fit_sha256'] = 'changed'
        with self.assertRaisesRegex(ValueError, 'receipt lost or changed'):
            validate_row(self.foreign, profile, sampler)
        missing = dict(self.manifest)
        missing['source_code_hashes'] = {}
        with self.assertRaisesRegex(ValueError, 'implementation differs'):
            reconstruct(self.run, missing, self.registry)

    def test_partial_declarations_and_edited_conditioning_cannot_silently_pass(self):
        self.freeze()
        plain = {'generation_contract': {}}
        self.assertIsNone(reconstruct(self.run, plain, self.old_registry))
        validate_row(self.baseline[1], self.profile(self.baseline[1]), None)
        with self.assertRaisesRegex(ValueError, 'no declared'):
            reconstruct(self.run, plain, self.registry)
        with self.assertRaisesRegex(ValueError, 'Undeclared'):
            validate_row(self.foreign, self.profile(self.foreign), None)
        values = self.foreign['components']['assignments']
        editor = rp.editor_payload(self.foreign['base'], values)
        self.assertFalse(IDS & set(editor['allowed_values']))
        self.assertTrue(IDS <= set(editor['fixed_derived_components']))
        for ident in IDS:
            value = next(a for a in values if a['id'] == ident)['value']
            proposal = {'classification':'incoherent', 'reason':'Offline test', 'edits':[
                {'id':ident,'value':value,'basis':'model_judgment','reason':'Offline test'}]}
            with self.subTest(ident=ident), self.assertRaisesRegex(ValueError, 'fixed'):
                rp.edited_assignments(values, proposal)
        # Removing all top-level declarations still leaves a detectable assignment marker.
        row = copy.deepcopy(self.foreign); row.pop(KEY)
        with self.assertRaisesRegex(ValueError, 'Undeclared'):
            validate_row(row, self.profile(row), None)

    def test_cli_guard_and_supported_contract(self):
        result = subprocess.run([sys.executable, str(ROOT/'src/rich_generate.py'),
            '--output', str(self.run/'invalid'), '--sample-only', '--migration-scenario', 'reference'],
            cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('requires --religious-practice', result.stderr)
        self.assertFalse((self.run/'invalid').exists())
        with self.assertRaisesRegex(ValueError, 'recipe 0.30'):
            rp.sample_rich(0, 1, migration_scenario='reference')
        for scenario in ('reference','suppressed_low','suppressed_high','weaker','independent'):
            self.assertEqual(rp.generation_contract(recipe=rp.RELIGIOUS_PRACTICE_RECIPE,
                migration_scenario=scenario)[KEY], VERSION)
        with self.assertRaisesRegex(ValueError, 'named sensitivity'):
            rp.generation_contract(recipe=rp.RELIGIOUS_PRACTICE_RECIPE, migration_scenario='invented')
        collected=[]
        rows, registry = rp.sample_rich(2, 20261129104, row_consumer=collected.append,
            recipe=rp.RELIGIOUS_PRACTICE_RECIPE, migration_scenario='independent')
        self.assertEqual(rows, [])
        self.assertEqual(len(collected), 2)
        self.assertTrue(all(r['registry_sha256'] == rp.digest(registry) for r in collected))

    def test_mismatched_person_recipe_is_rejected_before_any_inference(self):
        class NoInference:
            def chat(self, *args, **kwargs):
                raise AssertionError('No inference may be sent for an incompatible recipe')
        with self.assertRaisesRegex(ValueError, 'recipe 0.30'):
            rp.run_person(self.foreign, self.run, NoInference(), recipe=rp.RECIPE)

    def test_real_person_stages_and_export_keep_model_and_all_eleven_fields(self):
        self.freeze()
        source = next(p for p in ex.read_jsonl(SOURCE/'profiles.jsonl') if p['id'] == self.foreign['id'])
        # Archived life serves only as an offline schema fixture. Its sentences
        # are not accepted as a new biography or evidence of current prose quality.
        for item in source['life_record']['major_attributes']:
            if set(item.get('component_ids', [])) & IDS:
                item['origin'] = 'model_prior_assignment'
        client = OfflineClient(source, 4, {})
        profile = rp.run_person(self.foreign, self.run, client, editor=False,
            writer_style=guide.STYLE, life_material='concrete-notes', recipe=rp.RELIGIOUS_PRACTICE_RECIPE)
        self.assertEqual(len(client.calls), 3)  # temperament, life, prose; no migration inference.
        self.assertEqual(profile[KEY], self.foreign[KEY])
        self.assertEqual(profile['generation_contract'], self.manifest['generation_contract'])
        (self.run/'profiles.jsonl').write_text(json.dumps(profile, ensure_ascii=False)+'\n')
        self.assertEqual(ex.load_run(self.run)['profiles'], [profile])
        target = self.run.parent/'export.parquet'
        result = ex.export_run(self.run, target, allow_development=True)
        self.assertEqual(result['dropped_records'], 0)
        actual = pq.read_table(self.run.parent/'export_hub.parquet').to_pylist()[0]
        self.assertEqual({field:actual[field] for field in ex.FIELDS}, profile['texts'])
        retained = ex.read_json(self.run.parent/'export_rich_registry.json')
        self.assertEqual(retained[REGISTRY_KEY], self.registry[REGISTRY_KEY])
        full = ex.read_jsonl(self.run.parent/'export_rich_profiles.jsonl')[0]
        self.assertEqual(full['profile'][KEY], self.foreign[KEY])
        self.assertEqual(full['sample'][KEY], self.foreign[KEY])
        profile['selected_components'] = copy.deepcopy(profile['selected_components'])
        next(a for a in profile['selected_components'] if a['id']=='foreign_birth_country')['value'] = 'SE'
        (self.run/'profiles.jsonl').write_text(json.dumps(profile, ensure_ascii=False)+'\n')
        with self.assertRaisesRegex(ValueError, 'draw or fixed'):
            ex.load_run(self.run)


if __name__ == '__main__':
    unittest.main()
