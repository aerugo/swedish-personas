"""Scouting prior: eligibility, evidence status, and narrative boundaries."""
import copy
import hashlib
import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import rich_components as rc
from rich_context import project_components
from rich_salience import anchor_selection


class FixedDraw:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


class ScoutingPriorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = rc.load_registry()
        cls.prior = next(c for c in cls.registry['components'] if c['id'] == rc.SCOUTING_PRIOR_ID)

    def sample(self, age, draw=0, **extra):
        context = dict(age=age, registered_sex='Man', **extra)
        return rc.sample_components({'components':[self.prior]}, context, FixedDraw(draw))

    def test_only_inclusive_age_8_to_25_receives_a_draw(self):
        for age in (8, 12, 17, 18, 25):
            with self.subTest(age=age):
                self.assertEqual(self.sample(age)['assignments'][0]['value'], 'yes')
        for age in (0, 7, 26, 60, 100):
            with self.subTest(age=age):
                result = self.sample(age)
                self.assertEqual(result['assignments'], [])
                self.assertEqual(result['unavailable'][0]['id'], rc.SCOUTING_PRIOR_ID)
                self.assertIn('eligibility', result['unavailable'][0]['reason'])

    def test_nominal_probability_is_separate_from_published_approximation(self):
        yes = self.sample(15, .024999)['assignments'][0]
        no = self.sample(15, .025)['assignments'][0]
        self.assertEqual((yes['value'], no['value']), ('yes', 'no'))
        self.assertEqual(yes['origin'], 'model_prior_assignment')
        self.assertEqual(yes['distribution']['probabilities'], {'yes':.025, 'no':.975})
        self.assertNotIn('raw_percent', yes['distribution'])
        self.assertEqual(yes['distribution']['nominal_percent'], {'yes':2.5, 'no':97.5})
        self.assertEqual(yes['distribution']['source_statement']['qualifier'], 'just_under')
        self.assertIsNone(yes['reference_year'])
        self.assertEqual(yes['distribution']['publication_year'], 2024)
        self.assertEqual(yes['reference_period'], rc.SCOUTING_PRIOR_PERIOD)
        self.assertTrue(any('rounded 2.5%' in a for a in self.sample(15)['assumptions']))
        scenario = yes['distribution']['model_prior']['sensitivity_scenarios'][0]
        self.assertEqual(scenario['probability'], .02)
        self.assertIn('not_active', scenario['status'])
        self.assertIn('not a sourced', scenario['meaning'].lower())

    def test_sex_origin_and_other_traits_do_not_invent_conditioning(self):
        outcomes = []
        for sex in ('Man', 'Kvinna', 'unknown'):
            context = {'age':15, 'registered_sex':sex, 'base_background':'utrikes född',
                       'religion':'muslim', 'kommun':'Rinkeby', 'household_has_parent_scout':True}
            a = rc.sample_components({'components':[self.prior]}, context, FixedDraw(.02))['assignments'][0]
            self.assertEqual(a['distribution']['conditioning'], {})
            outcomes.append(a)
        self.assertEqual(outcomes[0], outcomes[1])
        self.assertEqual(outcomes[1], outcomes[2])

    def test_prior_is_bound_to_its_own_source(self):
        self.assertEqual(self.prior['source_ids'], ['scouts_strategy_2024'])
        self.assertTrue(self.prior['enabled'])

    def test_primary_source_cache_and_unknown_observation_year_are_traceable(self):
        source = self.registry['sources']['scouts_strategy_2024']
        path = ROOT/'research/rich_personas/everyday'/source['cache_path']
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), source['sha256'])
        self.assertEqual(source['publication_year'], 2024)
        self.assertIsNone(source['reference_year'])
        self.assertIsNone(source['method']['observation_year'])
        self.assertEqual(self.prior['source_locator']['pdf_page_1based'], 9)
        self.assertIn('8–25', self.prior['raw_evidence']['statistic']['source_quote'])

    def test_unreviewed_scope_or_rate_cannot_silently_activate(self):
        edits = [
            lambda r:r['eligible_population'].update(minimum_age=7),
            lambda r:r['eligible_population'].update(maximum_age=26),
            lambda r:r.update(reference_year=2024),
            lambda r:r.update(reference_period='past 12 months'),
            lambda r:r.update(source_id='scouts_2025'),
            lambda r:r.update(id='unreviewed_prior'),
            lambda r:r['model_prior'].update(nominal_probability=.02),
            lambda r:r['statistic'].update(qualifier='exact'),
            lambda r:r.update(joint_cells=[{'age_min':8,'age_max':10,'percent':9}]),
        ]
        for edit in edits:
            row = copy.deepcopy(self.prior['raw_evidence'])
            edit(row)
            with self.subTest(row=row):
                self.assertFalse(rc._everyday(row)['enabled'])

    def test_positive_rarity_is_a_prior_and_negative_is_not_a_topic(self):
        yes = self.sample(15)['assignments'][0]
        no = self.sample(15,.8)['assignments'][0]
        plans = [anchor_selection({'id':'scout-example','base':{'age':15}}, [a], 1) for a in (yes,no)]
        candidates = [next(c for c in p['candidates'] if c['id']==rc.SCOUTING_PRIOR_ID) for p in plans]
        self.assertEqual(candidates[0]['prevalence']['probability'], .025)
        self.assertEqual(candidates[0]['prevalence']['basis'], 'evidence_informed_approximate_model_prior')
        self.assertEqual(candidates[0]['prevalence']['evidence_status'], 'model_prior_assignment')
        self.assertGreater(candidates[0]['inclusion_probability'], .88)
        self.assertLess(candidates[0]['inclusion_probability'], 1)
        self.assertEqual(candidates[1]['inclusion_probability'], 0)
        self.assertFalse(candidates[1]['selected'])
        self.assertIsNone(candidates[1]['prevalence']['probability'])

    def test_writer_fallback_preserves_scope_and_prior_without_relabeling(self):
        for draw in (0,.8):
            a = self.sample(15,draw)['assignments'][0]
            item = project_components([a], reference_year=2025, precise=True)['items'][0]
            self.assertEqual(item['projection'], 'full_assignment_fallback')
            self.assertEqual({k:v for k,v in item.items() if k!='projection'}, a)
            self.assertIsNone(item['reference_year'])
            self.assertTrue(any('mötesfrekvens' in n for n in item['notes']))

    def test_registry_and_assignments_remain_reproducible_without_mutation(self):
        before = copy.deepcopy(self.prior)
        registry = {'components':[self.prior]}
        a = rc.sample_components(registry, {'age':15}, random.Random(34))
        b = rc.sample_components(registry, {'age':15}, random.Random(34))
        self.assertEqual(a,b)
        self.assertEqual(self.prior,before)


if __name__ == '__main__':
    unittest.main()
