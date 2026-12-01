"""Life-course measurement, scope transport, and cross-field consistency."""
import copy
import math
import random
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from rich_life_history import LifeHistorySampler, religion_joint, validate_life_history_constraints


class ConstantRng:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


def base(age=40, sex="Kvinna", background="inrikes född med två inrikes födda föräldrar"):
    return {"age": age, "sex": sex, "background": background}


def by_id(result):
    return {a["id"]: a for a in result["assignments"]}


class LifeHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sampler = LifeHistorySampler()

    def test_source_age_bands_use_stock_and_exclusive_parent_counts(self):
        for age, rate in [(0,.0017),(5,.0017),(6,.0081),(12,.0081),(13,.0179),(17,.0179),(18,.0281),(21,.0281)]:
            row = by_id(self.sampler.sample(base(age), random.Random(7)))["parental_loss_by_current_age"]
            p = row["distribution"]["probabilities"]
            self.assertAlmostEqual(1-p["none"], rate)
            self.assertAlmostEqual(sum(p.values()), 1)
            self.assertGreater(p["both"], 0)
            self.assertEqual(row["event_age_window"], [0,age])
        male = by_id(self.sampler.sample(base(18,"Man"), random.Random(7)))["parental_loss_by_current_age"]
        p = male["distribution"]["probabilities"]
        self.assertAlmostEqual(p["both"], .0289*93/7345)
        self.assertAlmostEqual(p["mother_only"], .0289*2307/7345)

    def test_suppressed_girl_cell_pools_conditional_partition_without_zeroing(self):
        row = by_id(self.sampler.sample(base(3), ConstantRng(.999999)))["parental_loss_by_current_age"]
        self.assertEqual(row["value"], "both")
        self.assertEqual(row["conditioning"]["partition_sex_code"], "5+6")
        self.assertEqual(row["origin"], "model_prior_assignment")
        self.assertAlmostEqual(row["distribution"]["probabilities"]["both"], .0017*4/1063)

    def test_adult_history_is_age18_not_current_parent_survival(self):
        row = by_id(self.sampler.sample(base(40), random.Random(2)))["parental_loss_by_age18"]
        p = row["distribution"]["probabilities"]
        self.assertEqual(row["conditioning"]["source_birth_cohort"], 1985)
        self.assertAlmostEqual(p["mother_only"]+p["both"], .01)
        self.assertAlmostEqual(p["father_only"]+p["both"], .03)
        self.assertEqual(row["event_age_window"], [0,18])
        self.assertTrue(any("later adult bereavement" in n for n in row["notes"]))
        self.assertEqual(row["origin"], "model_prior_assignment")

    def test_scope_transport_is_visible_and_can_be_disabled(self):
        row = by_id(self.sampler.sample(base(80,background="utrikes född"), random.Random(3)))
        for ident in ("parental_loss_by_age18","registered_own_child_count_group"):
            self.assertTrue(row[ident]["conditioning"]["scope_transport"])
            self.assertTrue(any("OUTSIDE" in n for n in row[ident]["notes"]))
        result = LifeHistorySampler(allow_scope_transport=False).sample(base(80,background="utrikes född"), random.Random(3))
        self.assertEqual({x["id"] for x in result["unavailable"]}, {"parental_loss_by_age18","registered_own_child_count_group"})
        self.assertIn("personal_religious_affiliation", by_id(result))

    def test_existing_childlessness_is_preserved_despite_new_source_year(self):
        for state in ("yes","no"):
            prior = [{"id":"childlessness_by_age", "value":state, "reference_period":"2023", "source_ids":["old_scb"]}]
            before = copy.deepcopy(prior)
            result = self.sampler.sample(base(), random.Random(8), prior)
            row = by_id(result)["registered_own_child_count_group"]
            self.assertEqual(prior,before)
            self.assertEqual(row["value"]=="zero", state=="yes")
            self.assertEqual(row["conditioning"]["preserved_childlessness"]["reference_period"], "2023")
            self.assertNotIn("scb_childlessness_2025", row["source_ids"])
            self.assertEqual(row["editable"], state=="no")

    def test_current_age_zero_anchor_and_explicit_interpolation(self):
        for age, sex, expected in [(25,"Kvinna",.90),(30,"Man",.75),(40,"Kvinna",.18),(50,"Man",.20),(32,"Kvinna",.476)]:
            row = by_id(self.sampler.sample(base(age,sex), random.Random(8)))["registered_own_child_count_group"]
            self.assertAlmostEqual(row["distribution"]["probabilities"]["zero"], expected)
        teen = by_id(self.sampler.sample(base(18), random.Random(1)))["registered_own_child_count_group"]
        self.assertIn("extrapolation", teen["conditioning"]["zero_probability_method"])
        self.assertGreater(teen["distribution"]["probabilities"]["zero"], .90)
        older = by_id(self.sampler.sample(base(70), random.Random(1)))["registered_own_child_count_group"]
        self.assertIn("carried_forward", older["conditioning"]["zero_probability_method"])

    def test_parity_four_plus_is_group_and_young_tilt_is_declared(self):
        older = by_id(self.sampler.sample(base(43), random.Random(1)))["registered_own_child_count_group"]
        younger = by_id(self.sampler.sample(base(25), random.Random(1)))["registered_own_child_count_group"]
        po, py = (x["distribution"]["probabilities"] for x in (older,younger))
        self.assertGreater(py["one"]/(1-py["zero"]), po["one"]/(1-po["zero"]))
        self.assertGreater(py["four_or_more"], 0)
        last = by_id(self.sampler.sample(base(43), ConstantRng(.999999)))["registered_own_child_count_group"]
        self.assertEqual(last["value"], "four_or_more")
        self.assertNotIn("exact_count", last)

    def test_household_children_do_not_become_own_children_or_parity_floor(self):
        prior = [{"id":"household_person_position","value":{"household_type":"SBMB24","position":"BBarn"}},
                 {"id":"household_resident_child_count_group","value":"M3+B"},
                 {"id":"childlessness_by_age","value":"yes"}]
        result = self.sampler.sample(base(25), random.Random(8), prior)
        row = by_id(result)["registered_own_child_count_group"]
        self.assertEqual(row["value"], "zero")
        self.assertEqual(row["conditioning"]["resident_children_context"], "M3+B")
        self.assertEqual(validate_life_history_constraints(prior+result["assignments"]), [])

    def test_religion_rounding_bounds_and_joint_preserve_their_marginals(self):
        e = self.sampler.evidence["religion"]
        for z in (0,.10,.25,.49):
            aff, imp, joint = religion_joint(e,z)
            self.assertAlmostEqual(aff["jewish"]*100,z)
            self.assertAlmostEqual(aff["christian"]*100,45-z)
            self.assertAlmostEqual(imp["very"],7/101)
            self.assertAlmostEqual(sum(aff.values()),1)
            for a,p in aff.items():self.assertAlmostEqual(sum(joint[a].values()),p,places=10)
            for i,p in imp.items():self.assertAlmostEqual(sum(r[i] for r in joint.values()),p,places=10)
        for bad in (-.1,.5,True,float("nan")):
            with self.assertRaises(ValueError):religion_joint(e,bad)

    def test_religion_existing_practice_and_identity_preserved(self):
        prior = [{"id":"belief_in_god","value":"no"},{"id":"weekly_prayer","value":"yes"},
                 {"id":"church_of_sweden_membership","value":"yes"},
                 {"id":"personal_religious_affiliation","value":"muslim"}]
        before=copy.deepcopy(prior)
        result=self.sampler.sample(base(),random.Random(4),prior)
        self.assertEqual(prior,before)
        self.assertNotIn("personal_religious_affiliation",by_id(result))
        importance=by_id(result)["religion_personal_importance"]
        self.assertEqual(importance["conditioning"]["personal_affiliation"],"muslim")
        self.assertEqual(importance["conditioning"]["unmodified_religious_context"]["belief_in_god"],"no")
        self.assertEqual(validate_life_history_constraints(prior+result["assignments"]),[])
        zero=LifeHistorySampler(rounded_zero_percent=0)
        preserved=[{"id":"personal_religious_affiliation","value":"jewish"}]
        row=by_id(zero.sample(base(),random.Random(4),preserved))["religion_personal_importance"]
        self.assertIn("whole_sample_prior",row["conditioning"]["conditional_model"])

    def test_no_child_religion_or_own_parity_inference_and_no_identity_mapping(self):
        result=self.sampler.sample(base(15),random.Random(2))
        self.assertEqual(list(by_id(result)),["parental_loss_by_current_age"])
        self.assertEqual(len(result["unavailable"]),3)
        named=base();named.update(name="Ali",municipality="Rinkeby",ethnicity="unobserved")
        a=by_id(self.sampler.sample(base(),random.Random(2)))
        b=by_id(self.sampler.sample(named,random.Random(2)))
        self.assertEqual(a["personal_religious_affiliation"],b["personal_religious_affiliation"])
        nonbinary=[{"id":"gender_identity_self_description","value":"nonbinary"}]
        parity=by_id(self.sampler.sample(base(),random.Random(2),nonbinary))["registered_own_child_count_group"]
        self.assertEqual(parity["conditioning"]["registered_sex"],"Kvinna")

    def test_deterministic_nonmutating_idempotent_and_edit_constraints(self):
        b=base();original=copy.deepcopy(b)
        first=self.sampler.sample(b,random.Random(5))
        self.assertEqual(b,original)
        self.assertEqual(first,self.sampler.sample(b,random.Random(5)))
        second=self.sampler.sample(b,random.Random(88),first["assignments"])
        self.assertEqual(second["assignments"],[])
        self.assertEqual(second["unavailable"],[])
        bad=[{"id":"childlessness_by_age","value":"yes"},
             {"id":"registered_own_child_count_group","value":"two"}]
        self.assertTrue(any("conflicts" in x for x in validate_life_history_constraints(bad)))
        with self.assertRaises(ValueError):self.sampler.sample(base(),random.Random(1),bad)
        with self.assertRaises(ValueError):self.sampler.sample(base(True),random.Random(1))
        with self.assertRaises(ValueError):self.sampler.sample(base(),ConstantRng(float("nan")))

    def test_seeded_adult_religion_counts_follow_modeled_joint_not_misery_quota(self):
        rng=random.Random(78123);n=8000;aff=Counter();imp=Counter();loss=Counter()
        for _ in range(n):
            rows=by_id(self.sampler.sample(base(),rng))
            aff[rows["personal_religious_affiliation"]["value"]]+=1
            imp[rows["religion_personal_importance"]["value"]]+=1
            loss[rows["parental_loss_by_age18"]["value"]]+=1
        for state,p in self.sampler.affiliation_probabilities.items():
            tolerance=6*math.sqrt(p*(1-p)/n)+1/n
            self.assertLess(abs(aff[state]/n-p),tolerance)
        self.assertLess(abs(imp["very"]/n-7/101),.012)
        self.assertGreater(loss["none"]/n,.94)


if __name__=="__main__":
    unittest.main()
