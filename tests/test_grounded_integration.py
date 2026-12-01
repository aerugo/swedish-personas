"""Exercise the existing CLI entry points using deterministic fake inference.

These tests validate wiring and preservation, not the quality of model prose.
No network requests or real credentials are used.
"""
import contextlib
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    import pyarrow as pa
    import pyarrow.parquet as pq
except ImportError:
    pq = None
import inference_client
from grounded_prose import FIELDS, kommun_phrase


class FakeClient:
    calls = []

    def __init__(self, model, *args, **kwargs):
        self.model = model

    def chat(self, messages, **kwargs):
        self.calls.append(self.model)
        payload = json.loads(messages[-1]["content"])
        identity = payload.get("identitet", payload.get("identity", {}))
        municipality = identity.get("kommun", "")

        def rendered_fact(text):
            # Only fake inference changes here; the original sampled facts remain intact.
            return text.replace(municipality + " kommun", kommun_phrase(municipality)) if municipality else text

        if self.model == "invalid-fake-writer":
            result = {"unexpected": "Unusable writer response"}
        elif "fakta_per_falt" in payload:
            result = {field: " ".join(rendered_fact(fact["text"]) for fact in facts) for field, facts in payload["fakta_per_falt"].items()}
        else:
            facts, output = payload["facts_per_field"], payload["output"]
            result = {"schema_version": "1.0", "fact_checks": [], "identity_checks": [],
                      "unsupported_claims": [], "style_checks": [], "unresolved": []}
            for field, assigned in facts.items():
                for fact in assigned:
                    result["fact_checks"].append({"fact_id": fact["id"], "field": field, "status": "retained",
                                                  "quote": rendered_fact(fact["text"]), "explanation": "Fake reviewer confirms fixture fact with supplied municipality wording."})
                result["style_checks"].append({"field": field, "natural_swedish": 5, "register_fit": 5,
                                               "sentimental_embellishment": 1, "quotes": [],
                                               "explanation": "Fixture wiring only; not a real language assessment."})
            for attr in ("name", "age", "kommun", "pronouns"):
                result["identity_checks"].append({"attribute": attr, "status": "not_mentioned", "field": None,
                                                  "quote": "", "explanation": "Synthetic reviewer response for transport test."})
        return {"text": json.dumps(result, ensure_ascii=False), "model": self.model,
                "usage": {"completion_tokens": 10}}


def cli(script, *args):
    with patch.object(sys, "argv", [script, *map(str, args)]), contextlib.redirect_stdout(io.StringIO()):
        try:
            runpy.run_path(str(ROOT / "src" / script), run_name="__main__")
        except SystemExit as error:
            return error.code or 0
    return 0


@unittest.skipIf(pq is None, "Run integration tests with repository .venv (pyarrow required)")
class GroundedCLIIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        self.data = self.directory / "population.parquet"
        self.seeds = self.directory / "writer_seeds.jsonl"
        self.prose = self.directory / "prose.jsonl"
        self.output = self.directory / "merged.parquet"
        FakeClient.calls = []
        self.client_patch = patch.object(inference_client, "GroundedClient", FakeClient)
        self.client_patch.start()
        self.assertEqual(cli("generate.py", "--mode", "grounded", "--size", "3", "--seed", "20261128", "--output", self.data), 0)
        self.assertEqual(cli("prose_seeds.py", "--mode", "grounded", "--data", self.data, "--out", self.seeds), 0)

    def tearDown(self):
        self.client_patch.stop()
        self.temp.cleanup()

    def prose_args(self, model="fake-writer", max_repairs=0):
        return (self.seeds, self.prose, "--recipe", "grounded", "--model", model,
                "--judge-model", "fake-judge", "--max-repairs", str(max_repairs), "--workers", "1")

    def test_real_entrypoints_preserve_people_unknowns_and_all_eleven_fields(self):
        before = pq.read_table(self.data).to_pylist()
        seeds = [json.loads(line) for line in self.seeds.read_text().splitlines()]
        self.assertEqual({r["uuid"] for r in before}, {r["uuid"] for r in seeds})
        self.assertTrue(all(s["grounded_dossier"]["identity"]["pronouns"] is None for s in seeds))
        self.assertEqual(cli("prose_generate.py", *self.prose_args()), 0)
        prose = [json.loads(line) for line in self.prose.read_text().splitlines()]
        self.assertEqual(len(prose), 3)
        self.assertTrue(all(row["grounded"]["status"] == "model_review_passed" for row in prose))
        self.assertTrue(all(set(FIELDS) <= set(row) for row in prose))
        for row in prose:
            for field, state in row["grounded"]["field_states"].items():
                if state != "known":
                    self.assertEqual(row[field], "")
        self.assertEqual(cli("prose_merge.py", self.prose, self.output, "--data", self.data), 0)
        merged = pq.read_table(self.output).to_pylist()
        self.assertEqual({r["uuid"] for r in merged}, {r["uuid"] for r in before})
        original = {r["uuid"]: r for r in before}
        for row in merged:
            for field in ("age", "sex", "marital_status", "occupation_code", "household_type", "kommun"):
                self.assertEqual(row[field], original[row["uuid"]][field])
            self.assertTrue(row["persona"])
        self.assertEqual(pq.read_table(self.output.with_name("merged_conditions.parquet")).num_rows, 0)
        saved_seeds = [json.loads(line) for line in self.output.with_name("merged_grounded_seeds.jsonl").read_text().splitlines()]
        saved_prose = [json.loads(line) for line in self.output.with_name("merged_grounded_prose.jsonl").read_text().splitlines()]
        self.assertEqual(saved_seeds, seeds)
        self.assertEqual({row["uuid"]: row for row in saved_prose}, {row["uuid"]: row for row in prose})
        receipt = json.loads(self.output.with_name("merged_provenance.json").read_text())
        self.assertEqual(receipt["dropped_records"], 0)
        self.assertFalse(receipt["population_release_approved"])

    def test_prose_metadata_cannot_override_the_sampled_demographics(self):
        self.assertEqual(cli("prose_generate.py", *self.prose_args()), 0)
        records = [json.loads(line) for line in self.prose.read_text().splitlines()]
        records[0]["age"] = 119
        self.prose.write_text("".join(json.dumps(row) + "\n" for row in records))
        try:
            cli("prose_merge.py", self.prose, self.output, "--data", self.data)
        except ValueError:
            self.assertFalse(self.output.exists())
        else:
            original = {row["uuid"]: row for row in pq.read_table(self.data).to_pylist()}
            for row in pq.read_table(self.output).to_pylist():
                self.assertEqual(row["age"], original[row["uuid"]]["age"])

    def test_resume_does_not_rerun_or_resample_any_people(self):
        self.assertEqual(cli("prose_generate.py", *self.prose_args()), 0)
        first = self.prose.read_bytes()
        count = len(FakeClient.calls)
        self.assertEqual(cli("prose_generate.py", *self.prose_args()), 0)
        self.assertEqual(self.prose.read_bytes(), first)
        self.assertEqual(len(FakeClient.calls), count)

    def test_changed_config_and_changed_seed_refuse_stale_resume(self):
        self.assertEqual(cli("prose_generate.py", *self.prose_args()), 0)
        before = self.prose.read_bytes()
        with self.assertRaisesRegex(ValueError, "configuration changed"):
            cli("prose_generate.py", *self.prose_args(max_repairs=1))
        seeds = [json.loads(line) for line in self.seeds.read_text().splitlines()]
        seeds[0]["age"] += 1
        self.seeds.write_text("".join(json.dumps(row) + "\n" for row in seeds))
        with self.assertRaisesRegex(ValueError, "configuration changed"):
            cli("prose_generate.py", *self.prose_args())
        self.assertEqual(self.prose.read_bytes(), before)

    def test_completed_failures_are_preserved_on_resume_and_merge_refuses_selection(self):
        args = self.prose_args(model="invalid-fake-writer")
        self.assertEqual(cli("prose_generate.py", *args), 1)
        first = self.prose.read_bytes()
        count = len(FakeClient.calls)
        self.assertEqual(cli("prose_generate.py", *args), 1)
        self.assertEqual(self.prose.read_bytes(), first)
        self.assertEqual(len(FakeClient.calls), count)
        with self.assertRaises(ValueError):
            cli("prose_merge.py", self.prose, self.output, "--data", self.data)
        self.assertFalse(self.output.exists())

    def test_missing_person_cannot_be_silently_filtered_at_merge(self):
        self.assertEqual(cli("prose_generate.py", *self.prose_args()), 0)
        lines = self.prose.read_text().splitlines()
        self.prose.write_text("\n".join(lines[:-1]) + "\n")
        with self.assertRaises(ValueError):
            cli("prose_merge.py", self.prose, self.output, "--data", self.data)
        self.assertFalse(self.output.exists())

    def test_source_cohort_cannot_be_overwritten_and_seed_extraction_has_bounds(self):
        original = self.data.read_bytes()
        with self.assertRaisesRegex(ValueError, "never overwritten"):
            cli("generate.py", "--mode", "grounded", "--size", "3", "--seed", "7", "--output", self.data)
        self.assertEqual(self.data.read_bytes(), original)
        with self.assertRaisesRegex(ValueError, "existing cohort size"):
            cli("prose_seeds.py", "--mode", "grounded", "--data", self.data, "--n", "4", "--out", self.directory / "bad.jsonl")

    def test_structured_demographic_tampering_is_rejected_before_merge(self):
        self.assertEqual(cli("prose_generate.py", *self.prose_args()), 0)
        table = pq.read_table(self.data)
        rows = table.to_pylist()
        rows[0]["age"] = 119
        pq.write_table(pa.Table.from_pylist(rows, schema=table.schema), self.data)
        with self.assertRaisesRegex(ValueError, "Structured source differs"):
            cli("prose_merge.py", self.prose, self.output, "--data", self.data)
        self.assertFalse(self.output.exists())

    def test_seed_companion_tampering_is_rejected_before_merge(self):
        self.assertEqual(cli("prose_generate.py", *self.prose_args()), 0)
        path = self.data.with_name("population_seeds.parquet")
        table = pq.read_table(path)
        rows = table.to_pylist()
        rows[0]["first_name"] = "A replacement name"
        pq.write_table(pa.Table.from_pylist(rows, schema=table.schema), path)
        with self.assertRaisesRegex(ValueError, "Seed companion differs"):
            cli("prose_merge.py", self.prose, self.output, "--data", self.data)
        self.assertFalse(self.output.exists())

    def test_unexpected_diagnosis_rows_are_rejected_before_merge(self):
        self.assertEqual(cli("prose_generate.py", *self.prose_args()), 0)
        path = self.data.with_name("population_conditions.parquet")
        table = pq.read_table(path)
        rid = pq.read_table(self.data).column("uuid").to_pylist()[0]
        rows = [{"uuid": rid, "source": "invented", "code": "X", "condition": "invented diagnosis"}]
        pq.write_table(pa.Table.from_pylist(rows, schema=table.schema), path)
        with self.assertRaisesRegex(ValueError, "unexpected diagnosis"):
            cli("prose_merge.py", self.prose, self.output, "--data", self.data)
        self.assertFalse(self.output.exists())

    def test_existing_companion_is_not_overwritten_when_main_output_is_absent(self):
        output = self.directory / "other.parquet"
        companion = self.directory / "other_seeds.parquet"
        companion.write_bytes(b"prior artifact to preserve")
        with self.assertRaisesRegex(ValueError, "never overwritten"):
            cli("generate.py", "--mode", "grounded", "--size", "1", "--seed", "7", "--output", output)
        self.assertEqual(companion.read_bytes(), b"prior artifact to preserve")
        self.assertFalse(output.exists())

    def test_invented_auxiliary_list_label_cannot_bypass_prose_hash(self):
        self.assertEqual(cli("prose_generate.py", *self.prose_args()), 0)
        rows = [json.loads(line) for line in self.prose.read_text().splitlines()]
        rows[0]["skills_and_expertise_list"].append("expert på neurokirurgi")
        self.prose.write_text("".join(json.dumps(row) + "\n" for row in rows))
        with self.assertRaises(ValueError):
            cli("prose_merge.py", self.prose, self.output, "--data", self.data)
        self.assertFalse(self.output.exists())

    def test_missing_auxiliary_list_cannot_pass_as_empty(self):
        self.assertEqual(cli("prose_generate.py", *self.prose_args()), 0)
        rows = [json.loads(line) for line in self.prose.read_text().splitlines()]
        del rows[0]["hobbies_and_interests_list"]
        self.prose.write_text("".join(json.dumps(row) + "\n" for row in rows))
        with self.assertRaises(ValueError):
            cli("prose_merge.py", self.prose, self.output, "--data", self.data)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
