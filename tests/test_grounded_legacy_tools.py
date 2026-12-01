"""The existing metrics/validate CLIs must preserve grounded unknowns."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import test_grounded_integration as integration


@unittest.skipIf(integration.pq is None, "Repository .venv with pyarrow required")
class GroundedLegacyToolTests(unittest.TestCase):
    def setUp(self):
        self.fixture = integration.GroundedCLIIntegrationTests()
        self.fixture.setUp()
        import metrics
        import validate
        self.metrics, self.validator = metrics, validate

    def tearDown(self):
        self.fixture.tearDown()

    def validate(self, path):
        with contextlib.redirect_stdout(io.StringIO()):
            return self.validator.validate(path)

    def merged(self):
        fixture = self.fixture
        self.assertEqual(integration.cli("prose_generate.py", *fixture.prose_args()), 0)
        self.assertEqual(integration.cli("prose_merge.py", fixture.prose, fixture.output, "--data", fixture.data), 0)
        return fixture.output

    def test_nullable_population_metrics_do_not_count_unknowns_as_workers(self):
        actual = integration.pq.read_table(self.fixture.data).to_pylist()
        result = self.metrics.compute(self.fixture.data)
        self.assertEqual(result["mode"], "grounded")
        self.assertEqual(result["stage"], "structured_only")
        self.assertEqual(result["known_employees"], sum(r["employment_status"] == "anställd" for r in actual))
        self.assertEqual(result["unknown_employment_status"], sum(r["employment_status"] is None for r in actual))
        self.assertEqual(result["structured_unknown_counts"]["household_type"], 3)
        self.assertTrue(all(v["populated_texts"] == 0 and v["commonest_opening_share_among_nonempty"] is None for v in result["fields"].values()))
        self.assertFalse(result["population_release_approved"])

    def test_structured_stage_replays_cells_without_legacy_release_defaults(self):
        result = self.validate(self.fixture.data)
        self.assertEqual(result["source_draw_replay"], "matched")
        self.assertEqual(result["stage"], "structured_only")
        self.assertFalse(result["model_prose_receipts_checked"])
        self.assertFalse(result["population_release_approved"])

    def test_merged_stage_checks_actual_assessment_and_supports_empty_fields(self):
        output = self.merged()
        result = self.validate(output)
        self.assertEqual(result["stage"], "merged_prose")
        self.assertTrue(result["model_prose_receipts_checked"])
        self.assertFalse(result["native_swedish_review_verified"])
        metrics = self.metrics.compute(output)
        self.assertEqual(metrics["fields"]["persona"]["populated_texts"], 3)
        self.assertEqual(metrics["fields"]["career_goals_and_ambitions"]["populated_texts"], 0)
        self.assertEqual(metrics["fields"]["career_goals_and_ambitions"]["field_states"]["undisclosed"], 3)

    def test_forged_fact_cannot_pass_by_updating_manifest_cohort_hash(self):
        from grounded_prose import digest
        side = self.fixture.data.with_name("population_grounded_seeds.jsonl")
        seeds = [json.loads(line) for line in side.read_text().splitlines()]
        seeds[0]["grounded_dossier"]["facts"][0]["text"] += " Personen äger dessutom ett slott."
        side.write_text("".join(json.dumps(seed, ensure_ascii=False) + "\n" for seed in seeds))
        manifest_path = self.fixture.data.with_name("population_generation.json")
        manifest = json.loads(manifest_path.read_text())
        manifest["cohort_sha256"] = digest(seeds)
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "exact replay"):
            self.validate(self.fixture.data)

    def test_post_review_parquet_text_mutation_is_rejected(self):
        import pyarrow as pa
        output = self.merged()
        table = integration.pq.read_table(output)
        rows = table.to_pylist()
        rows[0]["persona"] += " Personen har alltid varit lycklig."
        integration.pq.write_table(pa.Table.from_pylist(rows, schema=table.schema), output)
        with self.assertRaisesRegex(ValueError, "assessed receipt"):
            self.validate(output)

    def test_claimed_review_does_not_bypass_current_language_checks(self):
        import pyarrow as pa
        from grounded_prose import FIELDS, digest
        output = self.merged()
        table = integration.pq.read_table(output)
        rows = table.to_pylist()
        # A stale review can have internally matching hashes while its prose
        # fails a newly introduced deterministic language check.
        rows[0]["persona"] += " m.fl.."
        integration.pq.write_table(pa.Table.from_pylist(rows, schema=table.schema), output)
        side = output.with_name(output.stem + "_grounded_prose.jsonl")
        receipts = [json.loads(line) for line in side.read_text().splitlines()]
        receipt = next(r for r in receipts if r["uuid"] == rows[0]["uuid"])
        receipt["persona"] = rows[0]["persona"]
        text_hash = digest({field: rows[0][field] for field in FIELDS})
        receipt["grounded"]["output_sha256"] = text_hash
        receipt["grounded"]["semantic_assessment_output_sha256"] = text_hash
        side.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in receipts))
        manifest_path = output.with_name(output.stem + "_provenance.json")
        manifest = json.loads(manifest_path.read_text())
        manifest["parquet_sha256"] = hashlib.sha256(output.read_bytes()).hexdigest()
        manifest["prose_sha256"] = hashlib.sha256(side.read_bytes()).hexdigest()
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "deterministic language"):
            self.validate(output)

    def test_missing_grounded_sidecar_is_an_explicit_error_not_legacy_fallback(self):
        self.fixture.data.with_name("population_grounded_seeds.jsonl").unlink()
        for operation in (self.metrics.compute, self.validate):
            with self.assertRaisesRegex(ValueError, "evidence sidecar"):
                operation(self.fixture.data)


if __name__ == "__main__":
    unittest.main()
