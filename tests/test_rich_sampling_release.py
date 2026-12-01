"""Release sampling contracts: stable indexing, early identity, immutable facts."""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rich_pipeline import (prepare_rich_sampler, sample_rich, RELIGIOUS_PRACTICE_RECIPE,
                           generation_contract, name_model_for_base, base_context)
from rich_identity import validate_row
from rich_model_policy import KIMI_K31, stage_tokens, model_policy


class PreparedSamplingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sampler = prepare_rich_sampler(2026120101, recipe=RELIGIOUS_PRACTICE_RECIPE,
                                           name_model="independent", persist_joint_state=True)

    def test_global_indices_and_repeat_are_independent(self):
        before = self.sampler.sample_one(25)
        self.sampler.sample_one(40001)
        self.assertEqual(before, self.sampler.sample_one(25))
        before["components"]["assignments"][0]["value"] = "tampered"
        self.assertNotEqual(before, self.sampler.sample_one(25))

    def test_noncontiguous_indices_match_prepared_draws(self):
        rows, registry = sample_rich(2, 2026120101, recipe=RELIGIOUS_PRACTICE_RECIPE,
            name_model="independent", persist_joint_state=True, indices=[25, 40001])
        self.assertEqual(rows, [self.sampler.sample_one(i) for i in [25, 40001]])
        self.assertEqual(registry, self.sampler.registry)

    def test_bad_index_is_rejected(self):
        for value in [-1, True, 2.1]:
            with self.assertRaises(ValueError):
                self.sampler.sample_one(value)

    def test_reasoning_allowance_preserves_other_models(self):
        self.assertEqual(stage_tokens("legacy-model", "believability", 32), 32)
        self.assertIsNone(model_policy("legacy-model"))
        self.assertEqual(stage_tokens(KIMI_K31, "believability", 32), 8192)
        self.assertEqual(stage_tokens(KIMI_K31, "life", 8192), 16384)
        self.assertEqual(stage_tokens(KIMI_K31, "prose", 20000), 20000)


class EarlyIdentityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sampler = prepare_rich_sampler(2026120101, recipe=RELIGIOUS_PRACTICE_RECIPE,
            name_model="family-birthplaces", persist_joint_state=True)
        cls.row = cls.sampler.sample_one(25)

    def test_contract_and_prompt_preserve_parental_uncertainty(self):
        base = self.row["base"]
        self.assertEqual(name_model_for_base(base), "family-birthplaces")
        self.assertIn("name_family_birthplaces", generation_contract(name_model=name_model_for_base(base)))
        self.assertEqual(base_context(base)["parent_birth_countries"], base["parent_birth_countries"])
        self.assertIn("name_family_birthplaces", self.sampler.registry)

    def test_base_replays_and_mutation_fails(self):
        from rich_name_birthplaces import FamilyBirthplaceSampler
        model = FamilyBirthplaceSampler()
        profile = {"base": self.row["base"], "selected_components": self.row["components"]["assignments"]}
        validate_row(self.row, profile, model)
        broken = copy.deepcopy(profile)
        broken["base"]["country_of_birth"] = "tampered"
        with self.assertRaises(ValueError):
            validate_row(self.row, broken, model)

    def test_undeclared_identity_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_row(self.row, {"base": self.row["base"]}, None)


if __name__ == "__main__":
    unittest.main()
