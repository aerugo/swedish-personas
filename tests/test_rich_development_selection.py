"""Targeted debugging cohorts remain explicit and cannot masquerade as validation."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rich_generate import select_development_rows
from rich_pipeline import digest


class DevelopmentSelectionTests(unittest.TestCase):
    def test_selection_preserves_complete_rows_order_and_pool_identity(self):
        rows = [{"id": str(i), "nested": {"fact": i}} for i in range(5)]
        before = copy.deepcopy(rows)
        selected, metadata = select_development_rows(rows, "3,0,4", "development")
        self.assertEqual(selected, [rows[3], rows[0], rows[4]])
        self.assertEqual(rows, before)
        self.assertEqual(metadata["full_pool_sha256"], digest(rows))
        self.assertEqual(metadata["selected_ids"], ["3", "0", "4"])
        self.assertEqual(metadata["source_pool_size"], 5)
        self.assertEqual(metadata["indices"], [3, 0, 4])

    def test_regular_cohorts_unchanged_and_invalid_targets_rejected(self):
        rows = [{"id": str(i)} for i in range(3)]
        for role in ("development", "validation", "challenge"):
            self.assertEqual(select_development_rows(rows, None, role), (rows, None))
        for role in ("validation", "challenge"):
            with self.assertRaisesRegex(ValueError, "development only"):
                select_development_rows(rows, "0", role)
        for value in ("", "1,1", "-1", "3", "a", "0,"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                select_development_rows(rows, value, "development")


if __name__ == "__main__":
    unittest.main()
