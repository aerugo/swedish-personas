# Statistical breadth checkpoint — 29 November 2026

**Historical checkpoint:** the counts and scouting status below describe the recipe-0.12 inspection. A later same-day activation added a scoped scouting prior. The current [coverage inventory](../COVERAGE_STATUS.md) records recipe 0.15: 156 registry rows / 116 enabled, 246 inventory items, 131 families / 108 active, and 65 source records. Scouting now has a nominal 2.5% membership/affiliation prior only for ages 8–25, based on a 2024 publication saying just under 2.5% (observation year unknown); the separate 2025 count remains inactive/count-only. This does not update the earlier 10,000-proposal audit or its under-12 coverage results.

The component library meets the POR's initial breadth ambition, but several consequential distributions remain modeled or absent. Better prose, concrete life notes, family arithmetic and earlier work generation do not resolve those statistical gaps. R05–R08 and R12 remain open.

This was a bounded, offline inspection of the current recipe `rich-swedish-development-0.12`, [POR v1.13](../../../docs/RICH_PERSONAS_POR.md), [coverage builder](../build_coverage_status.py), current sampler modules and preserved [10,000-proposal audit](../POPULATION_AUDIT.md). No sources, data, sampler code or generated biographies were changed, and no inference or new population sample was run.

## Defensible counts

The coverage builder was executed with its final file write intercepted in memory. Its component and family records are identical to the saved recipe-0.4 checkpoint; the newly inspected recipe number is 0.12. All eight current sampler-module hashes also match the 10,000-proposal audit. The main registry's 36 recorded input hashes match current files. The builder's wider recorded input hashes differ from its saved checkpoint only for `rich_pipeline.py` and `rich_export.py`.

| Unit | Current count | Interpretation |
|---|---:|---|
| Main registry rows / enabled rows | 155 / 115 | Enabled rows still require individual eligibility. External adapters add assignments. |
| Complete research/operational inventory | 245 items | Includes aliases, source rows, operational measures and explicit gaps. |
| Active inventory items | 169 | Includes base endpoints and adapter outputs; not 169 independent traits. |
| Conservatively grouped families | 131 | Uses the builder's explicit grouping, not source cells, yes/no outcomes or derived flags. |
| Active families | 107 | At least one invoked operational component; 12 of these families retain unresolved parts. |
| Numeric but inactive families | 11 | Correspond to 28 inactive numeric items, including unresolved parts of active families. |
| Other nonactive families | 3 scope-unresolved; 1 count-only; 9 gaps | Unknown is not a negative answer or zero probability. |
| Source catalogue records | 64 | Different tables/years can share a publisher or study. |
| Cached base health endpoints | 11 | One endpoint selected per eligible adult; this is not complete morbidity coverage. |

The earlier 10,000 proposals actually emitted 152 distinct rich-assignment IDs and 991,113 assignment instances. Those empirical run counts are separate from the inventory's 169 active items: the latter includes base endpoints and eligibility-specific items. The audit's 90,804 `model_prior_assignment` instances are about 9.16% of assignments, **not** the total fraction relying on model assumptions: empirical-labelled items can also use modeled dependence. No post-editor or post-writing population validation follows from those proposal counts.

## What is covered, and what is still consequential

| POR domain | Executable coverage now | Highest-priority remaining work |
|---|---|---|
| Identity, partners and family | Registered sex, age-bounded identity/orientation observations, civil status, household position, resident-child groups, own-child parity and parental-loss components | Partner gender/history is not determined by orientation. Child ages, nonresident relationships, step/adoptive families and custody remain fictional/model choices. Existing separation, adoption, siblings and residence evidence is numerically catalogued but not activated. Family-schema completeness and linked-event arithmetic do not supply their prevalence. |
| Origin, language and ethnicity | Birth/parent-background categories, foreign birth country, cumulative residence and latest permit ground | Language repertoire and ethnic self-identification have no operational distribution. Minority-identity range candidates exist separately and are not active. Latest permit ground is only partial refugee-history coverage. Obtain matched definitions and denominators; do not relabel birthplace, religion or a name as these missing measures. |
| Faith and worldview | Belief, prayer, attendance, church membership, personal affiliation and importance | Affiliation/importance and their joint with practice are partly modeled; child personal religion is not covered by the adult Pew adapter. Sensitivity and conditional evidence matter more than adding more synonymous faith fields. |
| Health, function and life events | Symptoms, wellbeing, general health, disability/work-capacity partition, substance-use screens, gambling and childhood parental loss | Wider physical conditions and multimorbidity, treatment/recovery, caregiving and recent adult bereavement are incomplete. A screen does not establish clinical addiction, onset, consequences or treatment. |
| Work, money and housing | Education, employee/occupation/industry draws, resource constraints, current enforcement debt and the original task catalogue | The nonemployee complement is not a calibrated student/unemployed/self-employed/retired distribution. Income, wealth, general debt histories and housing tenure/type are incomplete. Housing-form evidence is already numeric but inactive. Canonical work profiles describe fictional work within a sampled group, not measured weekly shares. |
| Crime and victimisation | Annual personal victimisation and bounded recorded lagföring plus nested fraud/bidrag history | Tax/accounting/corruption histories are not supplied by the fraud subset. School self-reports, household property victimisation and several recorded subtypes have numeric evidence but no active appropriate joint/eligibility adapter. Current crime-free status and adult lifetime wrongdoing cannot be inferred from a negative bounded record. |
| Associations and ordinary life | Politics, volunteering, associations, adult culture/social activities, age-12–15 leisure, household pets and boats | Scouting remains count-only. The earlier audit's 1,311 children under 12 had no observed leisure-family answers. Diet/vegetarian measures remain scope-unresolved. Party choice, office and intensity remain unassigned. These are useful routes to varied ordinary lives, not only additional adversity. |

All 19 named user examples have a recorded disposition; disposition does not mean complete activation. Particularly visible unfinished examples are scouting, ethnicity/language, complete child/family arrangements and financial wrongdoing beyond fraud. The old municipality-specific first-name and regional-surname calibration is also still unestablished in this path. The original 4,348-task/428-group catalogue is present; it was model-written from JobTech taxonomy and must not be described as observed weekly task frequencies.

## Rate choices that must stay visible

| Implemented choice | What the evidence does not establish |
|---|---|
| Each of four rounded-zero religion categories receives a default 0.25% before normalization; minority importance uses a modeled joint | 0.25% is a selected sensitivity prior, not measured Swedish minority prevalence. The Swedish-language adult survey also has undercoverage and sampling uncertainty beyond rounding. |
| Positive own-child parity uses an age-43 cohort shape and an eight-year exponential tilt for younger ages | That tilt is not a measured age-specific parity schedule. Transport to foreign-born and out-of-anchor ages is explicit. |
| Adult childhood parental loss uses nearest cohorts and an independent-parent joint | Cohort transfer and mother/father dependence are not measured by those marginal tables. |
| Resource dependence strength defaults to 1; alcohol screen positivity is independent of weekly versus less-weekly use among drinkers | Preserving marginal rates does not identify the full joint. The resource audit showed substantial changes in concentration across allowed strengths. |
| Pet/boat outcomes use household-size, overlap and object-to-household projections | These are not direct personal ownership rates. |
| Recorded-crime eligibility uses Swedish birth as a proxy for residence at age 15 | All 4,558 eligible people in the earlier audit consequently received model-prior histories; foreign-born/unavailable people are not crime-free. |

These are disclosed, evidence-anchored modeling decisions, not wholly unsupported inventions. The important remaining problem is estimating or stress-testing them and recording distribution drift after the allowed model judgment and creative writing stages. New major attributes in life/prose can currently be logged as fiction or model priors without having a calibrated frequency across biographies.

## Next research actions

1. Activate a coherent family/housing layer using the already catalogued Swedish separation, residence, adoption and housing evidence; seek age-specific parity and child-age distributions. Keep own, resident and social children distinct and preserve compatible uncommon families.
2. Extend ordinary-life coverage for under-12 children and resolve scouting's unique-person/age denominator. Resolve the diet survey frame before activation. This adds everyday variety without requiring hardship.
3. Prioritize the nonemployee labour-market complement and income/housing calibration; these shape whole portraits more than another narrowly defined pastime.
4. Review language and minority self-identification estimates with their actual definitions, nonexclusive categories and uncertainty; use declared bounded priors where justified. Existing candidate ranges are a starting point, not current active rates.
5. Seek narrower Swedish tax/accounting/offending histories and treatment/care evidence, keeping annual events, recorded decisions, undetected acts and lifetime histories separate.
6. Reuse the large proposal audit for sensitivity comparisons of parity, faith, parental loss, resources and household projections, then add paired pre/post-editor and pre/post-writing counts for major traits. Report unavailable denominators and narration separately. A calibrated sample of polished biographies remains a later gate.

The immediate prose experiment can proceed. This checkpoint keeps the statistical work visible alongside it; none of these gaps requires ordinary meals, gestures, skills or dialogue to acquire individual source tables.
