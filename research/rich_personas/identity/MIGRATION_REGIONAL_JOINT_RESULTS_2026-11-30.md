# Regional migration joint: implemented, calibrated, still developmental

The real [household sampler](../../../src/rich_households.py) now supports
`HouseholdSampler(migration_scenario="reference")` through the new
[regional joint module](../../../src/rich_migration_joint.py). The default remains
the existing sampler. This optional path couples the sampled birthplace's broad
region to latest residence ground and cumulative time in Sweden, while preserving
the existing country frequencies and full residence-history marginal within
every age/registered-sex stratum. It does not choose the most typical history.

This closes a numerical prototype and low-level integration increment. It does
not establish an empirically observed country-specific joint, activate a production
recipe/export path, or demonstrate improved biographies. No inference was used.

## Source compatibility and assumptions

The [SCB 2024 table](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__LE__LE0105__LE0105X/LE0105Demogr01N/)
provides region, latest permit ground, cumulative registered time, age and sex.
The existing 2025 tables provide country and finer residence-history margins.
They cannot be directly joined as if their category boundaries matched.

The implemented common partition uses less than ten versus at least ten
registered years, and four ground groups: work/study, non-refugee family,
protection/refugee/family, and other/missing/not-applicable. The finer 2025 states
are restored using their existing within-group mixture. That last split, the
2024→2025 association transport, and equality of added effects within a birth
region are explicit assumptions. The output is marked `model_prior_assignment`,
with both source periods and conditional probabilities retained.

The crosswalk covers all 202 country codes in the country table, including Sweden
and historical/unknown codes; 201 are foreign-country codes used by this sampler.
The frozen [UN M49 classification](https://unstats.un.org/unsd/methodology/m49/overview/)
provides a classification aid. SCB's explicit Turkey/Cyprus exception overrides
its broad region, and historical/special-code mappings are documented separately.
An old LISA grouping would give a different answer for those two countries and
was therefore not used. The reconstruction script verifies all 248 retrieved UN
rows and the complete generated crosswalk against the frozen HTML and JSON.

## Iteration and numerical result

The [first model](../../../artifacts/rich/migration_regional_joint_v1/audit.json)
preserved the margins but was unstable when source cells were suppressed. Its
largest low/high-seed conditional total-variation distance was 0.5002; for
Africa-born men aged95–99 it was 0.4701. These are sensitivity distances, not
confidence intervals or an assertion about actual individual frequencies.

The [predeclared second-step amendment](MIGRATION_REGIONAL_SHRINKAGE_PLAN_2026-11-30.md)
fixes unknown birthplace to the existing age/sex distribution and reduces the
strength of regional association where much of the source row is suppressed.
The support-based shrinkage formula is a modeling choice, not a measured effect
or estimated reliability score. Every fit is still calibrated to the same margins.
The original model, results, code and protocol hash remain preserved.

| Check | v0.2 result |
| --- | --- |
| Age/sex strata × scenarios | 42 × 5 = 210 fitted matrices |
| Maximum fine-history marginal error | 5.44×10⁻¹³ or less |
| Maximum country marginal error | 5.56×10⁻¹⁷ or less |
| Independence scenario error against existing history probabilities | 1.12×10⁻¹⁶ or less |
| Previously positive country/history combinations made impossible | 0 |
| Seeded actual-sampler draws | 20,000; declared frequency checks pass |
| Maximum low/high suppression-scenario distance | 0.1366 or less; Asia-born men100+ |
| Maximum distance below age85 | 0.0476 or less |
| Unknown-birthplace conditional distribution | Exactly baseline within floating-point tolerance |
| Focused and regression tests | 82 passed |

The [full audit](../../../artifacts/rich/migration_regional_joint_v2/audit.json),
[fitted states](../../../artifacts/rich/migration_regional_joint_v2/fits.json),
[simulation](../../../artifacts/rich/migration_regional_joint_v2/simulations.json)
and [sensitivity records](../../../artifacts/rich/migration_regional_joint_v2/suppression_sensitivity.json)
retain all scenarios and sparse strata. These checks use analytical marginal
reconstruction as well as simulation. Known positive support is checked across
all fitted strata. The actual household integration test confirms unchanged
household/child-count records, country values/probabilities and RNG position;
only the conditional history draw and its provenance change.

For illustration, at ages35–39 among registered women the independent model gives
the same protection-ground probability to every birthplace. The regional model
produces different probabilities by region. Its country-keyed examples are
**model outputs**, not measured rates for Americans, Syrians, Congolese people or
Turks. The rest-of-world association cannot resolve differences between the US
and individual South American countries. No source identity is used to determine
religion, political belief, criminal history or a narrative about trauma.

## Remaining limitations and next activation gate

Suppression uncertainty remains material in a few very small older strata; the
second model reduces it rather than resolving it. The source seeds are sensitivity
choices and do not claim to recover suppressed values or jointly satisfy every
2024 subtotal. A constraint-aware uncertainty model and/or justified pooling
would strengthen this part. Association shrinkage and temporal transport also
need sensitivity review independent of numerical convergence.

The unchanged baseline has 84 missing fine-history cells across the 42 strata.
Its exclusion of those cells remains an inherited limitation; preserving existing
positive support is not proof of complete real-world support. Country sums and
available published Africa/Asia aggregates differ by up to24 people under the
source's disclosure-control limitations. One Africa aggregate row for men100+
is absent from the local source table while country rows sum to six; it is
recorded as missing, not zero.

The subsequent [generator integration](MIGRATION_GENERATOR_INTEGRATION_2026-11-30.md)
now binds metadata, unrounded fit state and draw receipts into full preparation,
registry and export with explicit research scope. Its actual 32-person audit
preserves unrelated draws; offline eleven-field export passes. This closes the
integration step, not the uncertainty and population limitations above. Shared
family continuity, detailed country dependencies and realistic Swedish
storytelling remain separate open requirements. No current biography or
twenty-person feedback sample is changed.
