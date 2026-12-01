"""The operational cache must fail closed on changed files or model identity."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from population_fit_cache import ARRAY_KEYS, VERSION, ExactFitCache, sha256


class ExactFitCacheTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.path = Path(self.temporary.name)
        shapes = {}
        for key in ARRAY_KEYS:
            value = np.arange(6, dtype=np.float64).reshape(2, 3)
            np.save(self.path / (key + ".npy"), value)
            shapes[key] = [3]
        (self.path / "contexts.json").write_text(json.dumps([
            {"key": [40, "1", "01"], "shapes": shapes, "metadata": {"fit_sha256": "exact-fit"}},
            {"key": [41, "1", "01"], "shapes": shapes, "metadata": {"fit_sha256": "other-fit"}}]))
        files = {path.name: {"bytes": path.stat().st_size, "sha256": sha256(path)} for path in self.path.iterdir()}
        (self.path / "manifest.json").write_text(json.dumps({"version": VERSION, "model_sha256": "model",
            "context_count": 2, "files": files}))
        self.model = SimpleNamespace(model_sha256="model", context=lambda age, sex, county: (age, sex, county))

    def tearDown(self):
        self.temporary.cleanup()

    def test_exact_context_views_are_read_only_and_model_checked(self):
        cache = ExactFitCache(self.path)
        result = cache.fit(self.model, 41, "1", "01")
        self.assertTrue(np.array_equal(result["prior"], [3., 4., 5.]))
        self.assertEqual(result["fit_sha256"], "other-fit")
        with self.assertRaises(ValueError):
            result["prior"][0] = 2
        self.model.model_sha256 = "changed"
        with self.assertRaisesRegex(ValueError, "model differs"):
            cache.fit(self.model, 41, "1", "01")

    def test_same_size_array_tampering_is_rejected(self):
        path = self.path / "prior.npy"
        payload = bytearray(path.read_bytes())
        payload[-1] ^= 1
        path.write_bytes(payload)
        with self.assertRaisesRegex(ValueError, "digest changed"):
            ExactFitCache(self.path)


if __name__ == "__main__":
    unittest.main()
