"""Fresh evaluation cannot silently become development receipt replay."""
import os
import copy
import contextlib
import io
import json
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_generate as cli
import rich_pipeline as rp
import rich_styleguide as sg
from test_rich_styleguide import fixture
from test_rich_automatic_runtime import CycleClient
from test_rich_stage_dispatch import RecordedClient
from rich_assessment import DIMENSIONS


class GenerationRoleTests(unittest.TestCase):
    def test_replay_is_rejected_before_creating_validation_or_challenge_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            for role in ("validation", "challenge"):
                out = Path(tmp) / role
                result = subprocess.run(
                    [sys.executable, str(ROOT / "src/rich_generate.py"), "--output", str(out),
                     "--sample-only", "--size", "1", "--reuse-run", str(Path(tmp) / "prior"),
                     "--cohort-role", role],
                    cwd=ROOT, capture_output=True, text=True,
                    env=dict(os.environ, PYTHONPYCACHEPREFIX="/private/tmp/personas-pycache"))
                self.assertEqual(result.returncode, 2)
                self.assertIn("require new inference", result.stderr)
                self.assertFalse(out.exists())

    def cli_context(self, argv, rows, client):
        stack = contextlib.ExitStack()
        stack.enter_context(patch.object(sys, "argv", ["rich_generate"] + argv))
        stack.enter_context(patch.object(cli, "sample_rich", return_value=(copy.deepcopy(rows), {})))
        stack.enter_context(patch.object(cli, "source_code_hashes", return_value={}))
        stack.enter_context(patch.object(cli, "freeze_hashes"))
        stack.enter_context(patch.object(cli, "freeze_request_inputs"))
        stack.enter_context(patch("rich_recondition_integration.reconstruct", return_value=None))
        stack.enter_context(patch.object(cli, "GroundedClient", return_value=client))
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        return stack

    def test_explicit_shard_freezes_exact_bytes_and_resumes_without_resampling(self):
        row, _, _, _, _ = fixture()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            indices = Path(tmp) / "indices.json"
            raw = b'[9,  0]\n'
            indices.write_bytes(raw)
            argv = ["--output", str(out), "--size", "2", "--population-size", "10",
                    "--population-indices-file", str(indices), "--sample-only"]
            for _ in range(2):
                with self.cli_context(argv, [row, row], None), patch.object(cli, "random") as rng:
                    cli.main()
                    self.assertEqual(cli.sample_rich.call_args.kwargs["indices"], [9, 0])
                    rng.Random.assert_not_called()
                    cli.GroundedClient.assert_not_called()
            self.assertEqual((out / "population-indices.json").read_bytes(), raw)
            selection = json.loads((out / "manifest.json").read_text())["population_selection"]
            self.assertEqual(selection["indices"], [9, 0])
            indices.write_bytes(b'[9, 1]\n')
            with self.cli_context(argv, [row, row], None):
                with self.assertRaisesRegex(ValueError, "configuration changed"):
                    cli.main()
            self.assertEqual((out / "population-indices.json").read_bytes(), raw)

    def test_cli_signal_exits75_with_pending_then_resumes_saved_person_without_new_call(self):
        row, _, life, _, _ = fixture()
        rows = [copy.deepcopy(row) for _ in range(3)]
        for i, item in enumerate(rows):
            item["id"] = item["base"]["uuid"] = "cli-person" + str(i)
        client = CycleClient(life, correct_after=0)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            argv = ["--output", str(out), "--size", "3", "--workers", "1", "--editor", "off",
                    "--writer-style", sg.STYLE, "--model", client.model,
                    "--base-url", "http://127.0.0.1:8000/v1"]
            def interrupted(*args, **kwargs):
                profile = rp.run_person(*args, **kwargs)
                signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
                return profile
            with self.cli_context(argv, rows, client), patch.object(cli, "run_person", side_effect=interrupted):
                with self.assertRaises(SystemExit) as caught:
                    cli.main()
                self.assertEqual(caught.exception.code, 75)
                self.assertEqual(cli.GroundedClient.call_args.kwargs["url"], "http://127.0.0.1:8000/v1")
            summary = json.loads((out / "summary.json").read_text())
            self.assertTrue(summary["stopped_before_submission"])
            self.assertEqual(summary["fully_completed_n"], 1)
            self.assertEqual(summary["pending_ids"], ["cli-person1", "cli-person2"])
            first = (out / "profiles/cli-person0.json").read_bytes()
            self.assertEqual(len(client.calls), 2)
            with self.cli_context(argv, rows, client):
                cli.main()
            self.assertEqual(len(client.calls), 6)
            self.assertEqual((out / "profiles/cli-person0.json").read_bytes(), first)
            final = json.loads((out / "summary.json").read_text())
            self.assertTrue(final["all_people_accounted_for"])
            self.assertEqual(final["pending_ids"], [])

    def test_cli_drain_inside_person_is_deferred_not_quarantined_then_resumes(self):
        row, _, life, _, _ = fixture()
        client = CycleClient(life)
        original_chat = client.chat
        def stop_after_response(*args, **kwargs):
            response = original_chat(*args, **kwargs)
            signal.getsignal(signal.SIGUSR1)(signal.SIGUSR1, None)
            return response
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            argv = ["--output", str(out), "--size", "1", "--workers", "1", "--editor", "off",
                    "--writer-style", sg.STYLE, "--model", client.model,
                    "--transport-policy", "safe-rejections"]
            with self.cli_context(argv, [row], client), patch.object(client, "chat", side_effect=stop_after_response):
                with self.assertRaises(SystemExit) as caught:
                    cli.main()
                self.assertEqual(caught.exception.code, 75)
                self.assertEqual(cli.GroundedClient.call_args.kwargs["retry_policy"], "safe-rejections")
            summary = json.loads((out / "summary.json").read_text())
            self.assertEqual(summary["deferred_ids"], [row["id"]])
            self.assertEqual(summary["failures"], [])
            self.assertFalse((out / "failure_events.jsonl").exists())
            self.assertEqual(json.loads((out / "manifest.json").read_text())["transport_config"]["retry_policy"], "safe-rejections")
            self.assertEqual(len(client.calls), 1)
            with self.cli_context(argv, [row], client):
                cli.main()
            self.assertEqual([s for s, _ in client.calls], ["life", "life", "prose"])
            self.assertTrue(json.loads((out / "summary.json").read_text())["all_people_accounted_for"])

    def test_cli_automatic_quality_isolated_quarantine_and_accepted_checkpoint_resume(self):
        row, _, life, _, _ = fixture()
        rows = [copy.deepcopy(row) for _ in range(2)]
        for i, item in enumerate(rows):
            item["id"] = item["base"]["uuid"] = "quality-person" + str(i)
            item["base"]["name"] = "Offline person " + str(i)
        writer = CycleClient(life, correct_after=0)
        class Reviewer(RecordedClient):
            model = "offline-cli-quality-reviewer"
            def chat(self, messages, **options):
                document = json.loads(messages[1]["content"])
                if document["base"]["name"] == "Offline person 0":
                    self.calls.append(copy.deepcopy(messages))
                    raise TimeoutError("offline ambiguous review fixture")
                references = document["references"]
                self.answers = [{"scores": dict.fromkeys(DIMENSIONS, 4), "issues": [],
                    "new_major_attributes": [], "summary": "Offline valid assessment",
                    "style_reference_comparison": {"reference_ids": [references["style_examples"][0]["id"]], "reason": "Fixture wording"},
                    "v3_substance_comparison": {"reference_id": references["v3_example"]["id"], "verdict": "mixed", "reason": "Fixture comparison"}}]
                return super().chat(messages, **options)
        reviewer = Reviewer()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            argv = ["--output", str(out), "--size", "2", "--workers", "1", "--editor", "off",
                    "--writer-style", sg.STYLE, "--model", writer.model,
                    "--review-model", reviewer.model, "--automatic-quality"]
            def clients(model, **kwargs):
                return reviewer if model == reviewer.model else writer
            for attempt in range(2):
                with self.cli_context(argv, rows, writer), patch.object(cli, "GroundedClient", side_effect=clients), \
                        patch.object(cli, "run_person", wraps=rp.run_person) as generate:
                    with self.assertRaises(SystemExit) as caught:
                        cli.main()
                    self.assertEqual(caught.exception.code, 1)
                    self.assertTrue(all(call.kwargs["review_client"] is None for call in generate.call_args_list))
                self.assertEqual(len(writer.calls), 4)
                self.assertEqual(len(reviewer.calls), 2)
                profiles = [json.loads((out / "profiles" / (r["id"] + ".json")).read_text()) for r in rows]
                self.assertEqual([p["automatic_quality"]["status"] for p in profiles], ["quarantined", "accepted"])
                self.assertEqual([p["base"] for p in profiles], [r["base"] for r in rows])
                self.assertEqual(json.loads((out / "failures.json").read_text())[0]["status"], "automatic_quality_quarantined")
                saved = [(out / "profiles" / (r["id"] + ".json")).read_bytes() for r in rows]
                if attempt == 0:
                    before = saved
                else:
                    self.assertEqual(saved, before)


if __name__ == "__main__":
    unittest.main()
