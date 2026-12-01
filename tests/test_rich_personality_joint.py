import copy
import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research/rich_personas/personality"))
from audit_education_crosswalk import audit
from fit_common_education import CELLS, FEATURES, design, fit, mse
import rich_personality as broad
from rich_personality_joint import (JointPersonalitySampler, calibrate_cell,
    parameter_draw, FIT, FIT_SHA, read_frozen)


class JointPersonalityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fit = read_frozen(FIT, FIT_SHA)
        cls.weights = {"3:2": {"0:1": 30, "1:2": 10, "2:3": 7, "2:4": 1}}
        cls.sampler = JointPersonalitySampler(cls.weights, strength=1, target_scope="test mixture only")
        cls.base = {"uuid": "joint-test", "age": 38, "sex": "Kvinna", "occupation_code": "4117",
                    "employment_status": "anställd", "grounded_dossier": {"assignments": [{"attribute": "education", "value": "5"}]}}

    def test_official_education_keys_agree_at_the_shared_resolution(self):
        result = audit()
        self.assertEqual(len(result["rows"]), 47)
        by_code = {r["sun_code"]: r for r in result["rows"]}
        self.assertEqual(by_code["327"]["common_group"], 0)
        self.assertEqual(by_code["413"]["common_group"], 1)
        self.assertEqual(by_code["535"]["isced97"], "5A")  # ISCED2011 would be 5, not 6.
        self.assertEqual(by_code["640"]["common_group"], 2)

    def test_common_education_estimator_recovers_weighted_multivariate_signal(self):
        rng = random.Random(8592)
        expected = [[rng.uniform(-.5, .5) for _ in range(5)] for _ in FEATURES]
        rows = []
        for cell in CELLS:
            for e in range(3):
                for o in range(1, 5):
                    x = design(cell, e, o)
                    y = [sum(x[i] * expected[i][t] for i in range(len(x))) for t in range(5)]
                    rows.append({"x": x, "y": y, "weights": [rng.uniform(.5, 5)]})
        actual = fit(rows)
        self.assertLess(max(abs(a-b) for x, y in zip(actual, expected) for a, b in zip(x, y)), 1e-8)
        self.assertLess(sum(mse(rows, actual)), 1e-15)
        self.assertGreater(sum(mse(rows, fit(rows, with_occupation=False))), .01)
        self.assertLess(sum(v*v for row in fit(rows, penalty=1)[12:] for v in row),
                        sum(v*v for row in actual[12:] for v in row))

    def test_calibration_preserves_total_mean_and_covariance_not_just_variances(self):
        c = self.sampler.cells["3:2"]
        weights = self.weights["3:2"]
        total = sum(weights.values())
        for i in range(5):
            self.assertAlmostEqual(sum(weights[k] * c["offsets"][k][i] for k in weights) / total, 0, places=12)
            for j in range(5):
                between = sum(weights[k] * c["offsets"][k][i] * c["offsets"][k][j] for k in weights) / total
                self.assertAlmostEqual(c["residual_covariance"][i][j] + between, c["target_covariance"][i][j], places=12)
        self.assertGreater(min(c["residual_covariance"][i][i] for i in range(5)), .5)

    def test_no_link_and_out_of_scope_are_exact_baseline_fallbacks(self):
        off = JointPersonalitySampler(self.weights, strength=0, target_scope="test mixture only")
        self.assertEqual(off.sample(self.base, 91), broad.sample(self.base, 91))
        cases = [{**self.base, "age": 65}, {**self.base, "employment_status": "egenföretagare"},
                 {**self.base, "occupation_code": "0002"}, {**self.base, "occupation_code": "0110"},
                 {**self.base, "grounded_dossier": {}}]
        split = next(k for k,v in self.sampler.mapping.items() if v["status"] == "ambiguous_coarse_groups")
        cases.append({**self.base, "occupation_code": split})
        for base in cases:
            self.assertIsNone(self.sampler.resolve(base)[0])
            self.assertEqual(self.sampler.sample(base, 91), broad.sample(base, 91))
        self.assertIsNone(self.sampler.sample({**self.base, "age": 15}, 91))

    def test_exact_key_controls_group_and_sampling_cannot_change_life_facts(self):
        # Medical secretaries map to ISCO group1, contrary to a SSYK-digit rule.
        before = copy.deepcopy(self.base)
        self.assertEqual(self.sampler.resolve(self.base), (("3:2", "1:1"), None))
        profile = self.sampler.sample(self.base, 67)
        self.assertEqual(profile, self.sampler.sample(self.base, 67))
        self.assertEqual(self.base, before)
        self.assertNotEqual(profile["scores"], self.sampler.sample({**self.base, "uuid": "another"}, 67)["scores"])
        self.assertIn("joint_relationship", profile)

    def test_population_uncertainty_is_shared_and_has_brr_covariance(self):
        # A known rank-one parameter covariance is an independent distributional oracle.
        synthetic = copy.deepcopy(self.fit)
        synthetic["coefficients"] = [[0.] * 5 for _ in FEATURES]
        synthetic["replicate_coefficients"] = []
        for i in range(80):
            beta = [[0.] * 5 for _ in FEATURES]
            beta[12][0], beta[12][1] = (.2, -.4) if i % 2 else (-.2, .4)
            synthetic["replicate_coefficients"].append(beta)
        values = [parameter_draw(synthetic, seed)[12] for seed in range(1500)]
        mean = sum(r[0] for r in values) / len(values)
        variance = sum((r[0]-mean)**2 for r in values) / len(values)
        self.assertLess(abs(mean), .025)
        self.assertAlmostEqual(variance, .04 / .7**2, delta=.009)
        self.assertLess(max(abs(r[1] + 2*r[0]) for r in values), 1e-12)
        one = JointPersonalitySampler(self.weights, strength=1, target_scope="test", parameter_seed=419)
        self.assertEqual(one.beta, JointPersonalitySampler(self.weights, strength=1, target_scope="test", parameter_seed=419).beta)
        before = copy.deepcopy(one.beta)
        one.sample(self.base, 1)
        one.sample({**self.base, "uuid": "two"}, 1)
        self.assertEqual(one.beta, before)

    def test_invalid_or_incompatible_calibration_fails_instead_of_hiding_attenuation(self):
        beta = [[0.] * 5 for _ in FEATURES]
        beta[12][0] = 10
        moment = {"mean": [0.] * 5, "covariance": [[float(i==j) for j in range(5)] for i in range(5)]}
        with self.assertRaises(ValueError):
            calibrate_cell(moment, {"0:1": 1, "0:2": 1}, beta, 1)
        for strength in [True, -1, 2, float("nan")]:
            with self.assertRaises(ValueError):
                calibrate_cell(moment, {"0:1": 1}, beta, strength)
        for weights in [{}, {"0:1": 0}, {"0:1": float("nan")}, {"8:1": 1}]:
            with self.assertRaises(ValueError):
                calibrate_cell(moment, weights, beta, .5)
        malformed = copy.deepcopy(self.fit)
        malformed["replicate_coefficients"][0][0][0] = float("nan")
        with self.assertRaises(ValueError):
            parameter_draw(malformed, 1)
        beta[12][0] = float("nan")
        with self.assertRaises(ValueError):
            calibrate_cell(moment, {"0:1": 1, "0:2": 1}, beta, .5)


if __name__ == "__main__":
    unittest.main()
