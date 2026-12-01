"""Recover explicit misplaced references without a factual or literary edit."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

import rich_pipeline as pipeline
from rich_birth_chronology import VALIDATION_POLICY, normalize_life
from rich_export import _stage
from rich_material import validate_material_annotations
from rich_origin_repair import VERSION, repair_origin_labels
from rich_request_representation import VERSION as REQUEST_VERSION
from rich_relationships import validate_interpretation
from test_rich_origin_repair import OfflineClient

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT/'artifacts/rich/gemma_integrated30_fresh12_scope2'
IDENT = 'ed04dc692607e86d6b5009a1b7763ef6'


class BaseReferenceRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = RUN/'stages'/IDENT
        cls.receipt = json.loads((folder/'life.attempt1.json').read_text())['receipt']
        cls.raw = pipeline.parse_json(cls.receipt['text'])
        cls.row = next(r for r in json.loads((RUN/'sampled.json').read_text()) if r['id'] == IDENT)
        cls.payload = json.loads(cls.receipt['request']['messages'][1]['content'])
        candidates = json.loads((folder/'candidates.json').read_text())
        cls.selected = candidates[candidates['selected']]
        cls.relationship = json.loads((folder/'relationship_context.json').read_text())

    def errors(self, life):
        return (pipeline.validate_life(life, self.row, self.selected,
                    schema_version=pipeline.LIFE_SCHEMA_VERSION, context_references=True,
                    established_work=self.payload.get('established_work'),
                    require_timeline_shape=True, require_source_origins=True)
                + validate_material_annotations(life)
                + validate_interpretation(life, self.relationship))

    def test_saved_failure_recovered_by_two_metadata_moves_only(self):
        before = copy.deepcopy(self.raw)
        self.assertEqual(len(self.errors(before)), 2)
        result, changes = normalize_life(before, self.row['base'], self.selected)
        self.assertEqual(self.errors(result), [])
        self.assertEqual([c['after'] for c in changes], [['base:background'], ['base:education_level']])
        self.assertTrue(all(c['policy'] == VERSION for c in changes))
        restored = copy.deepcopy(result)
        for c in changes:
            restored['major_attributes'][c['index']]['component_ids'] = c['before']
        self.assertEqual(restored, before)
        self.assertEqual(before, self.raw)
        self.assertEqual(normalize_life(result, self.row['base'], self.selected), (result, []))
        # Export sees the projected request, generation sees the complete base.
        self.assertEqual(normalize_life(before, self.payload['base'], self.payload['components']), (result, changes))

    def test_ambiguous_or_unsupported_claim_is_not_repaired(self):
        item = self.raw['major_attributes'][0]
        for mode in ('different_value', 'longer_value', 'longer_reason', 'two_references',
                     'nonempty_refs', 'missing_refs', 'malformed_refs', 'unknown_field',
                     'fictional_name', 'null_base', 'unknown_base', 'modeled_origin',
                     'derived_origin', 'numeric_value'):
            with self.subTest(mode=mode):
                candidate = copy.deepcopy(item); base = copy.deepcopy(self.row['base'])
                if mode == 'different_value': candidate['value'] = 'utrikes född'
                elif mode == 'longer_value': candidate['value'] += '; talar arabiska hemma'
                elif mode == 'longer_reason': candidate['reason'] += ' samt egen tolkning'
                elif mode == 'two_references': candidate['reason'] += ', base:education_level'
                elif mode == 'nonempty_refs': candidate['component_ids'] = ['base:sex']
                elif mode == 'missing_refs': candidate.pop('component_ids')
                elif mode == 'malformed_refs': candidate['component_ids'] = ''
                elif mode == 'unknown_field': candidate['reason'] = 'base:not_a_key'
                elif mode == 'fictional_name':
                    candidate['reason'] = 'base:name'; candidate['value'] = base['name']
                elif mode == 'null_base': base['background'] = None
                elif mode == 'unknown_base': base = None
                elif mode == 'modeled_origin': candidate['origin'] = 'model_prior_assignment'
                elif mode == 'derived_origin': candidate['origin'] = 'derived'
                elif mode == 'numeric_value': candidate['value'] = 41
                life = {'major_attributes': [candidate]}
                result, changes = repair_origin_labels(life, self.selected, base=base)
                self.assertEqual((result, changes), (life, []))

    def test_other_invalidity_survives_and_raw_receipt_replay_checks_metadata(self):
        bad = copy.deepcopy(self.raw); bad['timeline'][0]['age'] = -1
        fixed, changes = normalize_life(bad, self.row['base'], self.selected)
        self.assertEqual(len(changes), 2)
        self.assertIn('timeline age outside life', ' '.join(self.errors(fixed)))
        with tempfile.TemporaryDirectory() as temp:
            client = OfflineClient(self.receipt['text'])
            runner = pipeline.StageRunner(temp, client, recipe=pipeline.RELIGIOUS_PRACTICE_RECIPE)
            normalize = lambda x: normalize_life(x, self.row['base'], self.selected)
            result = runner.run(IDENT, 'life', 'test life', self.payload, self.errors,
                                max_tokens=8192, validation_policy=VALIDATION_POLICY, normalize=normalize)
            self.assertEqual(client.calls, 1)
            manifest = {'recipe':pipeline.RELIGIOUS_PRACTICE_RECIPE, 'model':client.model,
                        'source_code_hashes':pipeline.source_code_hashes(),
                        'generation_contract':pipeline.generation_contract(recipe=pipeline.RELIGIOUS_PRACTICE_RECIPE, birth_chronology=True),
                        'request_policy':{'version':'rich-request-policy-0.2','json_representation':REQUEST_VERSION}}
            self.assertEqual(_stage(temp, IDENT, 'life', manifest)[0], result)
            path = Path(temp)/'stages'/IDENT/'life.json'
            saved = json.loads(path.read_text())
            saved['validation_attempts'][0]['normalization'][0]['after'] = ['base:sex']
            path.write_text(json.dumps(saved))
            with self.assertRaisesRegex(ValueError, 'origin repair'):
                _stage(temp, IDENT, 'life', manifest)


if __name__ == '__main__':
    unittest.main()
