# v4 execution and acceptance register

Updated: 1 December 2026. **Population and 100-biography local delivery complete;
formal release acceptance is evidence-bound. Not published.** The [Plan of Record](RELEASE_V4_POR.md)
defines R01–R11. The [canonical configuration](../config/release-v4.json) fixes the
population, sample and model; no person or model was substituted.

The full draw contains **10,000,000 unique records**, **235 current catalog entries** and
**231 non-identifier distributions**. All five [population gates](../reports/release-v4/population-acceptance.json)
passed, including 100 exact frozen replays. The [canonical API check](../reports/release-v4/population-api-acceptance.json)
passed 146 assertions across 58 HTTP requests.

All **100 Kimi K3.1 biographies** have been generated, completely read, accepted
and joined to the population. The [review register](../reports/release-v4/biography-review.json)
records **355 resolved findings: 64 major and 291 minor**. There are **97 revised
portraits, three accepted unchanged, and 109 accepted correction layers**.
These are Codex editorial readings, not human-review claims. Original profiles,
life-ledger warnings and requests remain preserved; statistical values are unchanged.

| Requirement | Status | Evidence and acceptance boundary |
| --- | --- | --- |
| R01 Baseline | Reconstructable comparison | Released v3 `52f3388b0eeee1bb0c420664d9e55b48bec1b870`; [review guide](REVIEWING_V4.md), change ledger and reconstructable patches. Final edits require refreshed exact hashes. |
| R02 Structure | Cleanup and scoped checks recorded | [Code map](CODE_STRUCTURE.md), 19 inactive implementations and 18 tests archived, [coverage register](../reports/release-v4/final-snapshot-test-suite-coverage.json). |
| R03 Pipeline report | Revised guide and complete Kimi witness delivered | [Pipeline guide](PIPELINE_REPORT_V4.md), [75 historical findings](HISTORICAL_FINDINGS_V4.md), [Ella's exact trace](../reports/release-v4/worked-example-ella.json). Final qualitative acceptance remains part of sealing. |
| R04 10M population | Passed | Complete base and supplementary data, unique identities, full schema and 100 exact frozen replays. |
| R05 Statistics | Passed within declared scope | All 231 current distributions total 10M with assigned + missing = 10M; 21 declared source/model controls passed. Broader empirical calibration is not claimed. |
| R06 100 Kimi biographies | Complete and accepted | All 100 fixed IDs attached; all 355 findings resolved and 109 correction layers accepted. Exact join receipt: `artifacts/releases/v4/biography-join-acceptance.json`. |
| R07 Search/exploration | Canonical API checks passed | [146 assertions/58 requests](../reports/release-v4/population-api-acceptance.json); [UX scope and latency](REPORT_UX.md). |
| R08 HTML report | Full cohort attached | Population development checks are preserved; final browser evidence binds the delivered 100 biographies/traces, actual controls and desktop/mobile views. |
| R09 Release notes | Final results documented | [Changes, methodology, measured results and limits](RELEASE_NOTES_V4.md). |
| R10 Delivery | Evidence-bound operational finalization | [Finalization procedure](RELEASE_FINALIZATION.md); a seal is written only after every R01–R11 gate passes. |
| R11 Automatic production | Automatic runner implemented | [Slurm operations](RUNNING_ON_SLURM.md), automatic stage/quality validation, durable restart, deterministic shards and collected terminal outcomes. Offline/runtime evidence does not claim a Slurm deployment or 100k inference run. |

## Inference and verification scope

The [usage ledger](../reports/release-v4/inference-usage.json) records 605 durable
invocations: 457 responses, 144 explicit HTTP429 rejections and four HTTP500
outcomes with unknown usage. Successful responses reported 8,669,575 prompt and
1,420,015 completion tokens, totaling 10,089,590. None of those responses lacks
usage. The four uncertain error outcomes are not counted as zero, and no price
is inferred. Inference workers were idle when this final ledger was reconciled.

The prior immutable source snapshot passed **1,154 actual tests**, with no failures,
errors or skips. Later changes have separate scoped evidence in the coverage
register; overlapping runs are not summed. The automatic production runner
has machine quality gates and no per-person Codex dependency. The [260-case
offline runtime verification](../reports/release-v4/automatic-production-runtime-tests.json)
checks client, campaign, quality, assessment and export behavior with provider
doubles and fixtures. Its acceptance is distinct from the 100-person editorial audit.

Anton's original circular life reference remains preserved. Its explicitly
authorized one-edge repair was executed and verified through the frozen
runtime, followed by full portrait acceptance. Future active runs reject such
cycles inside bounded life-stage validation. The historical 108-file runtime
was not silently updated.

## Current field cleanup

The assigned-field revision removes 60 globally empty entries at their producers and from the physical serving data. It preserves all 10 million retained records and all 100 biography texts. The original release seal remains historical and does not attest this later revision. Current validation is recorded separately in [the cleanup report](FIELD_CLEANUP_V4.md) and `reports/release-v4/current-revision.json`.

## Closeout and history

The finalizer binds delivered browser/public-content/restart evidence, R11
proof, exact source comparison and qualitative review to R01–R11 in
`reports/release-v4/release-manifest.json` and
`reports/release-v4/acceptance-register.json`. It writes a seal only when every
required gate passes; the saved register governs formal acceptance. A real Slurm site pilot remains deferred deployment work, not a local-release claim.

The immutable [34-person](../reports/release-v4/biography-checkpoint-34.json) and
[55-person](../reports/release-v4/biography-checkpoint-55.json) checkpoints and
[71-person trace probe](../reports/release-v4/public-trace-compatibility-71.json)
retain their original limited scopes. Execution chronology and earlier process,
approval, recovery and promotion details are preserved in repository-only
`docs/history/V4_EXECUTION_NOTES_2026-12-01.md`, indexed by
`docs/history/README.md`; they are not current status.
