import copy
import json
from pathlib import Path
import unittest

from experiments.archive.rich_timeline_view import build, restore, KEY, digest

ROOT=Path(__file__).resolve().parents[2]


class TimelineViewTests(unittest.TestCase):
    def payload(self):
        return {'givna_forhallanden':{'base':{'age':62},'liv':{'timeline':[
            {'age':53,'event':'Flyttade till nuvarande hus.','family_event':None},
            {'age':62,'event':'Började i en kör.'}]}},
            'berattelsematerial':[{'id':'d1','text':'Har också bott utomlands.'}],
            'statistiska_ramar':{'all':'unchanged'},'other':{'unknown':True}}

    def test_age_arithmetic_is_approximate_and_reversible_without_other_changes(self):
        source=self.payload();before=copy.deepcopy(source)
        view,ledger=build(source)
        self.assertEqual([e[KEY]['ungefar_ar_sedan'] for e in view['givna_forhallanden']['liv']['timeline']],[9,0])
        self.assertEqual(restore(view,ledger),before)
        self.assertEqual(source,before)
        for key in ('berattelsematerial','statistiska_ramar','other'):
            self.assertEqual(view[key],source[key])
        self.assertIn('Ungefärlig',view['givna_forhallanden']['liv']['timeline'][0][KEY]['precision'])

    def test_empty_timeline_does_not_invent_an_event(self):
        source=self.payload();source['givna_forhallanden']['liv']['timeline']=[]
        view,ledger=build(source)
        self.assertEqual(view,source)
        self.assertEqual(ledger['changes'],[])
        self.assertEqual(restore(view,ledger),source)

    def test_invalid_ages_or_preexisting_hints_are_not_silently_fixed(self):
        for age in (True,-1,63,53.5,'53',None):
            source=self.payload();source['givna_forhallanden']['liv']['timeline'][0]['age']=age
            with self.assertRaises(ValueError):build(source)
        for age in (False,-1,'62',None):
            source=self.payload();source['givna_forhallanden']['base']['age']=age
            with self.assertRaises(ValueError):build(source)
        view,_=build(self.payload())
        with self.assertRaises(ValueError):build(view)

    def test_rehashed_wrong_arithmetic_and_changed_provenance_are_rejected(self):
        view,ledger=build(self.payload())
        view['givna_forhallanden']['liv']['timeline'][0][KEY]['ungefar_ar_sedan']=13
        ledger['view_sha256']=digest(view)
        with self.assertRaises(ValueError):restore(view,ledger)
        view,ledger=build(self.payload());ledger['changes'][0]['current_age']=66
        with self.assertRaises(ValueError):restore(view,ledger)

    @unittest.skipUnless((ROOT/'artifacts/rich/gemma_integrated30_fresh12_budget_recovered').exists(), 'Captured cohort missing')
    def test_all_twelve_captured_writer_inputs_roundtrip_exactly(self):
        paths=list((ROOT/'artifacts/rich/gemma_integrated30_fresh12_budget_recovered/stages').glob('*/prose.attempt1.json'))
        self.assertEqual(len(paths),12)
        for path in paths:
            source=json.loads(json.loads(path.read_text())['receipt']['request']['messages'][1]['content'])
            view,ledger=build(source)
            self.assertEqual(restore(view,ledger),source)


if __name__=='__main__':unittest.main()
