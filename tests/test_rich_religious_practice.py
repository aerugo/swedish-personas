import copy
import random
import unittest

from rich_religious_practice import AttendanceModel, FREQUENCY, THRESHOLD, STATES, constraints, validate_row
from rich_pipeline import (edited_assignments, sample_rich, generation_contract,
    HISTORY_PERSONALITY_RECIPE, RELIGIOUS_PRACTICE_RECIPE)
from rich_context import project_components
from rich_salience import anchor_selection


class Fixed:
    def __init__(self,u):self.u=u
    def random(self):return self.u


class ReligiousPracticeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.model=AttendanceModel()

    def test_source_partition_and_threshold_are_one_draw(self):
        counts=dict.fromkeys(STATES,0)
        for i in range(10000):
            f,m=self.model.sample({'age':40},Fixed((i+.5)/10000))
            counts[f['value']]+=1
            self.assertEqual(m['value']=='yes',f['value']=='at_least_monthly')
            self.assertFalse(constraints([f,m]))
        self.assertEqual(counts,dict(zip(STATES,(900,3000,6100))))
        self.assertEqual(self.model.sample({'age':15},Fixed(.2)),[])
        for invalid in (-.01,1,float('nan'),True):
            with self.assertRaises(ValueError):self.model.sample({'age':20},Fixed(invalid))

    def test_faith_name_origin_and_personality_do_not_override_source_draw(self):
        first=self.model.sample({'age':40},Fixed(.15))
        for extra in ({'name':'Fatima','background':'utrikes född','belief_in_god':'no'},
                      {'name':'Lars','personality':{'conscientiousness':95}}):
            self.assertEqual(first,self.model.sample({'age':40,**extra},Fixed(.15)))
        for state,u in zip(STATES,(.01,.2,.8)):
            a=self.model.sample({'age':40},Fixed(u))
            p=project_components(a,2025,precise=True,scope_clarifications=True)
            item=next(x for x in p['items'] if x['id']==FREQUENCY)
            self.assertNotEqual(item.get('projection'),'full_assignment_fallback')
            plan=anchor_selection({'id':'faith-test','base':{'age':40}},a)
            matches=[x for x in plan['candidates'] if x['id']==FREQUENCY]
            self.assertEqual(len(matches),1)
            if state=='none_in_year':self.assertFalse(matches[0]['selected'])
            else:self.assertAlmostEqual(matches[0]['prevalence']['probability'],self.model.probabilities[state])

    def test_authorized_edit_recomputes_threshold_but_rejects_direct_derived_edit(self):
        original=self.model.sample({'age':40},Fixed(.7));before=copy.deepcopy(original)
        proposal={'classification':'very_unlikely','reason':'test', 'edits':[
            {'id':FREQUENCY,'value':'at_least_monthly','reason':'explicit model judgment','basis':'model_judgment'}]}
        changed=edited_assignments(original,proposal)
        self.assertEqual(original,before)
        self.assertEqual(changed[1]['value'],'yes')
        self.assertEqual(changed[1]['source_assigned_value'],'not_reported_yes')
        self.assertEqual(changed[1]['derivation']['model_edit'],proposal['edits'][0])
        self.assertFalse(constraints(changed))
        proposal['edits'][0]['id']=THRESHOLD;proposal['edits'][0]['value']='yes'
        with self.assertRaisesRegex(ValueError,'fixed'):edited_assignments(original,proposal)
        broken=copy.deepcopy(changed);broken[1]['value']='not_reported_yes'
        self.assertTrue(constraints(broken))

    def test_real_recipe_preserves_other_draws_and_reconstructs_new_source(self):
        rows,registry=sample_rich(20,2026112999,recipe=RELIGIOUS_PRACTICE_RECIPE,name_model="independent")
        # Isolate attendance integration from the later default-name revision.
        old,_=sample_rich(20,2026112999,recipe=HISTORY_PERSONALITY_RECIPE,name_model="independent")
        seen=set()
        for row,prior in zip(rows,old):
            self.assertEqual(row['base'],prior['base'])
            a,b=row['components'],prior['components']
            new={x['id']:x for x in a['assignments']};previous={x['id']:x for x in b['assignments']}
            for key in previous:
                if key not in (THRESHOLD,'religion_personal_importance','personal_religious_affiliation'):
                    self.assertEqual(new[key],previous[key])
            # Religion values stay identical; only the recorded attendance context can change.
            for key in ('religion_personal_importance','personal_religious_affiliation'):
                if key in previous:self.assertEqual(new[key]['value'],previous[key]['value'])
            profile={'religious_practice_receipt':a['religious_practice_receipt'],'selected_components':a['assignments']}
            validate_row(row,profile,self.model)
            if FREQUENCY in new:seen.add(new[FREQUENCY]['value'])
        self.assertTrue(seen <= set(STATES))  # A small random cohort need not contain a rare state.
        self.assertIn('religious_practice_module',registry)
        self.assertIn('religious_practice',generation_contract(recipe=RELIGIOUS_PRACTICE_RECIPE))
        self.assertNotIn('religious_practice',generation_contract(recipe=HISTORY_PERSONALITY_RECIPE))
        changed=copy.deepcopy(rows[0]);target=next(x for x in changed['components']['assignments'] if x['id']==FREQUENCY)
        target['value']='tampered'
        profile={'religious_practice_receipt':rows[0]['components']['religious_practice_receipt'],
                 'selected_components':rows[0]['components']['assignments']}
        with self.assertRaisesRegex(ValueError,'draw differs'):validate_row(changed,profile,self.model)


if __name__=='__main__':unittest.main()
