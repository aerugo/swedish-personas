"""HBSC evidence boundaries and isolated sampling, rather than prose judgments."""
import copy
import hashlib
import json
import math
import random
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rich_child_health import (ChildHealthSampler, child_health_rng, COMPONENT_ID,
    SOURCE_ID, EVIDENCE, STATES, VALUE_LABELS, PERIOD, SOURCE_YEAR, SOURCE_WAVE)


class CountingRng:
    def __init__(self, value):
        self.value, self.calls = value, 0

    def random(self):
        self.calls += 1
        return self.value


class ChildHealthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sampler = ChildHealthSampler()

    def test_six_primary_rates_and_complements_have_exact_age_category_boundaries(self):
        # Published rounded percentages, independently written from the source
        # paragraph; the poorer group is the derived grouped complement.
        rates = {(11, "1"): 96, (11, "2"): 96, (13, "1"): 92,
                 (13, "2"): 84, (15, "1"): 93, (15, "2"): 85}
        self.assertEqual(len(self.sampler._cells), 6)
        for (age, sex), percent in rates.items():
            with self.subTest(age=age, sex=sex):
                base = {"age": age, "registered_sex_code": sex}
                below, at = CountingRng(percent / 100 - 1e-8), CountingRng(percent / 100)
                good = self.sampler.sample(base, below)["assignments"][0]
                poor = self.sampler.sample(base, at)["assignments"][0]
                self.assertEqual((good["value"], poor["value"]), STATES)
                self.assertEqual(good["distribution"]["raw_percent"],
                                 {STATES[0]: percent, STATES[1]: 100 - percent})
                self.assertEqual(good["value_sv"], VALUE_LABELS[STATES[0]])
                self.assertEqual(poor["value_sv"], VALUE_LABELS[STATES[1]])
                self.assertEqual((below.calls, at.calls), (1, 1))

    def test_all_other_ages_and_invalid_registered_codes_stay_unavailable_without_draw(self):
        bases = [{"age": age, "registered_sex_code": "1"}
                 for age in [None, True, "11", 11.0, -1, 0, 4, 10, 12, 14, 16, 26, 90]]
        bases += [{"age": 11, "registered_sex_code": sex, "sex": "Man", "name": "Leo"}
                  for sex in [None, True, 1, 2, "male", "Man", "3", ""]]
        for base in bases:
            with self.subTest(base=base):
                rng = CountingRng(0)
                result = self.sampler.sample(base, rng)
                self.assertEqual(result["assignments"], [])
                self.assertEqual(result["unavailable"][0]["id"], COMPONENT_ID)
                self.assertEqual(result["receipt"]["status"], "unavailable")
                self.assertEqual(rng.calls, 0)

    def test_category_crosswalk_does_not_remap_identity_or_infer_from_names(self):
        for sex, compatible, other in [("1", "man", "woman"), ("2", "woman", "man")]:
            base = {"age": 13, "registered_sex_code": sex, "name": "Name unrelated to register sex",
                    "gender_identity": None, "origin": "not used", "religion": "not used"}
            for value in [other, "nonbinary", "declines_categorisation", "uncertain", None, {}, ""]:
                assignments = [{"id": "gender_identity_self_description", "value": value}]
                before = copy.deepcopy(assignments)
                rng = CountingRng(0)
                result = self.sampler.sample(base, rng, assignments)
                self.assertEqual(result["assignments"], [])
                self.assertIn("unavailable rather than remapped", result["unavailable"][0]["reason"])
                self.assertEqual(assignments, before)
                self.assertEqual(rng.calls, 0)
            assignments = [{"id": "gender_identity_self_description", "value": compatible}]
            result = self.sampler.sample(base, CountingRng(0), assignments)
            self.assertEqual(result["receipt"]["conditioning"]["self_description_check"], "compatible_assigned_description")
            self.assertEqual(result["receipt"]["conditioning"]["source_sex_category"], "pojkar" if sex == "1" else "flickor")
            base["gender_identity"] = other
            self.assertFalse(self.sampler.sample(base, CountingRng(0))["assignments"])

    def test_missing_invalid_or_inconsistent_cells_never_become_zero_health_probability(self):
        for value in [None, True, -1, 101, float("nan"), float("inf"), "96"]:
            evidence = copy.deepcopy(self.sampler.evidence)
            evidence["cells"][0]["good_or_very_good_percent"] = value
            sampler = ChildHealthSampler(evidence=evidence)
            rng = CountingRng(0)
            result = sampler.sample({"age": 11, "registered_sex_code": "1"}, rng)
            self.assertEqual(result["assignments"], [])
            self.assertIn("not zero-imputed", result["unavailable"][0]["reason"])
            self.assertEqual(rng.calls, 0)
        evidence = copy.deepcopy(self.sampler.evidence)
        evidence["cells"] = evidence["cells"][1:]
        result = ChildHealthSampler(evidence=evidence).sample({"age": 11, "registered_sex_code": "1"}, CountingRng(0))
        self.assertIn("Missing", result["unavailable"][0]["reason"])
        evidence = copy.deepcopy(self.sampler.evidence)
        evidence["cells"][0]["fairly_poor_or_poor_percent_derived"] = 5
        result = ChildHealthSampler(evidence=evidence).sample({"age": 11, "registered_sex_code": "1"}, CountingRng(0))
        self.assertIn("complement disagrees", result["unavailable"][0]["reason"])

    def test_source_hashes_quotes_and_candidate_are_bound(self):
        candidate = "research/rich_personas/health_crime/child_health_candidate_2026-11-29.json"
        self.assertEqual(hashlib.sha256((ROOT / candidate).read_bytes()).hexdigest(),
                         "d60e2ae77ede7a27ac11bab5fbe546860010db895ad6bd32eb40965e0714ed8f")
        for relative, digest in self.sampler.input_hashes.items():
            self.assertEqual(hashlib.sha256((ROOT / relative).read_bytes()).hexdigest(), digest)
        evidence = copy.deepcopy(self.sampler.evidence)
        evidence["evidence_index"][0]["quote"] = "An invented question"
        with self.assertRaisesRegex(ValueError, "quote mismatch"):
            ChildHealthSampler(evidence=evidence)
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            for relative in [EVIDENCE, *[s["path"] for s in self.sampler.evidence["input_sources"]]]:
                (temp / relative).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, temp / relative)
            raw = temp / self.sampler.evidence["source"]["cached_file"]
            raw.write_bytes(raw.read_bytes() + b" altered")
            with self.assertRaisesRegex(ValueError, "source hash mismatch"):
                ChildHealthSampler(root=temp)

    def test_measurement_metadata_preserves_wave_transport_and_substantive_groups(self):
        for draw in [0, .999]:
            a = self.sampler.sample({"age": 15, "registered_sex_code": "2"}, CountingRng(draw))["assignments"][0]
            self.assertEqual(a["origin"], "model_prior_assignment")
            self.assertEqual((a["reference_year"], a["source_wave"], a["reference_period"]),
                             (SOURCE_YEAR, SOURCE_WAVE, PERIOD))
            self.assertEqual(a["target_population_year"], 2025)
            self.assertEqual(a["source_ids"], [SOURCE_ID])
            self.assertIsNone(a["distribution"]["item_denominator"])
            self.assertIsNone(a["distribution"]["confidence_intervals"])
            self.assertIn("Båda grupperna", a["narrative_policy"])
            self.assertNotIn("någorlunda", a["value_sv"])
            self.assertNotIn("no_condition", a["distribution"]["states"])
        metadata = self.sampler.registry_metadata()
        self.assertNotIn("fhm_health_report_2024", metadata["source_ids"])
        self.assertEqual(self.sampler.sources[SOURCE_ID]["publication_source_id"], "fhm_health_report_2024")
        self.assertEqual(metadata["components"][0]["eligible_population"], {"exact_ages": [11, 13, 15]})

    def test_enrich_is_nonmutating_fully_idempotent_and_preserves_existing_observation(self):
        base = {"age": 11, "registered_sex_code": "1"}
        components = {"assignments": [{"id": "something_else", "value": "untouched"}],
                      "assumptions": ["upstream assumption"], "unavailable": [], "upstream_receipt": {"draw": .12}}
        original = copy.deepcopy(components)
        enriched = self.sampler.enrich(components, base, child_health_rng(42, "child"))
        self.assertEqual(components, original)
        self.assertEqual(enriched["assignments"][0], original["assignments"][0])
        self.assertEqual(enriched["upstream_receipt"], original["upstream_receipt"])
        rng = CountingRng(.999)
        self.assertEqual(self.sampler.enrich(enriched, base, rng), enriched)
        self.assertEqual(rng.calls, 0)
        existing = {"assignments": [{"id": COMPONENT_ID, "value": STATES[1],
                                     "source_ids": ["an_earlier_observation"], "draw": .98}]}
        result = self.sampler.enrich(existing, base, rng)
        self.assertEqual(result["assignments"], existing["assignments"])
        self.assertEqual(result["child_health_receipt"]["status"], "preserved_existing_assignment")
        self.assertEqual(rng.calls, 0)
        unsupported = self.sampler.enrich(components, {"age": 12, "registered_sex_code": "1"}, rng)
        self.assertEqual(self.sampler.enrich(unsupported, {"age": 12, "registered_sex_code": "1"}, rng), unsupported)

    def test_dedicated_seed_does_not_consume_upstream_rng_and_is_order_independent(self):
        upstream = random.Random(67)
        before = upstream.getstate()
        global_before = random.getstate()
        base = {"age": 13, "registered_sex_code": "2"}
        people = ["person-a", "person-b", "person-c"]
        forward = {p: self.sampler.sample(base, child_health_rng(51, p)) for p in people}
        reverse = {p: self.sampler.sample(base, child_health_rng(51, p)) for p in reversed(people)}
        self.assertEqual(forward, reverse)
        self.assertEqual(upstream.getstate(), before)
        self.assertEqual(random.getstate(), global_before)
        self.assertEqual(len({r["receipt"]["draw"] for r in forward.values()}), 3)
        self.assertNotEqual(child_health_rng(51, "person-a").random(), child_health_rng(52, "person-a").random())
        for seed, person in [(True, "x"), (None, "x"), (1, ""), (1, None)]:
            with self.assertRaises(ValueError):
                child_health_rng(seed, person)

    def test_invalid_rng_fails_without_emitting_a_health_assignment(self):
        for value in [-.1, 1, True, None, "0", float("nan"), float("inf")]:
            with self.assertRaisesRegex(ValueError, "RNG"):
                self.sampler.sample({"age": 11, "registered_sex_code": "1"}, CountingRng(value))

    def test_duplicate_or_misframed_evidence_is_rejected_before_sampling(self):
        evidence = copy.deepcopy(self.sampler.evidence)
        evidence["cells"].append(copy.deepcopy(evidence["cells"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            ChildHealthSampler(evidence=evidence)
        evidence = copy.deepcopy(self.sampler.evidence)
        evidence["cells"][0]["age"] = 12
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            ChildHealthSampler(evidence=evidence)
        evidence = copy.deepcopy(self.sampler.evidence)
        evidence["measurement"]["original_response_categories_sv"][2] = "Någorlunda"
        with self.assertRaisesRegex(ValueError, "response categories"):
            ChildHealthSampler(evidence=evidence)

    def test_seeded_draws_calibrate_to_six_transported_targets_not_population_claims(self):
        # Equal-cell synthetic test data; this does not establish Swedish
        # population calibration or the unidentified joint with other traits.
        n = 6000
        for age, sex, poor_rate in [(11, "1", .04), (11, "2", .04), (13, "1", .08),
                                     (13, "2", .16), (15, "1", .07), (15, "2", .15)]:
            poor = 0
            for i in range(n):
                result = self.sampler.sample({"age": age, "registered_sex_code": sex},
                                             child_health_rng(20261129, f"calibration:{age}:{sex}:{i}"))
                poor += result["assignments"][0]["value"] == STATES[1]
            # A deterministic, pre-specified five-standard-error tolerance.
            tolerance = 5 * math.sqrt(poor_rate * (1 - poor_rate) / n)
            self.assertLess(abs(poor / n - poor_rate), tolerance, (age, sex, poor / n, poor_rate))


if __name__ == "__main__":
    unittest.main()
