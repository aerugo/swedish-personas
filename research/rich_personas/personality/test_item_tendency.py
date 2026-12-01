import json
from pathlib import Path
import unittest
import numpy as np
from scipy.optimize._numdiff import approx_derivative
import item_tendency as m


class Tendencies(unittest.TestCase):
    def test_gradient_and_distribution(self):
        rng = np.random.default_rng(42)
        x = rng.normal(size=(90, 10))
        y = rng.integers(0, 5, size=90)
        theta = np.r_[rng.normal(0, .1, 10), -1.2, np.log([.8, .7, .9])]
        value, gradient = m.objective(theta, x, y)
        numeric = approx_derivative(lambda t: m.objective(t, x, y)[0], theta).ravel()
        np.testing.assert_allclose(gradient, numeric, atol=2e-7, rtol=2e-5)
        beta, cuts = m.unpack(theta)
        p = m.probabilities(x, beta, cuts)
        np.testing.assert_allclose(p.sum(axis=1), 1.)
        self.assertTrue(np.all(p > 0))
        self.assertTrue(np.isfinite(value))

    def test_no_target_leak_and_key_roundtrip(self):
        dictionary = json.loads((Path(__file__).parent / 'item_level_sources/item_dictionary.json').read_text())
        rng = np.random.default_rng(48)
        raw = rng.integers(1, 6, size=(50, 100))
        keys = [d['reverse'] for d in dictionary]
        keyed = m.key_responses(raw, keys)
        np.testing.assert_array_equal(m.key_responses(keyed, keys), raw)
        for block in range(5):
            target, _ = m.block_columns(dictionary, block)
            changed = keyed.copy()
            changed[:, target] = 10000
            np.testing.assert_array_equal(m.predictors(keyed, dictionary, block),
                                          m.predictors(changed, dictionary, block))

    def test_sampling_and_monotonicity(self):
        x = np.zeros((2000, 10))
        fit = {'beta': [1.] + [0.] * 9, 'cuts': [-1.5, -.5, .5, 1.5]}
        lo, hi = x[:1].copy(), x[:1].copy(); lo[0, 0] = -2; hi[0, 0] = 2
        e = lambda a: (m.probabilities(a, np.array(fit['beta']), np.array(fit['cuts'])) @ np.arange(1, 6)).item()
        self.assertGreater(e(hi), e(lo))
        corr = m.residual_correlation(np.random.default_rng(1).normal(size=(80, 2)), .5)
        self.assertGreater(np.linalg.eigvalsh(corr).min(), 0)
        a = m.draw(x, [fit, fit], corr, np.random.default_rng(3))
        b = m.draw(x, [fit, fit], corr, np.random.default_rng(3))
        np.testing.assert_array_equal(a, b)
        self.assertEqual(len(np.unique(a[:, 0])), 5)
        self.assertGreater(len(np.unique(a, axis=0)), 15)


if __name__ == '__main__':
    unittest.main()
