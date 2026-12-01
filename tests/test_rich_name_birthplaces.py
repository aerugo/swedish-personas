"""Numerical, behavioral and integration checks; not empirical calibration."""
import copy
import importlib.util
import json
import os
import random
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from rich_name_birthplaces import FamilyBirthplaceSampler, normalise, fit_matrix, UNKNOWN
from grounded_population import PopulationSampler, BACKGROUND
from rich_households import HouseholdSampler, draw_counts, JsonStatTable


class FamilyBirthplaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = FamilyBirthplaceSampler()

    def test_population_and_name_margins_and_support(self):
        m = self.model
        for age,sex,county in [(0,'1',None),(10,'2','01'),(35,'1',None),(70,'2','25'),(100,'2',None)]:
            f = m.fit(age,sex,county)
            np.testing.assert_allclose(f['latent_name_mass']@f['conditional_groups'],f['target'],atol=1e-8,rtol=0)
            p,_ = m.distribution('Muhammed','Nguyen',age,sex,county)
            self.assertTrue(np.all(p[f['prior']>0]>0))
            self.assertAlmostEqual(float(p.sum()),1,places=12)
            names = m.name_fit(sex,2025-age)['names']
            np.testing.assert_allclose(names['joint'].sum(1),names['p'],atol=1e-9,rtol=0)
            np.testing.assert_allclose(names['joint'].sum(0),names['q'],atol=1e-9,rtol=0)
            self.assertEqual(set(names['given_index']),set(m.names.base.stock[sex]))
            self.assertEqual(set(names['family_index']),set(m.names.base.surnames))

    def test_parent_pair_margins_zeros_and_unique_states(self):
        m = self.model
        np.testing.assert_allclose(m.parent_pair.sum(1),normalise(m.origin['Inr2uOM']),atol=1e-10,rtol=0)
        np.testing.assert_allclose(m.parent_pair.sum(0),normalise(m.origin['Inr2uOF']),atol=1e-10,rtol=0)
        self.assertTrue(all(m.parent_pair[i,i]==0 for i,c in enumerate(m.countries) if c!=UNKNOWN))
        self.assertEqual(len(m.states),len(set(m.states)))
        self.assertAlmostEqual(m.same_fraction,.7441922910887531)

    def test_joint_states_are_coherent_and_foreign_parents_unresolved(self):
        for (person,mother,father),kind in zip(self.model.states,self.model.kinds):
            if kind=='08':self.assertNotEqual(person,'SE');self.assertIsNone(mother);self.assertIsNone(father)
            elif kind=='6':self.assertEqual((person,mother,father),('SE','SE','SE'))
            elif kind=='5':self.assertEqual(person,'SE');self.assertEqual([mother,father].count('SE'),1)
            else:self.assertEqual(person,'SE');self.assertNotIn('SE',(mother,father))

    def test_unresolved_and_shared_names_are_exact_prior(self):
        for given,family in [('Unseen𐐷','Okänd🌸'),('Kim','Okänd🌸')]:
            p,f = self.model.distribution(given,family,35,'1')
            np.testing.assert_array_equal(p,f['prior'])

    def test_unicode_variants_and_compounds_keep_original_and_roles(self):
        m = self.model
        np.testing.assert_array_equal(m.feature('family','Nguyen'),m.feature('family','Nguye\u0302\u0303n'))
        np.testing.assert_array_equal(m.feature('family','NGUYEN'),m.feature('family','Nguyen'))
        q = m.query('Bo-Lennart','Nguyễn',35,'1')
        self.assertEqual(q['name']['given']['original'],'Bo-Lennart')
        self.assertEqual(q['name']['family']['original'],'Nguyễn')
        self.assertEqual(q['name']['family']['role'],'family')
        self.assertIsNotNone(q['name']['family']['variant_link'])
        self.assertFalse(q['name']['family']['generation_eligible'])

    def test_documented_associations_move_linked_countries_without_certainty(self):
        m = self.model
        def linked(g,s,c):
            p,f = m.distribution(g,s,35,'1')
            mask = [c in state for state in m.states]
            return float(p[mask].sum()),float(f['prior'][mask].sum())
        for g,s,c in [('Minh','Nguyen','VN'),('Mikko','Korhonen','FI')]:
            value,baseline = linked(g,s,c)
            self.assertGreater(value,baseline);self.assertLess(value,1)
        self.assertGreater(linked('Minh','Nguyen','VN')[0],linked('Muhammed','Nguyen','VN')[0])
        coherent,_ = m.distribution('Minh','Nguyen',35,'1')
        mixed,_ = m.distribution('Muhammed','Nguyen',35,'1')
        entropy = lambda p: float(-(p[p>0]*np.log(p[p>0])).sum())
        self.assertGreater(entropy(mixed),entropy(coherent))
        self.assertGreater(float(mixed[m.kinds=='6'].sum()),0)

    def test_zero_influence_and_alternative_parent_pair_seed(self):
        zero = FamilyBirthplaceSampler(strength=0)
        p,f = zero.distribution('Muhammed','Hassan',35,'1')
        np.testing.assert_allclose(p,f['prior'],atol=1e-14,rtol=0)
        alternative = FamilyBirthplaceSampler(pair_association=1)
        self.assertGreater(float(abs(alternative.parent_pair-self.model.parent_pair).sum()),0)
        np.testing.assert_allclose(alternative.parent_pair.sum(1),self.model.parent_pair.sum(1),atol=1e-10,rtol=0)
        np.testing.assert_allclose(alternative.parent_pair.sum(0),self.model.parent_pair.sum(0),atol=1e-10,rtol=0)

    def test_fixed_country_conditions_without_changing_fact(self):
        p,_ = self.model.distribution('Minh','Nguyen',35,'1',fixed_birth_country='SE')
        self.assertEqual(float(p[self.model.kinds=='08'].sum()),0)
        for i in np.flatnonzero(p):self.assertEqual(self.model.states[i][0],'SE')
        with self.assertRaises(ValueError):self.model.distribution('Minh','Nguyen',35,'1',fixed_birth_country='ZZ')

    def test_missing_sex_is_population_weighted_not_name_inferred(self):
        m = self.model
        p,f = m.distribution('Anna','Nguyen',35,None)
        expected = np.zeros(len(m.states))
        for c in f['context']['marginalized_contexts']:
            expected += c['weight']*m.distribution('Anna','Nguyen',35,c['registered_sex'])[0]
        np.testing.assert_allclose(p,expected,atol=1e-14,rtol=0)
        self.assertEqual({c['registered_sex'] for c in f['context']['marginalized_contexts']},{'1','2'})

    def test_replay_and_tamper_detection(self):
        q = self.model.query('Minh','Nguyen',35,'1',seed=42)
        self.model.validate_receipt(q)
        for field in ('selected_probability','draw','model_sha256'):
            bad = copy.deepcopy(q);bad[field]='tampered'
            with self.assertRaisesRegex(ValueError,'reconstruction'):self.model.validate_receipt(bad)

    def test_compact_receipt_preserves_exact_draw(self):
        for age, sex, county in [(0, '1', '01'), (35, '2', '14'), (100, '2', '25')]:
            full = self.model.query('Minh', 'Nguyen', age, sex, county, seed='123:4')
            compact = self.model.query_compact('Minh', 'Nguyen', age, sex, county, seed='123:4')
            for key in ('selected', 'selected_probability', 'prior_selected_probability',
                        'draw', 'rng_scope', 'model_sha256', 'fit_sha256'):
                self.assertEqual(full[key], compact[key])
            for country_code, probability in full['country_probabilities']['person'].items():
                self.assertAlmostEqual(probability, compact['country_probabilities']['person'].get(country_code, 0), places=13)

    def test_zero_count_county_context_has_explicit_national_transport(self):
        p, context = self.model.prior(100, '1', '09')
        national, _ = self.model.prior(100, '1', None)
        np.testing.assert_array_equal(p, national)
        self.assertEqual(context['raw_background_counts'], [0, 0, 0, 0])
        self.assertEqual(context['background_context_transport']['origin'], 'model_prior_assignment')
        self.assertEqual(context['county'], '09')
        self.assertIsNone(context['effective_county'])
        _, positive = self.model.prior(35, '1', '01')
        self.assertNotIn('background_context_transport', positive)

    def test_every_positive_base_context_has_a_valid_prior(self):
        population = PopulationSampler()
        contexts = {(r['county_code'], r['age'], r['sex_code']) for r in population.base.rows}
        transported = []
        for county, age, sex in contexts:
            p, context = self.model.prior(100 if age.startswith('100') else int(age), sex, county)
            self.assertAlmostEqual(float(p.sum()), 1, places=12)
            if context.get('background_context_transport'):
                transported.append((county, age, sex))
        self.assertEqual(transported, [('09', '100+1', '1')])

    def test_process_hash_randomization_cannot_change_results(self):
        program = "from rich_name_birthplaces import FamilyBirthplaceSampler; print(FamilyBirthplaceSampler().query('Minh','Nguyen',35,'1',seed=42)['probabilities_sha256'])"
        outputs = [subprocess.check_output([sys.executable,'-c',program],cwd=ROOT,
            env={**os.environ,'PYTHONPATH':str(ROOT/'src'),'PYTHONHASHSEED':seed,'OPENBLAS_NUM_THREADS':'1'}) for seed in ('1','77')]
        self.assertEqual(*outputs)

    def test_frozen_original_name_matcher_draws_and_probabilities(self):
        # Captured from the archived original implementation, before pruning.
        fixture = json.loads((ROOT/'tests/fixtures/name-matcher-parity.json').read_text())
        actual = self.model.names.sample(20, seed=fixture['seed'])
        for expected, observed in zip(fixture['records'], actual):
            for key in ('conditional_surname_probability', 'baseline_surname_probability', 'ratio_to_baseline'):
                self.assertAlmostEqual(expected[key], observed[key], places=12)
            for key in ('given', 'family', 'route', 'given_evidence', 'family_evidence'):
                self.assertEqual(expected[key], observed[key])

    def test_batch_actual_names_reproduce_distribution(self):
        m = self.model;n = 20000;batch = m.sample_batch(n,35,'1',seed=20261201);f=m.fit(35,'1')
        observed = np.bincount(batch['state_indices'],minlength=len(m.states))
        expected = n*f['prior'];sd=np.sqrt(expected*(1-f['prior']))
        self.assertTrue(np.all(abs(observed-expected)<=7*sd+2))
        self.assertTrue(all(g in m.names.base.stock['1'] for g in batch['given']))
        self.assertTrue(all(s in m.names.base.surnames for s in batch['family']))

    def test_invalid_inputs_and_infeasible_constraints_fail(self):
        for age,sex,county in [(-1,'1',None),(True,'1',None),(101,'1',None),(35,'X',None),(35,'1','99')]:
            with self.assertRaises(ValueError):self.model.distribution('Anna','Nguyen',age,sex,county)
        with self.assertRaises(ValueError):fit_matrix([[0,0],[1,1]],[1,1],[1,1])
        with self.assertRaises(ValueError):FamilyBirthplaceSampler(strength=float('nan'))

    def test_missing_source_cell_is_not_silently_zero(self):
        original = JsonStatTable.get
        def suppressed(table,**coordinates):
            if coordinates.get('Ursprung')=='Inr2uS' and coordinates.get('Fodelseland')=='VN':return None
            return original(table,**coordinates)
        with patch.object(JsonStatTable,'get',suppressed):
            with self.assertRaisesRegex(ValueError,'cannot be treated as zero'):FamilyBirthplaceSampler()

    def test_early_integration_and_no_duplicate_country_draw(self):
        population = PopulationSampler();households = HouseholdSampler();m = self.model
        foreign = 0
        for i in range(12):
            legacy = population.sample_one(20261201,i)
            early = population.sample_one(20261201,i,identity_sampler=m)
            receipt = early['family_birthplace_receipt'];m.validate_receipt(receipt)
            self.assertEqual(early['background'],BACKGROUND[receipt['selected']['background_code']])
            for key in ('age','registered_sex_code','county_code','kommun_code','education_level','occupation','industry','employment_status'):
                self.assertEqual(early[key],legacy[key])
            self.assertEqual(len([a for a in early['grounded_dossier']['assignments'] if a['attribute']=='background']),1)
            self.assertTrue(all(f['text'].startswith(early['name']) for f in early['grounded_dossier']['facts']))
            with patch('rich_households.draw_counts',wraps=draw_counts) as draws:
                result = households.sample(early,random.Random(i))
                if early['background']=='utrikes född':
                    foreign += 1
                    countries = [a for a in result['assignments'] if a['id']=='foreign_birth_country']
                    self.assertEqual(len(countries),1);self.assertEqual(countries[0]['value'],early['country_of_birth_code'])
                    self.assertFalse(countries[0]['editable'])
                    band = receipt['context']['foreign_birth_country_age_band']
                    cells = households.birthplaces[(band,early['registered_sex_code'])]
                    self.assertFalse(any(call.args[0] is cells for call in draws.call_args_list))
            self.assertEqual(legacy,population.sample_one(20261201,i))
        self.assertGreater(foreign,0)


if __name__=='__main__':unittest.main()
