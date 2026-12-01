"""Bounded batch policy uses real recovery receipts with no network calls."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import recover_rejected_batch as batch
import tests.test_rate_limit_recovery as fixtures
from recover_rate_limit import recover
from rich_pipeline import StageRunner


class RejectedBatchTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.RecoveryTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)

    def run_batch(self, errors, *, allow500):
        errors = iter(errors)
        policies = []
        def replay(*args, **kwargs):
            policies.append(kwargs['server_error_retry'])
            fixtures.Client.error = next(errors)
            return recover(*args, **kwargs, client_factory=fixtures.Client)
        args = ['batch', '--run', str(self.fixture.run), '--key-file', 'unused',
                '--max-invocations-per-request', '2', '--backoff-seconds', '30']
        if allow500:
            args.append('--allow-explicit-500')
        with (patch.object(sys, 'argv', args), patch.object(batch, 'recover', side_effect=replay),
              patch.object(batch.time, 'sleep'), patch('builtins.print')):
            batch.main()
        return policies

    def test_explicit500_optin_applies_after_initial429_within_same_bounded_pass(self):
        policies = self.run_batch(['Inference failed: [{"status":500}]', None], allow500=True)
        self.assertEqual(policies, [True, True])
        self.assertEqual(fixtures.Client.calls, 2)
        saved = json.loads((self.fixture.folder / 'life.attempt1.json').read_text())
        self.assertEqual(saved['recovery']['version'], 'explicit-mixed-http-new-invocation-1')
        StageRunner.validate_saved_attempt(self.fixture.folder, self.fixture.person, 'life', 1, saved, require=True)

    def test_no500_optin_stops_after_first_explicit500(self):
        self.assertEqual(self.run_batch(['Inference failed: [{"status":500}]'], allow500=False), [False])
        self.assertEqual(fixtures.Client.calls, 1)
        self.assertFalse((self.fixture.folder / 'life.attempt1.json').exists())

    def test_preexisting_legacy500_receipt_is_preserved_and_opted_in_on_next_pass(self):
        before = self.fixture.first_recovery_returns500(legacy=True)
        self.assertEqual(self.run_batch([None], allow500=True), [True])
        self.assertEqual(fixtures.Client.calls, 2)
        for name, value in before.items():
            self.assertEqual((self.fixture.folder / name).read_bytes(), value)


if __name__ == '__main__':
    unittest.main()
