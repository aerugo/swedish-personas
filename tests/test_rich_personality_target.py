import copy
import unittest

from grounded_population import Distribution
from rich_personality_target import implied_weights
from rich_personality_joint import JointPersonalitySampler
from rich_personality_integration import bundle, validate_row
from rich_pipeline import ASPECT_RECIPE, JOINT_PERSONALITY_RECIPE, RECIPE, generation_contract


class PersonalityTargetTests(unittest.TestCase):
    def test_expected_generator_mix_uses_education_and_employee_denominators(self):
        # Two counties give 400 lower-educated / 600 higher-educated adults.
        # Employee counts come from a different population with different totals.
        population = [{"county_code": c, "age": age, "sex_code": "2", "population": n}
                      for c,age,n in [("a","30",600),("b","30",400),("a","10",100),("a","70",100)]]
        education = {(c,"30","2"): Distribution([{"UtbildningsNiva": "1", "count": low},
                                                   {"UtbildningsNiva": "6", "count": high}])
                     for c,low,high in [("a",1,1),("b",1,3)]}
        jobs = {("30-34","2",e): Distribution([{"Yrke2012": o,"count": n} for o,n in counts])
                for e,counts in [("1",[("x",100),("y",300)]),("6",[("x",1000),("y",500),("z",100)])]}
        denom = {("30-34","2","1"): 1000, ("30-34","2","6"):2000}
        mapping = {"x":{"status":"unique_coarse_group","possible_piaac_groups":[1]},
                   "y":{"status":"unique_coarse_group","possible_piaac_groups":[2]},
                   "z":{"status":"ambiguous_coarse_groups","possible_piaac_groups":[1,2]}}
        weights, receipt = implied_weights(population,education,jobs,denom,mapping)
        self.assertEqual(weights, {"2:2":{"0:1":40.,"0:2":120.,"2:1":300.,"2:2":150.}})
        self.assertEqual(receipt["expected_eligible_count"], 610)
        self.assertAlmostEqual(receipt["expected_fallback_counts"]["not_current_employee"],360)
        self.assertEqual(receipt["expected_fallback_counts"]["ambiguous_coarse_groups"],30)
        self.assertEqual(receipt["expected_fallback_counts"]["outside_16_64_adapter_scope"],200)
        self.assertEqual(receipt["population_total"],1200)

    def test_ledger_carries_link_and_fallback_and_rejects_score_or_receipt_edits(self):
        sampler=JointPersonalitySampler({"3:2":{"0:1":1,"2:2":2}},strength=1,target_scope="test")
        base={"uuid":"person","age":38,"sex":"Kvinna","employment_status":"anställd",
              "occupation_code":"4117","grounded_dossier":{"assignments":[{"attribute":"education","value":"6"}]}}
        b=bundle(base,23,sampler)
        row={"id":"person","seed":23,"base":base,"components":b}
        profile={"initial_components":copy.deepcopy(b["assignments"]),"selected_components":copy.deepcopy(b["assignments"]),
                 "personality_joint_receipt":copy.deepcopy(b["personality_joint_receipt"])}
        from rich_personality_aspects import load_model
        validate_row(row,profile,sampler,load_model())
        self.assertEqual(b["personality_joint_receipt"]["status"],"linked")
        for assignment in b["assignments"]:
            self.assertFalse(assignment["editable"])
        edited=copy.deepcopy(profile);edited["selected_components"][0]["value"]["extraversion"]+=1
        with self.assertRaises(ValueError):validate_row(row,edited,sampler,load_model())
        edited=copy.deepcopy(profile);edited["personality_joint_receipt"]["fallback_reason"]="invented"
        with self.assertRaises(ValueError):validate_row(row,edited,sampler,load_model())
        fallback=bundle({**base,"occupation_code":None},23,sampler)
        self.assertEqual(fallback["personality_joint_receipt"]["status"],"baseline_fallback")
        self.assertEqual(fallback["personality_joint_receipt"]["fallback_reason"],"occupation_unmapped")
        minor=bundle({**base,"age":11},23,sampler)
        self.assertEqual(minor["assignments"],[])
        self.assertEqual(minor["personality_joint_receipt"]["status"],"outside_adult_personality_scope")

    def test_new_recipe_adds_only_declared_statistical_contract(self):
        old=generation_contract(recipe=ASPECT_RECIPE)
        new=generation_contract(recipe=JOINT_PERSONALITY_RECIPE)
        self.assertEqual({k:v for k,v in new.items() if k not in {"personality_joint","personality_target"}},old)
        self.assertEqual(RECIPE,"rich-swedish-development-0.24")


if __name__=="__main__":unittest.main()
