"""Housing source units, complete cells, band boundaries and isolated draws."""
import copy
import hashlib
import json
import math
import random
import shutil
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rich_housing import (HousingSampler, AGE_BANDS, COUNTIES, STATES, COMPONENT_ID,
                          SOURCE_ID, RAW, age_band)
from rich_households import HouseholdSampler


class FixedRng:
    def __init__(self, value):
        self.value, self.calls = value, 0

    def random(self):
        self.calls += 1
        return self.value


class HousingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sampler = HousingSampler()
        cls.base = {"county_code": "12", "registered_sex_code": "2", "age": 41,
                    "uuid": "housing-test", "sex": "Kvinna", "marital_status": "ogift"}

    def modified_cache(self, edit):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        dest = root / RAW
        dest.mkdir(parents=True)
        for suffix in ("data", "metadata", "query"):
            name = f"scb_housing_persons_{suffix}.json"
            shutil.copyfile(ROOT / RAW / name, dest / name)
        path = dest / "scb_housing_persons_data.json"
        data = json.loads(path.read_text())
        edit(data)
        path.write_text(json.dumps(data, ensure_ascii=False))
        return root

    @staticmethod
    def replace_cell(data, value, state="SMAG"):
        coords = {"Region": "12", "Boendeform": state, "Kon": "2", "Alder": "40-49",
                  "ContentsCode": "HE0111AA", "Tid": "2025"}
        offset = 0
        for dimension, size in zip(data["id"], data["size"]):
            offset = offset * size + data["dimension"][dimension]["category"]["index"][coords[dimension]]
        data["value"][offset] = value

    def test_all_504_real_slices_have_complete_eight_state_denominators(self):
        audit = self.sampler.audit_slices()
        self.assertEqual((audit["slice_count"], audit["state_cell_count"]), (504, 4032))
        self.assertEqual(audit["missing_cells"], 0)
        self.assertEqual(audit["positive_denominators"], 504)
        self.assertEqual(audit["nonzero_total_discrepancies"], 466)
        self.assertEqual((audit["minimum_total_discrepancy"], audit["maximum_total_discrepancy"]), (-14, 13))
        self.assertEqual(len({tuple(s["coordinates"].items()) for s in audit["slices"]}), 504)
        for cell in audit["slices"]:
            self.assertEqual([v["value"] for v in cell["state_counts"]], list(STATES))
            self.assertGreater(cell["denominator"], 0)
            self.assertEqual(sum(v["count"] for v in cell["state_counts"]), cell["denominator"])
            self.assertEqual(cell["sum_minus_published_total"], cell["denominator"] - cell["published_total"])

    def test_actual_skane_slice_uses_person_counts_not_published_total_or_households(self):
        result = self.sampler.sample(self.base, FixedRng(0))
        a = result["assignments"][0]
        expected = [45133, 3393, 2078, 12469, 23548, 433, 873, 2108]
        self.assertEqual([c["count"] for c in a["distribution"]["state_counts"]], expected)
        self.assertEqual(a["distribution"]["denominator"], 90035)
        self.assertEqual(a["distribution"]["published_total"], 90037)
        self.assertEqual(a["distribution"]["sum_minus_published_total"], -2)
        self.assertAlmostEqual(a["distribution"]["selected_probability"], 45133 / 90035)
        self.assertEqual(a["unit"], "person")
        self.assertEqual(a["origin"], "empirical_assignment")
        self.assertEqual(a["id"], COMPONENT_ID)
        self.assertEqual(a["conditioning"], {"county_code": "12", "age_band": "40-49", "registered_sex": "2"})
        self.assertEqual(a["source_cell"], {"Region": "12", "Kon": "2", "Alder": "40-49",
                                         "ContentsCode": "HE0111AA", "Tid": "2025", "Boendeform": "SMAG"})

    def test_unknown_special_and_other_are_independent_reachable_states(self):
        counts = [45133, 3393, 2078, 12469, 23548, 433, 873, 2108]
        cumulative = 0
        for state, count in zip(STATES, counts):
            rng = FixedRng((cumulative + count / 2) / sum(counts))
            result = self.sampler.sample(self.base, rng)
            a = result["assignments"][0]
            self.assertEqual(a["value"], state)
            self.assertEqual(rng.calls, 1)
            self.assertEqual(result["unavailable"], [])
            cumulative += count
        self.assertEqual(self.sampler.value_labels["ÖVRIGT"], "uppgift saknas")
        self.assertEqual(self.sampler.value_labels["OB"], "övrigt boende")
        self.assertEqual(self.sampler.value_labels["SPBO"], "specialbostad")
        notes = " ".join(self.sampler.sample(self.base, FixedRng(.999))["assignments"][0]["notes"])
        self.assertIn("not the resident's personal ownership", notes)
        self.assertIn("Unknown does not establish homelessness", notes)
        self.assertIn("special housing does not establish student status, retirement or diagnosis", notes)

    def test_disjoint_age_boundaries_and_open_oldest_band(self):
        cases = {0:"-5", 5:"-5", 6:"6-12", 12:"6-12", 13:"13-19", 19:"13-19",
                 20:"20-24", 24:"20-24", 25:"25-29", 29:"25-29", 30:"30-39", 39:"30-39",
                 40:"40-49", 49:"40-49", 50:"50-59", 59:"50-59", 60:"060-64", 64:"060-64",
                 65:"065-69", 69:"065-69", 70:"70-79", 79:"70-79", 80:"80+", 100:"80+", 110:"80+"}
        for age, expected in cases.items():
            self.assertEqual(age_band(age), expected)
            a = self.sampler.sample({**self.base, "age": age}, FixedRng(.5))["assignments"][0]
            self.assertEqual(a["conditioning"]["age_band"], expected)
        for age in range(121):
            self.assertEqual(sum(age >= low and (high is None or age <= high) for _, low, high in AGE_BANDS), 1)

    def test_all_county_sex_band_inputs_are_sampleable_without_aggregates(self):
        for county in COUNTIES:
            for sex in ("1", "2"):
                for code, low, _ in AGE_BANDS:
                    a = self.sampler.sample({"county_code":county, "registered_sex_code":sex, "age":low}, FixedRng(.99))["assignments"][0]
                    self.assertEqual(a["conditioning"]["age_band"], code)
                    self.assertEqual(a["conditioning"]["county_code"], county)
                    self.assertEqual(a["conditioning"]["registered_sex"], sex)
                    self.assertNotIn("TOT", a["distribution"]["states"])

    def test_unsupported_inputs_remain_unavailable_without_consuming_rng(self):
        changes = [{"county_code": value} for value in (None, "00", "1287", "02", 12)]
        changes += [{"registered_sex_code": value} for value in (None, "4", "nonbinary", 1, True)]
        changes += [{"age": value} for value in (None, -1, 41.0, "41", True)]
        for change in changes:
            rng = FixedRng(.5)
            result = self.sampler.sample({**self.base, **change}, rng)
            self.assertEqual(result["assignments"], [])
            self.assertEqual(result["unavailable"][0]["id"], COMPONENT_ID)
            self.assertTrue(result["unavailable"][0]["reason"])
            self.assertEqual(rng.calls, 0)
            self.assertEqual(result["receipt"]["rng_draws"], 0)

    def test_bad_source_cells_are_rejected_before_sampling_not_dropped(self):
        for value in (None, -1, True, float("nan"), .5):
            with self.subTest(value=value):
                root = self.modified_cache(lambda data: self.replace_cell(data, value))
                with self.assertRaisesRegex(ValueError, "source cell"):
                    HousingSampler(root)
        root = self.modified_cache(lambda data: self.replace_cell(data, None, "ÖVRIGT"))
        with self.assertRaisesRegex(ValueError, "source cell"):
            HousingSampler(root)
        root = self.modified_cache(lambda data: self.replace_cell(data, None, "TOT"))
        with self.assertRaisesRegex(ValueError, "source cell"):
            HousingSampler(root)

    def test_zero_counts_stay_in_distribution_and_zero_denominator_fails(self):
        root = self.modified_cache(lambda data: self.replace_cell(data, 0, "SMAG"))
        sampler = HousingSampler(root)
        a = sampler.sample(self.base, FixedRng(0))["assignments"][0]
        self.assertEqual(a["value"], "SMBO")
        self.assertEqual(a["distribution"]["state_counts"][0], {"value":"SMAG", "count":0})
        def zero_all(data):
            for state in STATES:
                self.replace_cell(data, 0, state)
        root = self.modified_cache(zero_all)
        with self.assertRaisesRegex(ValueError, "no positive state counts"):
            HousingSampler(root)

    def test_draw_weights_match_counts_on_a_deterministic_uniform_grid(self):
        observed = Counter(self.sampler.sample(self.base, FixedRng((i + .5) / 10000))["assignments"][0]["value"]
                           for i in range(10000))
        expected = dict(zip(STATES, [45133, 3393, 2078, 12469, 23548, 433, 873, 2108]))
        for state, count in expected.items():
            self.assertLessEqual(abs(observed[state] - 10000 * count / 90035), 1.01)

    def test_source_hashes_and_return_values_remain_bound_and_isolated(self):
        for path, expected in self.sampler.input_hashes.items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), expected)
        self.assertEqual(len(self.sampler.input_hashes), 3)
        self.assertEqual(self.sampler.sources[SOURCE_ID]["unit"], "person")
        base = copy.deepcopy(self.base)
        first = self.sampler.sample(base, random.Random(421))
        preserved = copy.deepcopy(first)
        first["assignments"][0]["distribution"]["state_counts"][0]["count"] = -99
        first["assignments"][0]["value_labels"]["SMAG"] = "personally owns home"
        self.assertEqual(self.sampler.sample(base, random.Random(421)), preserved)
        self.assertEqual(base, self.base)
        metadata = self.sampler.registry_metadata()
        metadata["value_labels"]["OB"] = "homeless"
        self.assertEqual(self.sampler.registry_metadata()["value_labels"]["OB"], "övrigt boende")

    def test_independent_housing_draw_cannot_advance_existing_household_rng(self):
        household = HouseholdSampler()
        existing_rng = random.Random("existing-household-stream")
        control_rng = random.Random("existing-household-stream")
        state = existing_rng.getstate()
        self.sampler.sample(self.base, random.Random("separate-housing-stream"))
        self.assertEqual(existing_rng.getstate(), state)
        self.assertEqual(household.sample(self.base, existing_rng), household.sample(self.base, control_rng))

    def test_rng_rejects_invalid_values_and_accepts_upper_endpoint_neighbour(self):
        for value in (True, None, -0.01, 1, float("nan"), float("inf")):
            with self.assertRaisesRegex(ValueError, "RNG"):
                self.sampler.sample(self.base, FixedRng(value))
        a = self.sampler.sample(self.base, FixedRng(math.nextafter(1, 0)))["assignments"][0]
        self.assertEqual(a["value"], "ÖVRIGT")


if __name__ == "__main__":
    unittest.main()
