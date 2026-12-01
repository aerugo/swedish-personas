"""Actual client + stage/export integration with mocked HTTP; no live inference."""
import copy
import io
import json
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from inference_client import GroundedClient
import rich_pipeline as rp
from rich_export import _stage
from rich_run_inputs import request_policy


class TransportBudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.client = GroundedClient('offline-budget-model', url='http://localhost:8099/v1',
                                    timeout=12, max_transport_attempts=1)
        self.opener = MagicMock()
        self.opener.open.return_value = io.BytesIO(json.dumps({
            'choices': [{'message': {'content': '{"ok":true}'}, 'finish_reason': 'stop'}],
            'usage': {'total_tokens': 9}}).encode())
        self.open_patch = patch('inference_client.urllib.request.build_opener', return_value=self.opener)
        self.open_patch.start()
        self.budget_patch = patch('rich_request_budget.audit_request_budget', return_value=None)
        self.budget_patch.start()
        self.sleep_patch = patch('inference_client.time.sleep')
        self.sleep = self.sleep_patch.start()

    def tearDown(self):
        self.sleep_patch.stop(); self.budget_patch.stop(); self.open_patch.stop(); self.tmp.cleanup()

    def run_stage(self, root=None, reuse=None):
        return rp.StageRunner(root or self.root, self.client, reuse_run=reuse).run(
            'a', 'teststage', 'system', {'fact': True}, lambda value: [])

    def read(self, name):
        return json.loads((self.root/'stages/a'/name).read_text())

    def manifest(self):
        return {'model': self.client.model, 'recipe': rp.RECIPE,
                'source_code_hashes': rp.source_code_hashes(),
                'request_policy': request_policy(self.client.model),
                'transport_config': self.client.transport_config()}

    def test_success_binds_dispatch_budget_receipt_resume_and_export(self):
        self.assertEqual(self.run_stage(), {'ok': True})
        for name in ['teststage.dispatch1.json', 'teststage.budget1.json']:
            self.assertEqual(self.read(name)['transport_config'], self.client.transport_config())
        envelope = self.read('teststage.attempt1.json')
        self.assertEqual(envelope['receipt']['http_attempts'], 1)
        self.assertEqual(self.run_stage(), {'ok': True})
        self.assertEqual(self.opener.open.call_count, 1)
        self.assertEqual(_stage(self.root, 'a', 'teststage', self.manifest())[0], {'ok': True})
        self.client.max_transport_attempts = 2
        with self.assertRaisesRegex(ValueError, 'Stage inputs changed'):
            self.run_stage()
        with self.assertRaisesRegex(ValueError, 'transport policy differs'):
            _stage(self.root, 'a', 'teststage', self.manifest())
        self.assertEqual(self.opener.open.call_count, 1)

    def test_transport_failure_is_once_and_retained_despite_three_stage_attempts(self):
        self.opener.open.side_effect = socket.timeout('test timeout')
        with self.assertRaisesRegex(RuntimeError, 'Inference failed'):
            self.run_stage()
        failed = self.read('teststage.failure1.json')
        self.assertEqual(failed['transport_config']['max_attempts'], 1)
        self.assertTrue(failed['usage_unknown'])
        self.assertEqual(self.opener.open.call_count, 1)
        self.sleep.assert_not_called()
        with self.assertRaisesRegex(ValueError, 'terminal uncertain'):
            self.run_stage()
        self.assertEqual(self.opener.open.call_count, 1)

    def test_same_policy_replays_without_dispatch_different_policy_does_not(self):
        self.run_stage()
        receipt = self.read('teststage.attempt1.json')['receipt']
        self.assertEqual(self.run_stage(self.root/'replay', reuse=self.root), {'ok': True})
        self.assertFalse((self.root/'replay/stages/a/teststage.dispatch1.json').exists())
        self.assertEqual(self.opener.open.call_count, 1)
        self.client.max_transport_attempts = 2
        runner = rp.StageRunner(self.root/'other', self.client, reuse_run=self.root)
        self.assertIsNone(runner.matching_prior_receipt('a', 'teststage', receipt['request']['messages'], .7, 6000))

    def test_export_rejects_http_count_beyond_declared_budget_even_with_rehashed_receipt(self):
        self.run_stage()
        folder = self.root/'stages/a'
        envelope = self.read('teststage.attempt1.json')
        envelope['receipt']['http_attempts'] = 2
        envelope['receipt']['transport_errors'] = [{'status': 503}]
        envelope['request_guard']['receipt_sha256'] = rp.digest(envelope['receipt'])
        (folder/'teststage.attempt1.json').write_text(json.dumps(envelope))
        with self.assertRaisesRegex(ValueError, 'HTTP attempt count violates'):
            _stage(self.root, 'a', 'teststage', self.manifest())


if __name__ == '__main__':
    unittest.main()
