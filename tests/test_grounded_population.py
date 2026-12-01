"""Evidence and distribution regression checks for the population sampler."""
import json
import random
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import grounded_population as gp


class GroundedPopulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sampler = gp.PopulationSampler()
        cls.rows = cls.sampler.sample(200, 20261128)

    def test_reproducible_and_prefix_stable(self):
        self.assertEqual(self.rows[:5], self.sampler.sample(5, 20261128))
        self.assertNotEqual(self.rows[0]["uuid"], self.sampler.sample(1, 20261129)[0]["uuid"])
        self.assertEqual(len({r["uuid"] for r in self.rows}), len(self.rows))

    def test_unknowns_are_not_inferred_from_names_or_registered_sex(self):
        for row in self.rows:
            self.assertIsNone(row["grounded_dossier"]["identity"]["pronouns"])

    def test_facts_and_assignments_bind_published_cells(self):
        for row in self.rows:
            dossier = row["grounded_dossier"]
            self.assertEqual(set(dossier["field_states"]), set(gp.FIELDS))
            for fact in dossier["facts"]:
                self.assertTrue(fact["source_ids"])
                self.assertTrue(set(fact["source_ids"]).issubset(dossier["sources"]))
                self.assertIn(fact["provenance"], dossier["assignments"])
                for field in fact["fields"]:
                    self.assertEqual(dossier["field_states"][field], "known")
            for source_id, source in dossier["sources"].items():
                self.assertEqual(source["cache_sha256"], gp.sha256(gp.ROOT / source["cache_path"]))
                self.assertNotIn("socialstyrelsen", source_id)

    def test_education_and_background_use_correct_conditioning_cells(self):
        for row in self.rows:
            for a in row["grounded_dossier"]["assignments"]:
                if a["attribute"] in ("education", "background"):
                    cell = a["cell"]
                    self.assertEqual(cell["Region"], row["county_code"])
                    self.assertEqual(cell["Kon"], row["registered_sex_code"])
                    expected_age = "95+" if a["attribute"] == "education" and row["age"] >= 95 else "100+1" if row["age"] >= 100 else str(row["age"])
                    self.assertEqual(cell["Alder"], expected_age)
                    self.assertEqual(a["probability"], a["numerator"] / a["denominator"])

    def test_education_is_retained_only_in_the_professional_narrative(self):
        known = 0
        for row in self.rows:
            dossier = row["grounded_dossier"]
            self.assertEqual(dossier["narrative_allocation_policy"], "grounded-field-allocation-v2")
            facts = [fact for fact in dossier["facts"] if fact["provenance"]["attribute"] == "education"]
            if row["education_level"] is None:
                self.assertEqual(facts, [])
                continue
            known += 1
            self.assertEqual(len(facts), 1)
            self.assertEqual(facts[0]["fields"], ["professional_persona"])
            self.assertIn(row["education_level"], facts[0]["text"])
            self.assertEqual(facts[0]["source_ids"], ["scb_education_2025"])
            self.assertIn(facts[0]["provenance"], dossier["assignments"])
            self.assertEqual(dossier["field_states"]["professional_persona"], "known")
        self.assertGreater(known, 0)

    def test_no_employee_complement_or_child_fabrications(self):
        for row in self.rows:
            assignments = {a["attribute"]: a for a in row["grounded_dossier"]["assignments"]}
            employee = assignments.get("employee_register_member")
            if employee:
                self.assertTrue(0 <= employee["probability"] <= 1)
                self.assertEqual(employee["probability"], employee["numerator"] / employee["denominator"])
                self.assertEqual(employee["denominator"], sum(c["count"] for c in employee["denominator_cells"]))
                if not employee["value"]:
                    self.assertIsNone(row["employment_status"])
                    self.assertIsNone(row["occupation"])
            else:
                self.assertIsNone(row["employment_status"])
            if row["age"] < 16:
                self.assertNotIn("education", assignments)
                self.assertNotIn("health_self_report", assignments)
                self.assertIsNone(row["education_level"])
            self.assertNotIn(row["employment_status"], ("pensionär", "arbetslös", "student", "skolelev"))

    def test_health_keeps_negative_draws_uncertainty_and_unknowns(self):
        positives = negatives = 0
        for row in self.rows:
            dossier = row["grounded_dossier"]
            health = [a for a in dossier["assignments"] if a["attribute"] == "health_self_report"]
            self.assertLessEqual(len(health), 1)
            if not health:
                continue
            a = health[0]
            self.assertEqual(a["value"], a["uniform_draw"] < a["probability"])
            self.assertEqual(a["probability"], a["percent"] / 100)
            self.assertEqual(len(a["confidence_interval_percent"]), 2)
            self.assertIsNotNone(a["respondent_count"])
            if a["value"]:
                positives += 1
                self.assertEqual(dossier["field_states"]["healthcare_persona"], "known")
                fact = next(f for f in dossier["facts"] if "healthcare_persona" in f["fields"])
                self.assertEqual(fact["fields"], ["healthcare_persona"])
                self.assertEqual(fact["provenance"], a)
            else:
                negatives += 1
                self.assertEqual(dossier["field_states"]["healthcare_persona"], "undisclosed")
        self.assertGreater(positives, 0)
        self.assertGreater(negatives, 0)

    def test_invalid_or_changed_sources_fail_closed(self):
        with patch.object(gp, "sha256", return_value="bad"):
            with self.assertRaisesRegex(ValueError, "Source integrity"):
                gp.PopulationSampler()
        for rows in ([], [{"count": -1}], [{"count": float("nan")}], [{"count": float("inf")}], [{"count": 0}]):
            with self.assertRaises(ValueError):
                gp.Distribution(rows)

    def test_weighted_draws_are_not_uniform(self):
        distribution = gp.Distribution([{"value": "rare", "count": 1}, {"value": "common", "count": 99}])
        rng = random.Random(50)
        rare = sum(distribution.sample(rng)[0]["value"] == "rare" for _ in range(10000))
        self.assertTrue(65 <= rare <= 135, rare)

    def test_open_age_band_is_not_claimed_as_exact_100(self):
        hundred = next(r for r in self.sampler.base.rows if r["age"] == "100+1" and int(r["population"]) > 0)
        with patch.object(self.sampler, "base", gp.Distribution([hundred], "population")):
            row = self.sampler.sample(1, 1)[0]
        self.assertEqual(row["age"], 100)
        self.assertTrue(row["age_is_lower_bound"])
        self.assertIn("100 år eller äldre", row["grounded_dossier"]["facts"][0]["text"])

    def test_distribution_smoke_has_no_release_claim(self):
        audit = gp.audit_population(self.rows, self.sampler)
        self.assertFalse(audit["release_approved"])
        self.assertEqual(sum(v["observed"] for v in audit["base_marginals"]["registered_sex"].values()), 200)
        self.assertIn("employee_register_member", audit["groups"])


if __name__ == "__main__":
    unittest.main()
