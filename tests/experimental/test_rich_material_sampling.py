import copy
import unittest
from experiments.archive.rich_material_sampling import select, validate


TEXTS=[' '.join([word]*70) for word in ('Första','Andra','Tredje')]


class SamplingTests(unittest.TestCase):
    def test_weights_change_mapping_not_uniform_draw_or_candidate_text(self):
        weighted={'alternativ':[{'text':t,'vikt':w} for t,w in zip(TEXTS,[.01,.01,.98])]}
        plain={'alternativ':[{'text':t} for t in TEXTS]}
        saved=copy.deepcopy(weighted)
        selected=[select(weighted,'weighted_set',str(i),53) for i in range(1000)]
        self.assertGreater(sum(x['selected_index']==2 for x in selected),950)
        for i,s in enumerate(selected[:20]):
            u=select(plain,'plain_set',str(i),53)
            self.assertEqual(s['draw'],u['draw'])
            self.assertAlmostEqual(sum(s['selection_probabilities']),1)
            self.assertEqual(s,select(weighted,'weighted_set',str(i),53))
            self.assertEqual(s['selected_text'],TEXTS[s['selected_index']])
            self.assertFalse(s['population_calibrated'])
        self.assertEqual(saved,weighted)

    def test_invalid_weights_fail_without_dropping_candidates(self):
        for invalid in (True,0,-.1,2,float('nan'),float('inf'),'0.5'):
            raw={'alternativ':[{'text':t,'vikt':.5} for t in TEXTS]}
            raw['alternativ'][1]['vikt']=invalid
            self.assertTrue(validate(raw,'weighted_set'))
            with self.assertRaises(ValueError):select(raw,'weighted_set','x',1)
        with self.assertRaises(ValueError):select({'alternativ':[]},'plain_set','x',1)


if __name__=='__main__':unittest.main()
