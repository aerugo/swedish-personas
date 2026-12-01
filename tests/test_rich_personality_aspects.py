import hashlib
import random
import unittest

from rich_personality import sample as sample_broad
from rich_personality_aspects import (ASPECTS, DOMAIN_PAIRS, MODEL, MODEL_SHA256, VERSION,
    assignment, cholesky, conditional_aspects, correlation_matrix, domain_matrix,
    load_model, matvec, sample)
from rich_pipeline import ASPECT_RECIPE, PERSONALITY_RECIPE, generation_contract, life_system
from rich_salience import anchor_selection
from rich_temperament_aspects import payload


class TenAspectTests(unittest.TestCase):
    def test_frozen_table_and_independent_random_stream(self):
        self.assertEqual(hashlib.sha256(MODEL.read_bytes()).hexdigest(), MODEL_SHA256)
        base = {"age": 38, "sex": "Kvinna", "uuid": "aspect-control"}
        broad = sample_broad(base, 91)
        original = dict(broad["scores"])
        one = sample(base, 91, broad)
        self.assertEqual(one, sample(base, 91, broad))
        self.assertEqual(broad["scores"], original)
        self.assertEqual(set(one["scores"]), set(ASPECTS))
        self.assertNotEqual(one["scores"], sample({**base, "uuid": "another"}, 91, broad)["scores"])
        self.assertIsNone(sample({**base, "age": 15}, 91, None))
        self.assertEqual(one["origin"], "model_prior_assignment")

    def test_swiss_joint_recovery_under_swiss_domain_input(self):
        # Independent oracle: draw domains from the Swiss source joint. The
        # conditional sampler must recover its whole 10x10 covariance, within
        # finite-simulation error and published-table/score rounding.
        model = load_model()
        source = correlation_matrix(model)
        lower = cholesky(source)
        mapping = domain_matrix(model)
        rng = random.Random(7193)
        rows = []
        for index in range(5000):
            latent = matvec(lower, [rng.gauss(0, 1) for _ in ASPECTS])
            domains = {name: round(max(20, min(80, 50 + 10 * z)))
                       for name, z in zip(DOMAIN_PAIRS, matvec(mapping, latent))}
            scores = conditional_aspects(domains, f"recovery:{index}", model)
            rows.append([(scores[name] - 50) / 10 for name in ASPECTS])
        means = [sum(row[j] for row in rows) / len(rows) for j in range(10)]
        covariance = [[sum((row[i] - means[i]) * (row[j] - means[j]) for row in rows) / len(rows)
                       for j in range(10)] for i in range(10)]
        self.assertLess(max(abs(m) for m in means), .06)
        self.assertLess(max(abs(covariance[i][j] - source[i][j])
                            for i in range(10) for j in range(10)), .07)
        # Paired aspects can rise together; they are not opposites overall.
        self.assertTrue(any(row[2] > 1 and row[3] > 1 for row in rows))
        self.assertTrue(any(row[2] > 1 and row[3] < -.5 for row in rows))

    def test_domain_and_aspect_age_scope_are_independent(self):
        for age in (16, 17, 18, 65, 66, 84):
            with self.subTest(age=age):
                base = {"age": age, "sex": "Kvinna", "uuid": "age-scope"}
                broad = sample_broad(base, 91)
                profile = sample(base, 91, broad)
                scope = profile["age_scope"]
                self.assertEqual(scope["persona_age"], age)
                self.assertEqual(scope["domains"]["within_source_age_frame"], age <= 65)
                self.assertEqual(scope["aspects"]["within_source_age_frame"], age >= 18)
                self.assertEqual(bool(scope["domains"]["age_transport"]), age > 65)
                self.assertEqual(bool(scope["aspects"]["age_transport"]), age < 18)
                self.assertEqual(profile["age_transport"], broad["age_transport"])
                self.assertIn("not age-specific", scope["aspects"]["age_conditioning"])
                component = assignment(profile)
                self.assertEqual(component["distribution"]["conditioning"]["age_scope"], scope)
                component["distribution"]["conditioning"]["age_scope"]["persona_age"] = 99
                self.assertEqual(profile["age_scope"]["persona_age"], age)

    def test_aspect_sampler_cannot_bypass_child_scope_with_an_adult_profile(self):
        base = {"age": 38, "sex": "Kvinna", "uuid": "age-scope"}
        broad = sample_broad(base, 91)
        for age in (7, 15, 17.5, True):
            with self.subTest(age=age), self.assertRaisesRegex(ValueError, "integer age"):
                sample({**base, "age": age}, 91, broad)

    def test_aspects_are_constraints_not_ten_narrative_obligations(self):
        base = {"age": 38, "sex": "Kvinna", "uuid": "salience-control"}
        aspect = assignment(sample(base, 19, sample_broad(base, 19)))
        candidates = anchor_selection({"id": base["uuid"], "base": base}, [aspect])["candidates"]
        self.assertFalse(candidates[0]["selected"])
        self.assertEqual(candidates[0]["inclusion_probability"], 0)
        self.assertFalse(aspect["editable"])

    def test_sketch_cannot_silently_accept_five_domains(self):
        broad = sample_broad({"age": 34, "sex": "Man", "uuid": "five"}, 8)["scores"]
        with self.assertRaises(ValueError):
            payload(broad)
        ten = {name: 50 for name in ASPECTS}
        self.assertEqual(payload(ten), ten)
        with self.assertRaises(ValueError):
            payload({**ten, "volatility": True})

    def test_new_contract_preserves_five_domain_recipe(self):
        old = generation_contract(recipe=PERSONALITY_RECIPE)
        new = generation_contract(recipe=ASPECT_RECIPE)
        self.assertNotIn("aspect_model", old)
        self.assertEqual(new["aspect_model"], VERSION)
        self.assertNotEqual(old["temperament"], new["temperament"])
        self.assertIn("tio modellerade aspektpoäng", life_system(personality="aspects"))
        self.assertIn("fem numeriska vuxenpoäng", life_system(personality=True))


if __name__ == "__main__":
    unittest.main()
