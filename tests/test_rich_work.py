"""Real StageRunner work reuse, bounded failures and frozen catalogue lineage."""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_pipeline as rp
import rich_work as rw
from rich_context import project_components
from test_rich_styleguide import fixture


def inputs(assets):
    row, selected, life, _, _ = fixture()
    row["base"].update(occupation_code="2273", occupation="Arbetsterapeuter", employment_status="anställd",
                       industry="Vård och omsorg", kommun="Malmö")
    factual = {"base": rp.base_context(row["base"], precise=True),
               "components": project_components(selected, 2025, precise=True)}
    raw = {"job_title": "Arbetsterapeut", "workplace": "Kommunal mottagning i Malmö",
           "seniority": "erfaren", "tools": ["Journal", "Bedömningsstöd"],
           "tasks": [{"task_id": t["task_id"], "share_percent": 25, "detail": t["task"]}
                     for t in assets["catalogue"]["groups"]["2273"]["tasks"][:4]]}
    return row, selected, life, factual, raw


class Client:
    model = "offline-work-test"
    url = "offline://work-test"

    def __init__(self, values):
        self.values, self.calls = values, []

    def chat(self, messages, **options):
        value = self.values[min(len(self.calls), len(self.values) - 1)]
        request = {"model": self.model, "messages": copy.deepcopy(messages), **options}
        self.calls.append(request)
        return {"text": value if isinstance(value, str) else json.dumps(value, ensure_ascii=False),
                "model": self.model, "endpoint": self.url, "request": request,
                "request_sha256": hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest()}


class WorkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assets = rw.load_assets()

    def test_freeze_replays_exact_input_files_and_rejects_changed_taxonomy(self):
        with tempfile.TemporaryDirectory() as tmp:
            rw.freeze_inputs(tmp, self.assets)
            loaded = rw.load_frozen_assets(tmp, rw.assets_contract(self.assets))
            self.assertEqual(loaded["catalogue"]["task_count"], 4348)
            self.assertEqual(loaded["catalogue"]["groups"], self.assets["catalogue"]["groups"])
            path = Path(tmp) / "prelife_work_inputs/taxonomy.json"
            path.write_text("{}")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                rw.load_frozen_assets(tmp, rw.assets_contract(self.assets))

    def test_original_share_normalization_preserves_raw_response(self):
        _, _, _, _, raw = inputs(self.assets)
        for task in raw["tasks"]:
            task["share_percent"] = 24
        before = copy.deepcopy(raw)
        result = rw.normalize_work(raw, "2273", self.assets["catalogue"])
        self.assertEqual([t["share_percent"] for t in result["tasks"]], [25] * 4)
        self.assertEqual(raw, before)

    def test_actual_stage_reuses_one_call_and_binds_original_task_meanings(self):
        row, selected, _, factual, raw = inputs(self.assets)
        client = Client([raw])
        with tempfile.TemporaryDirectory() as tmp:
            runner = rp.StageRunner(tmp, client)
            record = rw.run_work(row, selected, runner, self.assets, factual)
            self.assertEqual(rw.run_work(row, selected, runner, self.assets, factual), record)
            self.assertEqual(len(client.calls), 1)
            context = rw.work_context(record, self.assets)
            self.assertEqual(context["work_record_sha256"], rw.digest(record))
            originals = {t["task_id"]: t for t in self.assets["catalogue"]["groups"]["2273"]["tasks"]}
            for task in context["work"]["tasks"]:
                self.assertEqual(task["task"], originals[task["task_id"]]["task"])
            self.assertEqual(record["origin"], "model_prior_assignment")
            changed = copy.deepcopy(factual)
            changed["base"]["industry"] = "Another industry"
            with self.assertRaisesRegex(ValueError, "inputs changed"):
                rw.run_work(row, selected, runner, self.assets, changed)
            self.assertEqual(len(client.calls), 1)

    def test_unknown_and_missing_or_short_catalogue_need_no_calls(self):
        row, selected, _, factual, raw = inputs(self.assets)
        for mode in ("unknown", "missing", "short"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                local_row, local_assets = copy.deepcopy(row), copy.deepcopy(self.assets)
                if mode == "unknown":
                    local_row["base"].update(occupation_code=None, occupation=None, employment_status=None)
                elif mode == "missing":
                    del local_assets["catalogue"]["groups"]["2273"]
                else:
                    local_assets["catalogue"]["groups"]["2273"]["tasks"] = local_assets["catalogue"]["groups"]["2273"]["tasks"][:3]
                client = Client([raw])
                record = rw.run_work(local_row, selected, rp.StageRunner(tmp, client), local_assets, factual)
                self.assertEqual(client.calls, [])
                self.assertIsNone(record["work"])
                self.assertEqual(record["status"], "occupation_not_established" if mode == "unknown" else "catalogue_unavailable")
                folder = Path(tmp) / "stages" / row["id"]
                self.assertTrue((folder / "work_record.json").is_file())
                self.assertFalse((folder / "work.json").exists())

    def test_terminal_mismatch_preserves_group_without_another_work_call(self):
        row, selected, _, factual, _ = inputs(self.assets)
        raw = {"status": "catalogue_role_mismatch", "reason": "Katalogen har inte fyra förenliga uppgifter för dessa ramar.",
               "constraint_refs": ["base:industry"], "compatible_task_ids": ["2273-01"]}
        client = Client([raw])
        with tempfile.TemporaryDirectory() as tmp:
            runner = rp.StageRunner(tmp, client)
            record = rw.run_work(row, selected, runner, self.assets, factual)
            self.assertEqual(rw.run_work(row, selected, runner, self.assets, factual), record)
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(record["occupation_code"], "2273")
        self.assertEqual(record["status"], "catalogue_role_mismatch")
        self.assertEqual(record["problem"], raw)
        for change in ({"constraint_refs": ["invented"]}, {"compatible_task_ids": ["3339-01"]},
                       {"compatible_task_ids": ["2273-01"] * 2}):
            self.assertTrue(rw.validate_result({**raw, **change}, row, selected, self.assets, factual))

    def test_four_invalid_attempts_are_retained_without_a_valid_record(self):
        row, selected, _, factual, raw = inputs(self.assets)
        raw["tasks"][0]["task_id"] = "3339-01"
        client = Client([raw])
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "work failed"):
                rw.run_work(row, selected, rp.StageRunner(tmp, client), self.assets, factual)
            folder = Path(tmp) / "stages" / row["id"]
            self.assertEqual(len(list(folder.glob("work.attempt*.json"))), 4)
            self.assertFalse((folder / "work.json").exists())
            self.assertFalse((folder / "work_record.json").exists())
        self.assertEqual(len(client.calls), 4)

    def test_invalid_then_valid_response_preserves_attempts(self):
        row, selected, _, factual, raw = inputs(self.assets)
        client = Client(["{invalid", raw])
        with tempfile.TemporaryDirectory() as tmp:
            runner = rp.StageRunner(tmp, client)
            record = rw.run_work(row, selected, runner, self.assets, factual)
            self.assertEqual(rw.run_work(row, selected, runner, self.assets, factual), record)
            final = json.loads((Path(tmp) / "stages" / row["id"] / "work.json").read_text())
        self.assertEqual(len(client.calls), 2)
        self.assertTrue(final["validation_attempts"][0]["errors"])
        self.assertEqual(final["validation_attempts"][1]["errors"], [])

    def test_oversize_tool_list_retry_identifies_field_limit_and_actual_count(self):
        row, selected, _, factual, raw = inputs(self.assets)
        invalid = copy.deepcopy(raw)
        invalid["tools"] = [f"Verktyg {i}" for i in range(15)]
        client = Client([invalid, raw])
        with tempfile.TemporaryDirectory() as tmp:
            record = rw.run_work(row, selected, rp.StageRunner(tmp, client), self.assets, factual)
            self.assertEqual(record["work"]["tools"], raw["tools"])
            retry = client.calls[1]["messages"][-1]["content"]
            self.assertIn("work.tools must contain 2–8 entries; received 15", retry)
            saved = json.loads((Path(tmp) / "stages" / row["id"] / "work.attempt1.json").read_text())
            self.assertEqual(len(json.loads(saved["receipt"]["text"])["tools"]), 15)

    def test_seniority_and_tool_content_failures_are_distinguished(self):
        _, _, _, _, raw = inputs(self.assets)
        for field, value, error in (("seniority", "unsupported", "work.seniority must be one of"),
                                    ("tools", "hammer", "work.tools must be a list"),
                                    ("tools", ["hammer", " "], "Every work.tools entry")):
            with self.subTest(field=field, value=value):
                candidate = {**raw, field: value}
                with self.assertRaisesRegex(ValueError, error):
                    rw.validate_work(candidate, "2273", self.assets["catalogue"])


if __name__ == "__main__":
    unittest.main()
