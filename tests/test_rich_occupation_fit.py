import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research/rich_personas/personality"))
from fit_occupation_personality import BASE_FEATURES, CELLS, FEATURES, fit, mse


class OccupationEstimatorTests(unittest.TestCase):
    def test_recovers_known_multivariate_conditional_means_with_weights(self):
        # Balanced combinations, arbitrary unequal weights, known distinct
        # responses: catches feature ordering, normalization and RHS errors.
        rng = random.Random(197)
        coefficients = [[rng.uniform(-.5, .5) for _ in range(5)] for _ in FEATURES]
        rows = []
        for cell in CELLS:
            for education in range(1, 7):
                for occupation in range(1, 5):
                    x = [1.] + [float(cell == c) for c in CELLS[1:]]
                    x += [float(education == e) for e in range(2, 7)]
                    x += [float(occupation == o) for o in range(2, 5)]
                    y = [sum(x[i] * coefficients[i][t] for i in range(len(x))) for t in range(5)]
                    rows.append({"x": x, "y": y, "weights": [rng.uniform(.1, 10)]})
        actual = fit(rows)
        for a, b in zip(actual, coefficients):
            for v, target in zip(a, b):
                self.assertAlmostEqual(v, target, places=9)
        self.assertLess(max(mse(rows, actual)), 1e-16)
        # An independence baseline must actually omit the occupation signal.
        self.assertGreater(sum(mse(rows, fit(rows, with_occupation=False))), .01)
        shrunk = fit(rows, penalty=1)
        magnitude = lambda c: sum(v*v for line in c[len(BASE_FEATURES):] for v in line)
        self.assertLess(magnitude(shrunk), magnitude(actual))


if __name__ == "__main__":
    unittest.main()
