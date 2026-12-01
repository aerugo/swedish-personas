"""Independent readings cannot be merged against a different person or twice."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from merge_editorial_reviews import digest, merge


class EditorialRegisterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.profile = {"id": "a" * 32, "texts": {"persona": "Anna bor i huset och läser ofta hemma på kvällen."}}
        (self.root / (self.profile["id"] + ".json")).write_text(json.dumps(self.profile))
        self.entry = {"id": self.profile["id"], "source_profile_sha256": digest(self.profile),
                      "status": "passed", "findings": [], "read_scope": dict.fromkeys((
                          "all_eleven_final_texts", "both_lists", "complete_life_record", "base_and_assigned_components"), True)}

    def tearDown(self):
        self.temp.cleanup()

    def register(self, name, entry):
        path = self.root / name
        path.write_text(json.dumps({"profiles": [entry]}))
        return path

    def test_partial_coverage_and_original_hash_are_explicit(self):
        path = self.register("original.json", self.entry)
        result = merge([path], [], self.root, 100)
        self.assertEqual(result["status"], "partial_original_readings")
        self.assertEqual(result["reviewed_count"], 1)
        changed = copy.deepcopy(self.profile)
        changed["texts"]["persona"] += " Ändrat."
        (self.root / (changed["id"] + ".json")).write_text(json.dumps(changed))
        with self.assertRaisesRegex(ValueError, "anchored"):
            merge([path], [], self.root, 100)

    def test_duplicate_ownership_or_incomplete_reading_cannot_pass(self):
        first = self.register("first.json", self.entry)
        second = self.register("second.json", self.entry)
        with self.assertRaisesRegex(ValueError, "duplicate original"):
            merge([first, second], [], self.root, 1)
        self.entry["read_scope"]["complete_life_record"] = False
        self.register("second.json", self.entry)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            merge([second], [], self.root, 1)

    def test_followup_requires_original_reading_and_unique_exact_patch(self):
        first = self.register("first.json", self.entry)
        followup = copy.deepcopy(self.entry)
        followup["findings"] = [{"id": "one", "status": "confirmed", "reviewed_by": "test fixture",
                                  "field": "persona", "target": "texts.persona", "quote": "Anna", "replacement": "Annika"}]
        second = self.register("followup.json", followup)
        with self.assertRaisesRegex(ValueError, "no complete original"):
            merge([], [second], self.root, 1)
        result = merge([first], [second], self.root, 1)
        self.assertEqual(result["profiles"][0]["status"], "revision_required")
        self.assertEqual(result["summary"]["confirmed_findings"], 1)
        with self.assertRaisesRegex(ValueError, "duplicate finding"):
            merge([first], [second, second], self.root, 1)


if __name__ == "__main__":
    unittest.main()
