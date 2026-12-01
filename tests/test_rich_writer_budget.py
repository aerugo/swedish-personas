"""Replay captured requests without inference; protect rich material and budgets."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from rich_request_budget import MODEL
from inference_client import NVIDIA_URL
from rich_writer_budget import choose
from rich_writer_brief import expand_statistics

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "artifacts/rich/gemma_integrated30_fresh12_recovered"
MISSING = "ed04dc692607e86d6b5009a1b7763ef6"


@unittest.skipUnless(ARCHIVE.exists(), "Captured cohort not available")
class WriterBudgetTests(unittest.TestCase):
    def captured(self):
        request = json.loads((ARCHIVE / "stages" / MISSING / "prose.budget1.json").read_text())["request"]
        return request, json.loads(request["messages"][1]["content"])

    def choose(self, request, payload, **options):
        return choose(SimpleNamespace(model=MODEL, url=NVIDIA_URL),
                      request["messages"][0]["content"], payload,
                      temperature=request["temperature"], max_tokens=options.get("max_tokens", request["max_tokens"]))

    def test_real_overflow_fits_with_all_facts_life_text_and_output_retained(self):
        request, full = self.captured()
        original = copy.deepcopy(full)
        selected, receipt = self.choose(request, full)
        self.assertEqual(receipt["selected"], "canonical")
        self.assertFalse(receipt["full_budget"]["dispatch_allowed"])
        self.assertTrue(receipt["canonical_budget"]["dispatch_allowed"])
        self.assertEqual(receipt["output_allowance_unchanged"], 8192)
        self.assertEqual(selected["givna_forhallanden"], full["givna_forhallanden"])
        self.assertEqual(expand_statistics(selected), full["statistiska_ramar"])
        for before, after in zip(full["berattelsematerial"], selected["berattelsematerial"]):
            for key in ("id", "text", "anchor_ids", "origin", "prioriterad"):
                self.assertEqual(after[key], before[key])
        self.assertEqual(len(full["berattelsematerial"]), len(selected["berattelsematerial"]))
        self.assertEqual(full, original)

    def test_all_eleven_fitting_captured_requests_stay_exact(self):
        paths = list((ARCHIVE / "stages").glob("*/prose.attempt1.json"))
        self.assertEqual(len(paths), 11)
        for path in paths:
            request = json.loads(path.read_text())["receipt"]["request"]
            full = json.loads(request["messages"][1]["content"])
            selected, receipt = self.choose(request, full)
            self.assertEqual(receipt["selected"], "full", path.parent.name)
            self.assertEqual(selected, full)
            self.assertEqual(receipt["full_payload_sha256"], receipt["selected_payload_sha256"])

    def test_unknown_endpoint_stays_full_without_inventing_capacity(self):
        request, full = self.captured()
        selected, receipt = choose(SimpleNamespace(model=MODEL, url="offline://unknown"),
            request["messages"][0]["content"], full, temperature=0.7, max_tokens=8192)
        self.assertEqual(selected, full)
        self.assertEqual(receipt["selected"], "full")
        self.assertIsNone(receipt["full_budget"])
        self.assertIsNone(receipt["canonical_budget"])

    def test_still_oversized_remains_refused_without_cutting_material(self):
        request, full = self.captured()
        selected, receipt = self.choose(request, full, max_tokens=32768)
        self.assertFalse(receipt["canonical_budget"]["dispatch_allowed"])
        self.assertEqual(receipt["canonical_budget"]["max_tokens"], 32768)
        self.assertEqual(selected["givna_forhallanden"], full["givna_forhallanden"])
        self.assertEqual(expand_statistics(selected), full["statistiska_ramar"])


if __name__ == "__main__":
    unittest.main()
