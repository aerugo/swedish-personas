"""Measurement-unit and dependency tests for household assets."""
import copy
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from rich_household_assets import HouseholdAssetsSampler, pet_joint, SAILING_TYPES, validate_asset_constraints


class ConstantRng:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


def by_id(result):
    return {a["id"]: a for a in result["assignments"]}


class HouseholdAssetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sampler = HouseholdAssetsSampler()

    def test_pet_overlap_fits_union_and_species_without_independent_draws(self):
        probabilities = pet_joint(.34, [.14, .20, .05])
        self.assertAlmostEqual(sum(probabilities.values()), 1)
        self.assertAlmostEqual(probabilities["none"], .66)
        for species, target in [("dog", .14), ("cat", .20), ("small", .05)]:
            self.assertAlmostEqual(sum(p for state,p in probabilities.items() if species in state.split("+")), target, places=10)
        self.assertGreater(probabilities["dog+cat"], 0)
        self.assertGreater(probabilities["dog+cat+small"], 0)
        with self.assertRaises(ValueError):
            pet_joint(.34, [.4, .2, .05])

    def test_shared_household_has_one_asset_draw_and_one_household_weight(self):
        context = {"id": "shared", "size": 2, "member_ages": [40,42]}
        rows = [{"base": {"age": age}, "household_context": context} for age in (40,42)]
        results = self.sampler.sample_population(rows, random.Random(12))
        a,b = map(by_id, results)
        for ident in ("household_pet_any", "household_pet_dog", "household_pet_cat", "household_pet_small", "household_boat"):
            self.assertEqual(a[ident], b[ident])
        self.assertEqual(results[0]["household_context"]["household_weight"], 1)
        report = self.sampler.audit(results)
        self.assertEqual(report["metrics"]["household_boat"]["records"], 1)
        self.assertEqual(report["metrics"]["boating_participation"]["records"], 2)

    def test_source_age_frame_applies_to_household_and_person_separately(self):
        result = self.sampler.sample({"age": 77}, ConstantRng(0), household_context={"member_ages": [77,72]})
        assignments = by_id(result)
        self.assertIn("household_boat", assignments)
        self.assertNotIn("boating_participation", assignments)
        old_alone = self.sampler.sample({"age": 90}, random.Random(2), household_context={"member_ages": [90]})
        self.assertFalse(old_alone["assignments"])
        self.assertTrue(any(x["id"]=="household_pet_any" for x in old_alone["unavailable"]))
        younger_adult = self.sampler.sample({"age": 18}, random.Random(2), household_context={"member_ages": [18]})
        self.assertIn("household_pet_any", by_id(younger_adult))
        self.assertNotIn("household_boat", by_id(younger_adult))

    def test_child_scope_proxy_explicit_and_not_person_ownership(self):
        result = self.sampler.sample({"age": 8}, ConstantRng(0))
        self.assertEqual(result["household_context"]["size"], 3)
        self.assertIn("household_boat", by_id(result))
        self.assertNotIn("boating_participation", by_id(result))
        self.assertTrue(any("child+30" in n for n in result["assumptions"]))
        self.assertEqual(by_id(result)["household_boat"]["unit"], "household")

    def test_single_record_preserves_stable_person_identifier(self):
        a = self.sampler.sample({"age":40,"uuid":"person-a"}, random.Random(3))
        b = self.sampler.sample({"age":40,"uuid":"person-b"}, random.Random(3))
        self.assertEqual(a["household_context"]["id"], "focal-household:person-a")
        self.assertNotEqual(a["household_context"]["id"], b["household_context"]["id"])

    def test_existing_person_participation_preserved_even_when_household_owns(self):
        existing = [{"id": "boating_participation", "value": "no", "origin": "empirical_assignment"}]
        before = copy.deepcopy(existing)
        result = self.sampler.sample({"age": 40}, ConstantRng(0), assignments=existing)
        self.assertEqual(existing, before)
        self.assertNotIn("boating_participation", by_id(result))
        self.assertEqual(result["preserved_assignment_ids"], ["boating_participation"])
        self.assertEqual(by_id(result)["household_boat"]["value"], "yes")
        self.assertEqual(by_id(result)["boat_ownership_use_relationship"]["value"], "household_ownership_without_reported_recent_use")

    def test_nonowner_recent_use_does_not_become_ownership(self):
        result = self.sampler.sample({"age": 40}, ConstantRng(.999), assignments=[{"id":"boating_participation", "value":"yes"}])
        assignments = by_id(result)
        self.assertEqual(assignments["household_boat"]["value"], "no")
        self.assertNotIn("household_boat_inventory", assignments)
        self.assertEqual(assignments["boat_ownership_use_relationship"]["value"], "no_household_ownership_and_recent_use")

    def test_focal_child_already_counted_in_household_size(self):
        prior = [{"id":"household_person_position", "value":{"household_type":"SBMB25", "position":"BBarn"}},
                 {"id":"household_resident_child_count_group", "value":"M2B"}]
        result = self.sampler.sample({"age": 12}, random.Random(2), assignments=prior)
        self.assertEqual(result["household_context"]["size"], 4)

    def test_bad_context_and_duplicate_asset_assignment_fail(self):
        for ctx in ({"size":0}, {"size":True}, {"member_ages":[10,20]}, {"size":3,"member_ages":[40,41]}, {"person_weight":float("nan")}):
            with self.assertRaises(ValueError):
                self.sampler.sample({"age":40}, random.Random(1), household_context=ctx)
        with self.assertRaisesRegex(ValueError,"already assigned"):
            self.sampler.sample({"age":40}, random.Random(1), assignments=[{"id":"household_boat", "value":"no"}])

    def test_calibration_uses_household_weights_not_raw_person_counts(self):
        sampler = HouseholdAssetsSampler(boat_multi_person_odds_ratio=3)
        rows = [{"base":{"age":40}, "household_context":{"size":1 if i%2 else 4}} for i in range(200)]
        result = sampler.sample_population(rows, random.Random(42))
        expected = sum(r["household_context"]["household_weight"]*r["audit_observations"]["boat_expected_probability"] for r in result)
        total = sum(r["household_context"]["household_weight"] for r in result)
        self.assertAlmostEqual(expected/total, .19, places=12)
        raw_person_expected = sum(r["audit_observations"]["boat_expected_probability"] for r in result)/len(result)
        self.assertGreater(raw_person_expected, .19)
        report = sampler.audit(result)
        self.assertAlmostEqual(report["metrics"]["household_boat"]["weighted_denominator"], 125)
        self.assertIsNone(report["metrics"]["modeled_household_sailboat"]["source_target_percent"])

    def test_seeded_population_matches_measured_units_and_preserves_dependencies(self):
        rows = [{"base":{"age":40}, "household_context":{"size":1+i%4}} for i in range(6000)]
        results = self.sampler.sample_population(rows, random.Random(55177))
        report = self.sampler.audit(results)
        for ident in ("household_pet_any", "household_pet_dog", "household_pet_cat", "household_pet_small", "household_boat", "boating_participation"):
            metric = report["metrics"][ident]
            self.assertLess(abs(metric["observed_percent"]-metric["source_target_percent"]), 2.0, (ident,metric))
        for result in results:
            obs = result["audit_observations"]
            self.assertEqual(obs["household_pet_any"], any(obs[k] for k in ("household_pet_dog","household_pet_cat","household_pet_small")))
            self.assertEqual(obs["household_sailboat"], any(b["type"] in SAILING_TYPES for b in obs["boats"]))
            if not obs["household_boat"]:
                self.assertEqual(obs["boats"], [])
        sailing = [report["metrics"]["seaworthy_boat_type:"+kind] for kind in SAILING_TYPES]
        self.assertLess(abs(sum(m["observed_percent"] for m in sailing)-5.8), 2.0)

    def test_audit_reads_current_assignments_and_rejects_incoherent_edits(self):
        result = self.sampler.sample({"age":40}, ConstantRng(0))
        by_id(result)["household_boat"]["value"] = "no"
        with self.assertRaisesRegex(ValueError, "inventory requires"):
            self.sampler.audit([result])
        result = self.sampler.sample({"age":40}, ConstantRng(.999))
        by_id(result)["household_pet_any"]["value"] = "no"
        with self.assertRaisesRegex(ValueError, "union and species"):
            self.sampler.audit([result])
        result = self.sampler.sample({"age":40}, ConstantRng(.999))
        by_id(result)["boating_participation"]["value"] = "yes"
        result["assignments"] = [a for a in result["assignments"] if a["id"] != "boat_ownership_use_relationship"]
        self.assertEqual(self.sampler.audit([result])["metrics"]["boating_participation"]["observed_percent"], 100)

    def test_shared_household_rejects_conflicting_complete_ages(self):
        rows = [{"base":{"age":40},"household_context":{"id":"x","member_ages":[40,41]}},
                {"base":{"age":60},"household_context":{"id":"x","member_ages":[60,61]}}]
        with self.assertRaisesRegex(ValueError, "Inconsistent complete ages"):
            self.sampler.sample_population(rows, random.Random(3))

    def test_invariant_helper_detects_stale_derivation_and_locks_derived_fields(self):
        result = self.sampler.sample({"age":40}, ConstantRng(0))
        self.assertEqual(validate_asset_constraints(result["assignments"]), [])
        a = by_id(result)
        for ident in ("household_sailboat", "household_boat_inventory", "boat_ownership_use_relationship"):
            self.assertFalse(a[ident]["editable"])
        a["household_boat_count_group"]["value"] = "two"
        self.assertTrue(any("length" in e for e in validate_asset_constraints(result["assignments"])))
        a["household_boat_count_group"]["value"] = "one"
        a["boating_participation"]["value"] = "no"
        self.assertTrue(any("regenerated" in e for e in validate_asset_constraints(result["assignments"])))


if __name__ == "__main__":
    unittest.main()
