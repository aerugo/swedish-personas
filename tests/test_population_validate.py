"""Statistical acceptance must detect drift without discarding rare states."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from population_validate import compare_counts, key


class PopulationAcceptanceTests(unittest.TestCase):
    def test_exact_target_and_rare_states_are_retained(self):
        result = compare_counts({key("common"): 999999, key("rare"): 1},
                                {key("common"): .999999, key("rare"): .000001}, 1000000)
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["cells_tested"], 2)
        self.assertTrue(any(c["state"] == "rare" for c in result["largest_deviations"]))

    def test_material_drift_and_impossible_states_fail(self):
        probabilities = {key("a"): .5, key("b"): .5}
        drift = compare_counts({key("a"): 600000, key("b"): 400000}, probabilities, 1000000)
        self.assertEqual(drift["status"], "failed")
        impossible = compare_counts({key("a"): 499999, key("b"): 500000, key(None): 1}, probabilities, 1000000)
        self.assertEqual(impossible["status"], "failed")
        self.assertEqual(impossible["failed_cells"][0]["simultaneous_tolerance"], 0)

    def test_missing_records_and_invalid_probability_sum_fail(self):
        result = compare_counts({key("a"): 99}, {key("a"): 1.}, 100)
        self.assertEqual(result["status"], "failed")
        with self.assertRaises(ValueError):
            compare_counts({}, {key("a"): .99}, 100)


if __name__ == "__main__":
    unittest.main()
