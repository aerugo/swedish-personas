import copy
import json
from pathlib import Path
import unittest

from experiments.archive.rich_priority_view import build,restore,digest
from rich_styleguide import build_payload
from test_rich_styleguide import fixture


class PriorityViewTests(unittest.TestCase):
    def fixture(self):
        row,assignments,life,anchors,passages=fixture()
        return build_payload(row['base'],assignments,life,anchors,passages),passages,(row,assignments,life,anchors)

    def history(self,plan,selected):
        result=copy.deepcopy(plan)
        next(c for c in result['candidates'] if c['id']=='life:history')['selected']=selected
        result['selected']=[copy.deepcopy(c) for c in result['candidates'] if c['selected']]
        return result

    def test_old_writer_drops_history_selection_but_new_view_transmits_both_states(self):
        _,plan,(row,assignments,life,anchors)=self.fixture()
        yes,no=self.history(plan,True),self.history(plan,False)
        old_yes=build_payload(row['base'],assignments,life,anchors,yes)
        old_no=build_payload(row['base'],assignments,life,anchors,no)
        self.assertEqual(old_yes,old_no)
        added_yes,_=build(old_yes,yes);added_no,_=build(old_no,no)
        self.assertNotEqual(added_yes,added_no)
        self.assertIn('life:history',[p['id'] for p in added_yes['prioriterade_uppgifter']])
        self.assertNotIn('life:history',[p['id'] for p in added_no['prioriterade_uppgifter']])

    def test_selected_notes_only_with_unchanged_input_and_all_fact_priorities(self):
        payload,plan,_=self.fixture();original=copy.deepcopy(payload)
        view,ledger=build(payload,plan)
        self.assertEqual(payload,original)
        self.assertEqual(restore(view,ledger,plan),original)
        self.assertEqual(view['prioriterade_uppgifter'][:len(payload['prioriterade_uppgifter'])],payload['prioriterade_uppgifter'])
        expected={c['id'] for c in plan['selected'] if c['id'].startswith('detail:')}
        self.assertEqual({c['id'] for c in ledger['added_references'] if c['id'].startswith('detail:')},expected)
        for key in payload:
            if key!='prioriterade_uppgifter':self.assertEqual(view[key],payload[key])

    def test_stale_selection_wrong_note_or_timeline_cannot_be_forwarded(self):
        payload,plan,_=self.fixture()
        wrong=copy.deepcopy(payload);wrong['berattelsematerial'][0]['text']='A different story'
        with self.assertRaises(ValueError):build(wrong,plan)
        wrong=copy.deepcopy(payload);wrong['berattelsematerial'][0]['prioriterad']=not wrong['berattelsematerial'][0]['prioriterad']
        with self.assertRaises(ValueError):build(wrong,plan)
        wrong=copy.deepcopy(payload);wrong['givna_forhallanden']['liv']['timeline'][0]['age']+=1
        with self.assertRaises(ValueError):build(wrong,self.history(plan,True))

    def test_rehashed_reference_mutation_and_plan_mutation_are_rejected(self):
        payload,plan,_=self.fixture();view,ledger=build(payload,plan)
        view['prioriterade_uppgifter'][-1]['content_ref']='invented';ledger['view_sha256']=digest(view)
        with self.assertRaises(ValueError):restore(view,ledger,plan)
        view,ledger=build(payload,plan);changed=copy.deepcopy(plan);changed['variant_seed']+=1
        with self.assertRaises(ValueError):restore(view,ledger,changed)
        with self.assertRaises(ValueError):build(view,plan)

    def test_all_saved_cohort_profiles_roundtrip_full_or_canonical_without_changed_draws(self):
        root=Path(__file__).resolve().parents[2]/'artifacts/rich/gemma_integrated30_fresh12_budget_recovered'
        if not root.exists():self.skipTest('Captured cohort absent')
        profiles=list(map(json.loads,(root/'profiles.jsonl').read_text().splitlines()))
        self.assertEqual(len(profiles),12)
        for p in profiles:
            request=json.loads((root/'stages'/p['id']/'prose.attempt1.json').read_text())['receipt']['request']
            payload=json.loads(request['messages'][1]['content']);plan=p['narrative_selection']['passages']
            original=copy.deepcopy(plan);view,ledger=build(payload,plan)
            self.assertEqual(restore(view,ledger,plan),payload)
            self.assertEqual(plan,original)


if __name__=='__main__':unittest.main()
