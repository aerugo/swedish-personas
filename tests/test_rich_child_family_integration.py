"""Real population isolation and faithful source semantics for child families."""
import copy
import json
import sys
import unittest
from provenance_parity import refresh_implementation_provenance
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_pipeline as rp
from rich_child_family import ChildFamilySampler, COMPONENT_ID, SOURCE_ID, ASSUMPTIONS
from rich_context import project_components
from rich_salience import anchor_selection


def stripped(row):
    result = copy.deepcopy(row)
    result.pop("recipe")
    result.pop("registry_sha256")
    c = result["components"]
    c.pop("child_family_receipt", None)
    for key in ("assignments", "unavailable"):
        c[key] = [a for a in c[key] if a["id"] != COMPONENT_ID]
    c["assumptions"] = [a for a in c["assumptions"] if a not in ASSUMPTIONS]
    return result


class ChildFamilyIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = json.loads((ROOT / "artifacts/rich/child_family_preintegration_baseline_2026_11_29.json").read_text())
        cls.rows, cls.registry = rp.sample_rich(30, cls.before["seed"])
        cls.sampler = ChildFamilySampler()

    def test_frozen_people_and_all_prior_assignments_and_receipts_unchanged(self):
        for old, new in zip(self.before["rows"], self.rows):
            self.assertEqual(stripped(refresh_implementation_provenance(old, self.before["registry"])), stripped(new), old["id"])
            self.assertEqual(new["recipe"], "rich-swedish-development-0.24")
            self.assertEqual(new["registry_sha256"], rp.digest(self.registry))
        self.assertTrue(any(r["components"]["child_family_receipt"]["status"] == "assigned" for r in self.rows))

    def test_registry_only_adds_child_family_sources_and_module(self):
        registry = copy.deepcopy(self.registry)
        self.assertEqual(registry.pop("child_family_module"), self.sampler.registry_metadata())
        self.assertEqual(registry["sources"].pop(SOURCE_ID), self.sampler.sources[SOURCE_ID])
        for relative, sha in self.sampler.input_hashes.items():
            self.assertEqual(registry["input_hashes"].pop(relative), sha)
        self.assertEqual(json.loads(json.dumps(registry)), refresh_implementation_provenance(self.before["registry"], self.before["registry"]))

    def test_independent_draws_leave_prior_child_health_and_every_other_component(self):
        original = ChildFamilySampler.sample
        def extra(sampler, base, rng, existing_assignments=()):
            for _ in range(100):
                rng.random()
            return original(sampler, base, rng, existing_assignments)
        with patch.object(ChildFamilySampler, "sample", extra):
            changed, _ = rp.sample_rich(30, self.before["seed"])
        for old, new in zip(self.rows, changed):
            self.assertEqual(stripped(old), stripped(new))

    def test_projection_keeps_register_residence_and_fiction_boundary(self):
        a = next(a for r in self.rows for a in r["components"]["assignments"] if a["id"] == COMPONENT_ID)
        p = project_components([a], 2025, precise=True, scope_clarifications=True)
        self.assertEqual(p["items"][0]["value"], a["value"])
        self.assertEqual(p["items"][0]["origin"], "model_prior_assignment")
        rule = p["shared_rules"]["child_registered_family"]
        for term in ("vårdnad", "växelvis", "fiktion", "modellantagande"):
            self.assertIn(term, rule)
        for change in ({"source_ids": ["new"]}, {"reference_year": 2024},
                       {"reference_period": "now"}, {"measurement_semantics_version": "future"}):
            altered = dict(a, **change)
            item = project_components([altered])["items"][0]
            self.assertEqual(item["projection"], "full_assignment_fallback")
            for k, v in altered.items():
                self.assertEqual(item[k], v)

    def test_rarity_uses_full_child_source_rate_not_restricted_drawing_probability(self):
        assignments = [a for r in self.rows for a in r["components"]["assignments"] if a["id"] == COMPONENT_ID]
        for a in assignments:
            c = anchor_selection({"id": "family-selection"}, [a])["candidates"][0]
            self.assertAlmostEqual(c["prevalence"]["probability"], a["distribution"]["empirical_probabilities"][a["value"]])
            self.assertIsNone(c["narrative_exclusion_reason"])
            variants = [anchor_selection({"id": "family-selection"}, [a], seed)["candidates"][0]["selected"] for seed in range(100)]
            self.assertEqual(set(variants), {True, False})
        altered = dict(assignments[0], source_ids=["unknown"])
        self.assertIsNone(anchor_selection({"id": "family-selection"}, [altered])["candidates"][0]["prevalence"]["probability"])


if __name__ == "__main__":
    unittest.main()
