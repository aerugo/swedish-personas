# Final v4 release binding

`scripts/finalize_release.py` gathers the existing acceptance evidence into one local release manifest and a machine-readable R01–R11 register. It does not generate people, call a provider, scan population tables, launch services, perform a browser run, or replace the statistical and editorial validators.

```sh
.venv-names/bin/python scripts/finalize_release.py --check
.venv-names/bin/python scripts/finalize_release.py --seal
```

`--check` is read-only and exits 1 with a per-gate reason when evidence is missing, partial or stale. A successful check means **ready to seal**, not completed release acceptance. It hashes source and evidence files, but defers population Parquet, SQLite and frozen-replay hashes until sealing. Do not list large data files in the two review-input hash maps described below: their independent population receipts already bind them.

R01 requires Git and the recorded v3 commit in the local repository so unchanged v3 files remain part of the checked source inventory.

`--seal` first performs the same checks, then streams every inventoried file and compares its actual SHA-256 with the bound value. Only after all checks pass does it write:

- `reports/release-v4/release-manifest.json`: exact file paths, sizes and hashes; population contract, size, biography count and model.
- `reports/release-v4/acceptance-register.json`: all eleven requirement decisions and the manifest's byte-level SHA-256.

The two outputs exclude themselves from the artifact inventory to avoid a hash cycle. Historical receipts are read, never rewritten. The inventory includes private original/revision provenance for reproducibility; inclusion does **not** make a file safe to serve or authorize publication. The existing report allowlist remains the public boundary.

Keep the candidate stable while performing final checks and sealing. Subsequent changes to an inventoried file invalidate that seal. This is a local integrity receipt, not a cryptographic signature, independent scientific certification, human approval or external publication.

## Required existing evidence

| Requirement | Evidence consumed |
| --- | --- |
| R01 | v3 baseline/source archive; current change ledger and patches; patch-reconstruction receipt with matching hashes; current source inventory. |
| R02 | Successful immutable regression snapshot, documented later changes, structural review, and explicit final content review bound to every current source file. |
| R03 | All 75 historical findings, the complete Kimi worked example and request verification, current pipeline guide/HTML, and explicit final content review. |
| R04 | Exact canonical contract `08880a377b6bc26753218515d1dcc2874d528f52c3589c686a298381f9fd13e7`, complete/unique 10M, complete supplement, contiguous shard receipts, explanatory registry, optional freeze marker, canonical identity sample, supplement implementation snapshot, complete frozen runtime/input bindings and index. |
| R05 | Existing five-gate population acceptance, exact 100 replay indices, byte-identical public copy, final summary and property catalogs. |
| R06 | Exactly the predetermined 100 IDs; no unresolved failure ledger entries; original/final hashes, complete editorial acceptance and verified revision chains; exact Kimi model; authenticated public traces; active warning-audit bindings; exact reconstructed public prose/lists/metadata and matching online/offline bundles. Explicit life-reference repair metadata passes the existing approved-contract checker. |
| R07 | Passed canonical API evidence for this contract and data path, measured latency within its declared bound, complete property coverage, current checker/server hashes. Nonphysical properties are valid only when all 10M values are missing, with explanatory/availability checks passed. Fixture evidence is refused. |
| R08 | Passed canonical browser evidence for 10M/100 and the correct data path; exact tested UI/docs/data/evidence bindings in the operational receipt. Fixture evidence is refused. |
| R09 | Explicit final release-notes/methodology review bound to current documents and inference accounting. |
| R10 | Passed local startup, restart, served-link and final public-artifact checks; idle inference accounting with unknown HTTP500 usage preserved; matching candidate hashes; the manifest and register. |
| R11 | Source-bound offline automatic-production acceptance: all nine required fault/scale cases pass, at least the 19 declared runtime/test/Slurm files have exact hashes, and separate test-evidence files are bound. This is not a claim of cluster deployment or 100,000 completed biographies. |

The finalizer reuses population-acceptance, editorial-review, revision-chain, life-reference-repair, evidence-enrichment, statistical-warning, profile-projection and safe-trace helpers. It reconstructs the exact public biography and trace metadata from accepted originals/revisions. It does not rerun the underlying statistical algorithms. A malformed or fabricated upstream receipt is not independent proof; the named checks and reviews must actually have been performed.

The canonical frozen builder predates `freeze-complete.json` and never wrote that marker. Its absence is valid for this original frozen format; do not create a retrospective marker. If a marker exists, its contract must match. In either format, R04 requires the complete declared source inventory to match the replay directory, the statistical input inventory to agree with the frozen registry and foundational manifest, all four supplemental generation inputs, recorded runtime versions, and every declared file to exist with a valid hash binding. `--seal` verifies the actual bytes of all those files; a marker cannot substitute for them.

R10 also retains the one-off life-reference repair as private provenance. When `artifacts/releases/v4/life-reference-repair-01` exists, all seven implementation/plan files are required: `execute_isolated.py`, `check_frozen_composition.py`, `test_execute_isolated.py`, `prepare_contract.py`, `prepare_execution_inputs.py`, `promote_candidate.py` under its `implementation/` directory, and `EXECUTION_PLAN.md`. The first three have exact hashes in the execution authorization, inputs and guard-test receipts. The promotion helper must match `helper_sha256` in `candidate-01/promotion/receipt.json`, with version `v4-frozen-life-repair-promotion-1`. The remaining preparation files and plan are bound at finalization. Missing files, mismatched hashes or changes between check and seal block acceptance. Copied validation runtimes do not broaden this explicit Python-file list; none of these private files becomes a public route.

## Automatic-production evidence

R11 reads `reports/release-v4/automatic-production-acceptance.json`, requiring schema `automatic-production-acceptance-1`, status `passed` and deployment scope `offline_validation_not_cluster_deployment`. Its `cases` object must contain exactly these nine keys, each with status `passed`: `cycle_repair`, `bounded_validation`, `restart_without_redispatch`, `drain_resume`, `quality_bounded`, `partition_100000`, `quarantine_accounting`, `snapshot_integrity` and `duplicate_worker`.

The `source_files_sha256` map must bind at least these 19 files, using their current 64-character SHA-256 values:

| Group | Required paths |
| --- | --- |
| Eight runtime modules | `src/rich_pipeline.py`, `src/rich_generate.py`, `src/rich_batch.py`, `src/rich_campaign.py`, `src/rich_quality.py`, `src/rich_refine.py`, `src/rich_model_policy.py`, `src/inference_client.py` |
| Nine test modules | `tests/test_rich_automatic_runtime.py`, `tests/test_rich_generate.py`, `tests/test_rich_batch.py`, `tests/test_rich_campaign.py`, `tests/test_rich_quality.py`, `tests/test_rich_refine.py`, `tests/test_rich_life_cycles.py`, `tests/test_inference_safe_retries.py`, `tests/test_inference_client.py` |
| Two Slurm templates | `slurm/rich_campaign.sbatch`, `slurm/rich_collect.sbatch` |

A nonempty `test_evidence_sha256` map must separately bind the actual test receipts/logs under `reports/release-v4/`. It cannot point to the acceptance receipt itself. Null or malformed hashes do not count as bindings. The case decisions must describe observed tests, including their provider doubles and local filesystem scope. Preserve earlier receipts when a later focused run supersedes their source version, and count distinct tests without adding overlapping runs. The historical 1,154-test snapshot remains a separate result.

This gate establishes the tested local implementation and reproducible campaign partition. Actual Slurm signals/requeue, cross-node filesystem behavior, endpoint access, resource use and large-run throughput still require a deployment pilot as described in `docs/RUNNING_ON_SLURM.md`. A successful R11 does not assert that every generated record will pass the fallible machine quality gate; quarantined IDs remain visible and are never replaced with easier draws.

## Explicit final content review

After the final source and documentation edits, the reviewer writes `reports/release-v4/release-review.json`. The finalizer never creates this input or infers acceptance from a document's existence.

Required structure (illustrative, not a completed review):

```json
{
  "schema_version": "release-content-review-1",
  "reviewer_kind": "codex",
  "human_review_claimed": false,
  "requirements": {
    "R02": {"status": "passed", "rationale": "Describe the actual final structural review and scoped test evidence."},
    "R03": {"status": "passed", "rationale": "Describe the actual pipeline, historical-findings and worked-trace review."},
    "R09": {"status": "passed", "rationale": "Describe the actual change narrative, measured results, limitations and reproduction review."}
  },
  "files_sha256": {"relative/path": "actual 64-character SHA-256"}
}
```

The hash map must cover the current source selection used by `release_change_ledger.py`, the cleanup review and final regression-coverage file, all documents listed in `DOCS` in the finalizer, the current pipeline HTML, historical-findings JSON, worked-example JSON and final `inference-usage.json`. It binds the candidate considered during the review; it does not assert that every source line received a new manual reading. Rationale must distinguish the frozen full regression result from focused checks of later changes.

Refresh the source ledger and patch-reconstruction evidence after adding the finalizer and after the final documentation edits. The reconstruction receipt must name the refreshed hashes; the earlier successful reconstruction remains evidence only for its earlier source candidate.

## Operational and browser binding

The operator performs the existing canonical API/browser checks and the bounded local startup/restart/public-artifact checks, then writes `reports/release-v4/release-operational-acceptance.json`.

```json
{
  "schema_version": "release-operational-acceptance-1",
  "status": "passed",
  "population_contract_sha256": "08880a377b6bc26753218515d1dcc2874d528f52c3589c686a298381f9fd13e7",
  "population_size": 10000000,
  "biography_count": 100,
  "candidate_unchanged_during_checks": true,
  "checks": {
    "startup": {"status": "passed", "detail": "Record command, local address, observed contract/counts and evidence."},
    "restart": {"status": "passed", "detail": "Record an actual stop/restart of the owned test server and successful readback."},
    "served_links": {"status": "passed", "detail": "Record the actual checked routes and link evidence."},
    "public_artifacts": {"status": "passed", "detail": "Record the inspected served artifacts, secret/forbidden-field checks and their bounded scope."},
    "inference_usage": {"status": "passed", "detail": "Record summarize_inference_usage.py --require-idle and its exact output after all jobs finish."}
  },
  "files_sha256": {"relative/path": "actual 64-character SHA-256"}
}
```

This example is not permission to mark an unperformed check passed. Capture hashes before and after the checks; set `candidate_unchanged_during_checks` only if they match. The existing browser runner does not itself capture those source/data hashes, so this receipt supplies that binding.

The required map includes all `report_v4` files, the final documents in `DOCS`, server/checker files in `SERVER`, canonical API and browser receipts, population and biography-join acceptance receipts, biography bundle, population summary, both property catalogs, every public biography trace, `public-artifact-audit-final.json` and `inference-usage.json`. Exclude both final seal outputs and the operational receipt itself. Keep old partial-cohort and fixture checks explicitly historical; they cannot satisfy a canonical gate.

After the final 100 biographies are attached and the canonical local report server is running, run the public-delivery audit from the repository root:

```sh
.venv-names/bin/python scripts/audit_public_delivery.py \
  --base-url http://127.0.0.1:8765 \
  --key-file /private/path/to/inference-key
```

Replace the example port with the actual port printed by the report launcher. Replace the example key-file path with the private configured credential file; pass the path, never the credential itself. The scanner reads the key privately for exact-match detection and refuses to write or print a result containing it. HTTP origins must use literal loopback addresses (`127.0.0.1` or `::1`); hostnames, redirects and proxies are not used. No provider request is made.

The audit inspects every currently allowed static route, then fetches the actual server metadata, property catalog, population summary, full biography bundle, all 100 public traces and all 100 sampled statistical person records. Biography and trace responses must equal their delivered files. This is a bounded public-delivery inspection: it does not read all 10M person records, exercise every query result, perform image OCR or provide complete font-aware PDF extraction. Canonical population/API acceptance supplies separate statistical and query checks.

The scanner writes `reports/release-v4/public-artifact-audit-final.json` and leaves the earlier `public-artifact-audit.json` unchanged. Once the final content and operational review receipts exist, scan the excluded control receipts separately:

```sh
.venv-names/bin/python scripts/audit_public_delivery.py \
  --check-controls --key-file /private/path/to/inference-key
```

This local check prints its result and exact checked-file hashes without writing another receipt. Run it before sealing and again after a successful `finalize_release.py --seal`, so the new manifest and acceptance register are also inspected. The explicit control exclusions below avoid a circular audit hash; they do not exempt those files from the content scan.

The final public audit is a **new** `reports/release-v4/public-artifact-audit-final.json`; preserve the earlier `public-artifact-audit.json` unchanged. Use its existing `public-artifact-audit-1` asset structure, adding:

- `status: "passed_final_public_delivery"`, the exact `population_contract_sha256`, and an explicit nonempty `dynamic_scope` statement describing actual dynamic-output inspection.
- `canonical_public_trace_count_at_assessment: 100` and `canonical_public_trace_sha256`, mapping all 100 repository-relative trace paths to their exact file hashes.
- Empty `pending_final_checks`, `secret_pattern_findings` and `json_parse_errors` arrays after the actual final checks pass.
- `credential_check` confirming the configured credential was read for comparison, never written/printed, and `matches: 0`; `implementation_sha256` binding the current `scripts/audit_public_delivery.py` scanner.
- `reasoning_text_candidates`: an explicit list. Every retained candidate must have `provider_context_candidate: false`, classification `authored_historical_report_annotation`, and hash-bound `origin_evidence` with `exact_builder_string_constant_match: true`. An unclassified or provider-internal candidate blocks sealing even if the audit's overall status says passed.
- The existing `serving_implementation` path/hash and full `assets` inventory, with each route's `served_sha256`, `served_bytes`, and underlying `source_path`/`source_sha256` when applicable. Generated routes can have a null source path.
- `inventory_exclusions`: the exact sorted paths exported as `AUDIT_EXCLUSIONS` by the finalizer. These are the two final seal outputs, final public audit, final operational/content review receipts, and the two named readiness diagnostics (`finalizer-readiness-development.json` and `release-readiness.json`), all under `reports/release-v4/`. The control receipts contain audit hashes or are created after the audit, so including their own hashes would create a cycle. The seal still binds the audit/review inputs. Readiness diagnostics are explicitly outside release acceptance; no arbitrary filename or prefix is exempt. Scan control receipts separately for accidental secrets without adding circular hash references.

Use `public_asset_inventory(root)` from the finalizer to enumerate the candidate's current canonical static routes through the existing allowlist. It omits equivalent `/report_v4/` aliases and uses `/index.html` for the root document. The audit's route/source-path map must equal that current inventory: a newly served report file invalidates an earlier audit. The finalizer calls the existing `read_public_asset` helper for every inventoried static route and verifies both source bytes and served bytes, including sanitized and generated routes. It includes the complete inventory in the release manifest. Legitimate authored analysis classifications remain supported; this is not a blanket prohibition on fields named analysis or reasoning.

Generate inference accounting with the existing `scripts/summarize_inference_usage.py --require-idle` after inference jobs finish, using its canonical defaults (`biographies` and `reviewed-biographies` under `artifacts/releases/v4`). The finalizer consumes its existing `inference-usage-accounting-1` schema and reuses the same accounting function to compare the complete current dispatch inventory and outcomes, excluding only the receipt's creation timestamp. This catches new dispatches and altered usage/outcomes even when an older receipt has otherwise valid hashes. It also checks unique invocation accounting and absence of `unknown_outcome` or `dispatch_without_outcome`. Historical `failed_http500_usage_unknown` rows remain allowed and explicit, with unknown token values left null. This supports reproducibility/accounting; it is not a claim that all provider usage or monetary cost is known.

The public-artifact check concerns the actual served output, including safe trace projection. Private provider envelopes can contain fields deliberately excluded from the report and must not be copied wholesale into a public package. Record limitations accurately rather than claiming an exhaustive secret-detection guarantee.

## Verification scope

`tests/test_finalize_release.py` uses temporary directories and small opaque data bytes to exercise acceptance boundaries. It checks read-only readiness, successful manifest/register binding and rejection of partial/fixture/model/contract/stale/path/data-integrity cases. These tests are neither a 10M validation nor a completed 100-biography review. The live release must still produce every required upstream result and both explicit final review inputs.

## Archived release baseline

Historical seals and their original document requirements are preserved in the
development-history archive. Replaying a historical seal requires the complete
restored baseline and its separately retained run artifacts. Current R09 document
review binds `docs/EVIDENCE.md` and `evidence/README.md` in place of the retired
working plan and status diary; this requires a new explicit review, never a
retrospective edit to an existing seal.
