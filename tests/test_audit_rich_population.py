import copy
import json
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from audit_rich_population import (Controls, DomainAccumulator, ResourceSensitivity, ROOT,
                                  person_diagnostics, probability_map)
from rich_pipeline import sample_rich


class AuditPopulationTests(unittest.TestCase):
    def test_probability_shapes_keep_declared_joints_and_missing_separate(self):
        a = {"distribution": {"probabilities": {"mother": {"low": .25, "high": .75}, "father": {"low": .5, "high": .5}}}}
        p = probability_map(a)
        self.assertAlmostEqual(p['{"father":"low","mother":"low"}'], .125)
        self.assertAlmostEqual(sum(p.values()), 1)
        self.assertIsNone(probability_map(a, target=True))
        b = {"distribution": {"state_counts": [{"value": {"x": 1}, "count": 3}, {"value": {"x": 2}, "count": 1}], "denominator": 4}}
        self.assertEqual(probability_map(b), {'{"x":1}': .75, '{"x":2}': .25})
        self.assertIsNone(probability_map({"distribution": {"object_type_probabilities": {"boat": 1}}}))

    def test_receipt_controls_and_superseded_exclusion_are_not_missing_negatives(self):
        audit = Controls()
        a = {"id": "x", "value": "yes", "distribution": {"probabilities": {"yes": .2, "no": .8}}}
        audit.add([a], [{"id": "x", "reason": "requires external adapter"}, {"id": "y", "reason": "age ineligible"}])
        result = audit.report()
        self.assertEqual(result["disabled_registry_rows_superseded_by_active_adapter"]["x"], 1)
        self.assertEqual(result["unavailable_reasons"]["y"]["age ineligible"], 1)
        row = result["components"][0]
        self.assertEqual(row["target_probability_n"], 0)
        yes = next(r for r in row["state_controls"] if r["state"] == "yes")
        self.assertAlmostEqual(yes["draw_expected_n"], .2)
        self.assertIsNone(yes["target_expected_n"])

    def test_diagnostics_exclude_identity_and_preserve_unknowns(self):
        row = {"base": {"age": 10}, "components": {"assignments": [
            {"id": "gender_identity_self_description", "value": "nonbinary", "domain": "identity"},
            {"id": "sexual_orientation_self_description", "value": "bisexual", "domain": "identity"},
            {"id": "parental_loss_by_current_age", "value": "none"}]}}
        d = person_diagnostics(row, {})
        self.assertEqual(d["positive_domain_count"], 0)
        self.assertEqual(d["observed_domain_count"], 1)
        self.assertEqual(d["domains"]["health_symptom_function_markers"]["observed_items"], 0)
        self.assertIsNone(d["favorable_answers"]["health_good_general_health"])
        summary = DomainAccumulator(); summary.add(row, d)
        self.assertEqual(summary.report()["groups"]["under18"]["positive_domains_by_observed"], {"1:0": 1})

    def test_callback_is_exact_default_sampler_and_resource_replay_matches(self):
        seed = 2026112807
        normal, registry = sample_rich(8, seed)
        captured = []
        empty, other = sample_rich(8, seed, row_consumer=captured.append)
        self.assertEqual(empty, [])
        self.assertEqual(normal, captured)
        self.assertEqual(registry, other)
        sensitivity = ResourceSensitivity(ROOT, [0, .5, 1, 1.5], seed)
        original = copy.deepcopy(normal)
        for row in normal:
            sensitivity.add(row)
        self.assertEqual(original, normal)
        results = sensitivity.report()["strengths"]
        self.assertEqual(results["1"]["primary_replay_mismatches"], 0)
        self.assertEqual(results["0"]["target_expected"], results["1.5"]["target_expected"])


if __name__ == "__main__":
    unittest.main()
