"""Dependency, support, replay, and pipeline integrity acceptance checks."""
import copy
import json
import math
import random
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from grounded_population import PopulationSampler
from rich_name_dependencies import (DependentNameSampler, INPUTS, KEY, VERSION,
                                    couple, lock_country, reconstruct, validate_row)
from rich_pipeline import sample_rich, RELIGIOUS_PRACTICE_RECIPE, generation_contract, source_code_hashes, base_context
from rich_run_inputs import freeze_hashes


def without_base_fingerprint(value):
    # This upstream fingerprint includes the identifier. Values/draws must stay
    # identical; the new full-base fingerprint must change and replay correctly.
    if isinstance(value, dict):
        return {k: without_base_fingerprint(v) for k, v in value.items() if k != "fixed_record_sha256"}
    if isinstance(value, list):
        return [without_base_fingerprint(v) for v in value]
    return value


class DependentNameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = DependentNameSampler()
        cls.population = PopulationSampler()
        cls.base = cls.population.sample_one(20261130181, 0)
        cls.rows, cls.registry = sample_rich(12, 20261130181, recipe=RELIGIOUS_PRACTICE_RECIPE)

    def context(self, sex="1", year=1990):
        return {**self.base, "registered_sex_code": sex, "birth_year": year,
                "background": "inrikes född med två inrikes födda föräldrar"}

    def ratio(self, first, last, base):
        p = self.model.probability(first, last, base)
        independent = self.model.probability(first, last, base, independent=True)
        self.assertGreater(independent, 0)
        self.assertGreater(p, 0)
        return p / independent

    def test_heldout_cross_family_pairs_are_downweighted_across_cohorts(self):
        for sex, first in [("1", "Muhammed"), ("1", "Mahmoud"), ("1", "Piotr"), ("2", "Fatima")]:
            for year in (1930, 1950, 1970, 1990, 2010, 2025):
                with self.subTest(first=first, year=year):
                    self.assertLess(self.ratio(first, "Nguyen", self.context(sex, year)), .1)

    def test_shared_traditions_and_mixed_swedish_names_remain_possible(self):
        for last in ("Hassan", "Khan", "Yilmaz"):
            self.assertGreater(self.ratio("Muhammed", last, self.context()), 1)
        self.assertGreater(self.ratio("Erik", "Nguyen", self.context()), .2)
        self.assertGreater(self.ratio("Muhammed", "Andersson", self.context()), .1)
        self.assertGreater(self.ratio("Maria", "Nguyen", self.context("2")), 0)
        self.assertEqual(self.model.family("G", "Kim"), "INT")

    def test_joint_preserves_context_marginals_for_all_source_groups(self):
        for sex in ("1", "2"):
            for year in (1920, 1950, 1980, 2000, 2025):
                for country in (None, "Irak", "Vietnam", "Finland", "Somalia", "Unknown country"):
                    f = self.model.fitted(sex, year, country)
                    for i, mass in enumerate(f["given_marginal"]):
                        self.assertAlmostEqual(sum(f["joint"][i]), mass, places=9)
                    for j, mass in enumerate(f["surname_marginal"]):
                        self.assertAlmostEqual(sum(row[j] for row in f["joint"]), mass, places=9)
                    self.assertTrue(all(v > 0 for row in f["joint"] for v in row))

    def test_soft_birthplace_prior_does_not_exclude_other_families(self):
        for country, family in (("Vietnam", "EAS"), ("Irak", "AR"), ("Somalia", "HOA")):
            f = self.model.fitted("1", 1990, country)
            national = self.model.fitted("1", 1990, None)
            i = f["surname_groups"].index(family)
            self.assertGreater(f["surname_marginal"][i], national["surname_marginal"][i])
            self.assertTrue(all(v > 0 for v in f["surname_marginal"]))
        self.assertEqual(self.model.fitted("1", 1990, "Unknown country")["country_status"], "no_country_prior_available")

    def test_full_source_support_and_unclassified_names_are_retained(self):
        for sex in ("1", "2"):
            for year in (1925, 2025):
                names = {n for table in self.model.given_tables(sex, year).values() for n in table.weights}
                self.assertEqual(names, set(self.model.stock[sex]))
        self.assertEqual(sum(len(t.weights) for t in self.model.surname_tables.values()), len(self.model.surnames))
        self.assertGreater(self.model.surname_tables["UNKNOWN"].total, 0)
        self.assertEqual(self.model.family("S", "Nguyễn"), "UNKNOWN")  # no unobserved spelling invented

    def test_pairing_receipts_replay_and_do_not_infer_faith_or_history(self):
        a = self.model.sample(self.base, 8)
        b = self.model.sample({**self.base, "gender_identity": "nonbinary", "personal_religious_affiliation": "Muslim"}, 8)
        self.assertEqual(a, b)
        self.assertEqual(a, self.model.sample(self.base, 8))
        self.assertEqual(a["receipt"]["family_naming_background"]["specific_history"], "unestablished")
        self.assertEqual(a["receipt"]["pair_evidence"], "no_measured_pair_counts; conditional_family_fallback")
        probability = math.prod(d["selection_probability"] for d in a["receipt"]["draws"].values())
        self.assertAlmostEqual(probability, a["receipt"]["pair_probability"], places=15)

    def test_apply_changes_only_identifiers_and_provenance(self):
        before = copy.deepcopy(self.base)
        after = self.model.apply(before, 42)
        self.assertEqual(before, self.base)
        for key in before.keys() - {"name", "first_name", "last_name", "grounded_dossier"}:
            self.assertEqual(before[key], after[key])
        self.assertTrue(all(f["text"].startswith(after["name"]) for f in after["grounded_dossier"]["facts"]))
        self.assertIn("family", " ".join(after["naming_receipt"]["limitations"]))

    def test_sampler_matches_joint_probabilities(self):
        # This checks the actual draw implementation, not just IPF algebra.
        b = self.context()
        observed = Counter()
        n = 12000
        for i in range(n):
            result = self.model.sample({**b, "uuid": str(i)}, 20261130)
            f = result["receipt"]["family_naming_background"]
            observed[f["given_name_family"], f["surname_family"]] += 1
        fit = self.model.fitted("1", 1990, None)
        for i, g in enumerate(fit["given_groups"]):
            for j, s in enumerate(fit["surname_groups"]):
                expected = fit["joint"][i][j] * n
                self.assertLessEqual(abs(observed[g, s] - expected), 6 * math.sqrt(expected + 1) + 2)

    def test_pipeline_default_prefix_and_legacy_control(self):
        before, _ = sample_rich(12, 20261130181, recipe=RELIGIOUS_PRACTICE_RECIPE, name_model="independent")
        prefix, _ = sample_rich(2, 20261130181, recipe=RELIGIOUS_PRACTICE_RECIPE)
        self.assertEqual(prefix, self.rows[:2])
        for old, new in zip(before, self.rows):
            self.assertEqual(old["id"], new["id"])
            old_components = copy.deepcopy(old["components"])
            lock_country(old_components["assignments"])
            self.assertEqual(without_base_fingerprint(old_components), without_base_fingerprint(new["components"]))
            for key in old["base"].keys() - {"name", "first_name", "last_name", "grounded_dossier"}:
                self.assertEqual(old["base"][key], new["base"][key])
            self.assertIn("name_note", base_context(new["base"]))
            validate_row(new, {"base": new["base"], "selected_components": new["components"]["assignments"]}, self.model)

    def test_names_precede_persisted_history_state_and_coexist_with_migration(self):
        rows, _ = sample_rich(4, 20261129104, recipe=RELIGIOUS_PRACTICE_RECIPE,
                             persist_joint_state=True, migration_scenario="reference")
        from rich_migration_integration import validate_row as validate_migration, carry_to_profile
        from rich_households import HouseholdSampler
        households = HouseholdSampler(migration_scenario="reference")
        for row in rows:
            profile = {"base": row["base"], "initial_components": row["components"]["assignments"],
                       "selected_components": row["components"]["assignments"]}
            carry_to_profile(row, profile)
            validate_row(row, profile, self.model)
            validate_migration(row, profile, households)

    def test_receipt_and_source_tampering_fail_closed(self):
        r = copy.deepcopy(self.rows[0]);r["base"]["naming_receipt"]["pair_probability"] *= 2
        with self.assertRaisesRegex(ValueError, "reconstruction"):
            validate_row(r, {"base": r["base"]}, self.model)
        r = copy.deepcopy(self.rows[0]);r["base"]["naming_receipt"]["previous_identifier"]["name"] = "tampered"
        with self.assertRaisesRegex(ValueError, "reconstruction"):
            validate_row(r, {"base": r["base"]}, self.model)
        with tempfile.TemporaryDirectory() as tmp:
            freeze_hashes(self.model.root, Path(tmp)/"source_inputs", self.model.input_hashes)
            manifest = {"name_model": "dependent", "generation_contract": {KEY: VERSION},
                        "source_input_hashes": self.model.input_hashes, "source_code_hashes": source_code_hashes()}
            restored = reconstruct(tmp, manifest, self.registry)
            self.assertEqual(restored.sample(self.base, 4), self.model.sample(self.base, 4))
            path = Path(tmp)/"source_inputs"/INPUTS[1]
            path.write_bytes(path.read_bytes() + b"\n")
            with self.assertRaises(ValueError):
                reconstruct(tmp, manifest, self.registry)

    def test_invalid_inputs_and_unsupported_empirical_claims_fail_closed(self):
        with self.assertRaises(ValueError):
            couple([1], [1], [[0]])
        with self.assertRaises(ValueError):
            couple([1, 2], [1, 2], [[100, 1], [1, 100]], max_iterations=1, tolerance=1e-30)
        with self.assertRaises(ValueError):
            self.model.sample({**self.base, "registered_sex_code": ""}, 1)
        with self.assertRaises(ValueError):
            sample_rich(0, 1, name_model="typo")
        self.assertEqual(generation_contract(name_model="dependent")[KEY], VERSION)
        self.assertNotIn(KEY, generation_contract())


if __name__ == "__main__":
    unittest.main()
