"""Offline export replay of real StageRunner compact conversations."""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_export as ex
import rich_pipeline as rp
from rich_request_representation import VERSION, assistant_text, payload_text
from rich_run_inputs import request_policy
from test_rich_work import Client


class CompactStageExportTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.run = Path(temporary.name)
        self.ident = "offline-person"
        self.folder = self.run / "stages" / self.ident
        self.payload = {"sv": "Åmål och två  ord", "values": [True, None, 1, 1.0]}
        self.draft = '```json\n{\n  "ready": false, "decimal": 1.2300e+2,\n  "sv": "\\u00e5  med  mellanrum", "items": [true, null, 1]\n}\n```'

    def make_stage(self, drafts=None):
        values = (drafts if drafts is not None else [self.draft]) + ['{"ready":true}']
        self.client = Client(values)
        self.manifest = {"recipe": rp.RECIPE, "model": self.client.model,
                         "source_code_hashes": rp.source_code_hashes(),
                         "request_policy": request_policy(self.client.model)}
        result = rp.StageRunner(self.run, self.client).run(self.ident, "life", "Fixed Swedish instruction.",
            self.payload, lambda value: [] if value.get("ready") is True else ["Behåll å och två  ord."],
            temperature=.7, max_tokens=8192, max_attempts=3, validation_policy=rp.LIFE_VALIDATION_VERSION)
        self.assertEqual(result, {"ready": True})
        return result

    def export_stage(self):
        return ex._stage(self.run, self.ident, "life", self.manifest)

    def rewrite_request(self, number, change):
        """Keep the request's own hashes consistent to test semantic replay too."""
        path = self.folder / f"life.attempt{number}.json"
        envelope = ex.read_json(path)
        request = envelope["receipt"]["request"]
        change(request)
        envelope["messages_sha256"] = ex.digest(request["messages"])
        envelope["receipt"]["request_sha256"] = hashlib.sha256(
            json.dumps(request, ensure_ascii=False).encode()).hexdigest()
        ex.write_json(path, envelope)

    def test_compact_initial_and_fenced_retry_are_reconstructed_without_rewriting_receipts(self):
        expected = self.make_stage()
        before = {path.name: path.read_bytes() for path in self.folder.iterdir()}
        self.assertEqual(self.client.calls[0]["messages"][1]["content"], payload_text(self.payload))
        retry = self.client.calls[1]["messages"]
        self.assertEqual(retry[2]["content"], assistant_text(self.draft))
        self.assertIn('1.2300e+2', retry[2]["content"])
        self.assertIn('\\u00e5  med  mellanrum', retry[2]["content"])
        self.assertEqual(retry[3]["content"], 'Rätta JSON-resultatet. Behåll fungerande innehåll. Fel: ["Behåll å och två  ord."]')
        self.assertEqual(self.export_stage(), (expected, self.payload))
        self.assertEqual(before, {path.name: path.read_bytes() for path in self.folder.iterdir()})
        self.assertEqual(len(self.client.calls), 2)

    def test_malformed_and_duplicate_key_drafts_remain_raw_in_retry_replay(self):
        drafts = ['{ "ready": false,', '{ "ready": false, "ready": false }']
        self.make_stage(drafts)
        for index, draft in enumerate(drafts, 1):
            self.assertEqual(self.client.calls[index]["messages"][2]["content"], draft)
        self.assertEqual(self.export_stage()[0], {"ready": True})

    def test_changed_raw_failed_response_breaks_next_request_reconstruction(self):
        self.make_stage()
        path = self.folder / "life.attempt1.json"
        envelope = ex.read_json(path)
        envelope["receipt"]["text"] = self.draft.replace('1.2300e+2', '2.2300e+2')
        ex.write_json(path, envelope)
        with self.assertRaisesRegex(ValueError, "stage request replay differs"):
            self.export_stage()

    def test_changed_saved_validation_feedback_is_not_accepted(self):
        self.make_stage()
        path = self.folder / "life.json"
        final = ex.read_json(path)
        final["validation_attempts"][0]["errors"] = ["A different instruction"]
        ex.write_json(path, final)
        with self.assertRaisesRegex(ValueError, "stage request replay differs"):
            self.export_stage()

    def test_rehashed_retry_cannot_drop_a_draft_value(self):
        self.make_stage()
        self.rewrite_request(2, lambda request: request["messages"][2].update(content='{"ready":false}'))
        with self.assertRaisesRegex(ValueError, "stage request replay differs"):
            self.export_stage()

    def test_initial_request_cannot_silently_use_legacy_serialization(self):
        self.make_stage([])
        self.rewrite_request(1, lambda request: request["messages"][1].update(content=payload_text(self.payload, version=None)))
        with self.assertRaisesRegex(ValueError, "stage request replay differs"):
            self.export_stage()

    def test_earlier_attempt_cannot_change_temperature(self):
        self.make_stage()
        self.rewrite_request(1, lambda request: request.update(temperature=1.0))
        with self.assertRaisesRegex(ValueError, "stage request replay differs"):
            self.export_stage()

    def test_missing_prior_attempt_is_not_hidden_by_a_valid_final_receipt(self):
        self.make_stage()
        (self.folder / "life.attempt1.json").unlink()
        with self.assertRaisesRegex(ValueError, "attempt inventory"):
            self.export_stage()

    def test_unrecorded_extra_attempt_is_rejected(self):
        self.make_stage()
        (self.folder / "life.attempt3.json").write_bytes((self.folder / "life.attempt1.json").read_bytes())
        with self.assertRaisesRegex(ValueError, "attempt inventory"):
            self.export_stage()

    def test_earlier_success_cannot_be_relabelled_as_a_retry(self):
        self.make_stage()
        path = self.folder / "life.json"
        final = ex.read_json(path)
        final["validation_attempts"][0]["errors"] = []
        ex.write_json(path, final)
        with self.assertRaisesRegex(ValueError, "validation history"):
            self.export_stage()

    def test_representation_policy_and_frozen_helper_are_required(self):
        self.make_stage()
        for mutation in (lambda m: m["request_policy"].pop("json_representation"),
                         lambda m: m["request_policy"].update(json_representation="unknown"),
                         lambda m: m["source_code_hashes"].pop("src/rich_request_representation.py")):
            with self.subTest(mutation=mutation):
                manifest = copy.deepcopy(self.manifest)
                mutation(manifest)
                with self.assertRaisesRegex(ValueError, "request representation policy"):
                    ex._stage(self.run, self.ident, "life", manifest)

    def test_compact_signature_is_not_accepted_as_a_historical_recipe(self):
        self.make_stage()
        manifest = copy.deepcopy(self.manifest)
        manifest["recipe"] = "rich-swedish-development-0.16"
        with self.assertRaisesRegex(ValueError, "stage signature mismatch"):
            ex._stage(self.run, self.ident, "life", manifest)


if __name__ == "__main__":
    unittest.main()
