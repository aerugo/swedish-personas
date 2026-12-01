"""Measurement boundaries and coherent probability partitions for health/crime."""
import copy
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from rich_health_crime import HealthCrimeSampler, base_health_context, probabilities


class HealthCrimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sampler=HealthCrimeSampler()

    def spec(self, cid, sampler=None):
        return next(c for c in (sampler or self.sampler).components if c['id']==cid)

    def distribution(self,cid,age=35,sex='Kvinnor'):
        return self.sampler.distribution(self.spec(cid),age,sex)

    def test_all_supported_age_cells_resolve_without_imputation(self):
        for age in [16,18,29,30,44,45,49,50,64,65,66,74,75,84,85,100]:
            for sex in ['Kvinnor','Män']:
                for c in self.sampler.components:
                    lo,hi=c['eligible_population']['minimum_age'],c['eligible_population']['maximum_age']
                    if age<lo or (hi is not None and age>hi):continue
                    d=self.sampler.distribution(c,age,sex)
                    self.assertAlmostEqual(sum(d['probabilities'].values()),1)
                    self.assertGreaterEqual(min(d['probabilities'].values()),0)
                    self.assertEqual(set(d['states']),set(d['probabilities']))
                    self.assertTrue(d['source_cells'])

    def test_alcohol_screen_requires_use_and_preserves_source_marginals(self):
        d=self.distribution('alcohol_use_and_screen',25,'Män')
        weights=d['raw_percent']
        self.assertAlmostEqual(weights['no_use'],100-85.94)
        self.assertAlmostEqual(weights['weekly_below_screen']+weights['weekly_screen_positive'],34.01)
        source_screen=d['source_cells'][2]['value']
        self.assertAlmostEqual(weights['less_weekly_screen_positive']+weights['weekly_screen_positive'],source_screen)
        self.assertNotIn('no_use_screen_positive',weights)
        self.assertTrue(any('not empirically identified' in n for n in d['notes']))
        self.assertIn('ingen klinisk diagnos',d['value_labels']['weekly_screen_positive'])

    def test_gambling_participation_and_pgsi_are_one_partition(self):
        d=self.distribution('gambling_participation_and_risk',25,'Män')
        w=d['raw_percent']
        self.assertAlmostEqual(w['no_gambling'],100-46.36)
        self.assertAlmostEqual(w['pgsi_1_2'],11.01)
        self.assertAlmostEqual(w['pgsi_3_7'],5.15)
        self.assertAlmostEqual(w['pgsi_8_plus'],2.81)
        self.assertAlmostEqual(w['gambling_score_zero'],46.36-11.01-5.15-2.81)
        self.assertIn('viss risk för spelproblem enligt screeningen',d['value_labels']['pgsi_1_2'])

    def test_disability_is_not_independent_of_reduced_capacity(self):
        d=self.distribution('health_disability_status',35,'Kvinnor')
        w=d['raw_percent']
        self.assertAlmostEqual(w['disability_reduced_capacity'],8.1)
        self.assertAlmostEqual(w['disability_not_classified_reduced'],10.7-8.1)
        self.assertAlmostEqual(w['no_self_reported_disability'],89.3)
        self.assertNotIn('wheelchair',str(d))

    def test_base_health_positive_and_negative_are_never_redrawn(self):
        for outcome in [True,False]:
            observation={'attribute':'health_self_report','indicator':'Svåra sömnbesvär','value':outcome,
                         'source_ids':['base_fhm'],'probability':.081,'uniform_draw':.12}
            base={'age':35,'sex':'Kvinna','grounded_dossier':{'assignments':[observation]}}
            original=copy.deepcopy(base)
            result=self.sampler.sample(base,random.Random(3))
            self.assertEqual(base,original)
            self.assertNotIn('health_sleep_severity',[a['id'] for a in result['assignments']])
            reused=result['reused_base_health_observations'][0]
            self.assertEqual(reused['value'],outcome)
            self.assertEqual(reused['uniform_draw'],.12)
            self.assertIn('negative outcome can include light symptoms',reused['measurement_note'])
        depression={'grounded_dossier':{'assignments':[{'attribute':'health_self_report','indicator':'Diagnosen depression av läkare','value':True}]}}
        self.assertEqual(base_health_context(depression)[0]['reference_period'],'past 12 months')

    def test_null_percent_is_unavailable_not_zero(self):
        findings=copy.deepcopy(self.sampler.findings)
        component=next(c for c in findings['components'] if c['id']=='health_good_mental_wellbeing')
        for row in component['records']:
            if row['sex']=='Kvinnor' and row['age_band']=='30-44 år':row['percent']=None
        sampler=HealthCrimeSampler(findings=findings)
        result=sampler.sample({'age':35,'sex':'Kvinna'},random.Random(4))
        self.assertNotIn('health_good_mental_wellbeing',[a['id'] for a in result['assignments']])
        reason=next(x['reason'] for x in result['unavailable'] if x['id']=='health_good_mental_wellbeing')
        self.assertIn('not zero-imputed',reason)
        for values in [{'x':None,'y':100},{'x':float('nan'),'y':100},{'x':True,'y':99}]:
            with self.assertRaises(ValueError):probabilities(values)

    def test_scope_and_justice_count_exclusions_remain_visible(self):
        child=self.sampler.sample({'age':15,'sex':'Man'},random.Random(1))
        self.assertEqual(child['assignments'],[])
        older=self.sampler.sample({'age':85,'sex':'Kvinna'},random.Random(1))
        ids={a['id'] for a in older['assignments']}
        self.assertNotIn('alcohol_use_and_screen',ids)
        self.assertNotIn('health_disability_status',ids)
        self.assertNotIn('crime_person_victimization',ids)
        excluded={x['id'] for x in older['unavailable']}
        self.assertLessEqual(excluded, {c['id'] for c in self.sampler.components})
        self.assertTrue(excluded)

    def test_specific_ntu_age_cell_preserves_period_and_uncertainty(self):
        d=self.distribution('crime_person_victimization',35,'Män')
        self.assertEqual(d['source_cells'][0]['cell'],'K18')
        self.assertAlmostEqual(d['raw_percent']['reported_victimization'],20.97539445743926)
        self.assertIn('ci95_low',d['source_cells'][0])
        self.assertIn('2025',d['value_labels']['reported_victimization'])
        self.assertIn('tidigare utsatthet är okänd',d['value_labels']['no_reported_victimization'])

    def test_gender_mapping_is_explicit_and_unmeasured_categories_stay_unknown(self):
        base={'age':35,'sex':'Man'}
        observed=[{'id':'gender_identity_self_description','value':'woman'}]
        result=self.sampler.sample(base,random.Random(3),observed)
        alcohol=next(a for a in result['assignments'] if a['id']=='alcohol_use_and_screen')
        self.assertEqual(alcohol['distribution']['conditioning']['source_sex_category'],'Kvinnor')
        result=self.sampler.sample(base,random.Random(3),[{'id':'gender_identity_self_description','value':'nonbinary'}])
        self.assertFalse(any('can_vok_2025' in a['source_ids'] for a in result['assignments']))
        self.assertTrue(any('no applicable published' in x['reason'] for x in result['unavailable']))

    def test_enrichment_is_nonmutating_deterministic_and_idempotent(self):
        base={'age':35,'sex':'Kvinna'}
        components={'assignments':[],'unavailable':[],'assumptions':[]}
        a=self.sampler.enrich(components,base,random.Random(9))
        b=self.sampler.enrich(components,base,random.Random(9))
        self.assertEqual(a,b)
        self.assertEqual(components['assignments'],[])
        c=self.sampler.enrich(a,base,random.Random(10))
        self.assertEqual(c['assignments'],a['assignments'])
        self.assertEqual(len({r['id'] for r in c['assignments']}),len(c['assignments']))


if __name__=='__main__':
    unittest.main()
