import copy
import json
import math
import random
import unittest
from pathlib import Path

from grounded_population import PopulationSampler
from rich_crime_history import CrimeHistorySampler, PARENT, FRAUD
from rich_personality import TRAITS
from rich_personality_aspects import sample as sample_aspects
from rich_personality_history import (CalibratedHistoryLink, HistoryPersonalitySampler,
                                      calibrate_intercept, logistic, logistic_normal)
from rich_personality_joint import JointPersonalitySampler, digest
from rich_personality_target import from_population_sampler

ROOT = Path(__file__).resolve().parents[1]
MAPPING_PATH = ROOT / "research/rich_personas/personality/history_measurement_mappings_2026-11-29.json"


def integrate(function, n=4000):
    # Independent composite Simpson rule against a normal density on [-10,10].
    h = 20/n
    def f(x):
        return function(x)*math.exp(-x*x/2)/math.sqrt(2*math.pi)
    return h/3*(f(-10)+f(10)+sum((4 if i % 2 else 2)*f(-10+i*h) for i in range(1,n)))


class ProbabilityTests(unittest.TestCase):
    def test_normal_integration_against_dense_independent_integral(self):
        for mean in (-12, -3, 0, 2, 12):
            for variance in (0, .03, .5, 1):
                expected = integrate(lambda z: logistic(mean+math.sqrt(variance)*z))
                self.assertAlmostEqual(logistic_normal(mean, variance), expected, delta=1e-8)
        with self.assertRaises(ValueError):
            logistic_normal(0, 1.01)
        with self.assertRaises(ValueError):
            logistic_normal(float("nan"), .1)

    def test_calibration_at_rare_and_common_targets(self):
        for p in (1e-6, .01, .2, .5, .95, 1-1e-6):
            for beta in (-.3, 0, .15):
                alpha = calibrate_intercept(p, .4, 1.3, beta)
                expected = integrate(lambda z: logistic(alpha+beta*(.4+math.sqrt(1.3)*z)))
                self.assertAlmostEqual(expected, p, delta=1e-10)
        self.assertIsNone(calibrate_intercept(0, 0, 1, -.15))
        self.assertIsNone(calibrate_intercept(1, 0, 1, -.15))
        with self.assertRaises(ValueError):
            calibrate_intercept(True, 0, 1, -.15)

    def test_bayes_mixture_recovers_mean_second_moment_and_mass(self):
        mean = [0, .4, 0, 0, 0]
        covariance = [[float(i == j) for j in range(5)] for i in range(5)]
        covariance[1][1] = 1.3
        mapping = {"domain_order": list(TRAITS), "loading": [0, 1, 0, 0, 0],
                   "residual_variance": .5, "source_id": "test-only", "assumptions": ["test-only"]}
        link = CalibratedHistoryLink(.07, mean, covariance, mapping, -.15)
        def probability(z):
            return link.probability([0, .4+math.sqrt(1.3)*z, 0, 0, 0])
        mass = integrate(probability)
        self.assertAlmostEqual(mass, .07, delta=1e-10)
        for power, target in ((1, .4), (2, 1.3+.4**2)):
            yes = integrate(lambda z: (.4+math.sqrt(1.3)*z)**power*probability(z))/.07
            no = integrate(lambda z: (.4+math.sqrt(1.3)*z)**power*(1-probability(z)))/.93
            self.assertAlmostEqual(.07*yes+.93*no, target, delta=1e-9)
        self.assertGreater(probability(-2), probability(2))
        self.assertGreater(probability(4), 0)
        self.assertLess(probability(-4), 1)


class HistorySamplerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        population = PopulationSampler()
        weights, target = from_population_sampler(population)
        cls.joint = JointPersonalitySampler(weights, strength=1, target_scope=target["target_scope"])
        cls.mapping = json.loads(MAPPING_PATH.read_text())["mappings"]["kandler2019"]
        cls.crime = CrimeHistorySampler(transport="nearest_cohort")
        for i in range(1000):
            base = population.sample_one(2026112997, i)
            if 20 <= base["age"] <= 64 and cls.joint.resolve(base)[0]:
                history = cls.crime.sample(base, random.Random("test-history"))
                if history["assignments"]:
                    cls.base, cls.history = base, history
                    break
        else:
            raise AssertionError("No eligible real-generator fixture")

    def sampler(self, strength=1, **kwargs):
        return HistoryPersonalitySampler(self.joint, self.mapping, coefficient=-.15, strength=strength,
                    effect_source="bader_2025_single_co", assumptions=["test transport"], **kwargs)

    def test_mapping_recovers_source_joint_without_forced_equality(self):
        m = self.mapping
        r = m["source_domain_covariance"]
        fitted_cross = [sum(r[i][j]*m["loading"][j] for j in range(5)) for i in range(5)]
        for a,b in zip(fitted_cross,m["source_hexaco_c_cross_covariance"]):
            self.assertAlmostEqual(a,b,delta=1e-12)
        self.assertGreater(m["residual_variance"], .4)
        self.assertEqual(len(m["source_rows"]),55)

    def test_zero_strength_and_unsupported_scope_are_exact_fallbacks(self):
        old = self.joint.sample(self.base, 42)
        self.assertEqual(self.sampler(0).sample(self.base,42,self.history)["profile"],old)
        older = {**self.base,"age":84}
        got = self.sampler().sample(older,42,self.history)
        self.assertEqual(got["profile"],self.joint.sample(older,42))
        self.assertEqual(got["receipt"]["status"],"baseline_fallback")

    def test_deterministic_conditional_draw_preserves_fixed_bundle_and_ten_aspects(self):
        before = digest([self.base,self.history])
        a = self.sampler().sample(self.base,42,self.history)
        b = self.sampler().sample(self.base,42,self.history)
        self.assertEqual(a,b)
        self.assertEqual(before,digest([self.base,self.history]))
        self.assertEqual(set(a["profile"]["scores"]),set(TRAITS))
        self.assertEqual(len(sample_aspects(self.base,42,a["profile"])["scores"]),10)
        self.assertAlmostEqual(a["receipt"]["expected_probability"],a["receipt"]["target_probability"],delta=1e-10)
        self.assertGreaterEqual(a["receipt"]["proposals"],1)

    def test_inconsistent_fixed_history_fails_instead_of_being_edited(self):
        h = copy.deepcopy(self.history)
        by = {a["id"]:a for a in h["assignments"]}
        by[PARENT]["value"] = "no"
        by[FRAUD]["value"] = "yes"
        with self.assertRaisesRegex(ValueError,"subset"):
            self.sampler().sample(self.base,42,h)
        by[PARENT]["value"] = "yes"
        by[PARENT]["distribution"]["target_probabilities"]["yes"] = 0
        with self.assertRaisesRegex(ValueError,"inconsistent"):
            self.sampler().sample(self.base,42,h)

    def test_proposal_cap_is_a_failure_not_typicality_fallback(self):
        h = copy.deepcopy(self.history)
        by = {a["id"]:a for a in h["assignments"]}
        by[PARENT]["value"] = "yes"
        by[PARENT]["distribution"]["target_probabilities"]["yes"] = 1e-200
        with self.assertRaisesRegex(RuntimeError,"proposal cap"):
            self.sampler(max_proposals=1).sample(self.base,42,h)


if __name__ == "__main__":
    unittest.main()
