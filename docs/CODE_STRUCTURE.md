# Code structure and compatibility ledger

This map distinguishes the current rich pipeline, shared contracts, optional
research, and historical release tools. The released-v3 comparison baseline is
`52f3388b0eeee1bb0c420664d9e55b48bec1b870`. The inherited working state is preserved
in `reports/release-v4/baseline/manifest.json`, `inherited-source.tar.gz`, and
`inherited-tracked.patch`. Existing generated artifacts are evidence, not source
changes to duplicate in the release diff.

## Execution boundaries

| Responsibility | Entry points and modules | Contract |
| --- | --- | --- |
| Campaign orchestration | `release_campaign.py`, `config/release-v4.json` | Freeze one population, subset and model policy; prepare/generate/export biographies from the replay runtime and serve the local explorer. |
| Statistical population | `grounded_population.py`, `rich_sampling.py`, `rich_components.py`, domain samplers | Prepared sampling owns source models; `rich_pipeline.sample_rich` retains its compatibility entry point. Preserve seed, index, sources and assumptions; callbacks support streaming. |
| Names and family countries | `rich_names.py`, `rich_name_dependencies.py`, `rich_name_evidence_sampler.py`, `rich_name_birthplaces.py`, `rich_identity.py` | Name pairing, evidence features and family-country states are different model layers. Explicit family-birthplace integration and receipt reconstruction retain the experimental interpretation. |
| Current generation | `rich_generate.py`, `rich_pipeline.py` | Frozen run configuration and statistical sample; separate work, editor, life and prose stages with request receipts. |
| Automatic production | `rich_campaign.py`, `rich_batch.py`, `rich_quality.py`, `slurm/rich_campaign.sbatch`, `slurm/rich_collect.sbatch` | Freeze sample/source/configuration, partition deterministic shards, bound validation and model repair, resume durable per-person stages without duplicate dispatch, and isolate terminal failures. The collector preserves accepted/quarantined/pending outcomes with automatic-quality lineage; it requires no per-person Codex approval. See [Slurm operations](RUNNING_ON_SLURM.md). |
| Fixed work before life | `rich_work.py` | Catalogue-bound fictional occupation detail becomes fixed input to subsequent life and prose stages. |
| Writing context | `rich_context.py`, `rich_salience.py`, `rich_material.py`, `rich_styleguide.py`, active `rich_writer_*` modules | Retain source meanings; distinguish fixed facts, constraints, editorial attention and editable fiction. Alternative research writers are outside `src/`. |
| Transport and replay | `inference_client.py`, `rich_request_*`, `rich_model_policy.py`, `rich_run_inputs.py`, `rich_pipeline.StageRunner` | Record exact requests, attempts, limits and outputs; changed configurations require a new run directory. |
| Recorded recovery | `recover_rate_limit.py`, `recovery_contract.py`, `scripts/recover_rejected_batch.py` | Preserve rejected requests and every recovery invocation. Only explicit eligible HTTP outcomes can be retried; ambiguous transport outcomes remain blocked. An explicit 500 recovery retains unknown prior generation and usage. |
| Verification and export | `rich_export.py`, `audit_rich*.py` | Verify lineage and complete cohorts before export. Export makes no inference or publication call. |
| Editorial corrections | `biography_polish.py`, `scripts/freeze_review_runtime.py`, `scripts/run_editorial_queue.py`, `scripts/merge_editorial_reviews.py` | Apply reviewed exact corrections through Kimi, preserving original profiles and statistical facts. Every correction layer needs a separate complete reading and acceptance receipt. Queue execution never grants editorial acceptance. |
| Review and reporting | `rich_report.py`, evaluation CLIs, research report builders | Structured/schema checks do not certify literary quality or empirical joint calibration. |
| Population storage and lookup | `population_build.py`, `population_store.py` | Compact statistical values, property descriptions, indexed name/ID search and read-only population queries with full-range pagination. |
| Population completion and acceptance | `population_supplement.py`, `population_fit_cache.py`, `population_validate.py` | Complete deterministic statistical projections, reuse fits only under exact input contracts, and verify replay, distributions, source contracts and biography joins before population acceptance. |
| Unattended population completion | `scripts/supervise_population_acceptance.py` | Wait for the pinned canonical build, verify readiness and source contracts, then run supplementation and acceptance in order. A running supervisor pins its operational sources; changes require a coordinated new version. Launching the supervisor does not establish completion. |
| Final report delivery | `report_delivery.py`, `report_assets.py`, `report_v4/` | Attach accepted biographies to the frozen population, verify requested and provider-reported model identity, and expose explicit public evidence routes. Production statistical records, generated originals and editorial derivatives remain distinguishable. |
| Independent delivery evidence | `scripts/check_population_api.py`, `scripts/check_report_browser.mjs`, `scripts/summarize_inference_usage.py` | Compare live API results with independent database queries, exercise browser interactions and downloads, and inventory provider-reported usage without conflating unknown usage with zero. Fixture receipts and canonical release receipts remain separate. |
| Public-content audit and final acceptance | `scripts/audit_public_delivery.py`, `scripts/finalize_release.py` | Inspect named public assets and final biography traces, then bind current R01–R11 evidence. The [finalization guide](RELEASE_FINALIZATION.md) distinguishes offline checks, actual local-server checks and the final seal; fixtures and partial cohorts cannot satisfy release acceptance. |

## Shared contracts

`src/dataset_schema.py` owns the Arrow structured, seed and condition schemas
and the released-v3 combined export field groups. It preserves field order,
integer widths, nullability and list representations. `generate.py`,
`export_hub.py`, and `export_hub_v3.py` retain public import aliases so historical
callers keep working. `rich_export.py` and `grounded_io.py` import the shared
contract directly and no longer import a legacy generator for its schema.

`src/work_contracts.py` owns the JSON schema primitives, work vocabulary and
taxonomy lookup. It also retains the exact released work-profile algorithm used
by the legacy writer and explicit post-life work adapter. This module has no
transport, generator or Arrow dependency. `prose_generate.py` re-exports its old
names, while `rich_work.py` and `rich_export.py` import the shared module directly.
New rich runs should construct work before life; the historical work routine is
retained for compatibility, not selected as a second current pipeline.
Standalone container/Slurm staging must copy `work_contracts.py` alongside
`prose_generate.py`; both remain standard-library-only. The Slurm input lists
document this dependency.

The extraction does not change statistical distributions, prompts, model
requests, rounding, exported field values or release acceptance. Source hashes
necessarily change. Explicit provenance lists include the new dependencies;
historical frozen receipts and snapshots are never rewritten to match new code.

## Deprecation and research ledger

The former `experiments/archive/`, research drivers and their tests now live in
[versioned evidence archives](EVIDENCE.md), at their original paths. The table
below records the historical migration; those directories are not maintained
checkout code. Current source evidence is indexed in `evidence/`.

| Code | Status and disposition |
| --- | --- |
| `generate.py`, `structure.py`, `prose_generate.py`, `prose_seeds.py`, `prose_merge.py` | Historical v1–v3 and grounded CLI compatibility. Retained while callers and replay contracts exist; current rich generation has its own entry point. |
| `export_hub.py`, `export_hub_v3.py`, `name_swap.py`, `health_rewrite.py`, `make_site_v3.py` | Release-specific tools. Keep their published-release meaning; do not extend them into the new campaign. |
| `publish_hf.py`, `make_site_data.py`, `test_surname_tilt.py` | Historical standalone commands, not importable library modules. They execute their work at module scope; the first publishes the old 100k release, the second writes its preview, and the third checks its surname model. Retained for the documented historical workflow; the v4 campaign never imports or invokes them. |
| `rich_perspective_eval.py` | Retained downstream study task, called explicitly by `research/rich_personas/downstream/perspective_run.py` and its tests. It compares demographic, statistical and biography inputs; it is not an alternative biography generator. |
| `work_contracts.work_profile` and `rich_export.py work` | Explicit historical/post-life work route. Current pre-life route is `rich_work.py`. Compatibility remains tested. |
| `rich_life_account.py`, `rich_action_material.py`, `rich_focused_material.py`, `rich_material_examples.py`, `rich_material_position.py`, `rich_material_questions.py`, `rich_material_realizations.py`, `rich_material_sampling.py` | Moved to `experiments/archive/`; explicit research drivers and dedicated tests retain their behavior and evidence. Not promoted by this cleanup. |
| `rich_writer_dossier.py`, `rich_writer_fiction_scope.py`, `rich_writer_focus.py`, `rich_writer_stages.py`, `rich_priority_view.py`, `rich_timeline_view.py`, `rich_prose_assembly.py` | Moved to `experiments/archive/`. Failed and successful research results remain available; these writers are not implicitly enabled. |
| `rich_measurement_contracts.py`, `rich_personality_context.py`, `rich_personality_items.py` | Moved to `experiments/archive/`. Their tests do not establish production acceptance or literary improvement. |
| `rich_selection.py` | Moved to `experiments/archive/`; inactive candidate selection with tests and no current production caller. Distinct from narrative emphasis in `rich_salience.py`. |
| `research/rich_personas/` | Maintained statistical parameters, source catalogs and transformations. Original publications and historical experiments are archived; runtime inputs are restored at unchanged paths by setup. |
| `artifacts/`, generated `reports/`, frozen snapshots | Historical and current run evidence. Keep outside ordinary source review, with manifests and concise indexes. No deletion is implied by deprecation. |

The archive contains nineteen implementations removed from the current source
tree; eighteen test modules now live under `tests/experimental/` and remain in
ordinary unittest discovery. One additional frozen v0.3 narrative selector is
preserved for the old continuous-life experiment; it is not a current selector.
Research drivers keep their established paths and
import the archive explicitly. The [migration map](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/experiments/archive/migration.json)
records every move and hash. The repository-only archive guide, `experiments/archive/README.md`,
explains execution and frozen-run compatibility. There are no import shims in
`src/` and no package initialization that runs experiments or changes import paths.

The top-level README now presents current entry points. Its accumulated diary
and the original working-note register remain in the repository-only history
index, `docs/history/README.md`. These indexes link to local research and run
artifacts; they are not report-server navigation.
The [historical findings register](HISTORICAL_FINDINGS_V4.md) accounts for all
75 review observations without treating cleanup or structural checks as proof
that scientific and editorial issues are fixed.

## Refactor safety

Keep behavior changes separate from mechanical extraction in the release notes.
Existing public aliases are compatibility surfaces; tests and historical tools
can import them. `source_code_hashes()` now discovers Python files recursively
under `src/`; explicit research drivers additionally hash their archived modules.
A future nested-package move must centralize project-root resolution; many
modules still use `parents[1]`.

The initial extraction is checked with `tests/test_shared_contracts.py`, which
compares pre-extraction schema/field and exact work-request fingerprints, verifies
legacy aliases, and checks the existing share normalization. The
[definition migration map](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/shared-contracts-migration.json)
records all sixteen extracted definitions and their exact released-v3 AST hashes. Existing rich work,
export and grounded CLI integration tests exercise actual receipt and output
paths. Model calls are unnecessary for these mechanical checks.

Statistical preparation/sampling is now separate in `rich_sampling.py`.
Remaining larger boundaries are stage execution, validators and orchestration
within `rich_pipeline.py`, and receipt
verification versus delivery formatting within `rich_export.py`. Recipe
declarations are still duplicated between those modules; consolidate them only
with the generation/export compatibility tests running together.

Historical recipe-bound wrapper tests use isolated manifest-verified runtimes
through `experiments/archive/frozen_runtime.py`. Their original approval and
request-byte contracts remain strict. Current statistical integration fixtures
refresh only explicitly named implementation/runtime metadata and the checksums
derived from it; all values, probabilities and draws remain exact comparisons.
See the repository-only `experiments/archive/README.md` for snapshot mappings
and the [field-level parity audit](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/frozen-population-differences.json)
for the checked provenance-only differences.
