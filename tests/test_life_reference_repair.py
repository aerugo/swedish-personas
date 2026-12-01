"""Offline receipts exercise the repair boundary; no provider client is used."""
import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import life_reference_repair as repair
import rich_pipeline as pipeline
from rich_run_inputs import request_policy
from test_rich_work import Client


class OfflineClient(Client):
    def chat(self, *args, **kwargs):
        receipt = super().chat(*args, **kwargs)
        receipt["response"] = {"model": self.model}
        return receipt


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.run = self.root / "biographies"
        self.directory = self.root / repair.CONTRACT_DIRECTORY
        self.directory.mkdir()
        self.ident = "a" * 32
        self.folder = self.run / "stages" / self.ident
        self.row = {"id": self.ident, "base": {"age": 20}, "components": {"assignments": []}}
        self.original = {"details": [{"id": "d01", "anchor_ids": ["d02"], "text": "Unchanged first text."},
                                     {"id": "d02", "anchor_ids": ["base:age", "d01"], "text": "Unchanged second text."}],
                         "fixed": {"number": 1, "truth": True}}
        self.expected = copy.deepcopy(self.original)
        self.expected["details"][1]["anchor_ids"] = ["base:age"]
        self.payload = {"base": self.row["base"], "components": [], "fixed_contract": "offline fixture"}
        client = OfflineClient([self.original])
        self.manifest = {"recipe": pipeline.RELIABILITY_RECIPE, "model": client.model,
                         "source_code_hashes": pipeline.source_code_hashes(),
                         "request_policy": request_policy(client.model)}
        for relative in self.manifest["source_code_hashes"]:
            path = self.root / "population/replay" / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, path)
        pipeline.StageRunner(self.run, client, recipe=self.manifest["recipe"]).run(
            self.ident, "life", "Offline original fixture", self.payload, lambda value: [],
            validation_policy=pipeline.LIFE_VALIDATION_VERSION)
        self.plans = {"anchors": {"kind": "anchors"}, "passages": {"kind": "passages"},
                      "entrypoint": {"kind": "entrypoint"}}
        proof = {"person_id": self.ident, "original_life_sha256": repair.digest(self.original),
                 "expected_result_sha256": repair.digest(self.expected),
                 "expected_plan_sha256": {key: repair.digest(value) for key, value in self.plans.items()},
                 "original_frozen_stage_authenticated": True, "frozen_life_material_validation_errors": [],
                 "frozen_passage_selection_passed": True, "scope": "offline test fixture only"}
        self.save(self.directory / "source-proof.json", proof)
        self.contract = {"version": repair.VERSION, "person_id": self.ident,
            "implementation_sha256": repair.file_hash(repair.__file__),
            "original_life_sha256": repair.digest(self.original),
            "original_payload_sha256": repair.digest(self.payload),
            "original_stage_file_sha256": repair.file_hash(self.folder / "life.json"),
            "original_envelope_file_sha256": repair.file_hash(self.folder / "life.attempt1.json"),
            "sample_record_sha256": repair.digest(self.row), "run_manifest_sha256": repair.digest(self.manifest),
            "frozen_source_manifest_sha256": repair.digest(self.manifest["source_code_hashes"]),
            "source_proof_file_sha256": repair.file_hash(self.directory / "source-proof.json"),
            "expected_result_sha256": repair.digest(self.expected),
            "expected_plan_sha256": proof["expected_plan_sha256"],
            "exact_change": {"detail_id": "d02", "removed_reference": "d01", "json_pointer": "/details/1/anchor_ids",
                             "before": ["base:age", "d01"], "after": ["base:age"]},
            "request": {"system": repair.SYSTEM, "temperature": .2, "max_tokens": 16384, "max_attempts": 3}}
        self.save(self.directory / "contract.json", self.contract)
        self.save(self.directory / "authorization.json", {"version": repair.VERSION,
            "decision": "approved_exact_local_repair_contract", "person_id": self.ident,
            "contract_file_sha256": repair.file_hash(self.directory / "contract.json")})
        client = OfflineClient([self.expected])
        pipeline.StageRunner(self.run, client, recipe=self.manifest["recipe"]).run(
            self.ident, "life_repair", repair.SYSTEM, repair.repair_payload(self.payload, self.original, self.contract),
            lambda value: repair.validate_result(self.original, value, self.contract),
            temperature=.2, max_tokens=16384, max_attempts=3)
        marker = repair.marker(self.contract, repair.file_hash(self.directory / "contract.json"))
        self.save(self.folder / "life_repair_contract.json", marker)
        self.profile = {"id": self.ident, "life_record": self.expected, "life_reference_repair": marker,
                        "narrative_selection": {key: self.plans[key] for key in ("anchors", "passages")},
                        "entrypoint_plan": self.plans["entrypoint"]}
        for key, name in (("anchors", "narrative_anchors"), ("passages", "narrative_passages"),
                          ("entrypoint", "narrative_entrypoint")):
            self.save(self.folder / (name + ".json"), self.plans[key])

    @staticmethod
    def save(path, value):
        path.write_text(json.dumps(value, ensure_ascii=False))

    def verify(self):
        return repair.verify_life_reference_repairs(self.run, self.manifest, [self.row], [self.profile], self.root)

    def test_exact_receipted_repair_passes_without_writing_or_changing_original(self):
        before = {str(path): path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
        projected, evidence = self.verify()
        self.assertEqual(evidence["count"], 1)
        self.assertEqual(projected[self.ident]["repaired_life_sha256"], repair.digest(self.expected))
        self.assertFalse(projected[self.ident]["life_texts_changed"])
        self.assertEqual(before, {str(path): path.read_bytes() for path in self.root.rglob("*") if path.is_file()})

    def test_unrepaired_cohort_needs_no_contract_and_preserves_projection(self):
        other = self.root / "unrepaired"
        self.assertEqual(repair.verify_life_reference_repairs(other, {}, [self.row], [{"id": self.ident}], other)[0], {})

    def test_additional_text_value_type_or_edge_edits_fail(self):
        for kind in ("text", "number_type", "bool_type", "other_edge", "extra_field"):
            with self.subTest(kind=kind):
                changed = copy.deepcopy(self.expected)
                if kind == "text": changed["details"][0]["text"] += " edited"
                elif kind == "number_type": changed["fixed"]["number"] = 1.0
                elif kind == "bool_type": changed["fixed"]["truth"] = 1
                elif kind == "other_edge": changed["details"][0]["anchor_ids"] = []
                else: changed["new"] = True
                self.assertTrue(repair.validate_result(self.original, changed, self.contract))

    def test_contract_cannot_remove_noncycle_edge_or_multiple_references(self):
        for kind in ("noncycle", "multiple", "position", "implementation"):
            with self.subTest(kind=kind):
                contract = copy.deepcopy(self.contract)
                if kind == "noncycle": contract["exact_change"]["removed_reference"] = "base:age"
                elif kind == "multiple": contract["exact_change"]["after"] = []
                elif kind == "position": contract["exact_change"]["json_pointer"] = "/details/0/anchor_ids"
                else: contract["implementation_sha256"] = "0" * 64
                self.assertTrue(repair.validate_result(self.original, self.expected, contract))

    def test_missing_stale_or_foreign_authorization_fails(self):
        path = self.directory / "authorization.json"
        original = path.read_bytes()
        for kind in ("missing", "decision", "contract_hash", "foreign"):
            with self.subTest(kind=kind):
                path.write_bytes(original)
                if kind == "missing": path.unlink()
                else:
                    value = json.loads(original)
                    value[{"decision": "decision", "contract_hash": "contract_file_sha256", "foreign": "person_id"}[kind]] = "bad"
                    self.save(path, value)
                with self.assertRaises(ValueError): self.verify()
        path.write_bytes(original)

    def test_profile_marker_and_stage_inventory_cannot_diverge(self):
        saved = self.profile.pop("life_reference_repair")
        with self.assertRaises(ValueError): self.verify()
        self.profile["life_reference_repair"] = saved
        foreign = self.run / "stages" / ("b" * 32)
        foreign.mkdir(); self.save(foreign / "life_repair.json", {})
        with self.assertRaises(ValueError): self.verify()

    def test_original_proof_and_frozen_source_drift_fail(self):
        paths = [self.folder / "life.json", self.folder / "life.attempt1.json", self.directory / "source-proof.json",
                 next((self.root / "population/replay/src").glob("*.py"))]
        for path in paths:
            with self.subTest(path=path.name):
                old = path.read_bytes(); path.write_bytes(old + b"\n")
                with self.assertRaises(ValueError): self.verify()
                path.write_bytes(old)
        extra = self.root / "population/replay/src/foreign.py"; extra.write_text("# extra")
        with self.assertRaises(ValueError): self.verify()

    def test_changed_sample_manifest_plan_sidecar_or_profile_fails(self):
        for key in ("row", "manifest", "profile", "sidecar", "plan"):
            with self.subTest(key=key):
                row, manifest, profile = copy.deepcopy((self.row, self.manifest, self.profile))
                sidecar = (self.folder / "life_repair_contract.json").read_bytes()
                plan = (self.folder / "narrative_passages.json").read_bytes()
                if key == "row": self.row["base"]["age"] = 21
                elif key == "manifest": self.manifest["extra"] = True
                elif key == "profile": self.profile["life_record"] = self.original
                elif key == "sidecar": self.save(self.folder / "life_repair_contract.json", {})
                else: self.save(self.folder / "narrative_passages.json", {})
                with self.assertRaises(ValueError): self.verify()
                self.row, self.manifest, self.profile = row, manifest, profile
                (self.folder / "life_repair_contract.json").write_bytes(sidecar)
                (self.folder / "narrative_passages.json").write_bytes(plan)

    def test_raw_repair_response_cannot_be_substituted(self):
        path = self.folder / "life_repair.attempt1.json"
        envelope = repair.read(path); envelope["receipt"]["text"] = json.dumps(self.original)
        self.save(path, envelope)
        with self.assertRaises(ValueError): self.verify()

    def test_gate_runs_before_any_delivery_write(self):
        from report_delivery import attach
        self.save(self.run / "manifest.json", self.manifest)
        self.save(self.run / "sampled.json", [self.row])
        (self.run / "profiles.jsonl").write_text(json.dumps(self.profile) + "\n")
        (self.directory / "authorization.json").unlink()
        with patch("report_delivery.write") as write:
            with self.assertRaisesRegex(ValueError, "authorization missing"):
                attach(self.root, self.root / "frontend")
            write.assert_not_called()

    def test_public_repair_metadata_is_separate_and_input_evidence_unchanged(self):
        from report_delivery import enrich_revision_evidence
        projected, _ = self.verify()
        evidence = [{"id": self.ident, "review": {"resolved_findings": ["narrative-1"]}}]
        readings = {"profiles": [{"id": self.ident, "findings": ["narrative-1"], "life_only_warnings": ["old"]}]}
        warnings = {self.ident: ["statistical-warning"]}
        before = copy.deepcopy((evidence, readings, warnings, projected))
        result = enrich_revision_evidence(evidence, readings, warnings, projected)[self.ident]
        self.assertEqual(result["life_reference_repair"], projected[self.ident])
        self.assertEqual(result["life_only_warnings"], ["old"])
        self.assertEqual(result["review"]["resolved_findings"], ["narrative-1"])
        self.assertEqual(before, (evidence, readings, warnings, projected))


if __name__ == "__main__":
    unittest.main()
