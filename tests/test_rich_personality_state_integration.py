"""Persistence must not change the people, prompts or established recipe paths."""
import copy
import json
import unittest

from rich_pipeline import (sample_rich, generation_contract, source_code_hashes,
                           HISTORY_PERSONALITY_RECIPE, RELIGIOUS_PRACTICE_RECIPE,
                           JOINT_PERSONALITY_RECIPE, editor_payload)
from rich_personality_joint import JointPersonalitySampler, digest
from rich_personality_history_integration import prepare as history_sampler, history_bundle
from rich_personality_aspects import load_model
from rich_personality_state_integration import (KEY, REGISTRY_KEY, VERSION, prepare,
                                               carry_to_profile, reconstruct, validate_row)


class JointStateIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline, cls.old_registry = sample_rich(64, 2026112998, recipe=HISTORY_PERSONALITY_RECIPE)
        cls.rows, cls.registry = sample_rich(64, 2026112998, recipe=HISTORY_PERSONALITY_RECIPE,
                                           persist_joint_state=True)
        module = cls.registry['personality_joint_module']
        joint = JointPersonalitySampler(module['target_weights'], strength=1,
                                       target_scope=module['target']['target_scope'])
        cls.sampler = history_sampler(joint, copy.deepcopy(cls.old_registry))
        cls.aspects = load_model()
        cls.api = prepare(cls.sampler, cls.aspects, {})
        cls.linked = next(r for r in cls.rows if r[KEY]['status'] == 'persisted')
        cls.fallback = next(r for r in cls.rows if r[KEY]['status'] == 'outside_scope')
        cls.manifest = {'recipe': HISTORY_PERSONALITY_RECIPE,
                        'generation_contract': generation_contract(recipe=HISTORY_PERSONALITY_RECIPE,
                                                                   persist_joint_state=True),
                        'source_code_hashes': source_code_hashes()}

    @staticmethod
    def profile(row):
        profile = {'id': row['id']}
        carry_to_profile(row, profile)
        return profile

    def test_same_people_and_editor_inputs_with_explicit_linked_and_fallback_states(self):
        registry = copy.deepcopy(self.registry)
        registry.pop(REGISTRY_KEY)
        self.assertEqual(registry, self.old_registry)
        states, fallback_count = set(), 0
        for row, old in zip(self.rows, self.baseline):
            comparison = {k: v for k, v in row.items() if k not in (KEY, 'registry_sha256')}
            self.assertEqual(comparison, {k: v for k, v in old.items() if k != 'registry_sha256'})
            self.assertEqual(editor_payload(row['base'], row['components']['assignments']),
                             editor_payload(old['base'], old['components']['assignments']))
            decoded = json.loads(json.dumps(row, allow_nan=False))
            validate_row(decoded, self.profile(decoded), self.api)
            if row[KEY]['state']:
                state = row[KEY]['state']
                self.assertEqual(len(state['latent_domains']), 5)
                self.assertEqual(len(state['aspect_receipt']['scores']), 10)
                self.api.restore(state, row['base'], row['seed'],
                                 fixed_history=history_bundle(row['components']['assignments']))
                states.add(state['route_receipt']['observed_history'])
            else:
                fallback_count += 1
        self.assertEqual(states, {'yes', 'no'})
        self.assertGreater(fallback_count, 0)

    def test_loss_or_rehashed_tampering_is_rejected(self):
        row = self.linked
        with self.assertRaisesRegex(ValueError, 'lost or changed'):
            validate_row(row, {'id': row['id']}, self.api)
        for field in ('latent_domains', 'route', 'model'):
            altered = copy.deepcopy(row)
            state = altered[KEY]['state']
            if field == 'latent_domains':
                state[field][0] += .00001
            elif field == 'route':
                state[field] = 'new_history'
            else:
                state[field]['runtime']['python'] = 'different'
            state['state_sha256'] = digest({k: v for k, v in state.items() if k != 'state_sha256'})
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'reconstructed draw'):
                validate_row(altered, self.profile(altered), self.api)
        fallback = copy.deepcopy(self.fallback)
        fallback[KEY]['state'] = row[KEY]['state']
        with self.assertRaisesRegex(ValueError, 'reconstructed draw'):
            validate_row(fallback, self.profile(fallback), self.api)

    def test_contract_code_and_runtime_cannot_silently_change(self):
        api = reconstruct(self.manifest, self.registry, self.sampler, self.aspects)
        validate_row(self.linked, self.profile(self.linked), api)
        registry = copy.deepcopy(self.registry)
        registry[REGISTRY_KEY]['runtime']['python'] = 'different'
        with self.assertRaisesRegex(ValueError, 'runtime'):
            reconstruct(self.manifest, registry, self.sampler, self.aspects)
        manifest = copy.deepcopy(self.manifest)
        manifest['source_code_hashes']['src/rich_personality_joint_state.py'] = 'tampered'
        with self.assertRaisesRegex(ValueError, 'implementation'):
            reconstruct(manifest, self.registry, self.sampler, self.aspects)
        manifest = copy.deepcopy(self.manifest)
        manifest['generation_contract'][KEY] = 'unknown'
        with self.assertRaisesRegex(ValueError, 'Unsupported'):
            reconstruct(manifest, self.registry, self.sampler, self.aspects)

    def test_legacy_contracts_and_undeclared_states(self):
        manifest = {'recipe': HISTORY_PERSONALITY_RECIPE,
                    'generation_contract': generation_contract(recipe=HISTORY_PERSONALITY_RECIPE)}
        self.assertNotIn(KEY, manifest['generation_contract'])
        self.assertIsNone(reconstruct(manifest, self.old_registry, self.sampler, self.aspects))
        validate_row(self.baseline[0], self.profile(self.baseline[0]), None)
        with self.assertRaisesRegex(ValueError, 'no declared'):
            reconstruct(manifest, self.registry, self.sampler, self.aspects)
        with self.assertRaisesRegex(ValueError, 'Undeclared'):
            validate_row(self.linked, self.profile(self.linked), None)
        with self.assertRaisesRegex(ValueError, 'reconstructed draw'):
            validate_row(self.baseline[0], self.profile(self.baseline[0]), self.api)

    def test_second_supported_recipe_and_unsupported_recipe(self):
        collected = []
        rows, registry = sample_rich(4, 2026112998, recipe=RELIGIOUS_PRACTICE_RECIPE,
                                    persist_joint_state=True, row_consumer=collected.append)
        self.assertEqual(rows, [])
        self.assertEqual(len(collected), 4)
        self.assertEqual(registry[REGISTRY_KEY]['version'], VERSION)
        self.assertTrue(all(KEY in r for r in collected))
        self.assertEqual(generation_contract(recipe=RELIGIOUS_PRACTICE_RECIPE,
                                            persist_joint_state=True)[KEY], VERSION)
        with self.assertRaisesRegex(ValueError, '0.29 or 0.30'):
            sample_rich(0, 1, recipe=JOINT_PERSONALITY_RECIPE, persist_joint_state=True)
        with self.assertRaisesRegex(ValueError, '0.29 or 0.30'):
            generation_contract(recipe=JOINT_PERSONALITY_RECIPE, persist_joint_state=True)


if __name__ == '__main__':
    unittest.main()
