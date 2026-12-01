# Research evidence and operational inputs

This directory is an evidence store as well as a research workspace. Some files
are runtime dependencies of the current generator. A file being under `research/`
does not mean it is unused, experimentally inactive, or safe to remove. The
[current pipeline report](../docs/PIPELINE_REPORT_V4.md) explains the methodology;
the [v4 acceptance register](../docs/RELEASE_V4_STATUS.md) states what is verified.

## Operational assets and source evidence

| Location under `rich_personas/` | Role and boundary |
| --- | --- |
| `identity/`, `everyday/`, `health_crime/` | Source inventories, measurement definitions and component inputs used by current samplers. Preserve raw receipts, source periods and unavailable states. |
| `family_followup/`, `housing_2025/`, `activity_status/` | Household, child-family, housing and activity evidence, reconciliation and fitting work. Candidate files do not become accepted sources merely by existing. |
| `naming/model.json`, `naming/evidence_v2/`, `naming/cluster_matching/`, `naming/birth_country_plan_2026-12-01/` | Distinct name-dependency, evidence, cluster and joint family-country model layers. Current sampler receipts select and hash their dependencies; family-country probabilities remain experimental. |
| `personality/` | Accepted input moments/aspect parameters coexist with research adapters, source mappings and failed narrative comparisons. Transport assumptions stay explicit. |
| `methods/tokenizer/gemma4/` | Pinned tokenizer assets for the Gemma request budget; operational for recipes using that gate, not required as a Kimi tokenizer. |
| `COVERAGE_STATUS.*`, `POPULATION_AUDIT.md`, `coverage_history/` | Coverage summaries and historical checkpoints. Consult the release acceptance register for current delivery claims. |

Use the selected run's `source_input_hashes`, registry, source snapshots and model
receipts to determine exactly which files affected a draw. Code references such
as `rich_components.py`, `rich_name_birthplaces.py` and `rich_run_inputs.py` define
the operational dependencies. Source data were not moved during cleanup.

## Experiment drivers, findings and old working notes

`methods/`, `personality/` and `downstream/` contain explicit experiment drivers,
predeclared protocols, raw outputs and readings. The source implementations of
inactive alternatives now live in [`experiments/archive/`](../experiments/archive/README.md);
their drivers retain established paths beside the protocols. The
[migration map](../experiments/archive/migration.json) records moved files and
compatibility repairs. They are not alternate release entry points.

Keep unsuccessful trials, incomplete runs and negative findings: they explain
why a candidate was rejected and prevent repeated unsupported claims. Historical
`code_snapshot/`, `prechange/` and `frozen_workspace/` trees remain frozen. New
experiments use new run directories and bind their own inputs; historical hashes
and receipts must not be rewritten to fit the current code.

The [history index](../docs/history/README.md) replaces the top-level working
diary with navigation. The original rich plan, goal and requirement register
remain at their cited paths with historical banners. New release decisions and
status updates belong in the [v4 POR](../docs/RELEASE_V4_POR.md) and acceptance
register, not appended to old evidence.
