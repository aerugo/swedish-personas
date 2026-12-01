"""Queue recovery must never turn a provenance error into another inference."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import run_editorial_queue as queue
from biography_polish import revise, expected_patch, verify_revision
from recover_rate_limit import recover
from rich_pipeline import digest
import recovery_contract
from tests.test_biography_polish import Client, fixture

HTTP429 = 'Inference failed: [{"status":429,"detail":"rate limit"}]'
HTTP500 = 'Inference failed: [{"status":500,"detail":"server error"}]'


class RejectedClient(Client):
    def __init__(self, error=HTTP429):
        super().__init__(None)
        self.error = error

    def chat(self, messages, temperature, max_tokens):
        self.calls += 1
        raise RuntimeError(self.error)


class EditorialQueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.runtime = self.root / "runtime"
        (self.runtime / "src").mkdir(parents=True)
        self.runtime_source = self.runtime / "src" / "known.py"
        self.runtime_source.write_text("# frozen runtime fixture\n")
        (self.runtime / "manifest.json").write_text(json.dumps({
            "version": "editorial-runtime-1",
            "files": {"src/known.py": hashlib.sha256(self.runtime_source.read_bytes()).hexdigest()}}))
        self.original, self.findings = fixture()
        self.profile = self.root / "original.json"
        self.profile.write_text(json.dumps(self.original))
        self.output = self.root / "derived"
        self.jobs = self.root / "jobs.json"
        self.client = RejectedClient()
        self.write_job(self.findings)

    def write_job(self, findings):
        self.jobs.write_text(json.dumps({"jobs": [{
            "profile_path": str(self.profile), "source_profile_sha256": digest(self.original),
            "output": str(self.output), "findings": findings}]}))

    def reject_first(self):
        with self.assertRaises(RuntimeError):
            revise(self.original, self.findings, self.output, self.client)
        self.assertEqual(self.client.calls, 1)

    def run_queue(self, recovery=None):
        # All inference is replaced by local deterministic clients. The queue
        # still exercises real revision contracts, guards and saved receipts.
        arguments = ["queue", "--runtime", str(self.runtime), "--jobs", str(self.jobs),
                     "--key-file", "unused", "--backoff-seconds", "30"]
        with (patch.object(sys, "argv", arguments), patch.object(sys, "path", list(sys.path)),
              patch("inference_client.GroundedClient", return_value=self.client) as construct,
              patch("recover_rate_limit.recover", side_effect=recovery) as recover_call,
              patch.object(queue.time, "sleep"), patch("builtins.print")):
            self.construct, self.recover_call = construct, recover_call
            queue.main()

    def test_unlisted_runtime_source_stops_before_constructing_client(self):
        (self.runtime / "src" / "unlisted.py").write_text("# not in manifest\n")
        with self.assertRaisesRegex(ValueError, "Unexpected or missing source"):
            self.run_queue()
        self.construct.assert_not_called()
        self.recover_call.assert_not_called()
        self.assertEqual(self.client.calls, 0)

    def test_changed_runtime_source_stops_before_constructing_client(self):
        self.runtime_source.write_text("# changed source\n")
        with self.assertRaisesRegex(ValueError, "runtime changed"):
            self.run_queue()
        self.construct.assert_not_called()
        self.recover_call.assert_not_called()

    def test_changed_findings_never_recover_old_rejection(self):
        self.reject_first()
        changed = copy.deepcopy(self.findings)
        changed[0]["replacement"] = "river den rivna osten"
        self.write_job(changed)
        with self.assertRaisesRegex(ValueError, "Preserved revision evidence differs"):
            self.run_queue()
        self.recover_call.assert_not_called()
        self.assertEqual(self.client.calls, 1)

    def test_changed_request_configuration_never_recovers_old_request(self):
        self.reject_first()
        self.client.reasoning_effort = "medium"
        with self.assertRaisesRegex(ValueError, "Dispatch marker"):
            self.run_queue()
        self.recover_call.assert_not_called()
        self.assertEqual(self.client.calls, 1)

    def recovery_with_answer(self, answer):
        def replay(*args, **kwargs):
            return recover(*args, **kwargs, client_factory=lambda *a, **k: answer)
        return replay

    def test_checked_resume_recovers_exact_rejection_without_accepting_prose(self):
        self.reject_first()
        original_files = {p: p.read_bytes() for p in self.output.rglob("*") if p.is_file()}
        answer = Client(expected_patch(self.original, self.findings))
        self.run_queue(self.recovery_with_answer(answer))
        self.assertEqual(self.recover_call.call_count, 1)
        self.assertEqual(answer.calls, 1)
        self.assertEqual(self.client.calls, 1)
        for path, before in original_files.items():
            self.assertEqual(path.read_bytes(), before)
        verified = verify_revision(self.original, self.output, require_review=False)
        self.assertIsNone(verified["review"])
        with self.assertRaisesRegex(ValueError, "separate complete editorial"):
            verify_revision(self.original, self.output)

    def test_uncertain_transport_failure_never_recovers(self):
        self.client.error = 'Inference failed: [{"status":"transport","detail":"timeout"}]'
        self.reject_first()
        with self.assertRaisesRegex(ValueError, "terminal uncertain"):
            self.run_queue()
        self.recover_call.assert_not_called()
        self.assertEqual(self.client.calls, 1)

    def test_new_explicit500_has_separate_invocation_and_unknown_prior_usage(self):
        self.client.error = HTTP500
        answer = Client(expected_patch(self.original, self.findings))
        self.run_queue(self.recovery_with_answer(answer))
        self.assertEqual(self.client.calls, 1)
        self.assertEqual(answer.calls, 1)
        self.assertTrue(self.recover_call.call_args.kwargs["server_error_retry"])
        folder = self.output / self.original["id"] / "stages" / self.original["id"]
        saved = json.loads((folder / "narrative_polish.attempt1.json").read_text())
        self.assertTrue(saved["recovery"]["prior_generation_and_usage_unknown"])
        self.assertEqual(saved["recovery"]["version"], "explicit-500-new-invocation-1")
        verify_revision(self.original, self.output, require_review=False)

    def test_mixed429_then500_recovers_with_new_runtime_and_keeps_separate_review_gate(self):
        self.reject_first()
        rejected500 = RejectedClient(HTTP500)
        answer = Client(expected_patch(self.original, self.findings))
        clients = iter([rejected500, answer])
        def replay(*args, **kwargs):
            client = next(clients)
            return recover(*args, **kwargs, client_factory=lambda *a, **k: client)
        self.run_queue(replay)
        self.assertEqual(self.recover_call.call_count, 2)
        self.assertEqual(rejected500.calls, 1)
        self.assertEqual(answer.calls, 1)
        folder = self.output / self.original['id'] / 'stages' / self.original['id']
        saved = json.loads((folder / 'narrative_polish.attempt1.json').read_text())
        self.assertEqual(saved['recovery']['version'], 'explicit-mixed-http-new-invocation-1')
        self.assertTrue(saved['recovery']['prior_generation_and_usage_unknown'])
        self.assertIsNone(verify_revision(self.original, self.output, require_review=False)['review'])

    def test_preserved_v1_runtime_receives_original429_policy(self):
        self.reject_first()
        answer = Client(expected_patch(self.original, self.findings))
        # A v1 runtime has no mixed-contract capability. Its pure429 primitive
        # must receive False, because True historically meant original500 only.
        legacy = SimpleNamespace(explicit_http_error=recovery_contract.explicit_http_error,
                                 validate_recovery=recovery_contract.validate_recovery)
        with patch.dict(sys.modules, {'recovery_contract': legacy}):
            self.run_queue(self.recovery_with_answer(answer))
        self.assertIs(self.recover_call.call_args.kwargs['server_error_retry'], False)
        self.assertEqual(answer.calls, 1)
        verify_revision(self.original, self.output, require_review=False)


if __name__ == "__main__":
    unittest.main()
