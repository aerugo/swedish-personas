import copy,json,math,random,tempfile,unittest
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from rich_name_dependencies import DependentNameSampler
from rich_name_evidence import EvidenceInventory,PairEvidenceModel,name_record,grouped_splits,stable_id
from rich_name_evidence_sampler import EvidenceNameSampler
from grounded_population import PopulationSampler


def source(kind='naming_tradition_association',population='Sweden',review='independently_reviewed'):
    return {'url':'https://example.test/fixture','population':population,'period':'fixture','coverage':'unit-test fixture only','observation_type':kind,'review_status':review}

class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model=EvidenceNameSampler();cls.inv=cls.model.inventory
        cls.base=PopulationSampler().sample_one(20261130181,0)

    def test_lossless_components_and_arbitrary_inputs(self):
        for value in ['محمد','Nguyễn','Nguye\u0302\u0303n','李 小龍','Anne-Marie de la Cruz','  Åsa  ','Sukarno','कुमार','김','𐐷','', 'a'*4000]:
            record=name_record(value)
            self.assertEqual(record['original'],value)
            self.assertEqual(record['components'][0]['original'],value)
            self.assertEqual(record['components'][0]['role'],'unknown')
            self.assertEqual(self.inv.decision(value)['fallback'],'exact_contextual_baseline')
        x=name_record('王 小明',[{'text':'王','role':'family'},{'text':'小明','role':'given'}])
        self.assertEqual([v['role'] for v in x['components']],['family','given'])
        with self.assertRaises(ValueError):name_record('x',[{'text':'x','role':'inferred_ethnicity'}])

    def test_all_vocabulary_has_a_decision_without_new_admission(self):
        for (role,text),ident in self.inv.vocabulary.items():
            d=self.inv.decision(text,role)
            self.assertTrue(d['generation_eligible']);self.assertIsNone(d['confidence'])
            self.assertEqual(d['record']['original'],text)
        self.assertFalse(self.inv.decision('Completely Unseen Name 𐐷','family')['generation_eligible'])

    def test_original_frequency_geography_and_provisional_labels_remain_distinct(self):
        d=self.inv.decision('Muhammed','given')
        self.assertEqual(d['status'],'provisional_association')
        self.assertIsNone(d['personal_ethnicity'])
        self.assertTrue(any(x['source_id']=='given_names_2020' for x in d['observations']))
        self.assertEqual(self.inv.decision('Kim','given')['fallback'],'exact_contextual_baseline')
        self.assertTrue(any(x['source_id']=='surname_landsdel_2021' for x in self.inv.decision('Marklund','family')['observations']))

    def test_reviewed_soft_associations_and_conflicting_sources(self):
        e=copy.deepcopy(self.inv.evidence);e['sources'].update({'a':source(),'b':source()})
        e['associations']=[{'name':'Unseen','role':'given','source_id':'a','memberships':{'AR':1}},
                           {'name':'Unseen','role':'given','source_id':'b','memberships':{'TR':1}}]
        d=EvidenceInventory(self.model.base,e,geography=False).decision('Unseen','given')
        self.assertEqual(d['memberships'],{'AR':.5,'TR':.5});self.assertIsNone(d['confidence'])
        self.assertFalse(d['generation_eligible'])
        e['sources']['a']['observation_type']='birthplace';e['sources']['b']['review_status']='provisional'
        d=EvidenceInventory(self.model.base,e,geography=False).decision('Unseen','given')
        self.assertEqual(d['status'],'unresolved')

    def test_calibration_promotion_fails_closed(self):
        p={**self.inv.policy,'encoder_predictions_enabled_for_pairing':True}
        with self.assertRaisesRegex(ValueError,'calibration'):EvidenceInventory(self.model.base,policy=p,geography=False)

    def test_documented_variants_and_related_groups_do_not_leak(self):
        names=['Nguyễn','Nguyen','nguyễn','NGUYỄN','Anne-Marie','Anne Marie','محمد','Muhammed']
        rs=[{'id':str(i),'original':n} for i,n in enumerate(names)]
        split=grouped_splits(rs,[('0','1'),('6','7')])
        for ids in [('0','1','2','3'),('4','5'),('6','7')]:
            self.assertEqual(len({split[i]['group'] for i in ids}),1)
            self.assertEqual(len({split[i]['split'] for i in ids}),1)
        self.assertEqual(split,grouped_splits(list(reversed(rs)),[('7','6'),('1','0')]))

    def test_observed_pairs_are_separate_smoothed_and_population_scoped(self):
        e=copy.deepcopy(self.inv.evidence);e['sources'].update({'pair':source('observed_full_name_pair_counts')})
        e['pairs']=[{'given':'Muhammed','family':'Hassan','count':100,'source_id':'pair'}]
        p=PairEvidenceModel(EvidenceInventory(self.model.base,e,geography=False))
        result=p.conditional('Muhammed',{'Hassan':.2,'Nguyen':.8})
        self.assertAlmostEqual(result['probabilities']['Hassan'],105/125)
        self.assertGreater(result['probabilities']['Nguyen'],0)
        self.assertAlmostEqual(result['influence'],.8)
        alias=p.conditional('Muhammed',{'Hassan':.1,'HASSAN':.1,'Nguyen':.8})
        self.assertEqual(alias['observations_in_vocabulary'],100)
        self.assertAlmostEqual(alias['probabilities']['Hassan']+alias['probabilities']['HASSAN'],105/125)
        self.assertEqual(p.conditional('Unseen',{'Hassan':.2,'Nguyen':.8})['probabilities'],{'Hassan':.2,'Nguyen':.8})
        e['sources']['pair']['population']='UK'
        self.assertFalse(PairEvidenceModel(EvidenceInventory(self.model.base,e,geography=False)).counts)

    def test_exact_marginals_unresolved_baseline_and_positive_support(self):
        for sex,year,country in [('1',1990,None),('2',2025,'Irak'),('1',1940,'Vietnam')]:
            f=self.model.fitted(sex,year,country)
            sums={s:0. for s in f['sm']}
            for g,p in f['gm'].items():
                q=self.model.surname_group_probabilities(f,g)
                self.assertAlmostEqual(sum(q.values()),1,places=9)
                self.assertTrue(all(v>0 for v in q.values()))
                if f['gr'][g]==0:self.assertEqual(q,f['sm'])
                for s,v in q.items():sums[s]+=p*v
            for s,v in sums.items():self.assertAlmostEqual(v,f['sm'][s],places=9)
            self.assertEqual(set(n for t in f['given'].values() for n in t.weights),set(self.model.base.stock[sex]))
            self.assertEqual(set(n for t in f['surname'].values() for n in t.weights),set(self.model.base.surnames))

    def test_draw_probability_matches_joint_and_receipts_replay(self):
        x=self.model.sample(self.base,2026);y=self.model.sample(self.base,2026)
        self.assertEqual(x,y);receipt=x['receipt']
        self.assertGreater(receipt['pair_probability'],0)
        self.assertEqual(receipt['pair_probability'],self.model.probability(x['first_name'],x['last_name'],self.base))
        self.assertFalse(receipt['pairing']['candidate_encoder_used'])
        self.assertEqual(receipt['pairing']['family_history'],'unestablished')
        self.assertEqual(receipt['given_evidence']['record']['original'],x['first_name'])

    def test_zero_influence_is_full_independence(self):
        p={**self.inv.policy,'provisional_label_influence':0.,'suffix_heuristic_influence':0.}
        m=EvidenceNameSampler(policy=p,geography=False);f=m.fitted('1',1990,None)
        for g in f['gm']:self.assertEqual(m.surname_group_probabilities(f,g),f['sm'])


class IndependentEvaluationTests(unittest.TestCase):
    def test_missing_and_training_leaked_labels_do_not_pass(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('independent_eval',ROOT/'research/rich_personas/naming/evidence_v2/independent_eval.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        self.assertEqual(module.evaluate([],{}, {},set())['status'],'unavailable')
        rows=[{'id':'one','source_id':'review','group':'train','memberships':{'AR':1}}]
        with self.assertRaisesRegex(ValueError,'overlaps'):
            module.evaluate(rows,{'review':source()},{'one':{'AR':.8,'TR':.2}},{'train'})
        rows[0]['group']='heldout'
        d=module.evaluate(rows,{'review':source()},{'one':{'AR':.8,'TR':.2}},{'train'})
        self.assertEqual(d['accuracy'],1);self.assertAlmostEqual(d['ece'],.2)

class MonteCarloTests(unittest.TestCase):
    def test_draws_follow_the_complete_positive_joint(self):
        from collections import Counter
        model=EvidenceNameSampler()
        base=PopulationSampler().sample_one(20261130181,0)
        f=model.fitted(*model.base.context(base));observed=Counter();n=10000
        for i in range(n):
            value=model.sample(base,888000+i)
            observed[model.info['given',value['first_name']],model.info['family',value['last_name']]]+=1
        for g,p in f['gm'].items():
            for s,q in model.surname_group_probabilities(f,g).items():
                expected=n*p*q
                self.assertLessEqual(abs(observed[g,s]-expected),7*math.sqrt(expected+1)+2)

if __name__=='__main__':unittest.main()
