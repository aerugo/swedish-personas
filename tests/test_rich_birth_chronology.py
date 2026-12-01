"""Conservative fictional date derivation and exact raw-response replay."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

import rich_pipeline as pipeline
from rich_birth_chronology import VERSION, VALIDATION_POLICY, derive_birth_ages, normalize_life
from rich_export import _stage
from rich_material import validate_material_annotations
from rich_request_representation import VERSION as REQUEST_VERSION
from test_rich_origin_repair import OfflineClient

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / 'artifacts/rich/identity_selection04_pilot'
IDENT = 'f56209a4faa10d770ae897142d89fc48'


class BirthChronologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = json.loads((RUN / 'stages' / IDENT / 'life.attempt1.json').read_text())['receipt']
        cls.raw = pipeline.parse_json(cls.receipt['text'])
        cls.row = json.loads((RUN / 'sampled.json').read_text())[0]
        candidates = json.loads((RUN / 'stages' / IDENT / 'candidates.json').read_text())
        cls.selected = candidates[candidates['selected']]
        cls.payload = json.loads(cls.receipt['request']['messages'][1]['content'])

    def errors(self, life):
        return pipeline.validate_life(life, self.row, self.selected,
            schema_version=pipeline.LIFE_SCHEMA_VERSION, context_references=True,
            require_timeline_shape=True, require_source_origins=True) + validate_material_annotations(life)

    def test_real_failure_becomes_valid_only_by_two_logged_numeric_derivations(self):
        original = copy.deepcopy(self.raw)
        self.assertEqual(len(self.errors(original)), 2)
        result, changes = normalize_life(original, self.row['base'], self.selected)
        self.assertEqual(self.errors(result), [])
        self.assertEqual([(c['before'], c['after']) for c in changes], [(33, 31), (36, 34)])
        self.assertTrue(all(c['policy'] == VERSION for c in changes))
        restored = copy.deepcopy(result)
        restored['timeline'][1]['age'], restored['timeline'][2]['age'] = 33, 36
        self.assertEqual(restored, original)
        self.assertEqual(original, self.raw)
        self.assertEqual(normalize_life(result, self.row['base'], self.selected), (result, []))

    def test_ambiguous_invalid_and_already_compatible_births_are_unchanged(self):
        for mode in ('compatible', 'birthday', 'unknown', 'lower_bound', 'richer_text',
                     'duplicate_birth', 'duplicate_member', 'bad_link', 'adoption',
                     'negative', 'nan', 'relative_older', 'bound_relative', 'extra_metadata'):
            with self.subTest(mode=mode):
                life = copy.deepcopy(self.raw)
                life['timeline'] = [life['timeline'][1]]
                event = life['timeline'][0]; base = copy.deepcopy(self.row['base'])
                member = next(m for m in life['household']['members'] if m['id'] == 'r2')
                if mode == 'compatible': event['age'] = 31
                elif mode == 'birthday': event['age'] = 32
                elif mode == 'unknown': member['age'] = None
                elif mode == 'lower_bound': base['age_is_lower_bound'] = True
                elif mode == 'richer_text': event['event'] = 'När han är 33 föds sonen Johan.'
                elif mode == 'duplicate_birth': life['timeline'].append(copy.deepcopy(event))
                elif mode == 'duplicate_member': life['household']['members'].append(copy.deepcopy(member))
                elif mode == 'bad_link': event['family_event']['person_id'] = 'missing'
                elif mode == 'adoption': event['family_event']['type'] = 'adoption'
                elif mode == 'negative': event['age'] = -1
                elif mode == 'nan': event['age'] = float('nan')
                elif mode == 'relative_older': member['age'] = 70
                elif mode == 'bound_relative': member['age_is_lower_bound'] = True
                elif mode == 'extra_metadata': event['source_ids'] = ['external-claim']
                result, changes = derive_birth_ages(life, base)
                self.assertEqual(changes, [])
                self.assertEqual(json.dumps(result, sort_keys=True), json.dumps(life, sort_keys=True))

    def test_policy_is_opt_in_and_raw_receipt_replays_with_tamper_detection(self):
        contract = pipeline.generation_contract(recipe=pipeline.RELIGIOUS_PRACTICE_RECIPE)
        self.assertNotIn('birth_chronology', contract)
        with self.assertRaisesRegex(ValueError, 'recipe 0.30'):
            pipeline.generation_contract(birth_chronology=True)
        contract = pipeline.generation_contract(recipe=pipeline.RELIGIOUS_PRACTICE_RECIPE, birth_chronology=True)
        self.assertEqual(contract['life_validation'], VALIDATION_POLICY)
        with tempfile.TemporaryDirectory() as temp:
            client = OfflineClient(self.receipt['text'])
            runner = pipeline.StageRunner(temp, client, recipe=pipeline.RELIGIOUS_PRACTICE_RECIPE)
            normalize = lambda x: normalize_life(x, self.row['base'], self.selected)
            result = runner.run(IDENT, 'life', 'test life', self.payload, self.errors,
                                max_tokens=8192, validation_policy=VALIDATION_POLICY, normalize=normalize)
            self.assertEqual(client.calls, 1)
            manifest = {'recipe': pipeline.RELIGIOUS_PRACTICE_RECIPE, 'model': client.model,
                        'source_code_hashes': pipeline.source_code_hashes(), 'generation_contract': contract,
                        'request_policy': {'version': 'rich-request-policy-0.2', 'json_representation': REQUEST_VERSION}}
            self.assertEqual(_stage(temp, IDENT, 'life', manifest)[0], result)
            path = Path(temp) / 'stages' / IDENT / 'life.json'
            saved = json.loads(path.read_text())
            self.assertEqual(saved['validation_attempts'][0]['normalization'], normalize(self.raw)[1])
            saved['validation_attempts'][0]['normalization'][0]['after'] += 1
            path.write_text(json.dumps(saved))
            with self.assertRaisesRegex(ValueError, 'origin repair'):
                _stage(temp, IDENT, 'life', manifest)


if __name__ == '__main__':
    unittest.main()
