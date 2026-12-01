import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from recover_rate_limit import recover, rejected
from rich_pipeline import StageRunner, digest


class Client:
    calls = 0
    error = None

    def __init__(self, model, url="https://inference-api.nvidia.com/v1", **kwargs):
        self.model, self.url = model, url
        self.timeout, self.max_transport_attempts = kwargs.get("timeout", 600), 1

    def transport_config(self):
        return {"max_attempts": 1, "timeout_seconds": self.timeout}

    def chat(self, messages, temperature, max_tokens):
        Client.calls += 1
        if Client.error:
            raise RuntimeError(Client.error)
        return {"model": self.model, "endpoint": self.url, "text": '{"ok":true}',
            "request": {"model": self.model, "messages": messages, "temperature": temperature,
                        "max_tokens": max_tokens, "stream": False},
            "transport_config": self.transport_config(), "http_attempts": 1, "transport_errors": []}


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        Client.calls, Client.error = 0, None
        self.temp = tempfile.TemporaryDirectory()
        self.run = Path(self.temp.name)
        self.person = "a" * 32
        self.folder = self.run / "stages" / self.person
        self.folder.mkdir(parents=True)
        runner = StageRunner(self.run, Client("test"))
        self.binding = runner._attempt_binding(self.person, "life", 1, "signature",
                                               [{"role": "user", "content": "example"}], 0.7, 100)
        budget = {**self.binding, "budget": None}
        dispatch = {**self.binding, "budget_sha256": digest(budget), "status": "dispatch_started", "started_utc": "test"}
        failure = {**self.binding, "status": "dispatch_exception", "received_response": False,
            "receipt_persisted": False, "error": 'Inference failed: [{"status":429,"detail":"rate limit"}]'}
        for kind, value in (("budget", budget), ("dispatch", dispatch), ("failure", failure)):
            (self.folder / f"life.{kind}1.json").write_text(json.dumps(value))
        self.original = {path.name: path.read_bytes() for path in self.folder.iterdir()}

    def tearDown(self):
        self.temp.cleanup()

    def run_recovery(self, *, server_error_retry=False):
        return recover(self.run, self.person, "life", 1, "unused", client_factory=Client,
                       server_error_retry=server_error_retry)

    def test_explicit_rejection_retries_exact_request_and_preserves_history(self):
        self.run_recovery()
        self.assertEqual(Client.calls, 1)
        for name, value in self.original.items():
            self.assertEqual((self.folder / name).read_bytes(), value)
        saved = json.loads((self.folder / "life.attempt1.json").read_text())
        StageRunner.validate_saved_attempt(self.folder, self.person, "life", 1, saved, require=True)
        self.assertEqual(saved["recovery"]["rejected_invocations_before_success"], 1)
        with self.assertRaisesRegex(ValueError, "completed response"):
            self.run_recovery()
        self.assertEqual(Client.calls, 1)

    def test_uncertain_original_never_dispatches(self):
        path = self.folder / "life.failure1.json"
        value = json.loads(path.read_text())
        value["error"] = 'Inference failed: [{"status":"transport","detail":"timeout"}]'
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, "explicit HTTP 429"):
            self.run_recovery()
        self.assertEqual(Client.calls, 0)

    def test_second_429_can_retry_but_timeout_cannot(self):
        Client.error = 'Inference failed: [{"status":429}]'
        with self.assertRaises(RuntimeError):
            self.run_recovery()
        Client.error = 'Inference failed: [{"status":"transport"}]'
        with self.assertRaises(RuntimeError):
            self.run_recovery()
        Client.error = None
        with self.assertRaisesRegex(ValueError, "uncertain"):
            self.run_recovery()
        self.assertEqual(Client.calls, 2)

    def test_mixed_or_malformed_error_is_not_rejection_proof(self):
        for value in (None, "429", "Inference failed: []", 'Inference failed: [{"status":429},{"status":500}]'):
            self.assertFalse(rejected(value))

    def test_explicit_500_requires_distinct_policy_and_retains_unknown_usage(self):
        path = self.folder / "life.failure1.json"
        value = json.loads(path.read_text())
        value["error"] = 'Inference failed: [{"status":500,"detail":"Internal server error; no fallback"}]'
        path.write_text(json.dumps(value))
        with self.assertRaises(ValueError):
            self.run_recovery()
        self.assertEqual(Client.calls, 0)
        recover(self.run, self.person, "life", 1, "unused", client_factory=Client, server_error_retry=True)
        saved = json.loads((self.folder / "life.attempt1.json").read_text())
        self.assertEqual(saved["recovery"]["version"], "explicit-500-new-invocation-1")
        self.assertTrue(saved["recovery"]["prior_generation_and_usage_unknown"])
        StageRunner.validate_saved_attempt(self.folder, self.person, "life", 1, saved, require=True)
        saved["recovery"]["prior_generation_and_usage_unknown"] = False
        with self.assertRaisesRegex(ValueError, "unknown prior"):
            StageRunner.validate_saved_attempt(self.folder, self.person, "life", 1, saved, require=True)

    def test_recovery_outcome_tampering_is_rejected(self):
        self.run_recovery()
        saved = json.loads((self.folder / "life.attempt1.json").read_text())
        path = self.folder / saved["recovery"]["outcome_file"]
        value = json.loads(path.read_text());value["receipt"]["text"] = "tampered"
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, "recovery receipt"):
            StageRunner.validate_saved_attempt(self.folder, self.person, "life", 1, saved, require=True)

    def first_recovery_returns500(self, *, legacy=False):
        Client.error = 'Inference failed: [{"status":500,"detail":"Internal server error"}]'
        with self.assertRaises(RuntimeError):
            self.run_recovery()
        Client.error = None
        path = self.folder / "life.recovery-for-attempt1-001.outcome.json"
        if legacy:
            # Exact historical v1 classification: explicit500 was recorded as
            # uncertain because only429 recovery was enabled at that point.
            value = json.loads(path.read_text());value["status"] = "uncertain"
            path.write_text(json.dumps(value))
        return {p.name: p.read_bytes() for p in self.folder.iterdir()}

    def test_legacy429_then_explicit500_needs_optin_and_preserves_every_original_byte(self):
        before = self.first_recovery_returns500(legacy=True)
        with self.assertRaisesRegex(ValueError, "uncertain"):
            self.run_recovery()
        self.assertEqual(Client.calls, 1)
        self.run_recovery(server_error_retry=True)
        self.assertEqual(Client.calls, 2)
        for name, value in before.items():
            self.assertEqual((self.folder / name).read_bytes(), value)
        saved = json.loads((self.folder / "life.attempt1.json").read_text())
        self.assertEqual(saved["recovery"]["version"], "explicit-mixed-http-new-invocation-1")
        self.assertTrue(saved["recovery"]["prior_generation_and_usage_unknown"])
        self.assertEqual(saved["recovery"]["http500_evidence"][0]["recorded_status"], "uncertain")
        StageRunner.validate_saved_attempt(self.folder, self.person, "life", 1, saved, require=True)
        saved["recovery"]["prior_generation_and_usage_unknown"] = False
        with self.assertRaisesRegex(ValueError, "unknown prior"):
            StageRunner.validate_saved_attempt(self.folder, self.person, "life", 1, saved, require=True)

    def test_mixed_chain_keeps_all429_and500_invocations_with_unknown_usage(self):
        for status in (429, 500, 429, 500):
            Client.error = 'Inference failed: [{"status":' + str(status) + '}]'
            with self.assertRaises(RuntimeError):
                self.run_recovery(server_error_retry=True)
        before = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        Client.error = None
        self.run_recovery(server_error_retry=True)
        saved = json.loads((self.folder / "life.attempt1.json").read_text())
        self.assertEqual(saved["recovery"]["failed_invocations_before_success"], 5)
        self.assertEqual(len(saved["recovery"]["http500_evidence"]), 2)
        self.assertEqual(Client.calls, 5)
        for name, value in before.items():
            self.assertEqual((self.folder / name).read_bytes(), value)
        StageRunner.validate_saved_attempt(self.folder, self.person, "life", 1, saved, require=True)
        saved["recovery"]["http500_evidence"] = []
        with self.assertRaisesRegex(ValueError, "recovery receipt"):
            StageRunner.validate_saved_attempt(self.folder, self.person, "life", 1, saved, require=True)

    def test_optin_alone_does_not_claim_unknown_usage_for_only429_history(self):
        self.run_recovery(server_error_retry=True)
        saved = json.loads((self.folder / "life.attempt1.json").read_text())
        self.assertEqual(saved["recovery"]["version"], "explicit-429-recovery-1")
        self.assertFalse(saved["recovery"]["prior_generation_and_usage_unknown"])
        StageRunner.validate_saved_attempt(self.folder, self.person, "life", 1, saved, require=True)

    def test_mixed_status_or_transport_outcome_remains_ineligible_with500_optin(self):
        for error in ('Inference failed: [{"status":429},{"status":500}]',
                      'Inference failed: [{"status":"transport","detail":"timeout"}]'):
            for path in self.folder.glob("*.recovery-*"):
                path.unlink()
            Client.calls = 0;Client.error = error
            with self.assertRaises(RuntimeError):
                self.run_recovery(server_error_retry=True)
            Client.error = None
            with self.assertRaisesRegex(ValueError, "uncertain"):
                self.run_recovery(server_error_retry=True)
            self.assertEqual(Client.calls, 1)

    def test_prior_marker_request_tampering_is_rejected_before_another_call(self):
        self.first_recovery_returns500(legacy=True)
        marker_path = self.folder / "life.recovery-for-attempt1-001.dispatch.json"
        outcome_path = self.folder / "life.recovery-for-attempt1-001.outcome.json"
        marker = json.loads(marker_path.read_text());marker["request"]["max_tokens"] += 1
        marker_path.write_text(json.dumps(marker))
        outcome = json.loads(outcome_path.read_text());outcome["dispatch_sha256"] = digest(marker)
        outcome_path.write_text(json.dumps(outcome))
        with self.assertRaisesRegex(ValueError, "original request"):
            self.run_recovery(server_error_retry=True)
        self.assertEqual(Client.calls, 1)

    def test_missing_or_orphan_recovery_outcomes_are_never_dispatched(self):
        self.first_recovery_returns500(legacy=True)
        outcome = self.folder / "life.recovery-for-attempt1-001.outcome.json"
        content = outcome.read_bytes();outcome.unlink()
        with self.assertRaisesRegex(ValueError, "uncertain"):
            self.run_recovery(server_error_retry=True)
        outcome.write_bytes(content)
        (self.folder / "life.recovery-for-attempt1-002.outcome.json").write_bytes(content)
        with self.assertRaisesRegex(ValueError, "orphan"):
            self.run_recovery(server_error_retry=True)
        self.assertEqual(Client.calls, 1)

    def test_received_recovery_without_installed_envelope_requires_offline_restoration(self):
        self.run_recovery()
        (self.folder / "life.attempt1.json").unlink()
        with self.assertRaisesRegex(ValueError, "completed"):
            self.run_recovery(server_error_retry=True)
        self.assertEqual(Client.calls, 1)


if __name__ == "__main__":
    unittest.main()
