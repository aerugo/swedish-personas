import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from inference_client import GroundedClient


class SafeRetryTests(unittest.TestCase):
    def client(self):
        return GroundedClient("test", url="http://127.0.0.1:8000/v1", max_transport_attempts=3,
                              retry_policy="safe-rejections")

    def rejection(self, code=429, retry_after="3"):
        return urllib.error.HTTPError("http://127.0.0.1:8000/v1/chat/completions", code,
                                      "test", {"Retry-After": retry_after}, io.BytesIO(b'{"error":"test"}'))

    def success(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}],
            "usage": {"total_tokens": 9}}).encode()
        return response

    def test_explicit_429_retries_with_requested_delay_and_records_all_attempts(self):
        opener = MagicMock()
        opener.open.side_effect = [self.rejection(), self.success()]
        with patch("inference_client.urllib.request.build_opener", return_value=opener), patch("inference_client.time.sleep") as sleep:
            receipt = self.client().chat([])
        sleep.assert_called_once_with(3.0)
        self.assertEqual(receipt["http_attempts"], 2)
        self.assertEqual(receipt["transport_errors"][0]["status"], 429)
        self.assertEqual(receipt["transport_config"]["retry_policy"], "safe-rejections")

    def test_timeout_and_server_failure_never_redispatch(self):
        for error in (TimeoutError("unknown"), urllib.error.URLError("unknown"), self.rejection(500)):
            opener = MagicMock()
            opener.open.side_effect = error
            with patch("inference_client.urllib.request.build_opener", return_value=opener), patch("inference_client.time.sleep") as sleep:
                with self.assertRaises(RuntimeError):
                    self.client().chat([])
            self.assertEqual(opener.open.call_count, 1)
            sleep.assert_not_called()

    def test_rate_limit_budget_is_finite(self):
        opener = MagicMock()
        opener.open.side_effect = [self.rejection(), self.rejection(), self.rejection()]
        with patch("inference_client.urllib.request.build_opener", return_value=opener), patch("inference_client.time.sleep") as sleep:
            with self.assertRaises(RuntimeError):
                self.client().chat([])
        self.assertEqual(opener.open.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    def test_long_retry_after_quarantines_instead_of_waiting_or_retrying_early(self):
        opener = MagicMock()
        opener.open.side_effect = self.rejection(retry_after="3600")
        with patch("inference_client.urllib.request.build_opener", return_value=opener), patch("inference_client.time.sleep") as sleep:
            with self.assertRaises(RuntimeError):
                self.client().chat([])
        self.assertEqual(opener.open.call_count, 1)
        sleep.assert_not_called()

    def test_legacy_transport_contract_is_unchanged(self):
        client = GroundedClient("test", url="http://127.0.0.1:8000/v1")
        self.assertEqual(client.transport_config(), {"max_attempts": 3, "timeout_seconds": 180})

    def test_drain_after_rejection_starts_no_retry(self):
        opener = MagicMock()
        opener.open.side_effect = self.rejection()
        client = self.client()
        client.stop_requested = lambda: True
        with patch("inference_client.urllib.request.build_opener", return_value=opener), patch("inference_client.time.sleep") as sleep:
            with self.assertRaises(RuntimeError):
                client.chat([])
        self.assertEqual(opener.open.call_count, 1)
        sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
