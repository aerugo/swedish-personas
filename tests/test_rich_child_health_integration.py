"""The new child measure must preserve old people and retain its own meaning."""
import copy
import json
import sys
import unittest
from provenance_parity import refresh_implementation_provenance
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import rich_pipeline as rp
from rich_child_health import ChildHealthSampler, COMPONENT_ID, SOURCE_ID, ASSUMPTIONS
from rich_context import project_components
from rich_salience import anchor_selection

BASELINE = ROOT / 'artifacts/rich/child_health_preintegration_baseline_2026_11_29.json'


def serialized(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def without_child(row):
    result = copy.deepcopy(row)
    result.pop('recipe')
    result.pop('registry_sha256')
    c = result['components']
    c.pop('child_health_receipt', None)
    c['assignments'] = [a for a in c['assignments'] if a['id'] != COMPONENT_ID]
    c['unavailable'] = [a for a in c['unavailable'] if a['id'] != COMPONENT_ID]
    c['assumptions'] = [a for a in c['assumptions'] if a not in ASSUMPTIONS]
    return result


class ChildHealthIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = json.loads(BASELINE.read_text())
        cls.rows, cls.registry = rp.sample_rich(30, cls.old['seed'], include_child_family=False)
        cls.sampler = ChildHealthSampler()

    def test_thirty_frozen_people_and_all_previous_draws_are_unchanged(self):
        self.assertEqual(len(self.rows), len(self.old['rows']))
        for old, new in zip(self.old['rows'], self.rows):
            self.assertEqual(serialized(without_child(new)), serialized(without_child(refresh_implementation_provenance(old, self.old["registry"]))), old['id'])
            self.assertEqual(new['recipe'], 'rich-swedish-development-0.24')
            self.assertEqual(new['registry_sha256'], rp.digest(self.registry))
            receipt = new['components']['child_health_receipt']
            self.assertEqual(receipt['rng_scope'], f"rich-child-health:{self.old['seed']}:{new['id']}")
        self.assertEqual(sum(c['components']['child_health_receipt']['status'] == 'assigned' for c in self.rows), 1)

    def test_registry_adds_only_reviewed_child_module_and_sources(self):
        stripped = copy.deepcopy(self.registry)
        self.assertEqual(stripped.pop('child_health_module'), self.sampler.registry_metadata())
        self.assertEqual(stripped['sources'].pop(SOURCE_ID), self.sampler.sources[SOURCE_ID])
        for path, sha in self.sampler.input_hashes.items():
            self.assertEqual(stripped['input_hashes'].pop(path), sha)
        self.assertEqual(serialized(stripped), serialized(refresh_implementation_provenance(self.old['registry'], self.old['registry'])))

    def test_additional_child_draws_cannot_change_prior_population(self):
        original = ChildHealthSampler.sample
        def extra_draws(sampler, base, rng, existing_assignments=()):
            for _ in range(20):
                rng.random()
            return original(sampler, base, rng, existing_assignments)
        with patch.object(ChildHealthSampler, 'sample', extra_draws):
            changed, _ = rp.sample_rich(30, self.old['seed'], include_child_family=False)
        for original, altered in zip(self.rows, changed):
            self.assertEqual(serialized(without_child(original)), serialized(without_child(altered)))

    def test_child_projection_retains_measurement_and_does_not_reinterpret_unknown_source(self):
        a = next(a for row in self.rows for a in row['components']['assignments'] if a['id'] == COMPONENT_ID)
        p = project_components([a])
        self.assertEqual(p['items'][0]['value'], a['value'])
        self.assertEqual(p['items'][0]['origin'], 'model_prior_assignment')
        rule = p['shared_rules']['child_selfrated_health']
        self.assertIn('diagnos', rule)
        self.assertIn('2021/22', rule)
        self.assertNotIn('full_assignment_fallback', p['items'][0].get('projection', ''))
        for changes in ({'reference_year': 2024}, {'source_ids': ['other']},
                        {'measurement_semantics_version': 'future'}, {'reference_period': 'past year'}):
            changed = dict(a, **changes)
            item = project_components([changed])['items'][0]
            self.assertEqual(item['projection'], 'full_assignment_fallback')
            for key, value in changed.items():
                self.assertEqual(item[key], value)

    def test_both_substantive_states_are_optional_and_lower_health_gets_own_rate(self):
        class Rng:
            def __init__(self, value): self.value = value
            def random(self): return self.value
        states = [self.sampler.sample({'age': 13, 'registered_sex_code': '2'}, Rng(d))['assignments'][0]
                  for d in (0, .999)]
        candidates = []
        for a, p in zip(states, (.84, .16)):
            variants = [anchor_selection({'id': 'health-salience-fixture'}, [a], seed)['candidates'][0]
                        for seed in range(100)]
            self.assertEqual({v['selected'] for v in variants}, {True, False})
            c = variants[0]
            self.assertIsNone(c['narrative_exclusion_reason'])
            self.assertAlmostEqual(c['prevalence']['probability'], p)
            candidates.append(c)
        self.assertGreater(candidates[1]['inclusion_probability'], candidates[0]['inclusion_probability'])
        unknown = dict(states[1], source_ids=['unknown'])
        c = anchor_selection({'id': 'health-salience-fixture'}, [unknown])['candidates'][0]
        self.assertIsNone(c['prevalence']['probability'])


if __name__ == '__main__':
    unittest.main()
