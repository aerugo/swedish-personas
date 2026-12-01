"""Bind existing v4 acceptance evidence to a complete local release.

No generation, database scans, browser launch or provider calls. --check is
read-only; --seal additionally streams artifact hashes and writes two receipts.
See docs/RELEASE_FINALIZATION.md for the two explicit review-input contracts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from report_delivery import (verify_population_acceptance, statistical_assignment_warnings, verify_editorial_review,
                             trace_for, report_profile, verify_life_reference_repairs, enrich_revision_evidence)
from biography_polish import load_reviewed_profiles, accepted_trace
from report_assets import (read_public_asset, resolve_public_asset, DOCUMENTS, SOURCE_FILES,
                           HISTORICAL_SOURCE_ALIASES, HISTORICAL_REPORTS, NESTED_RELEASE_EVIDENCE, EVIDENCE_FILES,
                           archive_links)
from summarize_inference_usage import summarize as summarize_inference_usage
from life_reference_repair import CONTRACT_DIRECTORY
from rich_pipeline import digest
from release_change_ledger import selected, FOLDERS
from population_store import merge_catalog, enrich_catalog

REPORT = "reports/release-v4/"
OUTPUT = "artifacts/releases/v4/"
POP = OUTPUT + "population/"
BIOS = OUTPUT + "biographies/"
CONTRACT = "08880a377b6bc26753218515d1dcc2874d528f52c3589c686a298381f9fd13e7"
MODEL = "nvidia/moonshotai/kimi-k3.1-pro"
N = 10_000_000
FINALS = {REPORT + "release-manifest.json", REPORT + "acceptance-register.json"}
# These control receipts necessarily follow the static audit or contain its hash.
# They are still bound by the seal, except its own two outputs and diagnostics.
AUDIT_EXCLUSIONS = FINALS | {REPORT + name for name in (
    "public-artifact-audit-final.json", "release-operational-acceptance.json",
    "release-review.json", "finalizer-readiness-development.json", "release-readiness.json")}
DOCS = ("README.md", "docs/RELEASE_V4_POR.md", "docs/RELEASE_V4_STATUS.md",
        "docs/RELEASE_NOTES_V4.md", "docs/PIPELINE_REPORT_V4.md",
        "docs/HISTORICAL_FINDINGS_V4.md", "docs/REPORT_UX.md",
        "docs/RELEASE_FINALIZATION.md")
SERVER = ("src/population_store.py", "src/report_assets.py", "src/report_delivery.py",
          "scripts/check_report_browser.mjs", "scripts/check_population_api.py", "scripts/summarize_inference_usage.py",
          "scripts/audit_public_delivery.py")
AUTOMATIC_CASES = frozenset(("cycle_repair", "bounded_validation", "restart_without_redispatch",
    "drain_resume", "quality_bounded", "partition_100000", "quarantine_accounting",
    "snapshot_integrity", "duplicate_worker"))
AUTOMATIC_SOURCES = frozenset(("src/rich_pipeline.py", "src/rich_generate.py", "src/rich_batch.py",
    "src/rich_campaign.py", "src/rich_quality.py", "src/rich_refine.py", "src/rich_model_policy.py",
    "src/inference_client.py", "tests/test_rich_automatic_runtime.py", "tests/test_rich_generate.py",
    "tests/test_rich_batch.py", "tests/test_rich_campaign.py", "tests/test_rich_quality.py",
    "tests/test_rich_refine.py", "tests/test_rich_life_cycles.py", "tests/test_inference_safe_retries.py",
    "tests/test_inference_client.py", "slurm/rich_campaign.sbatch", "slurm/rich_collect.sbatch"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def v3_source_hashes(root, commit):
    """Read selected blobs at the exact local v3 commit; never fetch or use the index."""
    require(isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{40}", commit), "Expected exact v3 commit SHA")
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0",
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

    def git(*args):
        try:
            return subprocess.run(["git", "--no-pager", "--no-replace-objects", "-C", str(root),
                "-c", "protocol.allow=never", "-c", "core.hooksPath=" + os.devnull, *args],
                env=env, check=True, capture_output=True, timeout=30).stdout
        except (OSError, subprocess.SubprocessError) as error:
            raise ValueError("Cannot read recorded v3 Git source; local Git and the complete recorded commit/blobs are required") from error

    require(git("cat-file", "-t", commit).strip() == b"commit", "Recorded v3 object is not a commit")
    result = {}
    for entry in git("ls-tree", "-r", "-z", "--full-tree", commit).split(b"\0"):
        if not entry:
            continue
        header, relative = entry.decode("utf-8").split("\t", 1)
        mode, kind, object_id = header.split()
        if selected(relative):
            require(kind == "blob" and mode in {"100644", "100755"}
                    and re.fullmatch(r"[0-9a-f]{40}", object_id), "Selected v3 source is not a regular Git blob")
            require(relative not in result, "Duplicate selected v3 source path")
            result[relative] = hashlib.sha256(git("cat-file", "blob", object_id)).hexdigest()
    require(bool(result), "Recorded v3 selected source inventory is empty")
    return result


def public_asset_inventory(root):
    """Enumerate candidate routes, letting the existing allowlist decide access.

    Canonical routes omit the equivalent /report_v4/ prefix and / alias. No
    population data walk or repository-wide scan is needed.
    """
    root = Path(root)
    frontend = root / "report_v4"
    candidates = {"hub_v3/README.md"} | set(HISTORICAL_SOURCE_ALIASES) | set(NESTED_RELEASE_EVIDENCE) | set(archive_links(root))
    candidates.update(EVIDENCE_FILES)
    candidates.update("docs/" + name for name in DOCUMENTS)
    candidates.update("src/" + name for name in SOURCE_FILES | {"rich_migration_integration.py", "rich_practices.py", "rich_relationships.py"})
    candidates.update(str(p.relative_to(frontend)) for p in frontend.rglob("*") if p.is_file())
    for folder in HISTORICAL_REPORTS:
        candidates.update(str(p.relative_to(root)) for p in (root / "reports" / folder).rglob("*") if p.is_file())
    candidates.update(str(p.relative_to(root)) for p in (root / REPORT).glob("*") if p.is_file())
    assets = {}
    for name in sorted(candidates - AUDIT_EXCLUSIONS):
        path = resolve_public_asset("/" + name, frontend, root)
        if path is not None:
            assets["/" + name] = str(path.relative_to(root))
    assets["/reports/pipeline-anatomy-2026-11-30/exact-requests"] = None
    return assets


def current_inference_usage(root):
    """Reuse the accounting scanner to detect new dispatches or changed outcomes."""
    root = Path(root)
    usage = summarize_inference_usage([root / BIOS, root / OUTPUT / "reviewed-biographies"])
    for row in usage["invocations"]:
        path = Path(row["dispatch_path"])
        if path.is_absolute():
            row["dispatch_path"] = str(path.relative_to(root))
    return {key: value for key, value in usage.items() if key != "created_utc"}


class Finalizer:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.artifacts = {}  # Expected content hashes; large data checked at seal.
        self.gates = {}

    def path(self, relative):
        require(isinstance(relative, str) and relative and not Path(relative).is_absolute(), "Expected repository-relative path")
        p = self.root / relative
        require(not any(part in {"..", "."} for part in relative.split("/")), "Unsafe artifact path")
        require(p.resolve() == p and p.is_relative_to(self.root), "Symlink or escaped artifact path")
        require(relative not in FINALS, "Final receipts cannot hash themselves")
        return p

    def bind(self, relative, expected=None, *, deferred=False):
        p = self.path(relative)
        require(p.is_file(), "Missing file: " + relative)
        if expected is not None:
            require(bool(re.fullmatch(r"[0-9a-f]{64}", expected)), "Invalid hash: " + relative)
        actual = expected if deferred else sha(p)
        require(expected is None or actual == expected, "Changed file: " + relative)
        previous = self.artifacts.get(relative)
        require(previous is None or previous["sha256"] == actual, "Conflicting file bindings: " + relative)
        self.artifacts[relative] = {"sha256": actual, "bytes": p.stat().st_size,
                                    "hash_verified_in_check": not deferred or bool(previous and previous["hash_verified_in_check"])}
        return p

    def read(self, relative):
        return json.loads(self.bind(relative).read_text())

    def bindings(self, mapping, required=()):
        require(isinstance(mapping, dict) and set(required) <= mapping.keys(), "Missing required exact-file bindings")
        for path, expected in mapping.items():
            self.bind(path, expected)

    def candidate_sources(self):
        paths = {str(p.relative_to(self.root)) for folder in FOLDERS
                 for p in (self.root / folder).rglob("*") if p.is_file() and selected(str(p.relative_to(self.root)))}
        paths.update(p.name for p in self.root.iterdir() if p.is_file() and selected(p.name))
        return paths

    def review(self, gate, required):
        review = self.read(REPORT + "release-review.json")
        require(review.get("schema_version") == "release-content-review-1" and review.get("reviewer_kind") == "codex"
                and review.get("human_review_claimed") is False, "Explicit Codex content review required")
        decision = review.get("requirements", {}).get(gate, {})
        require(decision.get("status") == "passed" and isinstance(decision.get("rationale"), str)
                and decision["rationale"].strip(), gate + ": explicit content acceptance missing")
        self.bindings(review.get("files_sha256"), required)

    def r01(self):
        baseline = self.read(REPORT + "baseline/manifest.json")
        ledger = self.read(REPORT + "source-diff/change-ledger.json")
        reconstruction = self.read(REPORT + "source-patch-reconstruction.json")
        require(ledger["v3_commit"] == baseline["v3_commit"] == self.read("config/release-v4.json")["v3_commit"], "v3 baseline differs")
        require(reconstruction.get("passed") is True and reconstruction["ledger_sha256"] == sha(self.path(REPORT + "source-diff/change-ledger.json")), "Patch reconstruction is missing or stale")
        self.bind(REPORT + "baseline/inherited-source.tar.gz", reconstruction["baseline_inputs"]["inherited_archive_sha256"])
        self.bind(REPORT + "baseline/manifest.json", reconstruction["baseline_inputs"]["manifest_sha256"])
        for name, record in ledger["patches"].items():
            require(reconstruction["patches"][name] == record["sha256"] or
                    isinstance(reconstruction["patches"][name], dict) and reconstruction["patches"][name].get("sha256") == record["sha256"], "Patch reconstruction differs")
            self.bind(REPORT + "source-diff/" + name, record["sha256"])
        expected = v3_source_hashes(self.root, ledger["v3_commit"])
        expected.update({item["path"]: item["sha256"] for item in baseline["files"] if selected(item["path"])})
        for item in ledger["files"]:
            if item["candidate_sha256"] is None:
                expected.pop(item["path"], None)
            else:
                expected[item["path"]] = item["candidate_sha256"]
        require(set(expected) == self.candidate_sources() and len(expected) == ledger["source_file_counts"]["candidate"], "Source ledger inventory differs from current candidate")
        self.bindings(expected)

    def r02(self):
        suite = self.read(REPORT + "final-snapshot-test-suite.json")
        coverage = self.read(REPORT + "final-snapshot-test-suite-coverage.json")
        require(suite.get("successful") is True and not suite.get("failures") and not suite.get("errors"), "Regression suite failed")
        require(coverage.get("all_recorded_live_deltas_have_documented_validation") is True, "Post-snapshot coverage incomplete")
        self.review("R02", ["README.md", REPORT + "cleanup-final-review.json", REPORT + "final-snapshot-test-suite-coverage.json", *self.candidate_sources()])

    def r03(self):
        history = self.read(REPORT + "historical-findings.json")
        require(len(history.get("findings", [])) == 75, "Historical findings coverage is incomplete")
        witness = self.read(REPORT + "worked-example-ella-validation.json")
        require(witness.get("status") == "passed" and witness.get("exact_request_hashes_verified", 0) >= 4, "Complete Kimi witness missing")
        # Witness document hashes may be historical; final content review binds current docs.
        self.bind(REPORT + "worked-example-ella.json", witness["file_sha256"][REPORT + "worked-example-ella.json"])
        self.review("R03", ["docs/PIPELINE_REPORT_V4.md", "report_v4/pipeline.html", "docs/HISTORICAL_FINDINGS_V4.md", REPORT + "historical-findings.json", REPORT + "worked-example-ella.json"])

    def bind_frozen_runtime(self, population, registry):
        """The original frozen builder predates the optional completion marker."""
        marker = self.path(POP + "freeze-complete.json")
        if marker.exists():
            require(self.read(POP + "freeze-complete.json").get("contract_sha256") == CONTRACT, "Population freeze marker differs")
        code = population.get("source_code_hashes", {})
        inputs = population.get("source_input_hashes", {})
        supplemental = population.get("supplemental_generation_inputs", {})
        runtime = population.get("runtime_versions", {})
        require(all(isinstance(runtime.get(key), str) and runtime[key] for key in ("python", "numpy", "pyarrow", "duckdb")), "Frozen runtime versions are incomplete")
        require(isinstance(code, dict) and {"src/population_build.py", "src/rich_sampling.py", "src/rich_generate.py"} <= code.keys(), "Frozen source inventory is incomplete")
        actual_code = {str(p.relative_to(self.root / POP / "replay")) for p in (self.root / POP / "replay/src").glob("*.py")}
        require(set(code) == actual_code, "Frozen source inventory differs from replay files")
        base_path = "data/grounded_sources/manifest.json"
        require(isinstance(inputs, dict) and base_path in inputs and isinstance(registry.get("input_hashes"), dict)
                and registry["input_hashes"], "Frozen statistical input inventory is incomplete")
        base = json.loads(self.bind(POP + "replay/" + base_path, inputs[base_path]).read_text())
        require(isinstance(base.get("files"), dict) and base["files"], "Frozen foundational input inventory is incomplete")
        expected_inputs = {**registry["input_hashes"], **base["files"], base_path: inputs[base_path]}
        require(inputs == expected_inputs, "Frozen inputs differ from registry and foundational manifest")
        required_supplemental = {"data/taxonomy/task_catalogue_v3.parquet", "data/taxonomy/task_catalogue_v3.source.json",
                                "data/taxonomy/ssyk4.json", "config/release-v4.json"}
        require(isinstance(supplemental, dict) and set(supplemental) == required_supplemental, "Frozen generation inputs are incomplete")
        for inventory in (code, inputs, supplemental):
            for name, expected in inventory.items():
                self.bind(POP + "replay/" + name, expected, deferred=True)

    def r04(self):
        population = self.read(POP + "manifest.json")
        config = self.read("config/release-v4.json")
        require(population.get("population_size") == config.get("population_size") == N and population.get("contract_sha256") == CONTRACT, "Wrong population size or canonical contract")
        require(config.get("biography_count") == population["biography_sample"]["count"] == 100 and config.get("model") == MODEL, "Wrong canonical model/cohort")
        progress = self.read(POP + "progress.json")
        require(progress.get("status") == "complete" and progress.get("completed_rows") == progress.get("unique_ids") == N and progress.get("population_contract_sha256") == CONTRACT, "Population is partial")
        supplement = self.read(POP + "supplement/manifest.json")
        require(supplement.get("status") == "complete" and supplement.get("rows") == N and supplement.get("population_contract_sha256") == CONTRACT and supplement.get("original_columns_exact_readback") is True, "Supplement is incomplete")
        registry = self.read(POP + "registry.json")
        require(digest(registry) == population["registry_sha256"], "Population explanatory registry differs")
        self.bind_frozen_runtime(population, registry)
        identity_sample = self.read(POP + "biography-sample.json")
        require(all(identity_sample.get(key) == value for key, value in population["biography_sample"].items()), "Population sample contract differs")
        implementation = self.read(POP + "supplement/implementation/manifest.json")
        require(implementation == supplement["implementation_hashes"] and implementation.get("population_supplement.py") == supplement["implementation_sha256"], "Supplement implementation snapshot differs")
        for name, expected in implementation.items():
            self.bind(POP + "supplement/implementation/" + name, expected)
        self.bind(POP + "identity.sqlite", progress["identity_index_sha256"], deferred=True)
        for folder, contract_key in (("shards", "contract_sha256"), ("supplement/shards", "population_contract_sha256")):
            stop = 0
            receipts = sorted((self.root / POP / folder).glob("*.json"))
            require(bool(receipts), "Missing shard receipts")
            for path in receipts:
                receipt = self.read(str(path.relative_to(self.root)))
                require(receipt["start"] == stop and receipt["stop"] > stop and receipt["rows"] == receipt["stop"] - stop and receipt[contract_key] == CONTRACT, "Shard gap, overlap or contract mismatch")
                stop = receipt["stop"]
                self.bind(str(path.with_suffix(".parquet").relative_to(self.root)), receipt["sha256"], deferred=True)
            require(stop == N and len(list((self.root / POP / folder).glob("*.parquet"))) == len(receipts), "Incomplete or unreceipted shards")

    def r05(self):
        acceptance = self.read(OUTPUT + "population-acceptance.json")
        verify_population_acceptance(self.read(POP + "manifest.json"), acceptance)
        self.bind(REPORT + "population-acceptance.json", sha(self.path(OUTPUT + "population-acceptance.json")))
        summary = self.read(POP + "summary.json")
        require(summary.get("population_size") == N, "Summary has wrong population")
        self.read(POP + "properties.json")
        self.read(POP + "supplement/properties.json")

    def r06(self):
        manifest = self.read(POP + "manifest.json")
        sample = self.read(BIOS + "sampled.json")
        ids = [row["id"] for row in sample]
        require(len(ids) == len(set(ids)) == 100 and [r["index"] for r in sample] == manifest["biography_sample"]["indices"], "Fixed 100 sample differs")
        require(self.read(POP + "biography-sample.json").get("people") ==
                [{"index": p["index"], "uuid": p["id"], "name": p["base"]["name"]} for p in sample], "Population identity sample differs from biographies")
        generation = self.read(BIOS + "manifest.json")
        require(generation.get("model") == MODEL and generation.get("n") == 100 and generation.get("sample_sha256") == digest(sample)
                and generation.get("population_selection", {}).get("indices") == manifest["biography_sample"]["indices"], "Frozen generation/sample binding differs")
        require(not self.read(BIOS + "failures.json"), "Unresolved generation failures")
        join = self.read(OUTPUT + "biography-join-acceptance.json")
        require(join.get("status") == "complete" and join.get("count") == 100 and join.get("model") == MODEL and join.get("population_contract_sha256") == CONTRACT and join.get("sample_indices") == manifest["biography_sample"]["indices"], "Biography delivery is partial or from another campaign")
        require(all(join.get(key) is True for key in ("statistical_values_unchanged", "availability_and_origins_unchanged", "exact_receipt_model_verified")), "Biography joins/model were not verified")
        require(join.get("population_acceptance_sha256") == digest(self.read(OUTPUT + "population-acceptance.json")), "Stale biography/population acceptance binding")
        originals = [json.loads(line) for line in self.bind(BIOS + "profiles.jsonl").read_text().splitlines() if line.strip()]
        require(len(originals) == 100 and {p["id"] for p in originals} == set(ids) and digest(originals) == join["original_profiles_sha256"], "Original profiles differ from accepted join")
        life_repairs, repair_evidence = verify_life_reference_repairs(self.root / BIOS, generation, sample, originals, self.root / OUTPUT)
        require(join.get("life_reference_repairs") == repair_evidence, "Life-reference repair evidence differs from delivered acceptance")
        review = self.read(REPORT + "biography-review.json")
        require(join.get("editorial_review", {}).get("reviewed_count") == 100 and join["editorial_review"]["review_sha256"] == digest(review), "Complete editorial review missing/stale")
        revised, revisions = load_reviewed_profiles(originals, self.root / OUTPUT / "reviewed-biographies")
        require(digest(revised) == join["delivered_profiles_sha256"] and verify_editorial_review(originals, revisions, review) == join["editorial_review"], "Accepted revision chain or editorial review changed")
        warnings, warning_evidence = statistical_assignment_warnings(sample, self.path(BIOS + "sampled.json"), self.bind(REPORT + "fixed100-activity-overlap-audit.json"))
        require(warning_evidence == join["statistical_assignment_audit"], "Statistical warnings differ from delivered audit")
        bios = self.read(POP + "biographies.json")
        require(bios["manifest"] == join and len(bios["items"]) == 100 and {p["id"] for p in bios["items"]} == set(ids), "Delivered biography bundle differs")
        original_by_id = {p["id"]: p for p in originals}
        sample_by_id = {p["id"]: p for p in sample}
        revision_by_id = enrich_revision_evidence(revisions, review, warnings, life_repairs)
        expected_items = [report_profile({**p, "index": sample_by_id[p["id"]]["index"], "uuid": p["id"],
            "name": sample_by_id[p["id"]]["base"]["name"], "model": MODEL, "status": "complete",
            "editorial_revision": revision_by_id[p["id"]]}) for p in revised]
        require(bios["items"] == expected_items, "Public biography prose, lists or metadata differs from accepted revisions")
        for p in bios["items"]:
            require(p.get("status") == "complete" and p.get("model") == MODEL, "Incomplete/substitute delivered biography")
            trace = self.read(POP + "biography-traces/" + p["id"] + ".json")
            require(trace.get("id") == p["id"] and any(s.get("stage_name") == "prose" and s.get("status") == "validated" for s in trace.get("stages", [])), "Validated public prose trace missing")
            require(all(s.get("receipt", {}).get("model") == s.get("receipt", {}).get("response_model") == s.get("receipt", {}).get("request", {}).get("model") == MODEL for s in trace["stages"]), "Public trace model differs")
            expected_trace = trace_for(self.root / BIOS, p["id"])
            polish = accepted_trace(original_by_id[p["id"]], self.root / OUTPUT / "reviewed-biographies")
            if polish:
                expected_trace["stages"].extend(polish["stages"])
            expected_trace["editorial_revision"] = revision_by_id[p["id"]]
            require(trace == expected_trace, "Public trace differs from authenticated receipts or exact editorial metadata")
        require(len(list((self.root / POP / "biography-traces").glob("*.json"))) == 100, "Unexpected public trace inventory")
        static = self.read("report_v4/report-data.json")
        require(static.get("delivery") == join and static.get("biographies") == bios, "Static report differs from delivered biographies")

    def r07(self):
        api = self.read(REPORT + "population-api-acceptance.json")
        require(api.get("version") == "population-api-acceptance-1" and api.get("scope") == "canonical_10000000" and api.get("canonical_acceptance") == "passed" and api.get("passed") is True and api.get("population_size") == N and api.get("contract_sha256") == CONTRACT, "Canonical API acceptance missing; fixture evidence is insufficient")
        require(Path(api["data"]).resolve() == (self.root / POP).resolve() and api.get("checks") and all(x.get("passed") is True for x in api["checks"]), "Wrong API data or failed check")
        self.bind("scripts/check_population_api.py", api["implementation_sha256"])
        self.bindings(api["source_sha256"], ("src/population_store.py", "src/report_assets.py"))
        require(api["latency"]["max_seconds"] <= api["bounds"]["max_api_seconds"], "API latency exceeds declared bound")
        properties = self.read(POP + "properties.json")
        merge_catalog(properties, self.read(POP + "supplement/properties.json"))
        enrich_catalog(properties, self.read(POP + "registry.json"))
        coverage = api.get("property_coverage", [])
        checked = {p.get("name") for p in api["checks"] if p.get("passed") is True}
        require({"catalog.identifiers", "catalog.explanatory_metadata", "catalog.physical_coverage", "summary.all_property_denominators"} <= checked, "API catalog/availability verification is incomplete")
        require(bool(properties) and len(coverage) == len(properties) and {p["id"] for p in coverage} == set(properties)
                and all(type(p.get("physical_column")) is bool and p["assigned"] >= 0 and p["missing"] >= 0
                        and p["assigned"] + p["missing"] == N
                        and (p["physical_column"] or p["assigned"] == 0 and p["missing"] == N)
                        and p.get("type") == properties[p["id"]].get("type")
                        and p.get("domain") == properties[p["id"]].get("domain") for p in coverage), "API property coverage is incomplete")

    def r08(self):
        browser = self.read(REPORT + "browser-acceptance/checks.json")
        require(browser.get("passed") is True and browser.get("scope") == "Canonical full-population and biography delivery" and browser.get("expectedSize") == N and browser.get("expectedBios") == 100 and not browser.get("errors") and browser.get("checks"), "Canonical browser acceptance missing; fixture evidence is insufficient")
        require(Path(browser["data"]).resolve() == (self.root / POP).resolve(), "Browser tested another dataset")
        self.operational_bindings()

    def r09(self):
        self.review("R09", [*DOCS, REPORT + "inference-usage.json"])

    def operational_bindings(self):
        operational = self.read(REPORT + "release-operational-acceptance.json")
        require(operational.get("schema_version") == "release-operational-acceptance-1" and operational.get("status") == "passed" and operational.get("population_contract_sha256") == CONTRACT and operational.get("population_size") == N and operational.get("biography_count") == 100 and operational.get("candidate_unchanged_during_checks") is True, "Fresh operational acceptance required")
        required = set(DOCS) | set(SERVER) | {REPORT + "browser-acceptance/checks.json", REPORT + "population-api-acceptance.json", REPORT + "public-artifact-audit-final.json", REPORT + "inference-usage.json", OUTPUT + "biography-join-acceptance.json", OUTPUT + "population-acceptance.json", POP + "biographies.json", POP + "summary.json", POP + "properties.json", POP + "supplement/properties.json"}
        required.update(str(p.relative_to(self.root)) for p in (self.root / "report_v4").rglob("*") if p.is_file())
        required.update(str(p.relative_to(self.root)) for p in (self.root / POP / "biography-traces").glob("*.json"))
        self.bindings(operational.get("files_sha256"), required)
        for key in ("startup", "restart", "served_links", "public_artifacts", "inference_usage"):
            check = operational.get("checks", {}).get(key, {})
            require(check.get("status") == "passed" and isinstance(check.get("detail"), str) and check["detail"].strip(), "Operational check missing: " + key)
        return operational

    def r10(self):
        operational = self.operational_bindings()
        audit_path = REPORT + "public-artifact-audit-final.json"
        require(audit_path in operational["files_sha256"], "Operational evidence must bind final public audit")
        audit = self.read(audit_path)
        require(audit.get("schema_version") == "public-artifact-audit-1" and audit.get("status") == "passed_final_public_delivery"
                and audit.get("population_contract_sha256") == CONTRACT and audit.get("canonical_public_trace_count_at_assessment") == 100
                and audit.get("pending_final_checks") == [] and audit.get("secret_pattern_findings") == []
                and audit.get("json_parse_errors") == [] and isinstance(audit.get("dynamic_scope"), str)
                and audit["dynamic_scope"].strip(), "Public-artifact audit is partial, pending or failed")
        credential = audit.get("credential_check", {})
        require(credential.get("configured_file_read") is True and credential.get("exact_credential_written_or_printed") is False
                and type(credential.get("matches")) is int and credential["matches"] == 0, "Exact configured-credential audit is missing or failed")
        candidates = audit.get("reasoning_text_candidates")
        require(isinstance(candidates, list), "Reasoning-field audit is missing")
        for candidate in candidates:
            origin = candidate.get("origin_evidence", {})
            require(candidate.get("provider_context_candidate") is False
                    and candidate.get("classification") == "authored_historical_report_annotation"
                    and origin.get("exact_builder_string_constant_match") is True,
                    "Unclassified or provider-internal reasoning candidate remains")
            self.bind(origin["path"], origin["sha256"])
        self.bind("scripts/audit_public_delivery.py", audit["implementation_sha256"])
        trace_paths = {str(p.relative_to(self.root)) for p in (self.root / POP / "biography-traces").glob("*.json")}
        require(set(audit.get("canonical_public_trace_sha256", {})) == trace_paths and len(trace_paths) == 100, "Final public trace audit inventory differs")
        self.bindings(audit["canonical_public_trace_sha256"])
        serving = audit["serving_implementation"]
        require(serving["path"] == "src/report_assets.py", "Unexpected public serving implementation")
        self.bind(serving["path"], serving["sha256"])
        assets = audit.get("assets", [])
        require(bool(assets) and len({a["route"] for a in assets}) == len(assets), "Missing/duplicate public audit assets")
        require(set(audit.get("inventory_exclusions", [])) == AUDIT_EXCLUSIONS, "Public audit must declare exact control-receipt exclusions")
        require({a["route"]: a.get("source_path") for a in assets} == public_asset_inventory(self.root), "Current public asset inventory differs from final audit")
        for asset in assets:
            rendered = read_public_asset(asset["route"], self.root / "report_v4", self.root)
            require(rendered is not None and hashlib.sha256(rendered[0]).hexdigest() == asset["served_sha256"]
                    and len(rendered[0]) == asset["served_bytes"], "Public served asset changed: " + asset["route"])
            if asset.get("source_path"):
                self.bind(asset["source_path"], asset["source_sha256"])
        self.public_assets = assets
        usage = self.read(REPORT + "inference-usage.json")
        rows = usage.get("invocations", [])
        require(usage.get("schema_version") == "inference-usage-accounting-1" and bool(rows)
                and usage.get("invocation_count") == len(rows)
                and usage.get("status_counts") == dict(Counter(row["status"] for row in rows)), "Invalid inference accounting receipt")
        require(not any(usage["status_counts"].get(key, 0) for key in ("unknown_outcome", "dispatch_without_outcome")), "Inference invocations are pending or ambiguous")
        require(set(usage["status_counts"]) <= {"response_received", "rejected_http429", "failed_http500_usage_unknown"}, "Unknown inference accounting status")
        require(all(all(row.get("provider_reported_usage", {}).get(key) is None for key in ("prompt_tokens", "completion_tokens", "total_tokens"))
                    for row in rows if row["status"] == "failed_http500_usage_unknown"), "Unknown HTTP500 usage must not be replaced with zero")
        dispatches = {row["dispatch_path"]: row["dispatch_sha256"] for row in rows}
        require(len(dispatches) == len(rows), "Duplicate inference dispatch accounting")
        self.bindings(dispatches)
        require({key: value for key, value in usage.items() if key != "created_utc"} == current_inference_usage(self.root), "Inference dispatch inventory or outcomes changed since accounting")
        # Include provenance separately; none of these are declared safe to serve.
        for folder in (BIOS + "profiles", BIOS + "stages", OUTPUT + "reviewed-biographies", OUTPUT + CONTRACT_DIRECTORY):
            for p in (self.root / folder).rglob("*.json"):
                self.bind(str(p.relative_to(self.root)))
        case = OUTPUT + CONTRACT_DIRECTORY + "/"
        case_path = self.path(case.rstrip("/"))
        if case_path.exists():
            require(case_path.is_dir(), "Repair provenance case must be a directory")
            authorization = self.read(case + "execution-authorization.json")
            inputs = self.read(case + "execution-inputs.json")
            guards = self.read(case + "execution-helper-tests.json")
            promotion = self.read(case + "candidate-01/promotion/receipt.json")
            require(promotion.get("version") == "v4-frozen-life-repair-promotion-1",
                    "Unsupported repair promotion provenance")
            # These one-off helpers sit outside the active source ledger. Bind
            # the reviewed bytes without exposing them as public report assets.
            expected = {
                "implementation/execute_isolated.py": authorization["helper_sha256"],
                "implementation/check_frozen_composition.py": inputs["files_sha256"]["implementation/check_frozen_composition.py"],
                "implementation/test_execute_isolated.py": guards["source_sha256"][case + "implementation/test_execute_isolated.py"],
                "implementation/promote_candidate.py": promotion.get("helper_sha256"),
            }
            for name, value in expected.items():
                require(isinstance(value, str), "Missing repair implementation hash: " + name)
                self.bind(case + name, value)
            for name in ("implementation/prepare_contract.py", "implementation/prepare_execution_inputs.py", "EXECUTION_PLAN.md"):
                self.bind(case + name)
        for name in (BIOS + "manifest.json", OUTPUT + "biography-export_provenance.json"):
            self.read(name)

    def r11(self):
        acceptance = self.read(REPORT + "automatic-production-acceptance.json")
        require(acceptance.get("schema_version") == "automatic-production-acceptance-1"
                and acceptance.get("status") == "passed"
                and acceptance.get("deployment_scope") == "offline_validation_not_cluster_deployment",
                "Automatic-production offline acceptance is missing or has an unsupported scope")
        cases = acceptance.get("cases", {})
        require(isinstance(cases, dict) and set(cases) == AUTOMATIC_CASES
                and all(isinstance(case, dict) and case.get("status") == "passed" for case in cases.values()),
                "Automatic-production fault/scale cases are incomplete or failed")
        sources = acceptance.get("source_files_sha256")
        require(isinstance(sources, dict) and all(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value)
                    for value in sources.values()), "Automatic-production source hashes are invalid")
        self.bindings(sources, AUTOMATIC_SOURCES)
        evidence = acceptance.get("test_evidence_sha256")
        require(isinstance(evidence, dict) and bool(evidence), "Automatic-production test evidence is missing")
        require(all(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) for value in evidence.values()),
                "Automatic-production test evidence hashes are invalid")
        require(all(path.startswith(REPORT) and path != REPORT + "automatic-production-acceptance.json"
                    for path in evidence), "Automatic-production evidence must name separate release test receipts/logs")
        self.bindings(evidence)

    def check(self):
        for number in range(1, 12):
            key = f"R{number:02}"
            try:
                getattr(self, key.lower())()
                self.gates[key] = {"status": "passed"}
            except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError) as exc:
                self.gates[key] = {"status": "not_ready", "reason": str(exc)}
        passed = all(gate["status"] == "passed" for gate in self.gates.values())
        return {"schema_version": "release-readiness-1", "ready_to_seal": passed,
                "complete_release_acceptance": False, "requirements": self.gates,
                "bound_file_count": len(self.artifacts),
                "deferred_data_hashes": sum(not x["hash_verified_in_check"] for x in self.artifacts.values()),
                "scope": "Read-only evidence readiness; no statistical scans or release seal."}

    def seal(self):
        result = self.check()
        require(result["ready_to_seal"], "Release gates remain open: " + json.dumps(result["requirements"]))
        for relative, expected in self.artifacts.items():
            require(sha(self.path(relative)) == expected["sha256"], "Artifact changed before seal: " + relative)
            expected["hash_verified_at_seal"] = True
            public = [a for a in self.public_assets if a.get("source_path") == relative]
            expected["role"] = ("private_source_for_sanitized_public_asset" if any(a.get("sanitized") for a in public)
                else "public_asset" if public or relative.startswith(POP + "biography-traces/")
                else "private_provenance" if relative.startswith((BIOS, OUTPUT + "reviewed-biographies/", OUTPUT + CONTRACT_DIRECTORY + "/"))
                else "replay_input" if relative.startswith(POP + "replay/")
                else "population_data" if relative.endswith((".parquet", ".sqlite")) and relative.startswith(POP)
                else "source_or_evidence")
        created = datetime.now(timezone.utc).isoformat()
        manifest = {"schema_version": "release-manifest-1", "created_utc": created,
                    "population_contract_sha256": CONTRACT, "population_size": N,
                    "biography_count": 100, "model": MODEL, "files": self.artifacts,
                    "public_served_assets": self.public_assets,
                    "scope": "Exact local artifact inventory. Raw provenance is not approved for public serving. Historical receipts retain their original scope; final outputs exclude themselves."}
        manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode()
        register = {"schema_version": "release-acceptance-1", "created_utc": created,
                    "status": "complete", "complete_release_acceptance": True,
                    "requirements": self.gates, "manifest_path": REPORT + "release-manifest.json",
                    "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
                    "reviewer_kind": "codex", "human_review_claimed": False}
        # No successful register is written until every guard and hash has passed.
        folder = self.root / REPORT
        folder.mkdir(parents=True, exist_ok=True)
        for name, content in (("release-manifest.json", manifest_bytes), ("acceptance-register.json", (json.dumps(register, ensure_ascii=False, indent=2) + "\n").encode())):
            target = folder / name
            temporary = target.with_suffix(".json.tmp")
            temporary.write_bytes(content)
            temporary.replace(target)
        return register


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--seal", action="store_true")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    finalizer = Finalizer(args.root)
    try:
        result = finalizer.seal() if args.seal else finalizer.check()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if args.seal or result["ready_to_seal"] else 1
    except (ValueError, OSError) as exc:
        print(json.dumps({"status": "not_sealed", "reason": str(exc)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
