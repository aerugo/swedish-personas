import copy
import unittest
from experiments.archive.rich_focused_material import reduce_items


class FocusedMaterialTests(unittest.TestCase):
    def test_silent_limits_and_scores_survive_competing_activity_removal(self):
        rows=[{'id':k,'value':v,'boundary':'unchanged'} for k,v in [
            ('som_crafts','weekly'),('som_cinema','none_in_year'),('som_holiday_advent_church','yes'),
            ('ulf_E218','yes'),('health_disability','yes'),('crime_recorded_lagforing_history','yes'),
            ('household_person_position',{'household_type':'other'}),
            ('personality_bfas_aspects',{'orderliness':63,'volatility':28})]]
        frozen=copy.deepcopy(rows);out=reduce_items(rows,{'som_crafts'})
        self.assertEqual([x['id'] for x in out],[x['id'] for x in rows if x['id'] not in ['som_cinema','som_holiday_advent_church']])
        self.assertEqual(out,[x for x in rows if x['id'] not in ['som_cinema','som_holiday_advent_church']])
        out[-1]['value']['orderliness']=0
        self.assertEqual(rows,frozen)

    def test_unknown_new_components_are_preserved(self):
        row={'id':'future_statistical_constraint','value':False}
        self.assertEqual(reduce_items([row],set()),[row])


if __name__=='__main__':unittest.main()
