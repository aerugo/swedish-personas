"""Joint calibration, source crosswalk and actual household-draw invariants."""
import copy
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from rich_households import HouseholdSampler
from rich_migration_joint import RegionalMigrationSampler, REGIONS, SCENARIOS, ipf


class MigrationJointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.households = HouseholdSampler()
        cls.models = {s: RegionalMigrationSampler(cls.households, s) for s in SCENARIOS}

    def test_ipf_known_solution_and_zero_margin(self):
        x, receipt = ipf([[1, 1], [1, 1]], [.3, .7], [.4, .6])
        for actual, expected in zip(x, [[.12, .18], [.28, .42]]):
            for a, b in zip(actual, expected): self.assertAlmostEqual(a, b)
        x, _ = ipf([[1, 1], [1, 1]], [0, 1], [.4, .6])
        self.assertEqual(x[0], [0, 0]); self.assertAlmostEqual(x[1][0], .4)

    def test_ipf_retains_odds_ratio(self):
        x, _ = ipf([[8, 2], [1, 9]], [.2, .8], [.6, .4])
        self.assertAlmostEqual(x[0][0]*x[1][1]/(x[0][1]*x[1][0]), 36)

    def test_ipf_refuses_invalid_support_and_nonconvergence(self):
        for seed in ([[0, 1], [1, 1]], [[-1, 1], [1, 1]], [[float('nan'), 1], [1, 1]]):
            with self.assertRaises(ValueError): ipf(seed, [1, 1], [1, 1])
        with self.assertRaisesRegex(ValueError, 'did not converge'):
            ipf([[99, 1], [1, 99]], [.1, .9], [.9, .1], max_iterations=1)

    def test_scb_exceptions_and_mapping_coverage(self):
        m = self.models['reference']
        self.assertFalse(set(self.households.birthplace_labels) - set(m.crosswalk))
        for code, region in {'TR':'020','CY':'020','SU':'050','XK':'020','QT':'020','TW':'040','ÖOF':'100'}.items():
            self.assertEqual(m.crosswalk[code]['region'], region)

    def test_all_strata_and_scenarios_preserve_margins_and_positive_support(self):
        for scenario, m in self.models.items():
            for band, sex in self.households.birthplaces:
                with self.subTest(scenario=scenario, band=band, sex=sex):
                    fit = m.fit(band, sex)
                    self.assertLessEqual(fit['convergence']['maximum_marginal_error'], 1e-10)
                    upper_age = 1000 if band == '100+5' else 4 if band == '-4' else int(band.split('-')[1])
                    for state, probability in zip(fit['fine_states'], fit['fine_probabilities']):
                        minimum_years = {'630':0, '640':5, '650':10, '660':15}[state['years_in_sweden']]
                        if minimum_years > upper_age:self.assertEqual(probability, 0)
                    recovered = [0.] * len(fit['fine_states'])
                    for i, r in enumerate(REGIONS):
                        if fit['row_probabilities'][i] == 0: continue
                        country = next(c for c, n in fit['country_counts'] if n > 0 and m.crosswalk[c]['region'] == r)
                        d = m.distribution(band, sex, country)
                        self.assertAlmostEqual(sum(d['probabilities']), 1.)
                        for j, (p, baseline) in enumerate(zip(d['probabilities'], fit['fine_probabilities'])):
                            self.assertEqual(p > 0, baseline > 0)
                            recovered[j] += fit['row_probabilities'][i]*p
                            if scenario == 'independent': self.assertAlmostEqual(p, baseline, places=10)
                            if r == '100': self.assertAlmostEqual(p, baseline, places=10)
                    self.assertLess(max(abs(a-b) for a,b in zip(recovered,fit['fine_probabilities'])), 1e-10)

    def test_returned_fit_cannot_mutate_cached_fit(self):
        model = self.models['reference']; fit = model.fit('35-39','2')
        fit['joint'][0][0] = -3
        self.assertGreaterEqual(model.fit('35-39','2')['joint'][0][0], 0)

    def test_unknown_or_zero_mass_countries_and_strata_rejected(self):
        m = self.models['reference']
        for country in ['UNKNOWN', 'SE']:
            with self.assertRaises(ValueError):m.distribution('35-39','2',country)
        with self.assertRaises(ValueError):m.fit('36','2')
        with self.assertRaises(ValueError):m.fit('35-39','female')
        with self.assertRaises(ValueError):RegionalMigrationSampler(self.households,'made_up')

    def test_real_household_sampler_preserves_unrelated_draws_and_rng_position(self):
        joined = HouseholdSampler(migration_scenario='reference')
        for seed in range(20):
            age = [3, 8, 13, 24, 38, 64, 82, 101][seed % 8]
            base = {'age':age, 'registered_sex_code':'1' if seed%2 else '2',
                    'marital_status':'ogift', 'background':'utrikes född'}
            a_rng, b_rng = random.Random(seed), random.Random(seed)
            a = self.households.sample(base,a_rng); b = joined.sample(base,b_rng)
            self.assertEqual(a_rng.random(),b_rng.random())
            aa={x['id']:x for x in a['assignments']};bb={x['id']:x for x in b['assignments']}
            self.assertEqual(set(aa),set(bb))
            for key in ['household_person_position','household_resident_child_count_group']:
                self.assertEqual(aa[key],bb[key])
            for key in ['value','value_sv','draw','distribution']:
                self.assertEqual(aa['foreign_birth_country'][key],bb['foreign_birth_country'][key])
            self.assertEqual(bb['migration_residence_history']['origin'],'model_prior_assignment')
            self.assertIn('scb_regional_migration_2024',bb['migration_residence_history']['source_ids'])
            self.assertEqual(aa['migration_residence_history']['draw'],bb['migration_residence_history']['draw'])

    def test_domestic_sample_is_unchanged(self):
        joined=HouseholdSampler(migration_scenario='reference')
        base={'age':36,'registered_sex_code':'2','marital_status':'gift','background':'inrikes född med två inrikes födda föräldrar'}
        self.assertEqual(self.households.sample(base,random.Random(11)),joined.sample(base,random.Random(11)))


if __name__ == '__main__':unittest.main()
