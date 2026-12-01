"""Offline proofs of context refusal and durable at-most-once stage dispatch."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rich_pipeline as rp


class RecordedClient:
    model = "offline-dispatch-test"
    url = "offline://dispatch-test"
    reasoning_effort = None
    enable_thinking = None

    def __init__(self, answers=None, error=None):
        self.answers = answers or [{"ok": True}]
        self.error = error
        self.calls = []

    def chat(self, messages, *, temperature, max_tokens):
        request = {"model": self.model, "messages": copy.deepcopy(messages),
                   "temperature": temperature, "max_tokens": max_tokens, "stream": False}
        if self.reasoning_effort is not None:
            request["reasoning_effort"] = self.reasoning_effort
        if self.enable_thinking is not None:
            request["chat_template_kwargs"] = {"enable_thinking": self.enable_thinking}
        self.calls.append(request)
        if self.error:
            raise self.error
        text = json.dumps(self.answers[min(len(self.calls) - 1, len(self.answers) - 1)])
        return {"text": text, "model": self.model, "endpoint": self.url,
                "request": request, "usage": {"prompt_tokens": 17, "completion_tokens": 4},
                "response": {"choices": [{"finish_reason": "stop", "message": {"content": text}}]}}


class StageDispatchTests(unittest.TestCase):
    def test_retry_compacts_valid_json_but_retains_raw_receipt_and_full_budget(self):
        raw = '{\n  "ok": false,\n  "text": "Saga sitter kvar  vid bordet.\\nNästa rad."\n}'

        class PrettyClient(RecordedClient):
            def chat(self, messages, *, temperature, max_tokens):
                receipt = super().chat(messages, temperature=temperature, max_tokens=max_tokens)
                if len(self.calls) == 1:
                    receipt["text"] = raw
                    receipt["response"]["choices"][0]["message"]["content"] = raw
                return receipt

        client = PrettyClient([{"ok": False}, {"ok": True}])
        with tempfile.TemporaryDirectory() as tmp:
            check = lambda value: [] if value["ok"] else ["fix ok"]
            self.assertEqual(self.run_stage(tmp, client, validate=check, max_tokens=8192), {"ok": True})
            first = self.read(tmp, "life.attempt1.json")
            second = self.read(tmp, "life.attempt2.json")
            self.assertEqual(first["receipt"]["text"], raw)
            compact = second["receipt"]["request"]["messages"][2]["content"]
            self.assertNotEqual(compact, raw)
            self.assertEqual(json.loads(compact), json.loads(raw))
            self.assertIn("kvar  vid", compact)
            self.assertEqual(client.calls[0]["messages"][1]["content"], '{"fact":false,"zero":0}')
            self.assertEqual([c["max_tokens"] for c in client.calls], [8192, 8192])
            self.assertEqual(self.run_stage(tmp, client, validate=check, max_tokens=8192), {"ok": True})
            self.assertEqual(len(client.calls), 2)
            self.assertEqual(self.read(tmp, "life.attempt1.json"), first)

    def run_stage(self, directory, client, **kwargs):
        return rp.StageRunner(directory, client, reuse_run=kwargs.pop("reuse_run", None)).run(
            "person", "life", "system", {"fact": False, "zero": 0},
            kwargs.pop("validate", lambda value: []), **kwargs)

    def folder(self, directory):
        return Path(directory) / "stages/person"

    def read(self, directory, name):
        return json.loads((self.folder(directory) / name).read_text())

    def test_success_and_received_orphan_resume_without_budget_or_dispatch(self):
        client = RecordedClient()
        with tempfile.TemporaryDirectory() as tmp, patch(
                "rich_request_budget.audit_request_budget", return_value={"dispatch_allowed": True}) as audit:
            self.assertEqual(self.run_stage(tmp, client), {"ok": True})
            folder = self.folder(tmp)
            self.assertTrue((folder / "life.dispatch1.json").is_file())
            self.assertTrue((folder / "life.budget1.json").is_file())
            original = (folder / "life.attempt1.json").read_bytes()
            self.assertEqual(self.run_stage(tmp, client), {"ok": True})
            (folder / "life.json").unlink()  # received response, stage commit interrupted
            self.assertEqual(self.run_stage(tmp, client), {"ok": True})
            self.assertEqual(audit.call_count, 1)
            self.assertEqual(len(client.calls), 1)
            self.assertEqual((folder / "life.attempt1.json").read_bytes(), original)
            self.assertEqual(len(list(folder.glob("life.attempt*.json"))), 1)

    def test_crash_after_marker_before_client_is_terminal_even_with_prior_replay(self):
        client = RecordedClient()
        original_write = rp.StageRunner._durable_json_new
        with tempfile.TemporaryDirectory() as tmp:
            prior, current = Path(tmp) / "prior", Path(tmp) / "current"
            self.run_stage(prior, client)

            def crash_after_publish(path, value):
                original_write(path, value)
                if path.name == "life.dispatch1.json":
                    raise KeyboardInterrupt("crash before chat")

            with patch.object(rp.StageRunner, "_durable_json_new", side_effect=crash_after_publish):
                with self.assertRaises(KeyboardInterrupt):
                    self.run_stage(current, client)
            self.assertEqual(len(client.calls), 1)
            for _ in range(2):
                with self.assertRaisesRegex(ValueError, "terminal uncertain"):
                    self.run_stage(current, client, reuse_run=prior)
            self.assertEqual(len(client.calls), 1)
            self.assertFalse((self.folder(current) / "life.attempt1.json").exists())

    def test_transport_exception_retains_failure_and_never_resubmits(self):
        client = RecordedClient(error=RuntimeError("simulated transport uncertainty"))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(RuntimeError, "transport uncertainty"):
                self.run_stage(tmp, client)
            failure = self.read(tmp, "life.failure1.json")
            self.assertTrue(failure["dispatched"])
            self.assertFalse(failure["received_response"])
            self.assertTrue(failure["usage_unknown"])
            with self.assertRaisesRegex(ValueError, "terminal uncertain"):
                self.run_stage(tmp, client)
            self.assertEqual(len(client.calls), 1)

    def test_response_without_persisted_receipt_is_not_requeried(self):
        client = RecordedClient()
        original_write = rp.StageRunner._durable_json_new
        with tempfile.TemporaryDirectory() as tmp:
            def fail_receipt_commit(path, value):
                if path.name == "life.attempt1.json":
                    raise OSError("simulated disk error")
                return original_write(path, value)
            with patch.object(rp.StageRunner, "_durable_json_new", side_effect=fail_receipt_commit):
                with self.assertRaisesRegex(OSError, "disk error"):
                    self.run_stage(tmp, client)
            failure = self.read(tmp, "life.failure1.json")
            self.assertTrue(failure["received_response"])
            self.assertFalse(failure["receipt_persisted"])
            with self.assertRaisesRegex(ValueError, "terminal uncertain"):
                self.run_stage(tmp, client)
            self.assertEqual(len(client.calls), 1)

    def test_budget_blocks_before_dispatch_and_does_not_change_request(self):
        client = RecordedClient()
        with tempfile.TemporaryDirectory() as tmp, patch(
                "rich_request_budget.audit_request_budget",
                return_value={"dispatch_allowed": False, "estimated_headroom": -80}) as audit:
            for _ in range(2):
                with self.assertRaisesRegex(ValueError, "no dispatch made"):
                    self.run_stage(tmp, client, max_tokens=8192)
            self.assertEqual(client.calls, [])
            self.assertFalse((self.folder(tmp) / "life.dispatch1.json").exists())
            failure = self.read(tmp, "life.failure1.json")
            self.assertFalse(failure["dispatched"])
            self.assertFalse(failure["usage_unknown"])
            budget = self.read(tmp, "life.budget1.json")
            self.assertEqual(budget["request"]["max_tokens"], 8192)
            self.assertEqual(json.loads(budget["request"]["messages"][1]["content"]),
                             {"fact": False, "zero": 0})
            self.assertEqual(audit.call_args.args[3], 8192)

    def test_retry_budget_counts_actual_assistant_and_correction_messages(self):
        client = RecordedClient([{"ok": False}, {"ok": True}])
        counted = []
        def budget(client, messages, temperature, max_tokens):
            counted.append(copy.deepcopy(messages))
            return {"dispatch_allowed": len(messages) == 2, "roles": [m["role"] for m in messages]}
        with tempfile.TemporaryDirectory() as tmp, patch(
                "rich_request_budget.audit_request_budget", side_effect=budget):
            for _ in range(2):
                with self.assertRaisesRegex(ValueError, "no dispatch made"):
                    self.run_stage(tmp, client, validate=lambda value: [] if value["ok"] else ["fix ok"])
            self.assertEqual(len(client.calls), 1)
            self.assertEqual([m["role"] for m in counted[1]], ["system", "user", "assistant", "user"])
            self.assertEqual(json.loads(counted[1][2]["content"]), {"ok": False})
            self.assertIn("fix ok", counted[1][3]["content"])
            self.assertTrue((self.folder(tmp) / "life.attempt1.json").is_file())
            self.assertFalse((self.folder(tmp) / "life.dispatch2.json").exists())

    def test_tampered_guard_budget_and_receipt_are_rejected_without_more_calls(self):
        for filename, mutate in (
            ("life.dispatch1.json", lambda x: x["request"].update(max_tokens=1)),
            ("life.budget1.json", lambda x: x.update(budget={"dispatch_allowed": False})),
            ("life.attempt1.json", lambda x: x["receipt"]["usage"].update(completion_tokens=999)),
        ):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                client = RecordedClient()
                self.run_stage(tmp, client)
                path = self.folder(tmp) / filename
                data = json.loads(path.read_text()); mutate(data); path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    self.run_stage(tmp, client)
                self.assertEqual(len(client.calls), 1)

    def test_request_tamper_cannot_hide_behind_recomputed_receipt_hash(self):
        client = RecordedClient()
        with tempfile.TemporaryDirectory() as tmp:
            self.run_stage(tmp, client)
            path = self.folder(tmp) / "life.attempt1.json"
            data = json.loads(path.read_text())
            data["receipt"]["request"]["messages"][1]["content"] = '{"fact":true}'
            data["request_guard"]["receipt_sha256"] = rp.digest(data["receipt"])
            path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "Received request differs"):
                self.run_stage(tmp, client)
            self.assertEqual(len(client.calls), 1)

    def test_prior_receipt_replay_is_not_budgeted_or_dispatched(self):
        client = RecordedClient()
        with tempfile.TemporaryDirectory() as tmp:
            prior, child = Path(tmp) / "prior", Path(tmp) / "child"
            self.run_stage(prior, client)
            with patch("rich_request_budget.audit_request_budget", side_effect=AssertionError("no dispatch")):
                self.run_stage(child, client, reuse_run=prior)
                self.run_stage(child, client, reuse_run=prior)
            self.assertEqual(len(client.calls), 1)
            folder = self.folder(child)
            self.assertFalse((folder / "life.dispatch1.json").exists())
            self.assertFalse((folder / "life.budget1.json").exists())
            self.assertIn("reused_from", self.read(child, "life.attempt1.json"))

    def test_explicit_modes_bind_same_run_and_prior_replay_including_false(self):
        client = RecordedClient()
        with tempfile.TemporaryDirectory() as tmp:
            prior, child = Path(tmp) / "prior", Path(tmp) / "child"
            self.run_stage(prior, client)
            client.enable_thinking = False
            with self.assertRaisesRegex(ValueError, "Stage inputs changed"):
                self.run_stage(prior, client)
            self.run_stage(child, client, reuse_run=prior)
            receipt = self.read(child, "life.attempt1.json")
            self.assertNotIn("reused_from", receipt)
            self.assertIs(receipt["receipt"]["request"]["chat_template_kwargs"]["enable_thinking"], False)
            client.enable_thinking = True
            with self.assertRaisesRegex(ValueError, "Stage inputs changed"):
                self.run_stage(child, client)
            probe = rp.StageRunner(Path(tmp) / "probe", client, reuse_run=child)
            self.assertIsNone(probe.matching_prior_receipt("person", "life",
                client.calls[1]["messages"], .7, 6000))
            client.enable_thinking = False
            corrupted = copy.deepcopy(receipt["receipt"])
            corrupted["request"]["chat_template_kwargs"]["enable_thinking"] = 0
            self.assertFalse(probe.receipt_config_matches(corrupted))
            self.assertEqual(len(client.calls), 2)

    def test_missing_or_malformed_guard_cannot_be_silently_ignored(self):
        for mutation in ("missing", "malformed"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as tmp:
                client = RecordedClient()
                self.run_stage(tmp, client)
                marker = self.folder(tmp) / "life.dispatch1.json"
                if mutation == "missing": marker.unlink()
                else: marker.write_text('{"partial":')
                with self.assertRaises(ValueError):
                    self.run_stage(tmp, client)
                self.assertEqual(len(client.calls), 1)

    def test_export_helper_binds_every_guard_and_preserves_legacy_option(self):
        client = RecordedClient()
        client.reasoning_effort, client.enable_thinking = "none", False
        budget = {"dispatch_allowed": True, "estimated_headroom": 250}
        with tempfile.TemporaryDirectory() as tmp, patch(
                "rich_request_budget.audit_request_budget", return_value=budget):
            self.run_stage(tmp, client)
            folder = self.folder(tmp)
            envelope = self.read(tmp, "life.attempt1.json")
            self.assertEqual(rp.StageRunner.validate_saved_attempt(
                folder, "person", "life", 1, envelope, require=True), budget)
            for field, value in (("input_sha256", "changed"), ("messages_sha256", "changed")):
                altered = copy.deepcopy(envelope); altered[field] = value
                with self.assertRaises(ValueError):
                    rp.StageRunner.validate_saved_attempt(folder, "person", "life", 1, altered, require=True)
            (folder / "life.dispatch1.json").unlink()
            (folder / "life.budget1.json").unlink()
            envelope.pop("request_guard")
            self.assertIsNone(rp.StageRunner.validate_saved_attempt(
                folder, "person", "life", 1, envelope, require=False))
            with self.assertRaisesRegex(ValueError, "missing its preserved request guard"):
                rp.StageRunner.validate_saved_attempt(folder, "person", "life", 1, envelope, require=True)
            (folder / "life.attempt1.json").write_text(json.dumps(envelope))
            with self.assertRaisesRegex(ValueError, "missing its preserved request guard"):
                self.run_stage(tmp, client)

    def test_replay_export_and_resume_verify_origin_hash_without_dispatch(self):
        client = RecordedClient()
        with tempfile.TemporaryDirectory() as tmp:
            prior, child = Path(tmp) / "prior", Path(tmp) / "child"
            self.run_stage(prior, client)
            self.run_stage(child, client, reuse_run=prior)
            envelope = self.read(child, "life.attempt1.json")
            self.assertIsNone(rp.StageRunner.validate_saved_attempt(
                self.folder(child), "person", "life", 1, envelope, require=True))
            origin = self.folder(prior) / "life.attempt1.json"
            origin.write_bytes(origin.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "preserved source"):
                self.run_stage(child, client, reuse_run=prior)
            self.assertEqual(len(client.calls), 1)

    def test_real_estimator_binds_mode_full_request_and_export_without_network(self):
        from inference_client import NVIDIA_URL
        from rich_request_budget import MODEL
        client = RecordedClient()
        client.model, client.url, client.enable_thinking = MODEL, NVIDIA_URL, True
        with tempfile.TemporaryDirectory() as tmp:
            self.run_stage(tmp, client, max_tokens=8192)
            envelope = self.read(tmp, "life.attempt1.json")
            budget = rp.StageRunner.validate_saved_attempt(
                self.folder(tmp), "person", "life", 1, envelope, require=True)
            self.assertTrue(budget["dispatch_allowed"])
            self.assertEqual(budget["max_tokens"], 8192)
            self.assertIs(budget["requested_enable_thinking"], True)
            self.assertEqual(budget["roles"], ["system", "user"])
            self.assertEqual(budget["request_sha256"], self.read(tmp, "life.dispatch1.json")["request_sha256"])
            self.assertEqual(self.run_stage(tmp, client, max_tokens=8192), {"ok": True})
            self.assertEqual(len(client.calls), 1)
            binding = self.read(tmp, "life.dispatch1.json")
            for key, altered in (("max_tokens", 8191), ("messages_sha256", "changed"),
                                 ("request_sha256", "changed"), ("roles", ["user"]),
                                 ("messages_truncated", True)):
                with self.subTest(key=key):
                    wrong = {**budget, key: altered}
                    with self.assertRaisesRegex(ValueError, "exact unchanged request"):
                        rp.StageRunner._check_budget_identity(wrong, binding)


if __name__ == "__main__":
    unittest.main()
