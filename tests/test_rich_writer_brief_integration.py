"""The canonical brief changes writer input only, with explicit replay lineage."""
import copy
import json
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
from test_rich_styleguide import fixture, WriterClient


class CanonicalBriefIntegrationTests(unittest.TestCase):
    def test_only_writer_changes_and_original_inputs_survive(self):
        row, selected, life, _, _ = fixture()
        before = copy.deepcopy((row, selected, life))
        clients = [WriterClient(life), WriterClient(life)]
        with tempfile.TemporaryDirectory() as tmp:
            full = rp.run_person(row, Path(tmp) / "full", clients[0], editor=False,
                                 narrative_seed=7, writer_style=sg.STYLE)
            brief = rp.run_person(row, Path(tmp) / "brief", clients[1], editor=False,
                                  narrative_seed=7, writer_style=sg.STYLE, writer_brief="canonical")
        self.assertEqual((row, selected, life), before)
        self.assertEqual(clients[0].calls[0], clients[1].calls[0])
        self.assertEqual(len(clients[1].calls), 2)
        self.assertEqual(full["life_record"], brief["life_record"])
        self.assertEqual(full["selected_components"], brief["selected_components"])
        self.assertEqual(full["narrative_selection"], brief["narrative_selection"])
        self.assertNotIn("writer_brief", full)
        self.assertEqual(brief["writer_brief"], "canonical")
        self.assertEqual(brief["writer_contract"], rp.writer_contract(sg.STYLE, brief="canonical"))
        full_request, brief_request = clients[0].calls[-1], clients[1].calls[-1]
        self.assertEqual(brief_request["messages"][0]["content"], sg.SYSTEM)
        self.assertEqual(brief_request["max_tokens"], 8192)
        self.assertEqual(brief_request["temperature"], full_request["temperature"])
        full_payload = json.loads(full_request["messages"][1]["content"])
        brief_payload = json.loads(brief_request["messages"][1]["content"])
        from rich_writer_brief import expand_statistics
        self.assertEqual(expand_statistics(brief_payload), full_payload["statistiska_ramar"])

    def test_changed_projection_cannot_replay_an_old_writer_response(self):
        row, selected, life, anchors, passages = fixture()
        with tempfile.TemporaryDirectory() as tmp:
            old, new = Path(tmp) / "old", Path(tmp) / "new"
            first, second = WriterClient(), WriterClient()
            rp.write_person_prose(row, selected, life, old, first, narrative_seed=7,
                                  anchors=anchors, passages=passages)
            rp.write_person_prose(row, selected, life, new, second, narrative_seed=7,
                                  anchors=anchors, passages=passages, reuse_run=old, writer_brief="canonical")
            self.assertEqual(len(second.calls), 1)
            receipt = json.loads((new / "stages" / row["id"] / "prose.attempt1.json").read_text())
            self.assertNotIn("reused_from", receipt)
            with self.assertRaisesRegex(ValueError, "inputs changed"):
                rp.write_person_prose(row, selected, life, old, first, narrative_seed=7,
                                      anchors=anchors, passages=passages, writer_brief="canonical")

    def test_invalid_modes_fail_before_inference(self):
        row, selected, life, _, _ = fixture()
        for style, brief in (("legacy", "canonical"), (sg.STYLE, "unknown")):
            client = WriterClient(life)
            with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
                rp.run_person(row, tmp, client, editor=False, writer_style=style, writer_brief=brief)
            self.assertEqual(client.calls, [])

    def test_cli_rejects_legacy_canonical_before_sampling(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, "sample_rich") as sampler:
            with patch.object(sys, "argv", ["rich_generate", "--output", tmp,
                                           "--writer-brief", "canonical", "--sample-only"]):
                with self.assertRaises(SystemExit) as raised:
                    cli.main()
            self.assertEqual(raised.exception.code, 2)
            sampler.assert_not_called()


class AdjacentBriefIntegrationTests(unittest.TestCase):
    def test_only_statistics_change_with_same_life_guide_budget_and_selection(self):
        from rich_statistical_brief import VERSION, expand_statistics
        row, selected, life, _, _ = fixture()
        before = copy.deepcopy((row, selected, life))
        clients = [WriterClient(life), WriterClient(life)]
        with tempfile.TemporaryDirectory() as tmp:
            full = rp.run_person(row, Path(tmp) / "full", clients[0], editor=False,
                                 narrative_seed=7, writer_style=sg.STYLE)
            adjacent = rp.run_person(row, Path(tmp) / "adjacent", clients[1], editor=False,
                                     narrative_seed=7, writer_style=sg.STYLE, writer_brief="adjacent")
        self.assertEqual((row, selected, life), before)
        self.assertEqual(clients[0].calls[0], clients[1].calls[0])
        self.assertEqual(len(clients[1].calls), 2)
        for key in ("life_record", "selected_components", "narrative_selection", "texts",
                    "skills_and_expertise_list", "hobbies_and_interests_list"):
            self.assertEqual(full[key], adjacent[key])
        self.assertNotIn("writer_brief", full)
        self.assertEqual(adjacent["writer_brief"], "adjacent")
        self.assertEqual(adjacent["writer_contract"]["writer_brief"], VERSION)
        old, new = (client.calls[-1] for client in clients)
        self.assertEqual(new["messages"][0], old["messages"][0])
        self.assertEqual(new["messages"][0]["content"], sg.SYSTEM)
        self.assertEqual(new["max_tokens"], 8192)
        self.assertEqual(new["temperature"], 0.7)
        full_payload, projected = (json.loads(request["messages"][1]["content"]) for request in (old, new))
        self.assertEqual(expand_statistics(projected), full_payload["statistiska_ramar"])
        self.assertEqual({k:v for k,v in projected.items() if k != "statistiska_ramar"},
                         {k:v for k,v in full_payload.items() if k != "statistiska_ramar"})
        self.assertNotIn("writer_brief_version", projected)

    def test_full_and_canonical_contracts_are_unchanged(self):
        for integrated in (False, True):
            expected = {"style":sg.STYLE, "version":sg.VERSION,
                "payload_version":"role-separated-writer-1.1" if integrated else "role-separated-writer-1.0",
                "prompt_sha256":sg.PROMPT_SHA256, "max_tokens":8192, "temperature":0.7,
                "writer_interface":sg.WRITER_INTERFACE_VERSION}
            self.assertEqual(rp.writer_contract(sg.STYLE, integrated=integrated), expected)
            expected.update(payload_version="canonical-writer-brief-1.0", writer_brief="canonical-writer-brief-0.1")
            self.assertEqual(rp.writer_contract(sg.STYLE, integrated=integrated, brief="canonical"), expected)

    def test_only_matching_adjacent_writer_requests_can_replay(self):
        row, selected, life, anchors, passages = fixture()
        for origin in ("full", "canonical"):
            with self.subTest(origin=origin), tempfile.TemporaryDirectory() as tmp:
                old, new, replay = (Path(tmp) / name for name in ("old", "new", "replay"))
                first, second, third = WriterClient(), WriterClient(), WriterClient()
                options = dict(narrative_seed=7, anchors=anchors, passages=passages)
                rp.write_person_prose(row, selected, life, old, first, writer_brief=origin, **options)
                rp.write_person_prose(row, selected, life, new, second, reuse_run=old,
                                      writer_brief="adjacent", **options)
                self.assertEqual(len(second.calls), 1)
                path = new / "stages" / row["id"] / "prose.attempt1.json"
                self.assertNotIn("reused_from", json.loads(path.read_text()))
                rp.write_person_prose(row, selected, life, replay, third, reuse_run=new,
                                      writer_brief="adjacent", **options)
                self.assertEqual(third.calls, [])
                replayed = json.loads((replay / "stages" / row["id"] / "prose.attempt1.json").read_text())
                self.assertIn("reused_from", replayed)
                with self.assertRaisesRegex(ValueError, "inputs changed"):
                    rp.write_person_prose(row, selected, life, old, first,
                                          writer_brief="adjacent", **options)

    def test_adjacent_legacy_is_rejected_before_inference_or_sampling(self):
        row, _, life, _, _ = fixture()
        client = WriterClient(life)
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
            rp.run_person(row, tmp, client, editor=False, writer_style="legacy", writer_brief="adjacent")
        self.assertEqual(client.calls, [])
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, "sample_rich") as sampler:
            with patch.object(sys, "argv", ["rich_generate", "--output", tmp,
                                           "--writer-brief", "adjacent", "--sample-only"]):
                with self.assertRaises(SystemExit) as raised:
                    cli.main()
            self.assertEqual(raised.exception.code, 2)
            sampler.assert_not_called()

    def test_explicit_research_attempt_limit_is_recorded_and_rejects_invalid_values(self):
        row, selected, life, anchors, passages = fixture()
        with tempfile.TemporaryDirectory() as tmp:
            client = WriterClient()
            rp.write_person_prose(row, selected, life, tmp, client, narrative_seed=7,
                                  anchors=anchors, passages=passages, writer_brief="adjacent", writer_max_attempts=1)
            saved = json.loads((Path(tmp) / "stages" / row["id"] / "prose.json").read_text())
            request = client.calls[0]
            signature = {"recipe":rp.RECIPE, "model":client.model, "system":request["messages"][0]["content"],
                "payload":json.loads(request["messages"][1]["content"]), "temperature":request["temperature"],
                "max_tokens":request["max_tokens"], "max_attempts":1,
                "request_representation": rp.REQUEST_REPRESENTATION_VERSION,
                "code_sha256":rp.digest(rp.source_code_hashes())}
            self.assertEqual(saved["input_sha256"], rp.digest(signature))
            self.assertEqual(len(client.calls), 1)
        for invalid in (0, -1, True, 1.5, "1"):
            client = WriterClient()
            with self.subTest(invalid=invalid), tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
                rp.write_person_prose(row, selected, life, tmp, client, narrative_seed=7,
                                      anchors=anchors, passages=passages, writer_max_attempts=invalid)
            self.assertEqual(client.calls, [])

    def test_research_single_attempt_preserves_invalid_response_without_retry(self):
        class InvalidWriterClient(WriterClient):
            def chat(self, messages, **options):
                result = super().chat(messages, **options)
                result["text"] = "{}"
                return result
        row, selected, life, anchors, passages = fixture()
        client = InvalidWriterClient()
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "prose failed"):
                rp.write_person_prose(row, selected, life, tmp, client, narrative_seed=7,
                    anchors=anchors, passages=passages, writer_brief="adjacent", writer_max_attempts=1)
            folder = Path(tmp) / "stages" / row["id"]
            self.assertEqual(len(client.calls), 1)
            self.assertEqual(len(list(folder.glob("prose.attempt*.json"))), 1)
            self.assertFalse((folder / "prose.json").exists())
            self.assertEqual(json.loads((folder / "prose.attempt1.json").read_text())["receipt"]["text"], "{}")

    def test_cli_records_adjacent_mode_and_freezes_projection_source(self):
        row, _, _, _, _ = fixture()
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli, "sample_rich", return_value=([row], {})):
            with patch.object(sys, "argv", ["rich_generate", "--output", tmp, "--size", "1",
                    "--writer-style", sg.STYLE, "--writer-brief", "adjacent", "--sample-only"]):
                cli.main()
            manifest = json.loads((Path(tmp) / "manifest.json").read_text())
            self.assertEqual(manifest["recipe"], "rich-swedish-development-0.24")
            self.assertEqual(manifest["writer_brief"], "adjacent")
            self.assertEqual(manifest["writer_contract"], rp.writer_contract(sg.STYLE, brief="adjacent"))
            self.assertEqual(manifest["generation_contract"], rp.generation_contract(sg.STYLE, writer_brief="adjacent"))
            self.assertEqual((Path(tmp) / "code_snapshot/src/rich_statistical_brief.py").read_bytes(),
                             (ROOT / "src/rich_statistical_brief.py").read_bytes())


if __name__ == "__main__":
    unittest.main()
