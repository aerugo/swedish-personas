"""Name-source scope, regional weighting, fallbacks and safe base renaming."""
import copy
import hashlib
import math
import random
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rich_names import RichNameSampler, apply_name, ROOT
from name_kommun import weight_exponent
from grounded_population import PopulationSampler


def base(age=35, kommun="2580", county="25", sex="1"):
    return {"uuid": "stable-test-id", "age": age, "registered_sex_code": sex,
            "kommun_code": kommun, "county_code": county,
            "grounded_dossier": {"population_reference_year": 2025}}


class RichNameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = RichNameSampler()

    def test_sources_and_raw_data_have_real_hashes_and_explicit_model_status(self):
        metadata = self.names.registry_metadata()
        self.assertFalse(metadata["population_calibrated"])
        self.assertEqual(metadata["measured_regional_surname_groups"], 25)
        self.assertEqual(metadata["surname_stock_names"], 96205)
        for path, value in self.names.input_hashes.items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), value)
        result = self.names.sample(base(), random.Random(42))
        for assignment in result["assignments"]:
            self.assertEqual(assignment["origin"], "model_prior_assignment")
            self.assertLessEqual(set(assignment["source_ids"]), set(result["sources"]))
            self.assertGreater(assignment["sampling"]["selection_probability"], 0)
            self.assertEqual(assignment["sampling"]["probability_type"], "normalized_model_sampling_weight")

    def test_regional_surname_mixture_preserves_every_national_cached_probability(self):
        regions = {"G": "14", "S": "01", "N": "25"}
        probabilities = {region: self.names.surname_distribution(county) for region, county in regions.items()}
        total = sum(self.names.surname_counts.values())
        for distribution in probabilities.values():
            self.assertAlmostEqual(sum(distribution.values()), 1, places=11)
        for name, count in self.names.surname_counts.items():
            mixture = sum(self.names.regional.share[region] * probabilities[region][name] for region in regions)
            self.assertAlmostEqual(mixture, count / total, delta=1e-12)
        for name in self.names._surname_factors:
            national = self.names.surname_counts[name] / total
            for region in regions:
                self.assertAlmostEqual(probabilities[region][name] / national,
                                       self.names.regional.measured[name.casefold()][region], places=10)

    def test_rounded_source_rates_do_not_pretend_to_recover_unrounded_article_ratio(self):
        north = self.names.surname_distribution("25")["Marklund"]
        south = self.names.surname_distribution("14")["Marklund"]
        self.assertAlmostEqual(north / south, 21.0, places=10)  # rounded2.1/.1, article's unrounded ratio18
        self.assertNotAlmostEqual(north / south, 18.0)

    def test_unlisted_surname_lookalike_is_not_measured_by_default(self):
        self.assertNotIn("Lindström", self.names._surname_factors)
        self.assertIn("Marklund", self.names._surname_factors)
        self.assertNotIn("Andersson", self.names._surname_factors)
        # Untilted names share only a residual normalization, not a claimed local observation.
        self.assertAlmostEqual(self.names.surname_distribution("25")["Lindström"] /
                               self.names.surname_distribution("25")["Andersson"],
                               self.names.surname_counts["Lindström"] / self.names.surname_counts["Andersson"])

    def test_exact_normalized_local_weights_match_reused_v3_factor(self):
        national, _ = self.names.given_distribution(base(age=10, kommun="9999"))
        local, metadata = self.names.given_distribution(base(age=10))
        exponent = weight_exponent(2015)
        normalizer = sum(p * self.names.local.factor("1", "2580", name) ** exponent for name, p in national.items())
        for name in ("Noah", "William", "Mohamed"):
            if name in national:
                expected = national[name] * self.names.local.factor("1", "2580", name) ** exponent / normalizer
                self.assertAlmostEqual(local[name], expected, places=12)
        self.assertTrue(metadata["municipal_factor_applied"])
        self.assertAlmostEqual(sum(local.values()), 1)

    def test_older_cohorts_have_no_local_tilt_and_broad_name_support(self):
        north, metadata = self.names.given_distribution(base(age=70))
        south, _ = self.names.given_distribution(base(age=70, kommun="1280", county="12"))
        self.assertEqual(north, south)
        self.assertFalse(metadata["municipal_factor_applied"])
        self.assertGreater(len(north), 10000)
        self.assertIn("scb_names_mean_age_2020", metadata["source_ids"])

    def test_recent_births_and_missing_geography_are_explicit_model_fallbacks(self):
        distribution, metadata = self.names.given_distribution(base(age=0, kommun="9999", county="99"))
        self.assertFalse(metadata["municipal_factor_applied"])
        self.assertTrue(any("carried forward" in note for note in metadata["notes"]))
        self.assertGreater(len(distribution), 100)
        result = self.names.sample(base(age=0, kommun="9999", county="99"), random.Random(1))
        self.assertEqual(result["assignments"][1]["sampling"]["basis"], "national_stock_fallback")
        with patch("rich_names.KommunNames", side_effect=FileNotFoundError(2, "missing", "missing-local.csv")), \
             patch("rich_names.SurnameTilt", side_effect=FileNotFoundError(2, "missing", "missing-regional.csv")):
            fallback = RichNameSampler()
        sampled = fallback.sample(base(), random.Random(1))
        self.assertEqual(sampled["receipt"]["missing_inputs"], ["missing-local.csv", "missing-regional.csv"])
        self.assertFalse(sampled["assignments"][0]["sampling"]["municipal_factor_applied"])
        self.assertIsNone(sampled["assignments"][1]["sampling"]["landsdel"])

    def test_name_does_not_condition_on_identity_faith_or_origin_and_uses_two_draws(self):
        a = base()
        b = {**a, "country_of_birth": "Irak", "name_heritage": "AR", "gender_identity": "icke-binär",
             "personal_religious_affiliation": "Muslim", "name": "A different existing name"}
        first_rng, second_rng = random.Random(11), random.Random(11)
        first, second = self.names.sample(a, first_rng), self.names.sample(b, second_rng)
        self.assertEqual(first, second)
        third_rng = random.Random(11)
        third_rng.random(); third_rng.random()
        self.assertEqual(first_rng.random(), third_rng.random())
        self.assertEqual(a, base())

    def test_invalid_sex_cannot_be_guessed_from_name_or_gender_identity(self):
        row = base(sex="")
        row.update(name="Anna", gender_identity="woman")
        with self.assertRaisesRegex(ValueError, "do not infer"):
            self.names.sample(row, random.Random(1))

    def test_safe_rename_updates_actual_base_identifiers_only_and_keeps_old_evidence(self):
        original = PopulationSampler().sample_one(20261128, 1)
        frozen = copy.deepcopy(original)
        naming = self.names.sample(original, random.Random(123))
        renamed = apply_name(original, naming)
        self.assertEqual(original, frozen)
        for key, value in original.items():
            if key not in {"name", "first_name", "last_name", "grounded_dossier"}:
                self.assertEqual(renamed[key], value)
        self.assertEqual(renamed["grounded_dossier"]["identity"]["name"], naming["name"])
        self.assertEqual(len(renamed["naming_receipt"]["previous_assignments"]), 2)
        old_nonname = [a for a in original["grounded_dossier"]["assignments"] if not a["attribute"].startswith("fictional_")]
        new_nonname = [a for a in renamed["grounded_dossier"]["assignments"] if not a["attribute"].startswith("fictional_")]
        self.assertEqual(old_nonname, new_nonname)
        for old, new in zip(original["grounded_dossier"]["facts"], renamed["grounded_dossier"]["facts"]):
            self.assertEqual(old["provenance"], new["provenance"])
            self.assertTrue(new["text"].startswith(naming["name"]))

    def test_names_ending_s_have_distinct_subject_and_possessive_renaming(self):
        row = {**base(), "name": "Anders Ross", "first_name": "Anders", "last_name": "Ross"}
        row["grounded_dossier"].update(facts=[
            {"text": "Anders Ross är 35 år.", "provenance": {"attribute": "demographic_joint"}},
            {"text": "Anders Ross högsta avslutade utbildningsnivå är gymnasial.", "provenance": {"attribute": "education"}},
        ])
        naming = self.names.sample(row, random.Random(12))
        naming.update(name="Erik Lind", first_name="Erik", last_name="Lind")
        naming["assignments"][0]["value"] = "Erik"
        naming["assignments"][1]["value"] = "Lind"
        renamed = apply_name(row, naming)
        self.assertEqual(renamed["grounded_dossier"]["facts"][0]["text"], "Erik Lind är 35 år.")
        self.assertTrue(renamed["grounded_dossier"]["facts"][1]["text"].startswith("Erik Linds högsta"))
        with self.assertRaisesRegex(ValueError, "before life/prose"):
            apply_name({**row, "texts": {}}, naming)
        naming["name"] = "A conflicting name"
        with self.assertRaisesRegex(ValueError, "fields disagree"):
            apply_name(row, naming)


if __name__ == "__main__":
    unittest.main()
