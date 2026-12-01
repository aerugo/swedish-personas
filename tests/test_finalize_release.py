"""Final release evidence must reject partial, stale and substituted artifacts."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from finalize_release import (Finalizer, REPORT, OUTPUT, POP, BIOS, DOCS, SERVER,
                              CONTRACT, MODEL, N, sha, digest, AUDIT_EXCLUSIONS,
                              public_asset_inventory, current_inference_usage, CONTRACT_DIRECTORY,
                              v3_source_hashes, AUTOMATIC_CASES, AUTOMATIC_SOURCES)
from report_assets import read_public_asset
from report_delivery import (statistical_assignment_warnings, verify_editorial_review, trace_for, report_profile,
                             verify_life_reference_repairs, enrich_revision_evidence)
from biography_polish import load_reviewed_profiles


class ReleaseFixture:
    """Tiny opaque data bytes: receipts model completed upstream verification.

    This tests the final evidence boundary, never pretends these bytes contain a
    population, and never starts a query engine, server, model or subprocess.
    """
    def __init__(self, root):
        self.root = root
        for path in set(DOCS) | set(SERVER) | AUTOMATIC_SOURCES | {"report_v4/index.html", "report_v4/app.js", "report_v4/pipeline.html"}:
            self.write(path, "fixture content\n", raw=True)
        self.write("config/release-v4.json", {"v3_commit": "a" * 40, "population_size": N, "biography_count": 100, "model": MODEL})
        indices = list(range(100))
        code = {}
        for name in ("src/population_build.py", "src/rich_sampling.py", "src/rich_generate.py"):
            self.write(POP + "replay/" + name, "# Frozen fixture runtime\n", raw=True)
            code[name] = self.hash(POP + "replay/" + name)
        self.write(POP + "replay/research/statistical-input.json", {"fixture": True})
        registry = {"input_hashes": {"research/statistical-input.json": self.hash(POP + "replay/research/statistical-input.json")}}
        self.write(POP + "replay/data/base.csv", "value\n1\n", raw=True)
        foundational = {"data/base.csv": self.hash(POP + "replay/data/base.csv")}
        self.write(POP + "replay/data/grounded_sources/manifest.json", {"files": foundational})
        inputs = {**registry["input_hashes"], **foundational,
            "data/grounded_sources/manifest.json": self.hash(POP + "replay/data/grounded_sources/manifest.json")}
        supplemental = {}
        for name in ("data/taxonomy/task_catalogue_v3.parquet", "data/taxonomy/task_catalogue_v3.source.json", "data/taxonomy/ssyk4.json", "config/release-v4.json"):
            self.write(POP + "replay/" + name, "opaque frozen generation input", raw=True)
            supplemental[name] = self.hash(POP + "replay/" + name)
        self.manifest = {"population_size": N, "contract_sha256": CONTRACT,
                         "biography_sample": {"count": 100, "indices": indices},
                         "source_code_hashes": code, "source_input_hashes": inputs,
                         "supplemental_generation_inputs": supplemental,
                         "runtime_versions": dict.fromkeys(("python", "numpy", "pyarrow", "duckdb"), "fixture"),
                         "registry_sha256": digest(registry)}
        self.write(POP + "manifest.json", self.manifest)
        self.write(POP + "registry.json", registry)
        self.write(POP + "freeze-complete.json", {"contract_sha256": CONTRACT})
        self.write(POP + "identity.sqlite", "opaque test index", raw=True)
        self.write(POP + "progress.json", {"status": "complete", "completed_rows": N,
                   "unique_ids": N, "population_contract_sha256": CONTRACT,
                   "identity_index_sha256": self.hash(POP + "identity.sqlite")})
        for folder, key in (("shards", "contract_sha256"), ("supplement/shards", "population_contract_sha256")):
            file = POP + folder + "/part-00000000-10000000.parquet"
            self.write(file, "opaque test population projection", raw=True)
            self.write(file.replace(".parquet", ".json"), {"start": 0, "stop": N, "rows": N,
                       "sha256": self.hash(file), key: CONTRACT})
        self.write(POP + "supplement/implementation/population_supplement.py", "fixture snapshot", raw=True)
        implementation = {"population_supplement.py": self.hash(POP + "supplement/implementation/population_supplement.py")}
        self.write(POP + "supplement/implementation/manifest.json", implementation)
        self.write(POP + "supplement/manifest.json", {"status": "complete", "rows": N,
                   "population_contract_sha256": CONTRACT, "original_columns_exact_readback": True,
                   "implementation_hashes": implementation, "implementation_sha256": implementation["population_supplement.py"]})
        acceptance = {"status": "passed", "population_size": N,
                      "population_contract_sha256": CONTRACT, "checks": {key: {"status": "passed"} for key in
                      ("integrity", "supplement_join", "properties_and_denominators", "declared_margins", "full_replay")}}
        acceptance["checks"]["full_replay"]["indices"] = indices
        self.write(OUTPUT + "population-acceptance.json", acceptance)
        self.write(REPORT + "population-acceptance.json", acceptance)
        for name, value in (("summary.json", {"population_size": N}), ("properties.json", {"base.age": {"type": "number", "domain": "demographics"}}), ("supplement/properties.json", {})):
            self.write(POP + name, value)
        sample = [{"id": f"{i:032x}", "index": i, "base": {"name": f"Person {i}"}, "components": {"assignments": []}} for i in indices]
        self.write(BIOS + "sampled.json", sample)
        self.write(POP + "biography-sample.json", {**self.manifest["biography_sample"],
                   "people": [{"index": p["index"], "uuid": p["id"], "name": p["base"]["name"]} for p in sample]})
        self.write(BIOS + "failures.json", [])
        originals = [{"id": x["id"], "base": x["base"], "texts": {"education": "Accepted fixture text."}, "fixture": True} for x in sample]
        self.write(BIOS + "profiles.jsonl", "".join(json.dumps(p) + "\n" for p in originals), raw=True)
        self.write(BIOS + "manifest.json", {"model": MODEL, "n": 100, "sample_sha256": digest(sample), "population_selection": {"indices": indices}})
        self.write(OUTPUT + "biography-export_provenance.json", {"fixture": True})
        register = {"reviewer": "Codex", "profiles": [{"id": p["id"], "status": "passed", "findings": [],
                    "source_profile_sha256": digest(p), "read_scope": dict.fromkeys(("all_eleven_final_texts", "both_lists", "complete_life_record", "base_and_assigned_components"), True)} for p in originals]}
        self.write(REPORT + "biography-review.json", register)
        warning = {"schema_version": "fixed100-activity-overlap-audit-1", "status": "completed_bounded_statistical_assignment_audit",
                   "fixed_inputs_unchanged": True, "scope": "Fixed100 fixture", "input": {"sample_file_sha256": self.hash(BIOS + "sampled.json"), "sample_canonical_sha256": digest(sample), "record_count": 100},
                   "summary": {"sample_count": 100, "flagged_comparisons": 0, "unique_flagged_people": 0}, "comparisons": [], "per_person_warnings": []}
        self.write(REPORT + "fixed100-activity-overlap-audit.json", warning)
        warnings, warning_evidence = statistical_assignment_warnings(sample, root / BIOS / "sampled.json", root / REPORT / "fixed100-activity-overlap-audit.json")
        revised, revisions = load_reviewed_profiles(originals, root / OUTPUT / "reviewed-biographies")
        life_repairs, repair_evidence = verify_life_reference_repairs(root / BIOS, self.read(BIOS + "manifest.json"), sample, originals, root / OUTPUT)
        join = {"status": "complete", "count": 100, "model": MODEL, "population_contract_sha256": CONTRACT,
                "sample_indices": indices, "statistical_values_unchanged": True, "availability_and_origins_unchanged": True,
                "exact_receipt_model_verified": True, "population_acceptance_sha256": digest(acceptance),
                "original_profiles_sha256": digest(originals), "delivered_profiles_sha256": digest(revised),
                "editorial_review": verify_editorial_review(originals, revisions, register), "statistical_assignment_audit": warning_evidence,
                "life_reference_repairs": repair_evidence}
        self.write(OUTPUT + "biography-join-acceptance.json", join)
        evidence = enrich_revision_evidence(revisions, register, warnings, life_repairs)
        bios = {"manifest": join, "items": [report_profile({**p, "index": i, "uuid": p["id"], "name": p["base"]["name"],
                "status": "complete", "model": MODEL, "editorial_revision": evidence[p["id"]]}) for i, p in enumerate(originals)]}
        self.write(POP + "biographies.json", bios)
        self.write("report_v4/report-data.json", {"delivery": join, "biographies": bios})
        for i, p in enumerate(originals):
            folder = BIOS + "stages/" + p["id"] + "/"
            self.write(folder + "prose.attempt1.json", {"receipt": {"model": MODEL, "response": {"model": MODEL}, "request": {"model": MODEL}}})
            self.write(folder + "prose.json", {"validation_attempts": [{"attempt": 1, "errors": []}]})
            self.write(POP + "biography-traces/" + p["id"] + ".json", {**trace_for(root / BIOS, p["id"]), "editorial_revision": evidence[p["id"]]})
        self.write(REPORT + "population-api-acceptance.json", {"version": "population-api-acceptance-1", "scope": "canonical_10000000", "canonical_acceptance": "passed", "passed": True,
                   "population_size": N, "contract_sha256": CONTRACT, "data": str(root / POP), "checks": [{"name": name, "passed": True} for name in ("catalog.identifiers", "catalog.explanatory_metadata", "catalog.physical_coverage", "summary.all_property_denominators")],
                   "implementation_sha256": self.hash("scripts/check_population_api.py"),
                   "source_sha256": {name: self.hash(name) for name in ("src/population_store.py", "src/report_assets.py")},
                   "property_coverage": [{"id": "base.age", "type": "number", "domain": "demographics", "physical_column": True, "assigned": N, "missing": 0}],
                   "bounds": {"max_api_seconds": 10}, "latency": {"max_seconds": 0.1}})
        self.write(REPORT + "browser-acceptance/checks.json", {"passed": True, "scope": "Canonical full-population and biography delivery", "expectedSize": N, "expectedBios": 100, "errors": [], "checks": ["fixture evidence boundary"], "data": str(root / POP)})
        self.write(REPORT + "cleanup-final-review.json", {"status": "bounded_structural_review_passed"})
        self.write(REPORT + "final-snapshot-test-suite.json", {"successful": True, "failures": [], "errors": []})
        self.write(REPORT + "final-snapshot-test-suite-coverage.json", {"all_recorded_live_deltas_have_documented_validation": True})
        self.write(REPORT + "historical-findings.json", {"findings": list(range(75))})
        self.write(REPORT + "worked-example-ella.json", {"fixture": True})
        self.write(REPORT + "worked-example-ella-validation.json", {"status": "passed", "exact_request_hashes_verified": 6,
                   "file_sha256": {REPORT + "worked-example-ella.json": self.hash(REPORT + "worked-example-ella.json")}})
        self.write(REPORT + "public-artifact-audit-final.json", {"schema_version": "public-artifact-audit-1", "status": "passed_final_public_delivery",
                   "population_contract_sha256": CONTRACT, "canonical_public_trace_count_at_assessment": 100,
                   "pending_final_checks": [], "secret_pattern_findings": [], "json_parse_errors": [],
                   "credential_check": {"configured_file_read": True, "exact_credential_written_or_printed": False, "matches": 0},
                   "reasoning_text_candidates": [], "implementation_sha256": self.hash("scripts/audit_public_delivery.py"),
                   "dynamic_scope": "Fixture evidence contract only, no live audit claimed.",
                   "canonical_public_trace_sha256": {str(p.relative_to(root)): sha(p) for p in (root / POP / "biography-traces").glob("*.json")},
                   "serving_implementation": {"path": "src/report_assets.py", "sha256": self.hash("src/report_assets.py")},
                   "assets": [{"route": "/index.html", "source_path": "report_v4/index.html", "source_sha256": self.hash("report_v4/index.html"),
                               "served_bytes": (root / "report_v4/index.html").stat().st_size, "served_sha256": self.hash("report_v4/index.html")}]})
        dispatch = BIOS + "stages/" + f"{0:032x}" + "/prose.dispatch1.json"
        self.write(dispatch, {"request": {"model": MODEL}})
        self.write(REPORT + "inference-usage.json", current_inference_usage(root))
        self.write(REPORT + "automatic-tests-fixture.json", {"scope": "Opaque upstream test evidence fixture"})
        self.write(REPORT + "automatic-production-acceptance.json", {
            "schema_version": "automatic-production-acceptance-1", "status": "passed",
            "deployment_scope": "offline_validation_not_cluster_deployment",
            "cases": {name: {"status": "passed"} for name in AUTOMATIC_CASES},
            "source_files_sha256": {name: self.hash(name) for name in AUTOMATIC_SOURCES},
            "test_evidence_sha256": {REPORT + "automatic-tests-fixture.json": self.hash(REPORT + "automatic-tests-fixture.json")}})
        self.bind_source_history()
        self.bind_reviews()

    def write(self, name, value, raw=False):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(value if raw else json.dumps(value, ensure_ascii=False))

    def read(self, name):
        return json.loads((self.root / name).read_text())

    def hash(self, name):
        return sha(self.root / name)

    def bind_source_history(self):
        paths = Finalizer(self.root).candidate_sources()
        baseline = {"v3_commit": "a" * 40, "files": [{"path": p, "sha256": self.hash(p)} for p in paths]}
        self.write(REPORT + "baseline/manifest.json", baseline)
        self.write(REPORT + "baseline/inherited-source.tar.gz", "opaque source archive fixture", raw=True)
        patches = {}
        for name in ("01-v3-to-inherited.patch", "02-inherited-to-candidate.patch", "03-v3-to-candidate.patch"):
            self.write(REPORT + "source-diff/" + name, "opaque reconstructed patch fixture", raw=True)
            patches[name] = {"sha256": self.hash(REPORT + "source-diff/" + name)}
        self.write(REPORT + "source-diff/change-ledger.json", {"v3_commit": "a" * 40, "patches": patches,
                   "files": [], "source_file_counts": {"candidate": len(paths)}})
        self.write(REPORT + "source-patch-reconstruction.json", {"passed": True, "ledger_sha256": self.hash(REPORT + "source-diff/change-ledger.json"), "patches": patches,
                   "baseline_inputs": {"manifest_sha256": self.hash(REPORT + "baseline/manifest.json"), "inherited_archive_sha256": self.hash(REPORT + "baseline/inherited-source.tar.gz")}})

    def bind_reviews(self):
        audit_path = REPORT + "public-artifact-audit-final.json"
        audit = self.read(audit_path)
        audit["assets"] = []
        audit["inventory_exclusions"] = sorted(AUDIT_EXCLUSIONS)
        for route, path in public_asset_inventory(self.root).items():
            content, mime = read_public_asset(route, self.root / "report_v4", self.root)
            import hashlib
            audit["assets"].append({"route": route, "source_path": path, "source_sha256": self.hash(path) if path else None,
                "served_bytes": len(content), "served_sha256": hashlib.sha256(content).hexdigest(), "mime": mime})
        self.write(audit_path, audit)
        files = {str(p.relative_to(self.root)): sha(p) for p in self.root.rglob("*") if p.is_file()
                 and p.name not in {"release-review.json", "release-operational-acceptance.json"}}
        self.write(REPORT + "release-review.json", {"schema_version": "release-content-review-1", "reviewer_kind": "codex", "human_review_claimed": False,
                   "requirements": {key: {"status": "passed", "rationale": "Explicit fixture acceptance, not real project review."} for key in ("R02", "R03", "R09")}, "files_sha256": files})
        self.write(REPORT + "release-operational-acceptance.json", {"schema_version": "release-operational-acceptance-1", "status": "passed", "population_contract_sha256": CONTRACT,
                   "population_size": N, "biography_count": 100, "candidate_unchanged_during_checks": True, "files_sha256": files,
                   "checks": {key: {"status": "passed", "detail": "Controlled fixture boundary, no live process."} for key in ("startup", "restart", "served_links", "public_artifacts", "inference_usage")}})


class V3SourceHashTests(unittest.TestCase):
    def test_exact_commit_selected_blobs_and_read_only_git_options(self):
        commit, blob = "a" * 40, "b" * 40
        tree = (f"100644 blob {blob}\tLICENSE-CODE\0"
                f"100644 blob {'c' * 40}\tdata/unselected.parquet\0").encode()
        outputs = [b"commit\n", tree, b"Released license\n"]
        with patch.dict("os.environ", {"GIT_DIR": "/foreign/repository", "GIT_CONFIG_COUNT": "1"}), \
                patch("finalize_release.subprocess.run", side_effect=[
                    subprocess.CompletedProcess([], 0, stdout=value) for value in outputs]) as run:
            result = v3_source_hashes(Path("/local/repository"), commit)
        self.assertEqual(result, {"LICENSE-CODE": hashlib.sha256(outputs[-1]).hexdigest()})
        self.assertEqual(run.call_count, 3)
        for call, tail in zip(run.call_args_list, (["cat-file", "-t", commit],
                ["ls-tree", "-r", "-z", "--full-tree", commit], ["cat-file", "blob", blob])):
            command = call.args[0]
            self.assertEqual(command[-len(tail):], tail)
            self.assertIn("--no-replace-objects", command)
            self.assertIn("protocol.allow=never", command)
            self.assertIn("core.hooksPath=/dev/null", command)
            self.assertEqual(command[command.index("-C") + 1], "/local/repository")
            env = call.kwargs["env"]
            self.assertNotIn("GIT_DIR", env)
            self.assertNotIn("GIT_CONFIG_COUNT", env)
            self.assertEqual(env["GIT_NO_LAZY_FETCH"], "1")
            self.assertEqual(env["GIT_OPTIONAL_LOCKS"], "0")
            self.assertEqual(call.kwargs["timeout"], 30)

    def test_missing_git_or_unavailable_object_is_a_clear_failure(self):
        for error in (FileNotFoundError("git"), subprocess.CalledProcessError(128, ["git"]),
                      subprocess.TimeoutExpired(["git"], 30)):
            with self.subTest(error=type(error).__name__), patch("finalize_release.subprocess.run", side_effect=error):
                with self.assertRaisesRegex(ValueError, "local Git and the complete recorded commit/blobs are required"):
                    v3_source_hashes(Path("/local/repository"), "a" * 40)

    def test_symbolic_revision_noncommit_and_selected_symlink_are_rejected(self):
        with patch("finalize_release.subprocess.run") as run:
            with self.assertRaisesRegex(ValueError, "exact v3 commit SHA"):
                v3_source_hashes(Path("/local/repository"), "HEAD")
            run.assert_not_called()
        with patch("finalize_release.subprocess.run", return_value=subprocess.CompletedProcess([], 0, stdout=b"tree\n")):
            with self.assertRaisesRegex(ValueError, "not a commit"):
                v3_source_hashes(Path("/local/repository"), "a" * 40)
        outputs = [b"commit\n", f"120000 blob {'b' * 40}\tLICENSE-CODE\0".encode()]
        with patch("finalize_release.subprocess.run", side_effect=[subprocess.CompletedProcess([], 0, stdout=v) for v in outputs]):
            with self.assertRaisesRegex(ValueError, "regular Git blob"):
                v3_source_hashes(Path("/local/repository"), "a" * 40)


class FinalizeReleaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        # These opaque release fixtures have no Git repository. The Git reader
        # is tested separately; fixture source history supplies its own inventory.
        self.v3_mock = self.enterContext(patch("finalize_release.v3_source_hashes", return_value={}))
        self.fixture = ReleaseFixture(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_automatic_production_gate_binds_sources_and_separate_test_evidence_read_only(self):
        before = {str(p): sha(p) for p in self.root.rglob("*") if p.is_file()}
        finalizer = Finalizer(self.root)
        finalizer.r11()
        self.assertTrue(AUTOMATIC_SOURCES <= finalizer.artifacts.keys())
        self.assertIn(REPORT + "automatic-tests-fixture.json", finalizer.artifacts)
        self.assertEqual(before, {str(p): sha(p) for p in self.root.rglob("*") if p.is_file()})

    def test_automatic_production_missing_failed_or_extra_case_cannot_pass(self):
        name = REPORT + "automatic-production-acceptance.json"
        original = self.fixture.read(name)
        for case in sorted(AUTOMATIC_CASES):
            for mutation in ("missing", "failed"):
                with self.subTest(case=case, mutation=mutation):
                    changed = copy.deepcopy(original)
                    if mutation == "missing":
                        changed["cases"].pop(case)
                    else:
                        changed["cases"][case]["status"] = "failed"
                    self.fixture.write(name, changed)
                    with self.assertRaisesRegex(ValueError, "fault/scale cases"):
                        Finalizer(self.root).r11()
        self.fixture.write(name, {**original, "cases": {**original["cases"], "cluster_deployed": {"status": "passed"}}})
        with self.assertRaisesRegex(ValueError, "fault/scale cases"):
            Finalizer(self.root).r11()

    def test_automatic_production_refuses_missing_receipt_scope_or_evidence(self):
        name = REPORT + "automatic-production-acceptance.json"
        original = self.fixture.read(name)
        (self.root / name).unlink()
        with self.assertRaisesRegex(ValueError, "Missing file"):
            Finalizer(self.root).r11()
        for field, value in (("status", "pending"), ("deployment_scope", "cluster_deployed"),
                             ("test_evidence_sha256", {}), ("source_files_sha256", {})):
            with self.subTest(field=field):
                self.fixture.write(name, {**original, field: value})
                with self.assertRaises(ValueError):
                    Finalizer(self.root).r11()

    def test_automatic_production_source_or_test_evidence_tampering_is_rejected(self):
        for name in ("src/rich_campaign.py", "tests/test_rich_automatic_runtime.py",
                     "slurm/rich_campaign.sbatch", REPORT + "automatic-tests-fixture.json"):
            with self.subTest(name=name):
                path = self.root / name
                before = path.read_bytes()
                path.write_bytes(before + b"\nchanged")
                with self.assertRaisesRegex(ValueError, "Changed file"):
                    Finalizer(self.root).r11()
                path.write_bytes(before)

    def test_automatic_production_null_or_malformed_hash_is_not_a_current_file_binding(self):
        name = REPORT + "automatic-production-acceptance.json"
        original = self.fixture.read(name)
        for field in ("source_files_sha256", "test_evidence_sha256"):
            for value in (None, "not-a-sha256", 123):
                with self.subTest(field=field, value=value):
                    changed = copy.deepcopy(original)
                    changed[field][next(iter(changed[field]))] = value
                    self.fixture.write(name, changed)
                    with self.assertRaisesRegex(ValueError, "hashes are invalid"):
                        Finalizer(self.root).r11()

    def test_automatic_production_check_cannot_be_sealed_after_source_drift(self):
        finalizer = Finalizer(self.root)
        self.assertTrue(finalizer.check()["ready_to_seal"])
        self.fixture.write("src/rich_quality.py", "# Changed after readiness\n", raw=True)
        with self.assertRaisesRegex(ValueError, "Release gates remain open"):
            finalizer.seal()
        self.assertFalse((self.root / REPORT / "acceptance-register.json").exists())

    def unchanged_v3_license(self):
        self.fixture.write("LICENSE-CODE", "Unchanged released license\n", raw=True)
        self.v3_mock.return_value = {"LICENSE-CODE": self.fixture.hash("LICENSE-CODE")}
        # Unchanged v3 files are absent from both captured and changed-file lists.
        ledger = self.fixture.read(REPORT + "source-diff/change-ledger.json")
        ledger["source_file_counts"]["candidate"] += 1
        self.fixture.write(REPORT + "source-diff/change-ledger.json", ledger)
        reconstruction = self.fixture.read(REPORT + "source-patch-reconstruction.json")
        reconstruction["ledger_sha256"] = self.fixture.hash(REPORT + "source-diff/change-ledger.json")
        self.fixture.write(REPORT + "source-patch-reconstruction.json", reconstruction)

    def test_unchanged_v3_file_absent_from_capture_and_change_list_is_bound(self):
        self.unchanged_v3_license()
        finalizer = Finalizer(self.root)
        finalizer.r01()
        self.assertEqual(finalizer.artifacts["LICENSE-CODE"]["sha256"], self.fixture.hash("LICENSE-CODE"))
        self.v3_mock.assert_called_once_with(self.root, "a" * 40)

    def test_unchanged_v3_file_tampering_and_removal_are_rejected(self):
        self.unchanged_v3_license()
        self.fixture.write("LICENSE-CODE", "Unexpected replacement", raw=True)
        with self.assertRaisesRegex(ValueError, "Changed file: LICENSE-CODE"):
            Finalizer(self.root).r01()
        (self.root / "LICENSE-CODE").unlink()
        with self.assertRaisesRegex(ValueError, "Source ledger inventory differs"):
            Finalizer(self.root).r01()

    def test_unavailable_recorded_git_history_cannot_pass_r01(self):
        self.v3_mock.side_effect = ValueError("Cannot read recorded v3 Git source")
        gate = Finalizer(self.root).check()["requirements"]["R01"]
        self.assertEqual(gate["status"], "not_ready")
        self.assertIn("Cannot read recorded v3 Git source", gate["reason"])

    def test_api_coverage_uses_same_merged_and_enriched_catalog_as_server(self):
        properties = self.fixture.read(POP + "properties.json")
        properties["base.background"] = {"type": "categorical", "domain": "demographics"}
        properties["component.fixture_health"] = {"type": "number", "domain": "other"}
        self.fixture.write(POP + "properties.json", properties)
        self.fixture.write(POP + "supplement/properties.json", {
            "component.fixture_health": {"type": "categorical", "domain": "unavailable", "never_assigned_in_shard": True}})
        registry = self.fixture.read(POP + "registry.json")
        registry["components"] = [{"id": "fixture_health", "domain": "health"}]
        self.fixture.write(POP + "registry.json", registry)
        api = self.fixture.read(REPORT + "population-api-acceptance.json")
        api["property_coverage"].extend([
            {"id": "base.background", "type": "categorical", "domain": "migration", "physical_column": True, "assigned": N, "missing": 0},
            {"id": "component.fixture_health", "type": "number", "domain": "health", "physical_column": True, "assigned": N, "missing": 0}])
        self.fixture.write(REPORT + "population-api-acceptance.json", api)
        finalizer = Finalizer(self.root)
        finalizer.r07()
        self.assertEqual(finalizer.artifacts[POP + "registry.json"]["sha256"], self.fixture.hash(POP + "registry.json"))
        for field, value in (("domain", "other"), ("domain", "unavailable"), ("type", "categorical")):
            with self.subTest(field=field, value=value):
                changed = copy.deepcopy(api)
                changed["property_coverage"][-1][field] = value
                self.fixture.write(REPORT + "population-api-acceptance.json", changed)
                with self.assertRaisesRegex(ValueError, "API property coverage is incomplete"):
                    Finalizer(self.root).r07()

    def test_api_coverage_still_rejects_missing_duplicate_and_bad_denominator(self):
        api = self.fixture.read(REPORT + "population-api-acceptance.json")
        coverage = api["property_coverage"]
        malformed = [[], coverage + copy.deepcopy(coverage), [{**coverage[0], "id": "foreign.property"}],
                     [{**coverage[0], "assigned": N-1}], [{**coverage[0], "assigned": -1, "missing": N+1}]]
        for rows in malformed:
            with self.subTest(rows=rows):
                self.fixture.write(REPORT + "population-api-acceptance.json", {**api, "property_coverage": rows})
                with self.assertRaisesRegex(ValueError, "API property coverage is incomplete"):
                    Finalizer(self.root).r07()

    def add_repair_case(self):
        case = OUTPUT + CONTRACT_DIRECTORY + "/"
        names = ("implementation/execute_isolated.py", "implementation/check_frozen_composition.py",
                 "implementation/test_execute_isolated.py", "implementation/prepare_contract.py",
                 "implementation/prepare_execution_inputs.py", "EXECUTION_PLAN.md", "implementation/promote_candidate.py")
        for name in names:
            self.fixture.write(case + name, "# Offline fixture provenance: " + name + "\n", raw=True)
        self.fixture.write(case + "execution-authorization.json", {
            "helper_sha256": self.fixture.hash(case + names[0])})
        self.fixture.write(case + "execution-inputs.json", {
            "files_sha256": {names[1]: self.fixture.hash(case + names[1])}})
        self.fixture.write(case + "execution-helper-tests.json", {
            "source_sha256": {case + names[2]: self.fixture.hash(case + names[2])}})
        self.fixture.write(case + "candidate-01/promotion/receipt.json", {
            "version": "v4-frozen-life-repair-promotion-1", "helper_sha256": self.fixture.hash(case + names[6])})
        return case, names

    def test_repair_case_sources_are_bound_as_private_provenance(self):
        case, names = self.add_repair_case()
        # A future copied candidate runtime must not broaden the seven-file scope.
        self.fixture.write(case + "candidate-copy/unrelated.py", "# Not a repair helper\n", raw=True)
        finalizer = Finalizer(self.root)
        readiness = finalizer.check()
        self.assertTrue(readiness["ready_to_seal"], readiness)
        finalizer.seal()  # Temporary fixture only.
        manifest = self.fixture.read(REPORT + "release-manifest.json")
        public = {asset.get("source_path") for asset in manifest["public_served_assets"]}
        for name in names:
            self.assertEqual(manifest["files"][case + name]["sha256"], self.fixture.hash(case + name))
            self.assertEqual(manifest["files"][case + name]["role"], "private_provenance")
            self.assertNotIn(case + name, public)
        self.assertNotIn(case + "candidate-copy/unrelated.py", manifest["files"])

    def test_repair_case_requires_all_seven_files_and_four_hash_receipts(self):
        case, names = self.add_repair_case()
        for name in (*names, "execution-authorization.json", "execution-inputs.json", "execution-helper-tests.json",
                     "candidate-01/promotion/receipt.json"):
            with self.subTest(name=name):
                path = self.root / case / name
                original = path.read_bytes()
                path.unlink()
                with self.assertRaisesRegex(ValueError, "Missing file"):
                    Finalizer(self.root).r10()
                path.write_bytes(original)
        self.assertFalse((self.root / REPORT / "release-manifest.json").exists())

    def test_repair_helper_drift_is_rejected_against_each_reviewed_hash(self):
        case, names = self.add_repair_case()
        for name in (*names[:3], names[6]):
            with self.subTest(name=name):
                path = self.root / case / name
                original = path.read_bytes()
                path.write_bytes(original + b"# Unreviewed change\n")
                with self.assertRaisesRegex(ValueError, "Changed file"):
                    Finalizer(self.root).r10()
                path.write_bytes(original)

    def test_repair_helper_null_hash_and_symlink_cannot_escape_binding(self):
        case, names = self.add_repair_case()
        authorization = self.fixture.read(case + "execution-authorization.json")
        self.fixture.write(case + "execution-authorization.json", {"helper_sha256": None})
        with self.assertRaisesRegex(ValueError, "Missing repair implementation hash"):
            Finalizer(self.root).r10()
        self.fixture.write(case + "execution-authorization.json", authorization)
        path = self.root / case / names[3]
        path.unlink()
        path.symlink_to(self.root / "README.md")
        with self.assertRaisesRegex(ValueError, "Symlink"):
            Finalizer(self.root).r10()

    def test_same_finalizer_rejects_unpinned_case_file_drift_between_check_and_seal(self):
        case, names = self.add_repair_case()
        for name in names[3:6]:
            with self.subTest(name=name):
                finalizer = Finalizer(self.root)
                self.assertTrue(finalizer.check()["ready_to_seal"])
                path = self.root / case / name
                original = path.read_bytes()
                path.write_bytes(original + b"# Changed after readiness\n")
                with self.assertRaisesRegex(ValueError, "Conflicting file bindings"):
                    finalizer.seal()
                self.assertFalse((self.root / REPORT / "release-manifest.json").exists())
                self.assertFalse((self.root / REPORT / "acceptance-register.json").exists())
                path.write_bytes(original)

    def test_promotion_helper_requires_supported_receipt_and_exact_nonnull_hash(self):
        case, names = self.add_repair_case()
        relative = case + "candidate-01/promotion/receipt.json"
        original = self.fixture.read(relative)
        for changed in ({**original, "version": "foreign"}, {**original, "helper_sha256": None},
                        {**original, "helper_sha256": "0" * 64}):
            with self.subTest(changed=changed):
                self.fixture.write(relative, changed)
                with self.assertRaises(ValueError):
                    Finalizer(self.root).r10()
        self.fixture.write(relative, original)
        finalizer = Finalizer(self.root)
        self.assertTrue(finalizer.check()["ready_to_seal"])
        self.fixture.write(case + names[6], "# Changed promotion helper\n", raw=True)
        with self.assertRaisesRegex(ValueError, "Release gates remain open"):
            finalizer.seal()
        self.assertFalse((self.root / REPORT / "acceptance-register.json").exists())


    def test_inventory_enumerates_exact_miscellaneous_reader_files_only(self):
        before = public_asset_inventory(self.root)
        names = ("config/release-v4.json", "config/population-api-evidence.schema.json",
                 "experiments/archive/migration.json", "research/rich_personas/methods/writer_styleguide_sv_v1.txt",
                 "scripts/render_pipeline_report.py",
                 "reports/release-v4/historical-findings-inputs/biography-review-at-assessment.json")
        for name in names:
            self.fixture.write(name, {"fixture": "Reader evidence"})
            path = Path(name)
            self.fixture.write(str(path.with_name(path.stem + ".private" + path.suffix)), {"fixture": "Not public"})
        self.assertEqual(public_asset_inventory(self.root), before | {"/" + name: name for name in names})
        linked = self.root / names[1]
        linked.unlink()
        linked.symlink_to(self.root / "README.md")
        self.assertNotIn("/" + names[1], public_asset_inventory(self.root))

    def test_new_named_historical_witness_invalidates_prior_public_audit(self):
        name = "reports/release-v4/historical-findings-inputs/biography-review-at-assessment.json"
        self.fixture.write(name, {"fixture": "Historical assessment witness"})
        gate = Finalizer(self.root).check()["requirements"]["R10"]
        self.assertEqual(gate["status"], "not_ready")
        self.assertIn("Current public asset inventory", gate["reason"])
        self.fixture.bind_reviews()
        self.assertTrue(Finalizer(self.root).check()["ready_to_seal"])

    def test_complete_receipts_seal_and_register_binds_exact_manifest(self):
        before = {str(p): sha(p) for p in self.root.rglob("*") if p.is_file()}
        readiness = Finalizer(self.root).check()
        self.assertTrue(readiness["ready_to_seal"], readiness)
        self.assertFalse(readiness["complete_release_acceptance"])
        self.assertEqual(before, {str(p): sha(p) for p in self.root.rglob("*") if p.is_file()})
        register = Finalizer(self.root).seal()
        self.assertEqual(register["manifest_sha256"], self.fixture.hash(REPORT + "release-manifest.json"))
        self.assertEqual(set(register["requirements"]), {f"R{i:02}" for i in range(1, 12)})
        self.assertTrue(register["complete_release_acceptance"])
        self.assertEqual(before, {p: sha(Path(p)) for p in before})

    def test_partial_population_and_partial_biographies_cannot_seal(self):
        for path, key, value, gate in ((POP + "progress.json", "completed_rows", 9_999_999, "R04"),
                                      (OUTPUT + "biography-join-acceptance.json", "count", 99, "R06")):
            with self.subTest(gate=gate):
                original = self.fixture.read(path)
                self.fixture.write(path, {**original, key: value})
                self.assertEqual(Finalizer(self.root).check()["requirements"][gate]["status"], "not_ready")
                with self.assertRaises(ValueError): Finalizer(self.root).seal()
                self.assertFalse((self.root / REPORT / "acceptance-register.json").exists())
                self.fixture.write(path, original)

    def test_fixture_api_or_browser_evidence_is_never_canonical(self):
        for path, key, value, gate in ((REPORT + "population-api-acceptance.json", "scope", "fixture", "R07"),
                                      (REPORT + "browser-acceptance/checks.json", "expectedBios", 0, "R08")):
            with self.subTest(gate=gate):
                original = self.fixture.read(path)
                self.fixture.write(path, {**original, key: value})
                self.assertEqual(Finalizer(self.root).check()["requirements"][gate]["status"], "not_ready")
                self.fixture.write(path, original)

    def test_seal_detects_large_data_corruption_deferred_by_check(self):
        # Restrict the fixture's review bindings to small inputs, like real runs.
        for name in ("release-review.json", "release-operational-acceptance.json"):
            data = self.fixture.read(REPORT + name)
            data["files_sha256"] = {p: h for p, h in data["files_sha256"].items() if not p.endswith((".parquet", ".sqlite"))}
            self.fixture.write(REPORT + name, data)
        self.fixture.write(POP + "shards/part-00000000-10000000.parquet", "corrupt bytes", raw=True)
        self.assertTrue(Finalizer(self.root).check()["ready_to_seal"])
        with self.assertRaisesRegex(ValueError, "Artifact changed before seal"):
            Finalizer(self.root).seal()
        self.assertFalse((self.root / REPORT / "release-manifest.json").exists())

    def test_missing_explicit_review_does_not_infer_document_acceptance(self):
        (self.root / REPORT / "release-review.json").unlink()
        gates = Finalizer(self.root).check()["requirements"]
        self.assertTrue(all(gates[key]["status"] == "not_ready" for key in ("R02", "R03", "R09")))

    def test_changed_ui_after_browser_run_is_rejected(self):
        self.fixture.write("report_v4/app.js", "new untested UI", raw=True)
        gates = Finalizer(self.root).check()["requirements"]
        self.assertEqual(gates["R08"]["status"], "not_ready")
        self.assertIn("Changed file", gates["R08"]["reason"])

    def test_model_substitution_and_wrong_contract_are_rejected(self):
        for key, value in (("model", "some-other-model"), ("population_contract_sha256", "0" * 64)):
            with self.subTest(key=key):
                path = OUTPUT + "biography-join-acceptance.json"
                original = self.fixture.read(path)
                self.fixture.write(path, {**original, key: value})
                self.assertEqual(Finalizer(self.root).check()["requirements"]["R06"]["status"], "not_ready")
                self.fixture.write(path, original)

    def test_missing_one_trace_or_foreign_trace_is_rejected(self):
        path = POP + "biography-traces/" + f"{0:032x}.json"
        original = (self.root / path).read_bytes()
        (self.root / path).unlink()
        self.assertEqual(Finalizer(self.root).check()["requirements"]["R06"]["status"], "not_ready")
        (self.root / path).write_bytes(original)
        self.fixture.write(POP + "biography-traces/" + "f" * 32 + ".json", {"id": "f" * 32})
        self.assertEqual(Finalizer(self.root).check()["requirements"]["R06"]["status"], "not_ready")

    def test_stale_reconstruction_and_unreviewed_new_source_are_rejected(self):
        self.fixture.write(REPORT + "source-diff/03-v3-to-candidate.patch", "changed patch", raw=True)
        self.assertEqual(Finalizer(self.root).check()["requirements"]["R01"]["status"], "not_ready")
        self.fixture.write("src/new_unreviewed.py", "pass\n", raw=True)
        self.assertEqual(Finalizer(self.root).check()["requirements"]["R02"]["status"], "not_ready")

    def test_source_path_escape_symlink_and_self_reference_are_rejected(self):
        finalizer = Finalizer(self.root)
        for path in ("../outside", "/tmp/outside", REPORT + "release-manifest.json"):
            with self.subTest(path=path), self.assertRaises(ValueError): finalizer.bind(path)
        (self.root / "linked").symlink_to(self.root / "README.md")
        with self.assertRaisesRegex(ValueError, "Symlink"): finalizer.bind("linked")

    def test_all_missing_nonphysical_property_is_valid_but_assigned_value_is_not(self):
        properties = self.fixture.read(POP + "properties.json")
        properties["component.CAN_self_described_gender_mapping"] = {"type": "categorical", "domain": "unavailable"}
        self.fixture.write(POP + "properties.json", properties)
        api = self.fixture.read(REPORT + "population-api-acceptance.json")
        api["property_coverage"].append({"id": "component.CAN_self_described_gender_mapping", "type": "categorical", "domain": "unavailable", "physical_column": False, "assigned": 0, "missing": N})
        self.fixture.write(REPORT + "population-api-acceptance.json", api)
        self.fixture.bind_reviews()
        self.assertTrue(Finalizer(self.root).check()["ready_to_seal"])
        api["property_coverage"][-1].update(assigned=1, missing=N-1)
        self.fixture.write(REPORT + "population-api-acceptance.json", api)
        self.assertEqual(Finalizer(self.root).check()["requirements"]["R07"]["status"], "not_ready")

    def test_public_prose_mutation_fails_even_with_matching_offline_copy_and_fresh_hashes(self):
        bios = self.fixture.read(POP + "biographies.json")
        bios["items"][0]["texts"]["education"] = "Unreviewed replacement prose."
        self.fixture.write(POP + "biographies.json", bios)
        static = self.fixture.read("report_v4/report-data.json")
        static["biographies"] = bios
        self.fixture.write("report_v4/report-data.json", static)
        self.fixture.bind_reviews()
        gate = Finalizer(self.root).check()["requirements"]["R06"]
        self.assertEqual(gate["status"], "not_ready")
        self.assertIn("Public biography prose", gate["reason"])

    def test_trace_editorial_metadata_must_match_exact_review(self):
        path = POP + "biography-traces/" + f"{0:032x}.json"
        trace = self.fixture.read(path)
        trace["editorial_revision"]["life_only_warnings"].append("Invented limitation")
        self.fixture.write(path, trace)
        gate = Finalizer(self.root).check()["requirements"]["R06"]
        self.assertEqual(gate["status"], "not_ready")
        self.assertIn("exact editorial metadata", gate["reason"])

    def test_unapproved_life_repair_marker_is_rejected_by_existing_checker(self):
        path = BIOS + "profiles.jsonl"
        profiles = [json.loads(line) for line in (self.root / path).read_text().splitlines()]
        profiles[0]["life_reference_repair"] = {"invented": True}
        self.fixture.write(path, "".join(json.dumps(p) + "\n" for p in profiles), raw=True)
        join = self.fixture.read(OUTPUT + "biography-join-acceptance.json")
        join["original_profiles_sha256"] = digest(profiles)
        self.fixture.write(OUTPUT + "biography-join-acceptance.json", join)
        gate = Finalizer(self.root).check()["requirements"]["R06"]
        self.assertEqual(gate["status"], "not_ready")
        self.assertIn("repair stages and profile markers", gate["reason"])

    def test_old_public_audit_pending_scope_cannot_satisfy_final_gate(self):
        path = REPORT + "public-artifact-audit-final.json"
        audit = self.fixture.read(path)
        audit.update(canonical_public_trace_count_at_assessment=0, pending_final_checks=["100 traces"])
        self.fixture.write(path, audit)
        self.fixture.bind_reviews()
        gate = Finalizer(self.root).check()["requirements"]["R10"]
        self.assertEqual(gate["status"], "not_ready")
        self.assertIn("Public-artifact audit is partial", gate["reason"])

    def test_usage_unknown_outcome_blocks_but_recorded_http500_unknown_usage_is_preserved(self):
        path = REPORT + "inference-usage.json"
        dispatch = BIOS + "stages/" + f"{0:032x}" + "/earlier.dispatch1.json"
        self.fixture.write(dispatch, {"request": {"model": MODEL}})
        self.fixture.write(dispatch.replace("dispatch1", "failure1"), {"error": 'Inference failed: [{"status": 500, "body": "Internal error"}]'})
        usage = current_inference_usage(self.root)
        self.fixture.write(path, usage)
        self.fixture.bind_reviews()
        self.assertTrue(Finalizer(self.root).check()["ready_to_seal"])
        failed = next(row for row in usage["invocations"] if row["status"] == "failed_http500_usage_unknown")
        self.assertIsNone(failed["provider_reported_usage"]["total_tokens"])
        usage["invocations"][0]["status"] = "unknown_outcome"
        usage["status_counts"] = {"unknown_outcome": 1, "response_received": 1}
        self.fixture.write(path, usage)
        self.fixture.bind_reviews()
        self.assertEqual(Finalizer(self.root).check()["requirements"]["R10"]["status"], "not_ready")

    def test_new_dispatch_or_changed_outcome_invalidates_accounting(self):
        folder = BIOS + "stages/" + f"{0:032x}" + "/"
        self.fixture.write(folder + "prose.dispatch2.json", {"request": {"model": MODEL}})
        gate = Finalizer(self.root).check()["requirements"]["R10"]
        self.assertEqual(gate["status"], "not_ready")
        self.assertIn("Inference dispatch inventory", gate["reason"])
        (self.root / folder / "prose.dispatch2.json").unlink()
        envelope = self.fixture.read(folder + "prose.attempt1.json")
        envelope["receipt"]["usage"] = {"total_tokens": 9}
        self.fixture.write(folder + "prose.attempt1.json", envelope)
        # Refresh unrelated file bindings; stale accounting must still fail.
        self.fixture.bind_reviews()
        gate = Finalizer(self.root).check()["requirements"]["R10"]
        self.assertEqual(gate["status"], "not_ready")
        self.assertIn("Inference dispatch inventory", gate["reason"])

    def test_new_public_file_requires_fresh_audit_but_explicit_control_receipts_do_not(self):
        self.fixture.write(REPORT + "new-unaudited-file.json", {"fixture": True})
        gate = Finalizer(self.root).check()["requirements"]["R10"]
        self.assertEqual(gate["status"], "not_ready")
        self.assertIn("Current public asset inventory", gate["reason"])
        (self.root / REPORT / "new-unaudited-file.json").unlink()
        self.fixture.write(REPORT + "release-readiness.json", {"ready_to_seal": False})
        self.assertTrue(Finalizer(self.root).check()["ready_to_seal"])

    def test_population_registry_sample_and_supplement_snapshot_are_bound(self):
        for path, replacement, gate in (
            (POP + "registry.json", {"fixture": "changed"}, "R04"),
            (POP + "biography-sample.json", {**self.fixture.read(POP + "biography-sample.json"), "people": []}, "R06"),
            (POP + "supplement/implementation/manifest.json", {}, "R04")):
            with self.subTest(path=path):
                original = self.fixture.read(path)
                self.fixture.write(path, replacement)
                self.assertEqual(Finalizer(self.root).check()["requirements"][gate]["status"], "not_ready")
                self.fixture.write(path, original)

    def test_passed_audit_status_does_not_override_secret_or_unclassified_reasoning(self):
        path = REPORT + "public-artifact-audit-final.json"
        original = self.fixture.read(path)
        for updates in ({"credential_check": {"configured_file_read": True, "exact_credential_written_or_printed": False, "matches": 1}},
                        {"reasoning_text_candidates": [{"provider_context_candidate": True, "classification": "authored_historical_report_annotation"}]},
                        {"reasoning_text_candidates": [{"provider_context_candidate": False}]}):
            with self.subTest(updates=updates):
                self.fixture.write(path, {**original, **updates})
                self.fixture.bind_reviews()
                self.assertEqual(Finalizer(self.root).check()["requirements"]["R10"]["status"], "not_ready")

    def test_authored_historical_analysis_requires_exact_origin_binding(self):
        source = "reports/pipeline-anatomy-2026-11-30/build_report.py"
        self.fixture.write(source, 'annotation = "Authored report analysis"\n', raw=True)
        path = REPORT + "public-artifact-audit-final.json"
        audit = self.fixture.read(path)
        audit["reasoning_text_candidates"] = [{"field": "analysis", "provider_context_candidate": False,
            "classification": "authored_historical_report_annotation", "origin_evidence": {
                "path": source, "sha256": self.fixture.hash(source), "exact_builder_string_constant_match": True}}]
        self.fixture.write(path, audit)
        self.fixture.bind_reviews()
        self.assertTrue(Finalizer(self.root).check()["ready_to_seal"])
        self.fixture.write(source, 'annotation = "Changed after classification"\n', raw=True)
        self.fixture.bind_reviews()
        gate = Finalizer(self.root).check()["requirements"]["R10"]
        self.assertEqual(gate["status"], "not_ready")
        self.assertIn("Changed file", gate["reason"])

    def test_original_no_marker_freeze_is_valid_only_with_complete_bound_inputs(self):
        (self.root / POP / "freeze-complete.json").unlink()
        self.fixture.bind_reviews()
        self.assertTrue(Finalizer(self.root).check()["ready_to_seal"])
        manifest_path = POP + "manifest.json"
        original = self.fixture.read(manifest_path)
        for key in ("source_code_hashes", "source_input_hashes", "supplemental_generation_inputs", "runtime_versions"):
            with self.subTest(key=key):
                self.fixture.write(manifest_path, {**original, key: {}})
                self.assertEqual(Finalizer(self.root).check()["requirements"]["R04"]["status"], "not_ready")
        self.fixture.write(manifest_path, original)
        required_input = self.root / POP / "replay/research/statistical-input.json"
        required_input.unlink()
        gate = Finalizer(self.root).check()["requirements"]["R04"]
        self.assertEqual(gate["status"], "not_ready")
        self.assertIn("Missing file", gate["reason"])

    def test_marker_cannot_replace_frozen_hashes_and_tampering_blocks_seal(self):
        (self.root / POP / "freeze-complete.json").unlink()
        self.fixture.bind_reviews()
        # Operational/content reviews need not hash large frozen inputs; sealing must.
        for name in ("release-review.json", "release-operational-acceptance.json"):
            review = self.fixture.read(REPORT + name)
            review["files_sha256"] = {p: h for p, h in review["files_sha256"].items() if not p.startswith(POP + "replay/")}
            self.fixture.write(REPORT + name, review)
        self.fixture.write(POP + "replay/research/statistical-input.json", {"tampered": True})
        self.assertTrue(Finalizer(self.root).check()["ready_to_seal"])
        with self.assertRaisesRegex(ValueError, "Artifact changed before seal"):
            Finalizer(self.root).seal()
        self.assertFalse((self.root / REPORT / "acceptance-register.json").exists())
        self.fixture.write(POP + "freeze-complete.json", {"contract_sha256": "0" * 64})
        self.assertEqual(Finalizer(self.root).check()["requirements"]["R04"]["status"], "not_ready")


if __name__ == "__main__":
    unittest.main()
