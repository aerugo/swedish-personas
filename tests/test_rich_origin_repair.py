"""Receipt-bound metadata repair; no life fact or prose is rewritten."""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_pipeline as pipeline
from rich_export import _stage
from rich_material import validate_material_annotations
from rich_origin_repair import VERSION, repair_origin_labels
from rich_request_representation import VERSION as REQUEST_VERSION
import test_rich_export_integrated as integrated
import rich_export as exporter

RUN = ROOT / "artifacts/rich/gemma_reliability24_fresh3"
IDENT = "4a0f78ffe9f663070735f6108e3c4fde"


class OfflineClient:
    model = "offline-origin-repair"
    url = "offline://origin-repair"

    def __init__(self, text):
        self.text, self.calls = text, 0

    def chat(self, messages, *, temperature, max_tokens):
        self.calls += 1
        request = {"model": self.model, "messages": copy.deepcopy(messages),
                   "temperature": temperature, "max_tokens": max_tokens, "stream": False}
        return {"model": self.model, "endpoint": self.url, "text": self.text,
                "request": request, "request_sha256": hashlib.sha256(
                    json.dumps(request, ensure_ascii=False).encode()).hexdigest()}


class OriginRepairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = json.loads((RUN / "stages" / IDENT / "life.attempt1.json").read_text())
        cls.raw = pipeline.parse_json(cls.receipt["receipt"]["text"])
        cls.row = next(row for row in json.loads((RUN / "sampled.json").read_text()) if row["id"] == IDENT)
        candidates = json.loads((RUN / "stages" / IDENT / "candidates.json").read_text())
        cls.selected = candidates[candidates["selected"]]
        cls.payload = json.loads(cls.receipt["receipt"]["request"]["messages"][1]["content"])

    def errors(self, value):
        return pipeline.validate_life(value, self.row, self.selected,
            schema_version=pipeline.LIFE_SCHEMA_VERSION, context_references=True,
            require_timeline_shape=True, require_source_origins=True) + validate_material_annotations(value)

    def test_archived_first_response_becomes_valid_with_one_logged_ledger_edit(self):
        self.assertEqual(len(self.errors(self.raw)), 1)
        repaired, changes = repair_origin_labels(self.raw, self.selected)
        self.assertEqual(self.errors(repaired), [])
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0]["component_origins"],
                         {"personal_religious_affiliation": "model_prior_assignment"})
        restored = copy.deepcopy(repaired)
        restored["major_attributes"][changes[0]["index"]].update(changes[0]["before"])
        self.assertEqual(restored, self.raw)
        self.assertEqual(repair_origin_labels(repaired, self.selected), (repaired, []))
        self.assertEqual(VERSION, "major-attribute-origin-repair-0.2")

    def test_unrelated_invalidity_is_not_repaired(self):
        altered = copy.deepcopy(self.raw)
        altered["timeline"][0]["age"] = -2
        repaired, changes = repair_origin_labels(altered, self.selected)
        self.assertEqual(len(changes), 1)
        self.assertIn("timeline age outside life", " ".join(self.errors(repaired)))
        self.assertEqual(repaired["timeline"][0]["age"], -2)

    def test_stage_replay_and_export_reconstruction_reject_tampering(self):
        with tempfile.TemporaryDirectory() as temp:
            client = OfflineClient(self.receipt["receipt"]["text"])
            runner = pipeline.StageRunner(temp, client, recipe=pipeline.ORIGIN_REPAIR_RECIPE)
            normalizer = lambda life: repair_origin_labels(life, self.selected)
            result = runner.run(IDENT, "life", "test life", self.payload, self.errors,
                                max_tokens=8192,
                                validation_policy=pipeline.ORIGIN_REPAIR_LIFE_VALIDATION_VERSION,
                                normalize=normalizer)
            self.assertEqual(client.calls, 1)
            self.assertEqual(result, repair_origin_labels(self.raw, self.selected)[0])
            self.assertEqual(runner.run(IDENT, "life", "test life", self.payload, self.errors,
                max_tokens=8192, validation_policy=pipeline.ORIGIN_REPAIR_LIFE_VALIDATION_VERSION,
                normalize=normalizer), result)
            self.assertEqual(client.calls, 1)
            manifest = {"recipe": pipeline.ORIGIN_REPAIR_RECIPE, "model": client.model,
                        "source_code_hashes": pipeline.source_code_hashes(),
                        "request_policy": {"version": "rich-request-policy-0.2",
                                           "json_representation": REQUEST_VERSION}}
            self.assertEqual(_stage(temp, IDENT, "life", manifest)[0], result)
            path = Path(temp) / "stages" / IDENT / "life.json"
            saved = json.loads(path.read_text())
            saved["validation_attempts"][0]["normalization"] = []
            path.write_text(json.dumps(saved))
            with self.assertRaisesRegex(ValueError, "origin repair"):
                _stage(temp, IDENT, "life", manifest)

    def test_complete_opt_in_person_exports_with_original_writing_fields(self):
        helper = integrated.IntegratedExportTests()
        helper.setUpClass()
        helper.setUp()
        self.addCleanup(helper.doCleanups)
        profile = helper.make_run(recipe=pipeline.ORIGIN_REPAIR_RECIPE, origin_mismatch=True)
        self.assertEqual(profile["recipe"], pipeline.ORIGIN_REPAIR_RECIPE)
        self.assertEqual(len(profile["texts"]), 11)
        life = profile["life_record"]
        self.assertEqual(life["major_attributes"][0]["origin"], "model_prior_assignment")
        stage = json.loads((helper.run / "stages" / profile["id"] / "life.json").read_text())
        self.assertEqual(len(stage["validation_attempts"][0]["normalization"]), 1)
        self.assertEqual(exporter.load_run(helper.run)["profiles"], [profile])
        output = helper.root / "origin25.parquet"
        result = exporter.export_run(helper.run, output, allow_development=True)
        self.assertEqual(result["rows"], 1)
        self.assertEqual(len(helper.client.calls), 3)  # work, life, prose; no new judge


if __name__ == "__main__":
    unittest.main()
