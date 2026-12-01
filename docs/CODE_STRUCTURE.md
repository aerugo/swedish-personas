# Current code structure

The maintained tree contains one product implementation. Older generators,
websites, release jobs and their dedicated tests are preserved in the
[retired-release snapshot](EVIDENCE.md#retired-release-implementations).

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


## Shared contracts and source evidence

`dataset_schema.py` defines the current export's storage fields, types and
nullability. `work_contracts.py` contains only the schemas and taxonomy lookup
used by `rich_work.py`; it has no independent work generator. `rich_export.py`
exports complete cohorts and validates their frozen receipts. It neither
invokes the old writer nor accepts a downstream work-generation command.

`grounded_population.py`, `name_kommun.py` and `surname_tilt.py` remain because
the current statistical sampler uses them. Source-fetch/extraction scripts
remain where needed to explain and rebuild the inputs; their original data
revision identifiers do not expose another product version.

`report_v4/` is the current frontend. It uses `population_store.py` and the
explicit public routes in `report_assets.py`. There is no separate legacy
website, Hugging Face application or old-site deployment workflow. Historical
reports are restored from archives and served separately.

The [property index](../evidence/README.md) connects active statistical values,
transformations, source catalogs and archived originals. Frozen sample and model
revision identifiers remain part of provenance. Never rewrite historical input
hashes, requests or population shards to match a later source tree.

## Validation

Use the locked [fresh setup](SETUP.md), current export/integration tests,
[release checks](RELEASE_FINALIZATION.md), and fixed-seed statistical comparisons.
The schema fingerprint test protects the current storage contract. Old CLI and
post-life-work tests live with their original implementation in the archive.
