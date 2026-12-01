"""Dossier replay retains hidden outcomes and distinguishes false from missing."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from population_supplement import sample_dossier, project_dossier
from grounded_population import PopulationSampler


class PopulationSupplementTests(unittest.TestCase):
    def test_exact_independent_stream_replay_across_demographics(self):
        sampler = PopulationSampler(ROOT)
        seen_false = seen_unavailable = seen_health = False
        for index in range(250):
            base = sampler.sample_one(2026120101, index)
            full = project_dossier({"base": base})
            replay = project_dossier(sample_dossier(sampler, 2026120101, index, base))
            self.assertEqual(full, replay, f"index {index}")
            seen_false |= full["component.grounded_employee_register_member"] == "false"
            seen_unavailable |= full["component.grounded_employee_register_member"] is None
            seen_health |= full["component.grounded_health_self_report"] is not None
        self.assertTrue(seen_false and seen_unavailable and seen_health)

    def test_unknown_code_is_assigned_and_negative_health_is_not_missing(self):
        row = {"base": {"grounded_dossier": {"assignments": [
            {"attribute": "education", "value": "US", "source_ids": ["scb_education_2025"]},
            {"attribute": "employee_register_member", "value": False, "source_ids": []},
            {"attribute": "health_self_report", "value": False, "indicator": "test", "source_ids": ["fhm"]}]}}}
        catalog = {}
        value = project_dossier(row, catalog)
        self.assertEqual(value["component.grounded_education_code"], "US")
        self.assertEqual(value["availability.grounded_education_code"], "assigned")
        self.assertEqual(value["component.grounded_health_self_report.outcome"], "false")
        self.assertIsNone(value["component.grounded_occupation_register_code"])
        self.assertEqual(value["availability.grounded_occupation_register_code"], "not assigned to employee-register membership")
        self.assertEqual(catalog["component.grounded_health_self_report.outcome"]["type"], "boolean")


if __name__ == "__main__":
    unittest.main()
