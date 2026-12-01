# Assigned-field cleanup

1 December 2026. Scope: purge unused fields from maintained code and current outputs; preserve historical evidence.

The current atlas exposes **231 statistical properties and four identifiers**, down from 291 properties and four identifiers. All 10,000,000 people and the fixed 100 biographies are retained. The change removes 60 globally empty entries: nine base aliases and 51 disabled, superseded or diagnostic component entries. A null for an eligible subset is different from a field that never receives a value anywhere.

## Implementation

Removed the unused definitions from the three maintained identity, everyday and health evidence catalogs. Household source measurements remain inputs to the household sampler rather than inactive person-field definitions. Separate source answer cells used by categorical bundles remain input evidence; the registry exposes the combined field. Invalid numerical evidence or missing source attribution now fails registry construction rather than producing a permanently disabled output entry.

The base sampler no longer emits empty aliases. Health and crime adapters no longer copy research-gap pseudo-fields into every person's unavailable list. Scope reasons for active fields remain. The projection omits empty base values and does not invent a property for a module-level diagnostic. Obsolete domain mappings, tests and API fixtures were updated. Five obsolete extraction/inventory builders were removed from the maintained tree and preserved in the adjacent historical archive. The current coverage inventory describes populated output fields rather than mixing them with research proposals.

`population_projection.py` builds a separate `population/current` directory. Its catalog is selected from exact full-population assigned counts, with identifiers retained. It physically removes unused Parquet columns and their availability/origin columns. Every retained column is read back and compared with its original Arrow column across all 1,000 shards. It retains conditional fields, nested values, names, IDs, the full identity index and all 100 biography texts. No RNG stream or provider is called.

The launcher selects the current directory only after a passing projection receipt with the matching original population contract. The report bundle uses the same catalog and summaries. Reattaching the report refreshes that projection rather than restoring retired fields. The original population manifest remains the draw contract; its source hashes describe the historical draw, while the projection receipt describes this later schema revision.

## Preserved evidence

The original population and supplement, frozen replay runtimes, original generated records, prompts, responses, editorial readings and prior release seal remain unchanged. Exact historical requests and review findings can still mention retired fields; they are evidence, not current output definitions. Fields with the same spelling in a populated nested value or the released v3 schema remain valid.

The pre-change maintained source snapshot, exact retirement list, obsolete builders, earlier inventories and copies of prior release controls are preserved outside the maintained tree in `../swedish-personas-cleanup-evidence/unused-fields-20261201` relative to the repository root. This is a local archival dependency, not a published artifact.

## Verification

- `artifacts/releases/v4/population/current/projection-acceptance.json`: 10 million rows; every retained column equal; 235 catalog entries; 231 statistical properties; 100 unchanged biography texts. Per-shard source/output hashes are included.
- `artifacts/releases/v4/field-cleanup/browser/checks.json`: actual Chrome navigation through every current property, exact saved counts and tables, filtered child-news counts, loading/error/race handling and mobile overflow checks.
- `artifacts/releases/v4/field-cleanup/api-acceptance.json`: independent DuckDB oracle for current full-population counts, filters, search and person records.
- `artifacts/releases/v4/field-cleanup/source-changes.patch`: reconstructable source/schema/test/document changes against the preserved pre-cleanup snapshot, checked with ordinary `git apply`. The companion JSON records file hashes and its comparison scope.
- `reports/release-v4/current-revision.json`: current source/schema revision checks and the separate status of the earlier release seal. Test and comparison receipts are in `artifacts/releases/v4/field-cleanup`.

Verification passed: **1,307 full-suite tests**, followed by **57 focused tests** after adding the stale-summary guard; **146 API assertions across 58 requests**; navigation through **all 231 properties**; and **30 report-browser checks**, including real CSV downloads, search, biography/trace dialogs and offline rendering. The maximum measured API response was 7.13 seconds. A separate scan of all 1,000 original shards confirms zero assigned values were discarded.

The tests retain historical statistical regression fixtures. Their adapter projects out explicitly retired definitions and empty aliases, refreshes declared implementation bindings, and still compares retained values, probabilities and draws. This does not rewrite the original fixtures.

## Operation

Run the atlas with the existing launcher or:

```sh
.venv-names/bin/python src/release_campaign.py serve --port 53664
```

For a different completed population, publish a new assigned-field projection into a destination that does not exist:

```sh
.venv-names/bin/python src/population_projection.py \
  --data artifacts/releases/v4/population \
  --output artifacts/releases/v4/population/current \
  --frontend report_v4
```

Existing destinations and incomplete projections fail closed. Inspect an interrupted `.building` directory before removing it and retrying. Do not edit the frozen source population to change the current schema.

New Slurm campaigns freeze the cleaned maintained sampler. Existing campaigns continue to use their original frozen runtime, as required for reproducibility. This revision makes no provider calls and does not claim a new Slurm deployment or a 100,000-person generation run.
