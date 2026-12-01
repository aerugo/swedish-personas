import copy
import json
import unittest
from pathlib import Path

from rich_context import project_components
from experiments.archive.rich_measurement_contracts import annotate, contract, remove

SAMPLE = Path(__file__).resolve().parents[2] / 'artifacts/rich/gemma_current30_fresh20_verified/profiles.jsonl'


class MeasurementContractsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = [json.loads(s) for s in SAMPLE.read_text().splitlines()]

    def row(self, ident, i=0):
        return copy.deepcopy(next(a for a in self.profiles[i]['selected_components'] if a['id']==ident))

    def test_frequency_does_not_choose_completed_book_quantity(self):
        c=contract(self.row('som_book_reading'))
        self.assertEqual(c['kind'],'activity_occurrence_frequency')
        self.assertIn('books_completed',c['unmeasured'])
        self.assertIn('läser i en bok',c['assigned_sv'])
        self.assertNotIn('books_completed',set(c)-{'unmeasured'})

    def test_affordability_polarity_and_nonuse_are_not_preferences_or_transitions(self):
        yes=self.row('ulf_E218');no=copy.deepcopy(yes);no['value']='no'
        self.assertTrue(contract(yes)['barrier_reported'])
        self.assertFalse(contract(no)['barrier_reported'])
        c=contract(self.row('alcohol_use_and_screen',16))
        self.assertFalse(c['past_year_use'])
        self.assertIn('decision_to_change',c['unmeasured'])
        self.assertIn('experienced_benefit',c['unmeasured'])

    def test_household_and_health_groups_keep_unknowns(self):
        c=contract(self.row('household_person_position',10))
        self.assertEqual(c['classification']['position'],'BBarn')
        self.assertIn('emotional_closeness',c['unmeasured'])
        health=contract(self.row('health_good_general_health',16))
        self.assertEqual(health['assigned_answer_set'],['någorlunda','dålig','mycket dålig'])
        self.assertIn('specific_answer_within_group',health['unmeasured'])

    def test_unknown_source_window_state_or_unit_cannot_gain_reviewed_meaning(self):
        a=self.row('som_book_reading')
        for change in [{'source_ids':['different']},{'reference_year':2024},
                       {'reference_period':'past month'},{'unit':'household'},{'value':'unknown'}]:
            b={**a,**change};self.assertIsNone(contract(b))

    def test_all_twenty_preserve_every_assignment_and_exact_old_frames(self):
        for p in self.profiles:
            rows=p['selected_components'];before=copy.deepcopy(rows)
            old=project_components(rows,2025,precise=True,scope_clarifications=True)
            new,receipt=annotate(old,rows)
            self.assertEqual(remove(new),old)
            self.assertEqual(rows,before)
            self.assertEqual([r['id'] for r in new['items']],[r['id'] for r in old['items']])
            self.assertEqual(len(receipt['applied'])+len(receipt['not_reviewed'])+
                             len(receipt['source_or_projection_mismatch']),len(rows))

    def test_writer_partitions_and_silent_constraints_remain_exact(self):
        a=self.row('church_of_sweden_membership')
        old=project_components([a],2025,precise=True,scope_clarifications=True)
        old['endast_kontroll']=old.pop('items');old['innehall']=[]
        new,_=annotate(old,[a])
        self.assertEqual(new['innehall'],[])
        self.assertFalse(new['endast_kontroll'][0]['measurement_contract']['member'])
        self.assertEqual(remove(new),old)

    def test_tampered_values_duplicate_missing_rows_and_double_application_fail(self):
        a=self.row('ulf_E218');old=project_components([a],2025,precise=True)
        tampered=copy.deepcopy(old);tampered['items'][0]['value']='no'
        for projection, rows in [(tampered,[a]),(old,[a,a]),(old,[])]:
            with self.assertRaises(ValueError):annotate(projection,rows)
        new,_=annotate(old,[a])
        with self.assertRaises(ValueError):annotate(new,[a])


if __name__=='__main__':unittest.main()
