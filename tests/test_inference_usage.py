"""Usage accounting must not double-count recovery copies or invent missing usage."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location("usage_inventory", Path(__file__).resolve().parents[1] / "scripts/summarize_inference_usage.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class UsageAccountingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.folder = self.root / "stages/person"
        self.folder.mkdir(parents=True)
        self.request = {"model": "kimi", "messages": [], "stream": False}

    def write(self, name, value):
        (self.folder / name).write_text(json.dumps(value))

    def response(self, usage=None):
        return {"request": self.request, "usage": usage, "elapsed_seconds": 1}

    def test_recovered_response_is_counted_once(self):
        dispatch = {"request": self.request}
        response = self.response({"prompt_tokens": 9, "completion_tokens": 4, "total_tokens": 13,
                                  "completion_tokens_details": {"reasoning_tokens": 3}})
        self.write("life.dispatch1.json", dispatch)
        self.write("life.failure1.json", {"error": 'Inference failed: [{"status":429}]'})
        self.write("life.recovery-for-attempt1-001.dispatch.json", dispatch)
        self.write("life.recovery-for-attempt1-001.outcome.json", {
            "dispatch_sha256": MODULE.digest(dispatch), "status": "received", "receipt": response})
        self.write("life.attempt1.json", {"receipt": response, "recovery": {"version": "test"}})
        report = MODULE.summarize([self.root, self.root])
        self.assertEqual(report["invocation_count"], 2)
        self.assertEqual(report["status_counts"], {"rejected_http429": 1, "response_received": 1})
        self.assertEqual(report["provider_reported_token_totals"]["total_tokens"], 13)

    def test_missing_usage_and_http500_are_explicit(self):
        for stage in ("life", "prose"):
            self.write(f"{stage}.dispatch1.json", {"request": self.request})
        self.write("life.attempt1.json", {"receipt": self.response()})
        self.write("prose.failure1.json", {"error": 'Inference failed: [{"status":500}]'})
        report = MODULE.summarize([self.root])
        self.assertEqual(report["status_counts"]["failed_http500_usage_unknown"], 1)
        self.assertEqual(report["successful_responses_missing_usage"], dict.fromkeys(
            ("prompt_tokens", "completion_tokens", "total_tokens"), 1))
        self.assertTrue(all(x["provider_reported_usage"]["total_tokens"] is None for x in report["invocations"]))

    def test_tampered_recovery_outcome_is_rejected(self):
        self.write("life.recovery-for-attempt1-001.dispatch.json", {"request": self.request})
        self.write("life.recovery-for-attempt1-001.outcome.json", {
            "dispatch_sha256": "wrong", "status": "received", "receipt": self.response()})
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            MODULE.summarize([self.root])

    def test_pending_and_ambiguous_dispatches_are_not_rejections(self):
        for stage in ("life", "prose"):
            self.write(f"{stage}.dispatch1.json", {"request": self.request})
        self.write("life.failure1.json", {"error": "Read timed out"})
        report = MODULE.summarize([self.root])
        self.assertEqual(report["status_counts"], {"unknown_outcome": 1, "dispatch_without_outcome": 1})


if __name__ == "__main__":
    unittest.main()
