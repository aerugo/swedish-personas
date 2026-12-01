import hashlib
import unittest

from rich_personality import (MODEL, MODEL_SHA256, TRAITS, age_cell, assignment, cholesky,
                              load_model, sample)
from rich_salience import anchor_selection
from rich_temperament import payload, validate


class SwedishBigFiveTests(unittest.TestCase):
    def test_public_swedish_moments_are_frozen_and_complete(self):
        self.assertEqual(hashlib.sha256(MODEL.read_bytes()).hexdigest(), MODEL_SHA256)
        model = load_model()
        self.assertEqual(model["eligible_n"], 3338)
        self.assertEqual(len(model["cells"]), 10)
        for cell in model["cells"].values():
            self.assertGreater(cell["n"], 250)
            self.assertEqual(len(cholesky(cell["covariance"])), 5)

    def test_age_scope_and_deterministic_joint_draw(self):
        self.assertEqual(age_cell(15), (None, None))
        self.assertEqual(age_cell(65), (5, False))
        self.assertEqual(age_cell(84), (5, True))
        minor = {"age": 15, "sex": "Kvinna", "uuid": "minor"}
        self.assertIsNone(sample(minor, 72))
        adult = {"age": 23, "sex": "Kvinna", "uuid": "adult"}
        one = sample(adult, 72)
        self.assertEqual(one, sample(adult, 72))
        self.assertEqual(set(one["scores"]), set(TRAITS))
        self.assertTrue(all(20 <= v <= 80 for v in one["scores"].values()))
        self.assertNotEqual(one["scores"], sample({**adult, "uuid": "another"}, 72)["scores"])
        old = sample({**adult, "age": 84}, 72)
        self.assertEqual(old["age_transport"], "55–65 proxy for older persona")
        a = assignment(old)
        self.assertFalse(a["editable"])
        self.assertEqual(a["origin"], "model_prior_assignment")

    def test_personality_is_latent_not_a_narrative_priority(self):
        profile = sample({"age": 34, "sex": "Man", "uuid": "trait-test"}, 8)
        candidate = next(x for x in anchor_selection({"id": "trait-test", "base": {"age": 34}},
                                                       [assignment(profile)])["candidates"]
                         if x["id"] == "personality_big_five")
        self.assertFalse(candidate["selected"])
        self.assertEqual(candidate["inclusion_probability"], 0)
        self.assertIn("latent_personality", candidate["narrative_exclusion_reason"])

    def test_scores_only_sketch_contract(self):
        scores = sample({"age": 34, "sex": "Man", "uuid": "trait-test"}, 8)["scores"]
        self.assertEqual(payload(scores), {trait: scores[trait] for trait in TRAITS})
        self.assertEqual(validate({"skiss": "ett " * 35}), [])
        self.assertTrue(validate({"skiss": "kort"}))
        with self.assertRaises(ValueError):
            payload({**scores, "extraversion": True})


if __name__ == "__main__":
    unittest.main()
