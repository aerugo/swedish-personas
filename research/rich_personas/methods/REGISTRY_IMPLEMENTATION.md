# Rich-component registry: implementation checkpoint

Checkpoint: 2026-11-28. Adapter version: `rich-components-0.2.0`.

The registry supplies **evidence-anchored proposals for rich fictional lives**. It does not identify Sweden's complete joint distribution, and its observations are not a checklist of mandatory biography topics. Richness, coherent life histories, active plausibility editing, natural Swedish and all eleven text fields remain downstream acceptance gates. Passing these sampler tests does not establish that the release is ready.

## API and provenance

`src/rich_components.py` is standard-library Python and performs no inference or network requests.

- `load_registry(root=None)` returns `version`, `sources`, `components`, `gaps`, `input_hashes`. The default root is the repository root. All research inputs are preserved unchanged. A second hash pass detects concurrent input changes and rejects an inconsistent load. The calling CLI must retain the returned snapshot with its run.
- `sample_components(registry, context, rng)` returns `assignments`, `unavailable`, `assumptions`. Required context is integer age in 0–125; registered sex is needed by sex-conditioned entries. `base_background` establishes Sweden-born eligibility where required. Other supplied context fields are reserved for dependency work; this adapter does not pretend that civil status or employee status is already conditioned throughout.
- Each assignment retains `id`, `label_sv`, typed `value`, `value_sv`, `origin`, `source_ids`, `unit`, `reference_period`, `reference_year`, `distribution`, `draw`, `notes`, `domain`, `eligible_population` and `narrative_policy`.
- `distribution.probabilities` is the actual conditional draw distribution. `target_probabilities`, when present, is the eligible proposal marginal before semantic parent conditioning; `source_marginal_probabilities` preserves the original subtype marginal when transported. `raw_percent` retains published or derived source weights before rounding normalization. A selected conditional cell, its source keys and available error margin remain in `conditioning.cell`. Source documents and complete measurement rows remain in the snapshot's `sources` and component `raw_evidence`.
- Parent education has a dictionary value and nine explicit dictionary states, with separate mother/father probabilities and random draws. This supports typed downstream edits without pretending that the observed marginals measure their joint distribution.
- `origin=empirical_assignment` means an evidence-anchored proposal. It does **not** assert that every conditional coupling is directly measured. Notes and run-level assumptions identify modeled couplings; a report should describe them accordingly.

The frozen research checkpoint has **153 measurement families**: 33 identity/family entries and 120 everyday-life entries. The adapter creates two exclusive-answer bundles, producing **155 registry rows: 115 enabled and 40 visible exclusions**, with 32 merged source records. These are measurements, not 115 independent traits. Enabled means usable for some eligible context, not everyone. With the checked seed and Swedish-born female context, ages 20 and 40 receive 92 and 91 assignments from 11 distinct sources respectively. Ages 5 and 13 receive 2 and 23; gaps for early childhood are substantial and must not be filled by misapplying adult rates.

Input hashes at this checkpoint:

| Input | SHA-256 |
|---|---|
| `identity/findings.json` | `5fc36f174b16d668a72c8256f05524f4b5f1c2438d98fafc2c2bd1f3d9f8ed65` |
| `everyday/components.json` | `19c3790012fb463a105151d6507b3f0dfd35dff45c35c1549fb3ab8e34dcbc82` |
| `everyday/sources.json` | `b0626066f82df4f0e4e9d19281fab8da426969c001cc404d9c9114012aac8df8` |

Paths are relative to `research/rich_personas/`. A later run's saved hashes take precedence over this descriptive checkpoint.

## Activated evidence and rules

1. Sexual orientation and gender identity use one categorical draw each, conditioned on the source's registered-sex columns and its 16–84 frame. Trans experience and intersex variation are separate self-reports, never inferred from another response. Their complement is “not a positive self-report,” not a medical conclusion. Raw published percentages are retained; sums within one percentage point of 100 are normalized explicitly for rounding.
2. Young-adult relationship status, disclosure and parental education retain the 16–29 frame. Disclosure applies only after an eligible non-heterosexual response. An unextracted residual remains unspecified. Parent education uses independent parental marginals, openly recording the unmeasured pairing.
3. Belief, prayer, religious attendance and church membership remain different constructs. Attendance or belief never supplies a denomination. The church membership measure is an all-resident marginal; age/origin dependence remains unknown. Source age and reference year remain visible.
4. Registered childlessness is available only for the exact published ages 25, 30, 35, 40, 45 and 50, with registered-sex and Sweden-born eligibility. There is no age interpolation, foreign-born transport or conversion to number of children. Household construction belongs to the separate household sampler.
5. SOM activity frequency uses five mutually exclusive bins derived from four cumulative thresholds. Where an age-specific annual participation rate is available, that annual rate is applied exactly, while the national frequency mix *among participants* is transported to that age. This does not claim an observed age-specific weekly rate.
6. “Watched Swedish film” is nested within “watched film.” Iterative proportional fitting constructs the maximum-entropy joint frequency table respecting the subset support and both marginals. Association beyond that constraint is an explicit modeling assumption. Infeasible source marginals fail visibly.
7. Any volunteering uses the published age-specific rates. Volunteering types are conditional on any volunteering; their national share among volunteers is transported across age bands. Given volunteering, types remain independent proposals. Adjusted odds ratios are retained in research but are not converted into probabilities without an intercept and matching covariate specification. Frequency among volunteers is retained in research but not yet drawn separately.
8. SCB ULF finance/leisure indicators use matching age × registered-sex cells, preserving suppressed values as unavailable. Different income and household conditional views are not multiplied together. `ulf_economic_ease` replaces independent E210/E211 draws with difficulty/ease/other; `ulf_paid_leisure` replaces F670/E241 with participation/cannot afford/other nonparticipation. These pairs are disjoint answers to one question. The residual is not assigned an invented middle interpretation.
9. Child leisure entries apply only to ages 12–15. The source labels girls/boys; mapping these to the adapter's registered-sex field is stated as a proxy, not an independently verified gender-identity measurement. An absent or suppressed cell never becomes zero.
10. Current enforcement debt uses source debtor counts divided by explicit, matching SCB age/registered-sex denominators. The published rounded headline percentage is not treated as exact. Denominator disclosure-control limitations remain visible. The 0–17 source band is coarse; it does not measure separate infant or teenage rates.

All source limitations and available measurement definitions are copied into assignment notes so the compact generation prompt retains the substantive meaning. ULF defines age at 31 December before the survey year; using the persona's age to choose that band is explicitly a snapshot proxy, not longitudinal age alignment. Broad age bands likewise assume a constant rate within the band unless finer evidence is available.

## Exclusions and unresolved modeling

Household pet/boat/housing rates, household shares, family-unit child counts, object stocks, association member totals and unsupported cohort rates cannot be sampled as person probabilities here. They remain visible with reasons. Conditional custody and migration-stock additions need appropriate household/history context and reviewed adapters. A religion-affiliation candidate with unresolved population coverage is not active. Diet entries with unresolved frame definitions are not silently enabled. Pensioner-association membership is withheld because its all-adult marginal does not supply the needed retirement/age dependency.

Across the remaining components, conditional independence is only a proposal mechanism. Material deprivation indicators in particular are correlated. The active LLM plausibility stage is authorized to edit some implausible combinations, must retain some unusual credible lives, and must log before/after values, reasons and the heuristic status of its judgment. Names, neighbourhoods and religion are not empirical conditional tables. There is no blanket religion/alcohol veto. Root's population audit must measure edit rates and marginal/joint drift; supported rates shifted by edits need cohort recalibration or an explicit failed gate. This sampler does not itself calibrate the edited population.

Source uncertainty is retained where available, but this checkpoint uses point estimates. It does not yet perform source-level uncertainty draws, survey-design propagation, estimated correlations for unmeasured pairs, longitudinal event histories or calibrated small-area geography. An absent confidence interval is not zero uncertainty. A pilot of four biographies can check engineering and writing, not population calibration or rare-intersection frequencies.

## Validation completed

Command:

```sh
PYTHONPYCACHEPREFIX=/private/tmp/personas-pycache .venv/bin/python -m unittest discover -s tests -p test_rich_components.py -q
```

**21 tests pass** on this checkpoint. They cover eligibility; household/count exclusion; source tracing; invalid and nonfinite statistics; categorical rounding; exact origin/age conditioning; nested-frequency conversion and subset coupling; annual-age transport; 5,000-draw volunteer implication/marginal checks; exclusive ULF answers; child suppression; debt denominator arithmetic; typed editable parental states; source definitions reaching prompt notes; unknown-sex rejection; deterministic draws and nonmutation. These are adapter tests, not a quality verdict on the generated biographies or the full pipeline.

Before declaring a population release ready, evaluate the fresh cohort against source-conditioned targets before and after LLM edits, distinguish sampling error from systematic deletion, inspect preserved rare cases separately from the random cohort, and pass the primary richness/individuality/continuity/Swedish-language rubric. This implementation deliberately does not substitute schema success for believable portraits.
