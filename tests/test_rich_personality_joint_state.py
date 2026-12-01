import copy
import json
import random
import unittest

from rich_crime_history import PARENT, FRAUD
from rich_personality_history import HistoryPersonalitySampler
from rich_personality_history_integration import prepare, history_bundle
from rich_personality_joint import JointPersonalitySampler, digest
from rich_personality_joint_state import JointHistoryState, marginal_specification, TRAITS
from rich_pipeline import sample_rich, HISTORY_PERSONALITY_RECIPE


class JointStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, registry = sample_rich(64, 2026112998, recipe=HISTORY_PERSONALITY_RECIPE)
        module = registry['personality_joint_module']
        cls.joint = JointPersonalitySampler(module['target_weights'], strength=1,
            target_scope=module['target']['target_scope'])
        cls.reverse = prepare(cls.joint, copy.deepcopy(registry))
        cls.api = JointHistoryState(cls.reverse)
        cls.linked = [r for r in cls.rows if r['components']['personality_history_receipt']['status'] == 'conditioned_research']
        cls.row = cls.linked[0]
        cls.base, cls.seed = cls.row['base'], cls.row['seed']
        cls.history = history_bundle(cls.row['components']['assignments'])
        cls.spec = marginal_specification(cls.history)

    def test_real_generation_rows_round_trip_without_mutation(self):
        before = digest(self.rows)
        states = set()
        for row in self.linked:
            state = self.api.from_generation_row(row)
            decoded = json.loads(json.dumps(state, ensure_ascii=False, allow_nan=False))
            restored = self.api.restore(decoded, row['base'], row['seed'],
                fixed_history=history_bundle(row['components']['assignments']))
            self.assertEqual(state, restored)
            self.assertEqual(len(restored['aspect_receipt']['scores']), 10)
            self.assertEqual(len(restored['latent_domains']), 5)
            states.add(restored['outcomes'][PARENT]['value'])
        self.assertEqual(states, {'yes', 'no'})
        self.assertEqual(before, digest(self.rows))

    def test_spec_does_not_carry_old_outcomes_or_outcome_dependent_probabilities(self):
        changed = copy.deepcopy(self.history)
        for a in changed['assignments']:
            a['value'], a['value_sv'], a['draw'] = 'tampered', 'tampered', .9999
            a['distribution']['probabilities'] = {'yes': .99, 'no': .01}
            a['distribution']['parent_conditioning'] = {'value': 'tampered'}
        self.assertEqual(marginal_specification(changed), self.spec)
        for a, frame in zip(self.history['assignments'], self.spec['source_frame']):
            self.assertEqual(a['reference_period'], frame['reference_period'])
            self.assertEqual(a['distribution']['conditioning'], frame['distribution']['conditioning'])
            self.assertEqual(a['notes'], frame['notes'])
        for invalid in ({**self.spec, 'value': 'yes'}, {**self.spec, 'subset_target': 1.01},
                        {**self.spec, 'parent_target': True}):
            with self.assertRaises(ValueError):
                self.api.new(self.base, self.seed, invalid)

    def test_rehashing_changed_state_cannot_authorize_a_different_draw(self):
        state = self.api.fixed(self.base, self.seed, self.history)
        def change_latent(s): s['latent_domains'][0] += .00001
        def use_rounded(s): s['latent_domains'] = [(s['public_domain_scores'][t]-50)/10 for t in TRAITS]
        def change_aspect(s): s['aspect_receipt']['scores']['volatility'] += 1
        def change_period(s): s['source_specification']['reference_period'] = 'lifetime'
        def change_route(s): s['route'] = 'new_history'
        def change_model(s): s['model']['history']['strength'] = .5
        def change_outcome(s): s['outcomes'][PARENT]['status'] = 'new_draw'
        def add_unknown(s): s['optional_new_meaning'] = True
        for change in (change_latent, use_rounded, change_aspect, change_period, change_route,
                       change_model, change_outcome, add_unknown):
            altered = copy.deepcopy(state)
            change(altered)
            altered['state_sha256'] = digest({k:v for k,v in altered.items() if k != 'state_sha256'})
            with self.subTest(change=change.__name__), self.assertRaisesRegex(ValueError, 'reconstructed'):
                self.api.restore(altered, self.base, self.seed, fixed_history=self.history)
        with self.assertRaisesRegex(ValueError, 'version'):
            self.api.restore({**state, 'version':'unknown'}, self.base, self.seed, fixed_history=self.history)

    def test_external_anchors_seed_and_parameter_scenario_are_required(self):
        state = self.api.fixed(self.base, self.seed, self.history)
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            self.api.restore(state, self.base, self.seed)
        for base, seed in (({**self.base, 'name':'Changed'}, self.seed), (self.base,self.seed+1)):
            with self.assertRaisesRegex(ValueError, 'reconstructed'):
                self.api.restore(state, base, seed, fixed_history=self.history)
        changed = copy.deepcopy(self.history)
        changed['assignments'][0]['reference_period'] = 'different observation period'
        with self.assertRaises(ValueError):
            self.api.restore(state, self.base, self.seed, fixed_history=changed)
        alternative = HistoryPersonalitySampler(self.joint, self.reverse.mapping,
            coefficient=self.reverse.coefficient, strength=.5,
            effect_source=self.reverse.receipt['effect_source'], assumptions=['test weaker link'])
        with self.assertRaisesRegex(ValueError, 'reconstructed'):
            JointHistoryState(alternative).restore(state, self.base, self.seed, fixed_history=self.history)
        with self.assertRaisesRegex(ValueError, 'reconstructed'):
            self.api.restore(state, self.base, self.seed, specification=self.spec)

    def test_forward_independent_streams_latent_likelihood_and_structural_targets(self):
        before = random.getstate()
        state = self.api.new(self.base, self.seed, self.spec)
        self.assertEqual(random.getstate(), before)
        self.assertEqual(state, self.api.new(self.base, self.seed, self.spec))
        self.assertEqual(state, self.api.restore(json.loads(json.dumps(state)), self.base,
            self.seed, specification=self.spec))
        self.assertEqual(self.api.probability(state, self.base, self.seed, specification=self.spec),
                         state['parent_likelihood_at_domains'])
        self.assertNotEqual(state['latent_domains'], [(state['public_domain_scores'][t]-50)/10 for t in TRAITS])
        for p, f in ((0,0),(1,0),(1,1)):
            spec = copy.deepcopy(self.spec)
            spec['parent_target'], spec['subset_target'] = p,f
            for frame, target in zip(spec['source_frame'],(p,f)):
                frame['distribution']['target_probabilities'] = {'yes':target,'no':1-target}
            got = self.api.new(self.base,self.seed,spec)
            self.assertEqual(got['outcomes'][PARENT]['value'], 'yes' if p else 'no')
            self.assertEqual(got['outcomes'][FRAUD]['value'], 'yes' if f else 'no')

    def test_zero_history_link_is_exact_and_unsupported_scope_is_not_imputed(self):
        reverse = HistoryPersonalitySampler(self.joint,self.reverse.mapping,
            coefficient=self.reverse.coefficient,strength=0,
            effect_source=self.reverse.receipt['effect_source'],assumptions=['test zero link'])
        api = JointHistoryState(reverse)
        fixed, new = api.fixed(self.base,self.seed,self.history), api.new(self.base,self.seed,self.spec)
        self.assertEqual(fixed['latent_domains'],new['latent_domains'])
        self.assertEqual(fixed['public_domain_scores'],new['public_domain_scores'])
        self.assertEqual(fixed['aspect_receipt']['scores'],new['aspect_receipt']['scores'])
        self.assertEqual(new['parent_likelihood_at_domains'],self.spec['parent_target'])
        for age in (4,19,65,84):
            with self.assertRaisesRegex(ValueError,'scope'):
                self.api.new({**self.base,'age':age},self.seed,self.spec)
        with self.assertRaises(ValueError):
            self.api.new(self.base,True,self.spec)
        mutated = copy.deepcopy(self.row)
        mutated['components']['personality_receipt']['scores']['extraversion'] += 1
        with self.assertRaisesRegex(ValueError,'domain profile'):
            self.api.from_generation_row(mutated)


if __name__ == '__main__':
    unittest.main()
