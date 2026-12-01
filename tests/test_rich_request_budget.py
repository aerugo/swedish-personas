"""Offline request-budget checks; no service calls or real credentials."""
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_request_budget as budget
from inference_client import GroundedClient, NVIDIA_URL

MESSAGES = [{"role": "system", "content": "Skriv på svenska."},
            {"role": "user", "content": "Bevara hela faktaunderlaget, även slutet: SLUTFAKTA."}]


def client(**options):
    return SimpleNamespace(model=budget.MODEL, url=NVIDIA_URL, **options)


class RequestBudgetTests(unittest.TestCase):
    def test_full_retry_can_fail_while_original_fits_without_altering_either(self):
        initial = copy.deepcopy(MESSAGES)
        retry = initial + [{"role": "assistant", "content": "utkast " * 26000 + "SLUT PÅ UTKAST"},
                           {"role": "user", "content": "Rätta JSON-formatet utan att tappa några fakta."}]
        before = copy.deepcopy(retry)
        first = budget.audit_request_budget(client(), initial, 0.7, 8192)
        repaired = budget.audit_request_budget(client(), retry, 0.7, 8192)
        self.assertTrue(first["dispatch_allowed"])
        self.assertFalse(repaired["dispatch_allowed"])
        self.assertGreater(repaired["estimated_prompt_tokens"], first["estimated_prompt_tokens"])
        self.assertEqual(repaired["roles"], ["system", "user", "assistant", "user"])
        self.assertEqual(repaired["message_count"], 4)
        self.assertEqual(repaired["max_tokens"], first["max_tokens"])
        self.assertFalse(repaired["messages_truncated"])
        self.assertFalse(repaired["output_allowance_reduced"])
        self.assertEqual(retry, before)
        self.assertEqual(initial, MESSAGES)
        self.assertNotEqual(repaired["request_sha256"], first["request_sha256"])

    def test_exact_reserve_boundary_preserves_requested_output(self):
        observed = budget.audit_request_budget(client(), MESSAGES, 0.7, 8192)
        maximum = budget.CONTEXT_LIMIT - observed["estimated_prompt_tokens"] - budget.SAFETY_RESERVE
        at_boundary = budget.audit_request_budget(client(), MESSAGES, 0.7, maximum)
        over_boundary = budget.audit_request_budget(client(), MESSAGES, 0.7, maximum + 1)
        self.assertEqual(at_boundary["estimated_headroom"], 64)
        self.assertTrue(at_boundary["dispatch_allowed"])
        self.assertIsNone(at_boundary["blocking_reason"])
        self.assertEqual(over_boundary["estimated_headroom"], 63)
        self.assertFalse(over_boundary["dispatch_allowed"])
        self.assertEqual(over_boundary["max_tokens"], maximum + 1)
        self.assertTrue(over_boundary["blocking_reason"])

    def test_mode_is_rendered_explicitly_and_omitted_request_stays_distinct(self):
        default = budget.audit_request_budget(client(), MESSAGES, 0.7, 8192)
        off = budget.audit_request_budget(client(enable_thinking=False), MESSAGES, 0.7, 8192)
        on = budget.audit_request_budget(client(enable_thinking=True), MESSAGES, 0.7, 8192)
        self.assertIsNone(default["requested_enable_thinking"])
        self.assertIs(off["requested_enable_thinking"], False)
        self.assertIs(on["requested_enable_thinking"], True)
        self.assertFalse(default["effective_template_enable_thinking"])
        self.assertTrue(on["effective_template_enable_thinking"])
        self.assertEqual(default["estimated_prompt_tokens"], off["estimated_prompt_tokens"])
        self.assertEqual(on["estimated_prompt_tokens"], off["estimated_prompt_tokens"] - 2)
        self.assertEqual(len({r["request_sha256"] for r in (default, off, on)}), 3)

    def test_hash_matches_actual_client_request_including_optional_settings(self):
        fake_key = "fake-budget-test-token-never-a-real-credential"
        with tempfile.TemporaryDirectory() as temporary:
            key_path = Path(temporary) / "key.txt"
            key_path.write_text(fake_key)
            for thinking, effort in ((None, None), (False, None), (True, None), (True, "high")):
                with self.subTest(thinking=thinking, effort=effort):
                    transport = GroundedClient(budget.MODEL, key_file=key_path,
                                               enable_thinking=thinking, reasoning_effort=effort)
                    check = budget.audit_request_budget(transport, MESSAGES, 0.7, 8192)
                    opener = MagicMock()
                    opener.open.return_value = io.BytesIO(json.dumps({"choices": [{
                        "finish_reason": "stop", "message": {"content": "Ett svar."}}],
                        "usage": {"completion_tokens": 4}}).encode())
                    with patch("inference_client.urllib.request.build_opener", return_value=opener):
                        receipt = transport.chat(MESSAGES, temperature=0.7, max_tokens=8192)
                    self.assertEqual(check["request_sha256"], receipt["request_sha256"])
                    self.assertEqual(check["messages_sha256"], budget._digest(receipt["request"]["messages"]))
                    serialized = json.dumps(check)
                    self.assertNotIn(fake_key, serialized)
                    self.assertNotIn("Authorization", serialized)
                    self.assertNotIn("SLUTFAKTA", serialized)

    def test_other_models_and_unconfigured_endpoints_have_no_gemma_limit_claim(self):
        with patch.object(budget, "_assets", side_effect=AssertionError("Must not load assets")):
            for candidate in (SimpleNamespace(model="other-model", url=NVIDIA_URL),
                              SimpleNamespace(model=budget.MODEL, url="http://localhost:8000/v1"),
                              SimpleNamespace(model=budget.MODEL), SimpleNamespace()):
                self.assertIsNone(budget.audit_request_budget(candidate, MESSAGES, 0.7, 8192))

    def test_invalid_or_unaccounted_message_structures_fail_explicitly(self):
        invalid = ([], {}, [{"role": "tool", "content": "result"}],
                   [{"role": "user", "content": [{"type": "text", "text": "hello"}]}],
                   [{"role": "user", "content": None}],
                   [{"role": "user", "content": "text", "name": "extra"}],
                   [{"role": "assistant", "content": "text", "reasoning_content": "extra"}],
                   [{"role": "user"}])
        for messages in invalid:
            with self.subTest(messages=messages), self.assertRaises(ValueError):
                budget.audit_request_budget(client(), messages, 0.7, 8192)

    def test_invalid_output_temperature_and_mode_types_fail_explicitly(self):
        for maximum in (0, -1, True, 8192.0, "8192", None):
            with self.subTest(maximum=maximum), self.assertRaises(ValueError):
                budget.audit_request_budget(client(), MESSAGES, 0.7, maximum)
        for temperature in (-1, float("nan"), float("inf"), True, "0.7", None):
            with self.subTest(temperature=temperature), self.assertRaises(ValueError):
                budget.audit_request_budget(client(), MESSAGES, temperature, 8192)
        for mode in (0, 1, "false", [], {}):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                budget.audit_request_budget(client(enable_thinking=mode), MESSAGES, 0.7, 8192)

    def test_pinned_asset_mismatch_blocks_instead_of_silently_estimating(self):
        budget._assets.cache_clear()
        try:
            with patch.dict(budget.PINNED_ASSETS, {"tokenizer.json": "0" * 64}):
                with self.assertRaisesRegex(ValueError, "Pinned Gemma asset hash mismatch"):
                    budget.audit_request_budget(client(), MESSAGES, 0.7, 8192)
        finally:
            budget._assets.cache_clear()

    def test_manifest_metadata_is_json_safe_bound_and_independently_mutable(self):
        first = budget.budget_metadata()
        self.assertEqual(first["tokenizer_revision"], budget.TOKENIZER_REVISION)
        self.assertEqual(len(first["source_hashes"]), 6)
        for name in ("tokenizers", "jinja2"):
            self.assertTrue(first["runtime_versions"][name])
        json.dumps(first, allow_nan=False)
        first["source_hashes"].clear()
        first["runtime_versions"].clear()
        self.assertEqual(len(budget.budget_metadata()["source_hashes"]), 6)
        self.assertTrue(budget.budget_metadata()["runtime_versions"])

    @unittest.skipUnless((ROOT / "artifacts/rich/gemma_explicit_mode_probe_v1/summary.json").exists(),
                         "Archived hosted-mode probe not available")
    def test_both_actual_mode_probe_counts_match_saved_provider_usage(self):
        run = ROOT / "artifacts/rich/gemma_explicit_mode_probe_v1"
        for arm in ("false", "true"):
            receipt = json.loads((run / arm / "receipt.json").read_text())
            request = receipt["request"]
            check = budget.audit_request_budget(client(enable_thinking=arm == "true"),
                request["messages"], request["temperature"], request["max_tokens"])
            self.assertEqual(check["estimated_prompt_tokens"], receipt["response"]["usage"]["prompt_tokens"])
            self.assertEqual(check["request_sha256"], receipt["request_sha256"])

    @unittest.skipUnless((ROOT / "artifacts/rich/gemma_decoding_v1_four/summary.json").exists(),
                         "Archived factorial receipts not available")
    def test_all_sixteen_saved_biography_counts_match_provider_in_both_modes(self):
        paths = sorted((ROOT / "artifacts/rich/gemma_decoding_v1_four/arms").glob(
            "*/stages/*/prose.attempt1.json"))
        self.assertEqual(len(paths), 16)
        for path in paths:
            receipt = json.loads(path.read_text())["receipt"]
            request = receipt["request"]
            check = budget.audit_request_budget(client(
                enable_thinking=request["chat_template_kwargs"]["enable_thinking"]),
                request["messages"], request["temperature"], request["max_tokens"])
            self.assertEqual(check["estimated_prompt_tokens"], receipt["usage"]["prompt_tokens"])
            self.assertEqual(check["request_sha256"], receipt["request_sha256"])
            self.assertTrue(check["dispatch_allowed"])


if __name__ == "__main__":
    unittest.main()
