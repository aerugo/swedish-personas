"""Transport safeguards using fake tokens and mocked HTTP only.

This suite never reads the user's inference credential, contacts a server or
executes contents of a credential file. Temporary files contain invented tokens.
"""
import hashlib
import io
import json
import os
import socket
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError
from urllib.request import Request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import inference_client as ic

FAKE_TOKEN = "invented-unit-test-token.only-not-a-real-credential"
MESSAGES = [{"role": "user", "content": "Skriv en kort svensk mening."}]


def response(content="Ett test."):
    body = {"choices": [{"message": {"content": content}}], "model": "fake-model",
            "usage": {"completion_tokens": 4}}
    return io.BytesIO(json.dumps(body, ensure_ascii=False).encode())


def http_error(code, body):
    return HTTPError(ic.NVIDIA_URL + "/chat/completions", code, "Synthetic HTTP error", {}, io.BytesIO(body.encode()))


class InferenceClientTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.key_file = Path(self.directory.name) / "fake-token.txt"
        self.key_file.write_text(FAKE_TOKEN)
        self.environment = patch.dict(os.environ, {}, clear=True)
        self.environment.start()
        self.opener = MagicMock()
        self.build_opener = patch.object(ic.urllib.request, "build_opener", return_value=self.opener)
        self.build_opener_mock = self.build_opener.start()
        self.sleep = patch.object(ic.time, "sleep")
        self.sleep_mock = self.sleep.start()

    def tearDown(self):
        self.sleep.stop()
        self.build_opener.stop()
        self.environment.stop()
        self.directory.cleanup()

    def client(self):
        return ic.GroundedClient("fake-model", key_file=self.key_file, timeout=17)

    def test_plain_and_assignment_credentials_are_data(self):
        for value in (FAKE_TOKEN, "  " + FAKE_TOKEN + "\n", "NVIDIA_API_KEY=" + FAKE_TOKEN,
                      'NVIDIA_API_KEY="' + FAKE_TOKEN + '"', "NVIDIA_API_KEY='" + FAKE_TOKEN + "'"):
            self.key_file.write_text(value)
            self.assertEqual(ic.read_key(self.key_file), FAKE_TOKEN)
        self.opener.open.assert_not_called()

    def test_padded_bare_token_is_not_misread_as_variable_assignment(self):
        for token in ("YWJjZA==", "YWJjZGU="):  # invented base64 strings, not credentials
            self.key_file.write_text(token)
            self.assertEqual(ic.read_key(self.key_file), token)

    def test_shell_expressions_multiline_and_invalid_values_fail_without_execution(self):
        marker = Path(self.directory.name) / "must-not-exist"
        inputs = ["NVIDIA_API_KEY=$(touch " + str(marker) + ")",
                  "NVIDIA_API_KEY=`touch " + str(marker) + "`",
                  FAKE_TOKEN + "\nANOTHER_KEY=value", "", "Bearer " + FAKE_TOKEN,
                  "NVIDIA_API_KEY=token; touch " + str(marker)]
        for value in inputs:
            self.key_file.write_text(value)
            with self.assertRaises(ValueError) as caught:
                ic.read_key(self.key_file)
            if value:
                self.assertNotIn(value, str(caught.exception))
            self.assertFalse(marker.exists())
        self.opener.open.assert_not_called()

    def test_remote_endpoint_is_exactly_authorized_nvidia(self):
        rejected = ["https://example.com/v1", "http://inference-api.nvidia.com/v1",
                    "https://inference-api.nvidia.com.evil.example/v1",
                    "https://inference-api.nvidia.com/v1/extra",
                    "https://user:password@inference-api.nvidia.com/v1",
                    "https://inference-api.nvidia.com/v1?api_key=value",
                    "https://inference-api.nvidia.com/v1#fragment",
                    "file:///tmp/server", "http://localhost.evil.example/v1"]
        for endpoint in rejected:
            with self.assertRaises(ValueError):
                ic.GroundedClient("fake", endpoint, self.key_file)
        self.assertEqual(ic.GroundedClient("fake", ic.NVIDIA_URL + "/", self.key_file).url, ic.NVIDIA_URL)
        self.opener.open.assert_not_called()

    def test_remote_requires_explicit_credential_but_local_can_run_without_one(self):
        with self.assertRaisesRegex(ValueError, "key-file"):
            ic.GroundedClient("fake")
        for endpoint in ("http://127.0.0.1:8000/v1", "http://localhost:8000/v1", "http://[::1]:8000/v1"):
            self.assertIsNone(ic.GroundedClient("fake", endpoint).key_file)
        with patch.dict(os.environ, {"PERSONAS_KEY_FILE": str(self.key_file)}):
            self.assertEqual(ic.GroundedClient("fake").key_file, str(self.key_file))

    def test_authentication_is_sent_but_never_saved_in_receipt(self):
        self.opener.open.return_value = response()
        receipt = self.client().chat(MESSAGES, temperature=0.2, max_tokens=32)
        request = self.opener.open.call_args.args[0]
        self.assertEqual(request.get_header("Authorization"), "Bearer " + FAKE_TOKEN)
        self.assertEqual(request.full_url, ic.NVIDIA_URL + "/chat/completions")
        self.assertEqual(self.opener.open.call_args.kwargs["timeout"], 17)
        self.assertEqual(receipt["request_sha256"], hashlib.sha256(request.data).hexdigest())
        self.assertEqual(receipt["request"], json.loads(request.data))
        encoded = json.dumps(receipt)
        self.assertNotIn(FAKE_TOKEN, encoded)
        self.assertNotIn("Authorization", encoded)
        self.assertNotIn(str(self.key_file), encoded)
        self.assertIsInstance(self.build_opener_mock.call_args.args[0], ic.NoRedirect)

    def test_echoed_token_is_redacted_from_text_and_full_response(self):
        self.opener.open.return_value = response("accidental echo: " + FAKE_TOKEN)
        receipt = self.client().chat(MESSAGES)
        self.assertNotIn(FAKE_TOKEN, json.dumps(receipt))
        self.assertIn("[REDACTED]", receipt["text"])
        self.assertIn("[REDACTED]", receipt["response"]["choices"][0]["message"]["content"])

    def test_json_escaped_token_is_redacted_after_parsing(self):
        encoded_token = "".join("\\u%04x" % ord(character) for character in FAKE_TOKEN)
        body = '{"choices":[{"message":{"content":"' + encoded_token + '"}}]}'
        self.opener.open.return_value = io.BytesIO(body.encode())
        receipt = self.client().chat(MESSAGES)
        self.assertNotIn(FAKE_TOKEN, json.dumps(receipt))
        self.assertEqual(receipt["text"], "[REDACTED]")

    def test_json_escaped_error_body_and_nested_echoes_are_redacted(self):
        encoded_token = "".join("\\u%04x" % ord(character) for character in FAKE_TOKEN)
        self.opener.open.side_effect = http_error(401, '{"error":"' + encoded_token + '"}')
        with self.assertRaises(RuntimeError) as caught:
            self.client().chat(MESSAGES)
        self.assertNotIn(FAKE_TOKEN, str(caught.exception))
        self.assertNotIn(encoded_token, str(caught.exception))
        self.assertIn("[REDACTED]", str(caught.exception))
        nested = {"choices": [{"message": {"content": encoded_token}}], FAKE_TOKEN: [FAKE_TOKEN]}
        self.opener.open.side_effect = None
        self.opener.open.return_value = io.BytesIO(json.dumps(nested).encode())
        receipt = self.client().chat(MESSAGES)
        self.assertEqual(receipt["text"], "[REDACTED]")
        self.assertIn("[REDACTED]", receipt["response"])
        self.assertNotIn(FAKE_TOKEN, json.dumps(receipt))

    def test_redirect_handler_never_constructs_a_followup_request(self):
        request = Request(ic.NVIDIA_URL, headers={"Authorization": "Bearer " + FAKE_TOKEN})
        self.assertIsNone(ic.NoRedirect().redirect_request(request, None, 302, "Found", {}, "https://example.com/steal"))
        self.opener.open.side_effect = http_error(302, "redirect rejected")
        with self.assertRaises(RuntimeError):
            self.client().chat(MESSAGES)
        self.assertEqual(self.opener.open.call_count, 1)
        self.sleep_mock.assert_not_called()

    def test_retryable_http_errors_are_bounded_and_redacted_in_success_receipt(self):
        self.opener.open.side_effect = [http_error(503, "echo " + FAKE_TOKEN), http_error(429, "rate limited"), response()]
        receipt = self.client().chat(MESSAGES)
        self.assertEqual(self.opener.open.call_count, 3)
        self.assertEqual([call.args[0] for call in self.sleep_mock.call_args_list], [2, 4])
        self.assertEqual([e["status"] for e in receipt["transport_errors"]], [503, 429])
        self.assertNotIn(FAKE_TOKEN, json.dumps(receipt))
        self.assertIn("[REDACTED]", receipt["transport_errors"][0]["detail"])

    def test_fatal_http_error_stops_immediately_without_leaking_token(self):
        self.opener.open.side_effect = http_error(401, "bad token " + FAKE_TOKEN)
        with self.assertRaises(RuntimeError) as caught:
            self.client().chat(MESSAGES)
        self.assertEqual(self.opener.open.call_count, 1)
        self.sleep_mock.assert_not_called()
        self.assertNotIn(FAKE_TOKEN, str(caught.exception))
        self.assertIn("[REDACTED]", str(caught.exception))

    def test_transport_failures_stop_after_three_and_redact_exception_text(self):
        self.opener.open.side_effect = [URLError("echo " + FAKE_TOKEN), TimeoutError("echo " + FAKE_TOKEN), URLError("still down")]
        with self.assertRaises(RuntimeError) as caught:
            self.client().chat(MESSAGES)
        self.assertEqual(self.opener.open.call_count, 3)
        self.assertEqual([call.args[0] for call in self.sleep_mock.call_args_list], [2, 4])
        self.assertNotIn(FAKE_TOKEN, str(caught.exception))

    def test_repeated_transient_http_failure_is_also_bounded(self):
        self.opener.open.side_effect = [http_error(503, "down") for _ in range(3)]
        with self.assertRaises(RuntimeError):
            self.client().chat(MESSAGES)
        self.assertEqual(self.opener.open.call_count, 3)
        self.assertEqual(self.sleep_mock.call_count, 2)

    def test_python39_socket_timeout_uses_same_bounded_transport_retry(self):
        # Python 3.9 socket.timeout is NOT a subclass of TimeoutError.
        self.opener.open.side_effect = [socket.timeout("timed out"), response()]
        result = self.client().chat(MESSAGES)
        self.assertEqual(result["text"], "Ett test.")
        self.assertEqual(self.opener.open.call_count, 2)
        self.assertEqual(result["transport_errors"][0]["status"], "transport")

    def test_single_transport_attempt_never_retries_timeout_or_retryable_http(self):
        for failure in (socket.timeout("echo " + FAKE_TOKEN),
                        http_error(503, "echo " + FAKE_TOKEN),
                        http_error(429, "echo " + FAKE_TOKEN)):
            with self.subTest(failure=type(failure).__name__):
                before = self.opener.open.call_count
                self.opener.open.side_effect = failure
                with self.assertRaises(RuntimeError) as caught:
                    ic.GroundedClient("fake-model", key_file=self.key_file,
                                      max_transport_attempts=1).chat(MESSAGES)
                self.assertEqual(self.opener.open.call_count, before + 1)
                self.assertNotIn(FAKE_TOKEN, str(caught.exception))
                self.assertEqual(len(json.loads(str(caught.exception).split("Inference failed: ", 1)[1])), 1)
        self.sleep_mock.assert_not_called()

    def test_explicit_two_attempt_budget_is_local_and_recorded(self):
        self.opener.open.side_effect = [http_error(503, "down"), response()]
        receipt = ic.GroundedClient("fake-model", key_file=self.key_file, timeout=17,
                                   max_transport_attempts=2).chat(MESSAGES)
        self.assertEqual(self.opener.open.call_count, 2)
        self.assertEqual(receipt["http_attempts"], 2)
        self.assertEqual(receipt["transport_config"], {"max_attempts": 2, "timeout_seconds": 17})
        self.assertNotIn("transport_config", receipt["request"])
        self.assertNotIn("max_transport_attempts", receipt["request"])
        self.assertEqual([c.args[0] for c in self.sleep_mock.call_args_list], [2])

    def test_invalid_transport_limits_fail_before_dispatch(self):
        for value in (0, -1, 4, True, False, 1.0, "1", None):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "max_transport_attempts"):
                ic.GroundedClient("fake-model", key_file=self.key_file, max_transport_attempts=value)
        self.opener.open.assert_not_called()

    def test_completed_invalid_responses_are_preserved_as_failures_without_retry(self):
        for body in (b"not-json", b'{"choices": []}', b'{"choices":[{"message":{"content":null}}]}',
                     b'{"choices":[{"message":{"content":[{"type":"text","text":"part"}]}}]}',
                     b'{"choices":[{"message":{"content":"  "}}]}'):
            with self.subTest(body=body):
                self.opener.open.return_value = io.BytesIO(body)
                before = self.opener.open.call_count
                receipt = self.client().chat(MESSAGES)
                self.assertEqual(self.opener.open.call_count, before + 1)
                self.assertEqual(receipt["raw_response"], body.decode())
                self.assertTrue(ic.completion_failure(receipt))
                self.assertIn("completion_failure", receipt)
        self.sleep_mock.assert_not_called()

    def test_reasoning_only_length_response_retains_usage_and_redacts_every_copy(self):
        body = {"choices": [{"finish_reason": "length", "message": {
            "content": None, "reasoning_content": "private diagnostic " + FAKE_TOKEN}}],
            "usage": {"completion_tokens": 7000, "completion_tokens_details": {"reasoning_tokens": 7000}}}
        self.opener.open.return_value = io.BytesIO(json.dumps(body).encode())
        receipt = self.client().chat(MESSAGES, max_tokens=7000)
        self.assertIsNone(receipt["text"])
        self.assertEqual(receipt["usage"], body["usage"])
        self.assertEqual(receipt["response"]["choices"][0]["finish_reason"], "length")
        self.assertIn("finish_reason=length", ic.completion_failure(receipt))
        self.assertNotIn(FAKE_TOKEN, json.dumps(receipt))
        self.assertIn("[REDACTED]", receipt["raw_response"])
        self.assertEqual(self.opener.open.call_count, 1)
        self.sleep_mock.assert_not_called()

    def test_reasoning_effort_is_explicit_and_default_request_is_unchanged(self):
        for effort in (None, "none", "low", "high"):
            with self.subTest(effort=effort):
                self.opener.open.return_value = response()
                client = ic.GroundedClient("fake-model", key_file=self.key_file, reasoning_effort=effort)
                receipt = client.chat(MESSAGES)
                request = json.loads(self.opener.open.call_args.args[0].data)
                self.assertEqual(receipt["request"], request)
                if effort is None:
                    self.assertEqual(set(request), {"model", "messages", "temperature", "max_tokens", "stream"})
                else:
                    self.assertEqual(request["reasoning_effort"], effort)
        for effort in ("medium", "", False, []):
            with self.assertRaisesRegex(ValueError, "reasoning_effort"):
                ic.GroundedClient("fake-model", key_file=self.key_file, reasoning_effort=effort)

    def test_unspecified_thinking_preserves_exact_legacy_request_bytes(self):
        expected = json.dumps({"model": "fake-model", "messages": MESSAGES,
                               "temperature": 0.7, "max_tokens": 5000,
                               "stream": False}, ensure_ascii=False).encode("utf-8")
        for options in ({}, {"enable_thinking": None}):
            with self.subTest(options=options):
                self.opener.open.return_value = response()
                client = ic.GroundedClient("fake-model", key_file=self.key_file, **options)
                receipt = client.chat(MESSAGES)
                actual = self.opener.open.call_args.args[0].data
                self.assertEqual(actual, expected)
                self.assertEqual(receipt["request_sha256"], hashlib.sha256(expected).hexdigest())
                self.assertNotIn("chat_template_kwargs", receipt["request"])

    def test_explicit_thinking_boolean_reaches_transport_and_receipt_unchanged(self):
        for enabled in (False, True):
            with self.subTest(enabled=enabled):
                self.opener.open.return_value = response()
                client = ic.GroundedClient("fake-model", key_file=self.key_file,
                                           enable_thinking=enabled)
                receipt = client.chat(MESSAGES, temperature=1.0, max_tokens=8192)
                request = self.opener.open.call_args.args[0]
                sent = json.loads(request.data)
                self.assertEqual(set(sent), {"model", "messages", "temperature",
                                             "max_tokens", "stream", "chat_template_kwargs"})
                self.assertEqual(sent["chat_template_kwargs"], {"enable_thinking": enabled})
                self.assertIs(sent["chat_template_kwargs"]["enable_thinking"], enabled)
                self.assertEqual(sent["temperature"], 1.0)
                self.assertEqual(sent["max_tokens"], 8192)
                self.assertEqual(receipt["request"], sent)
                self.assertEqual(receipt["request_sha256"], hashlib.sha256(request.data).hexdigest())
                self.assertEqual(request.get_header("Authorization"), "Bearer " + FAKE_TOKEN)
                self.assertNotIn(FAKE_TOKEN, json.dumps(receipt))
                self.assertNotIn("Authorization", json.dumps(receipt))
                self.assertIsInstance(self.build_opener_mock.call_args.args[0], ic.NoRedirect)

    def test_thinking_rejects_non_boolean_values_before_transport(self):
        for enabled in (0, 1, 0.0, 1.0, "true", "false", "", [], {}, ()):
            with self.subTest(enabled=enabled):
                with self.assertRaisesRegex(ValueError, "enable_thinking"):
                    ic.GroundedClient("fake-model", key_file=self.key_file,
                                      enable_thinking=enabled)
        self.opener.open.assert_not_called()

    def test_thinking_and_reasoning_effort_remain_independent_explicit_options(self):
        self.opener.open.return_value = response()
        receipt = ic.GroundedClient("fake-model", key_file=self.key_file,
                                    reasoning_effort="high", enable_thinking=False).chat(MESSAGES)
        self.assertEqual(receipt["request"]["reasoning_effort"], "high")
        self.assertEqual(receipt["request"]["chat_template_kwargs"], {"enable_thinking": False})

    def test_enabled_thinking_redacts_reasoning_and_preserves_final_and_usage(self):
        body = {"choices": [{"finish_reason": "stop", "message": {
            "content": "Slutsvar.", "reasoning_content": "private diagnostic " + FAKE_TOKEN}}],
            "usage": {"prompt_tokens": 20, "completion_tokens": 12,
                      "completion_tokens_details": {"reasoning_tokens": 8}}}
        self.opener.open.return_value = io.BytesIO(json.dumps(body).encode())
        receipt = ic.GroundedClient("fake-model", key_file=self.key_file,
                                    enable_thinking=True).chat(MESSAGES)
        self.assertEqual(receipt["text"], "Slutsvar.")
        self.assertEqual(receipt["usage"], body["usage"])
        self.assertNotIn("completion_failure", receipt)
        self.assertNotIn(FAKE_TOKEN, json.dumps(receipt))
        self.assertIn("[REDACTED]", receipt["response"]["choices"][0]["message"]["reasoning_content"])
        self.assertIn("[REDACTED]", receipt["raw_response"])
        self.assertEqual(self.opener.open.call_count, 1)
        self.sleep_mock.assert_not_called()

    def test_enabled_thinking_never_substitutes_reasoning_for_missing_final(self):
        body = {"choices": [{"finish_reason": "stop", "message": {
            "content": None, "reasoning_content": "private diagnostic"}}],
            "usage": {"completion_tokens": 12, "completion_tokens_details": {"reasoning_tokens": 12}}}
        self.opener.open.return_value = io.BytesIO(json.dumps(body).encode())
        receipt = ic.GroundedClient("fake-model", key_file=self.key_file,
                                    enable_thinking=True).chat(MESSAGES)
        self.assertIsNone(receipt["text"])
        self.assertEqual(receipt["usage"], body["usage"])
        self.assertEqual(receipt["completion_failure"], "inference response contains no final text")
        self.assertEqual(self.opener.open.call_count, 1)
        self.sleep_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
