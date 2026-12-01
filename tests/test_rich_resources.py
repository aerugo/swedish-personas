"""Resource dependence tests: preserve margins, eligibility and mixed lives."""

import copy
import json
import math
from pathlib import Path
import random
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rich_components as rc
import rich_resources as rr


class ResourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = rc.load_registry()
        cls.model = rr.load_resource_model()

    def assignments(self, age=40, sex="Man"):
        context = {"age": age, "registered_sex": sex, "base_background": "Sweden-born"}
        return rc.sample_components(self.registry, context, random.Random(47))["assignments"]

    def test_evidence_reconciled_and_source_shapes_traceable(self):
        model = self.model
        self.assertEqual(len(model["category_profiles"]), 15)
        self.assertEqual(len(model["household_evidence_not_applied"]), 80)
        self.assertEqual(set(model["input_hashes"]), set(rr.FILES))
        self.assertEqual(model["source_profiles"]["ulf_E640"]["DKV1"]["percent"], 50.4)
        self.assertEqual(model["source_profiles"]["ulf_F670"]["DKV5"]["percent"], 81.2)
        self.assertAlmostEqual(model["category_profiles"]["ulf_paid_leisure"][0]["other_nonparticipation"], .345)

    def test_every_eligible_margin_preserved_for_varied_strata(self):
        for age, sex in ((20, "Kvinna"), (40, "Man"), (55, "Kvinna"), (80, "Man"), (90, "Kvinna")):
            prepared = rr.prepare_resources(self.assignments(age, sex), self.model)
            for ident, target in prepared["targets"].items():
                rows = prepared["fitted"][ident]
                for row in rows:
                    self.assertAlmostEqual(sum(row.values()), 1, places=12)
                for state, p in target.items():
                    self.assertAlmostEqual(sum(.2 * row[state] for row in rows), p, places=10)

    def test_zero_strength_reduces_exactly_to_independence(self):
        prepared = rr.prepare_resources(self.assignments(), rr.load_resource_model(association_strength=0))
        for ident, rows in prepared["fitted"].items():
            for row in rows:
                for state, p in prepared["targets"][ident].items():
                    self.assertAlmostEqual(row[state], p, places=12)
        d = rr.resource_diagnostics(prepared, draws=100)
        union = 1 - math.prod(1 - prepared["targets"][i]["yes"] for i in rr.CORE_ADVERSE)
        self.assertAlmostEqual(d["theoretical"]["any_core_adversity"], union, places=12)

    def test_raking_preserves_powered_between_profile_odds_ratios(self):
        source = [{"yes": .5, "no": .5}, {"yes": .05, "no": .95}]
        for strength in (.5, 1, 1.5):
            rows = rr.fit_profile_marginal(source, {"yes": .11, "no": .89}, [.5, .5], strength)
            ratio = (rows[0]["yes"] / rows[0]["no"]) / (rows[1]["yes"] / rows[1]["no"])
            self.assertAlmostEqual(ratio, 19 ** strength, places=9)

    def test_conditional_variation_and_no_ease_deprivation_veto(self):
        p = rr.prepare_resources(self.assignments(), self.model)
        self.assertNotEqual(p["fitted"]["ulf_E640"][0], p["fitted"]["ulf_E640"][-1])
        d = rr.resource_diagnostics(p, draws=5000, seed=223)
        self.assertGreater(d["ease_with_core_adversity"], .1)
        self.assertGreater(d["burden_distribution"][1], .2)
        self.assertGreater(d["burden_distribution"][2], .1)
        self.assertLess(d["max_absolute_item_sampling_error"], .025)
        self.assertFalse(d["population_certified"])

    def test_uncertain_association_changes_concentration_not_mean_burden(self):
        results = []
        for strength in (0, .5, 1, 1.5):
            p = rr.prepare_resources(self.assignments(), rr.load_resource_model(association_strength=strength))
            results.append(rr.resource_diagnostics(p, draws=5000, seed=223))
        theory = [d["theoretical"] for d in results]
        self.assertGreater(theory[0]["any_core_adversity"], theory[-1]["any_core_adversity"])
        self.assertGreater(sum(theory[-1]["burden_distribution"][3:]), sum(theory[0]["burden_distribution"][3:]))
        for d in theory:
            self.assertAlmostEqual(d["mean_core_burden"], theory[0]["mean_core_burden"], places=10)
            self.assertGreater(d["ease_with_core_adversity"], 0)

    def test_resource_resampling_preserves_unrelated_assignments_and_provenance(self):
        original = self.assignments()
        before = json.dumps(original, sort_keys=True)
        prepared = rr.prepare_resources(original, self.model, {"age": 40})
        one = rr.sample_resources(prepared, random.Random(8))
        two = rr.sample_resources(prepared, random.Random(8))
        self.assertEqual(one, two)
        self.assertEqual(before, json.dumps(original, sort_keys=True))
        original_by_id = {a["id"]: a for a in original}
        for a in one["assignments"]:
            old = original_by_id[a["id"]]
            if a["id"] not in rr.ADVERSE_STATE:
                self.assertEqual(a, old)
            else:
                self.assertEqual(a["source_ids"], old["source_ids"])
                self.assertEqual(a["reference_period"], old["reference_period"])
                self.assertEqual(a["resource_sampling"]["pre_coupling_value"], old["value"])
                self.assertEqual(a["resource_sampling"]["joint_origin"], "model_informed_dependency")
                self.assertEqual(a["distribution"]["target_probabilities"], old["distribution"]["target_probabilities"])
        self.assertFalse(one["resource_receipt"]["class_is_person_income"])
        with self.assertRaisesRegex(ValueError, "already been applied"):
            rr.prepare_resources(one["assignments"], self.model)

    def test_child_gets_no_new_adult_resource_assignment(self):
        original = self.assignments(11)
        result = rr.sample_resources(rr.prepare_resources(original, self.model), random.Random(1))
        self.assertEqual(result["assignments"], original)
        self.assertFalse(result["resource_receipt"]["applied"])

    def test_zero_one_margins_and_source_rounded_zero(self):
        profiles = [{"yes": 0.0, "no": 1.0}, {"yes": .7, "no": .3}]
        mixed = rr.fit_profile_marginal(profiles, {"yes": .2, "no": .8}, [.5, .5], 1)
        self.assertGreater(mixed[0]["yes"], 0)  # printed zero is regularized, not structural support
        for target in (0.0, 1.0):
            rows = rr.fit_profile_marginal(profiles, {"yes": target, "no": 1 - target}, [.5, .5], 1)
            self.assertTrue(all(row["yes"] == target for row in rows))

    def test_invalid_targets_models_and_late_coupling_rejected(self):
        for value in (-1, float("nan"), True, 4):
            with self.assertRaises(ValueError):
                rr.load_resource_model(association_strength=value)
        for probabilities in ({"yes": .8, "no": .8}, {"yes": -.1, "no": 1.1}):
            with self.assertRaises(ValueError):
                rr.fit_profile_marginal([{"yes": .4, "no": .6}], probabilities, [1], 1)
        model = copy.deepcopy(self.model)
        model["parameters"]["association_strength"] = .3
        with self.assertRaisesRegex(ValueError, "hash"):
            rr.prepare_resources(self.assignments(), model)
        assignments = self.assignments()
        next(a for a in assignments if a["id"] == "ulf_E640")["origin"] = "model_plausibility_edit"
        with self.assertRaisesRegex(ValueError, "precede"):
            rr.prepare_resources(assignments, self.model)

    def test_source_extraction_mismatch_is_not_silently_used(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for relative in rr.FILES:
                content = (rr.ROOT / relative).read_bytes()
                if relative.endswith("dependency_evidence.json"):
                    d = json.loads(content)
                    d["cells"][0]["percent"] += 1
                    content = json.dumps(d).encode()
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
            with self.assertRaisesRegex(ValueError, "disagrees"):
                rr.load_resource_model(root)


if __name__ == "__main__":
    unittest.main()
