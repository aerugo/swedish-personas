# Regional migration in the real generator and export

Status: optional development integration tested, 2026-11-30. No production
default changed; no new biographies or inference calls. This completes the
preparation/registry/export step left open by the
[regional-model results](MIGRATION_REGIONAL_JOINT_RESULTS_2026-11-30.md).
It does not establish population or literary acceptance.

## What changed

`sample_rich(..., recipe=RELIGIOUS_PRACTICE_RECIPE, migration_scenario=...)`
and `rich_generate.py --migration-scenario` now enable the existing calibrated
regional model explicitly. The supported scenarios are `reference`,
`suppressed_low`, `suppressed_high`, `weaker`, and `independent`. The CLI requires
`--religious-practice` solely to select the existing recipe0.30 foundation;
this introduces no statistical link between migration and religion.

The registry stores all 42 unrounded fitted matrices, fine-history probabilities,
country margins, source hashes, suppression assumptions and convergence evidence
before any record is produced. It stores them once per run. Each person receives
a compact `regional_migration` receipt linking the exact draw and fitted stratum,
or explicitly declaring that the person is outside the foreign-born scope.
The generation contract declares `regional-migration-integration-0.1` alongside
the existing `regional-migration-joint-0.2` model in the registry.

Export reconstructs the model from frozen sources, verifies its implementation
and fit registry, and reproduces each country/history draw from its original
random stream. It compares both original and selected assignments and the
profile receipt. Missing declarations, changed probabilities, changed draw
values, altered conditioning or lost provenance fail verification. The existing
rich export ledger retains both the complete profile and sampled record; its
registry sidecar retains the fitted model. The public Parquet schema is unchanged.

The optional country/history pair is fixed during the current component editor.
A score-1 edit to either would require an explicit dependency-reconditioning
transaction, which has not been implemented for this pair. Other permitted
score-1 edits, including the separately implemented history/personality route,
remain available. This is a bounded implementation limitation, not a claim that
model plausibility judgments should never change demographic components.

## Evidence

The [actual CLI audit](../../../artifacts/rich/migration_generator_integration_v1/verification.json)
and [per-person comparisons](../../../artifacts/rich/migration_generator_integration_v1/comparisons.json)
are reproducible with [the saved audit program](migration_generator_integration_audit.py).
The program refuses to overwrite its prior result.

| Check | Result |
| --- | --- |
| Actual CLI sample | 32 people, seed 2026113004; nine foreign-born |
| Fitted age/registered-sex strata | 42, persisted before row hashes |
| Conditional history values changed versus the same-seed baseline | 1 of nine foreign-born records |
| Country values, country draws and country probabilities changed | 0 |
| Base demographics, unrelated components or personality states changed | 0 |
| Frozen generator code files verified | 110 |
| Frozen statistical/source files verified | 103 |
| Source-based reconstruction of complete records | All 32 pass |
| New model inference calls / new finished biographies | 0 / 0 |

The change count in this small cohort is an integration diagnostic. It is not an
estimate of the new model's population effect. Analytical margins, positive
baseline support and suppression sensitivity were tested separately in the
earlier 210-fit, 20,000-draw audit.

Across focused and regression batches, **194 distinct test cases pass**. These
include all-stratum numerical checks; real preparation with ten aspects and
persisted personality state; streaming preparation; frozen-source reconstruction;
invalid CLI/recipe guards; altered-draw/fit rejection; editor dependency limits;
and the real `run_person → load_run → export_run` path. The latter uses three
explicitly offline responses (temperament, life, prose) and verifies all eleven
text fields plus both sides of the complete provenance ledger. It provides no
evidence that a new live biography is good.

An initial test assertion looked for the new receipt at the top of the existing
export ledger instead of inside its `profile` and `sample` entries. The export
had retained it correctly; the assertion was corrected and rerun successfully.
The full-source freeze and model-dependency checks pass after the final code
change. Harmless sandbox warnings from Arrow's CPU-cache inspection occurred
during the Parquet test; the actual round-trip succeeded.

## Limits and next work

This integration preserves the model's existing limitations: 2024→2025 transport,
regional rather than country-specific association, suppression sensitivity in
small older strata, declared shrinkage, and 84 missing baseline history cells.
Countries within a broad region still share the added association. Latest
residence ground is not first-arrival motive, ethnicity, religion or trauma.
The method is not a validated full Swedish joint population model.

The default remains unchanged. Existing reviewed biographies and source artifacts
remain intact. Before a production decision, review sparse-cell/transport
uncertainty, within-region country differences and the effect of any future
reconditioning on frequencies and tails.

Return next to W1/W4/W5: shared life continuity, individual fictional material and
Swedish realization. The positive authored-material examples and the user's
preferred Gemma portraits remain comparison references, with their known flaws.
The previous priority-only and action-schema experiments did not establish a
remedy. Choose a mechanism after tracing what distinguishes the successful
material, then evaluate complete portraits. Richness, consistency and freedom
from repeated tropes remain acceptance conditions; a working statistical adapter
does not close them.
