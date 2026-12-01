# Structured population audit: 10,000 proposals

Completed **29 November 2026**, using frozen recipe **`rich-swedish-development-0.6`**, audit **`rich-population-audit-0.1`**, seed **`2026112807`**. Runtime was 141.64 seconds. There were **zero inference calls** and no plausibility-editor, life-writing, prose-writing or work-profile stages.

The actual production sampler delivered 10,000 records with **zero structural probability-receipt errors**, zero resource strength-1 replay mismatches, and no changes to the audited source files during the run. This establishes conformity to the implemented proposal mechanism. **It does not establish a valid full joint Swedish population, successful biographies, or production acceptance.**

## Reproduce and inspect

From the repository root, choose a new empty output directory:

```sh
PYTHONPYCACHEPREFIX=/private/tmp/personas-pycache python3 src/audit_rich_population.py \
  --output artifacts/rich/population_audit_10000_v1 \
  --size 10000 --seed 2026112807 \
  --strengths 0 0.5 1 1.5 --progress-every 250
```

The Python interface is `run_audit(output, size=10000, seed=2026112807, strengths=(0.0, .5, 1.0, 1.5), root=ROOT, progress_every=250)`. It calls the real `sample_rich(..., row_consumer=consume)` API; there is no source rewriting or substitute population sampler. The callback receives the same validated `PopulationSampler.sample_one(seed, index)` sequence as ordinary sampling. Four focused tests passed, including exact callback/default equality, missing-probability handling, exclusion of identities from difficulty diagnostics, nonmutation, and exact resource replay:

```sh
PYTHONPYCACHEPREFIX=/private/tmp/personas-pycache python3 -m unittest discover \
  -s tests -p test_audit_rich_population.py -v
```

The [artifact directory](../../artifacts/rich/population_audit_10000_v1/) contains:

- `manifest.json`, `summary.json`, `code_snapshot/`: version, seed, source hashes and completion status.
- `registry.json`: full evidence registry, adapter metadata, assumptions and input hashes as used.
- `component_controls.json`: eligibility/assignment counts, units, origins, states, expected counts, unavailable reasons and descriptive residuals.
- `domain_diagnostics.json`: separate current-resource, symptom/function, screen, victimisation, parental-loss and recorded-history diagnostics; positive activities and favorable answers are also retained.
- `resource_sensitivity.json`: matched resource-only replays at four dependence strengths.
- `coverage_snapshot.json`, `named_coverage.json`: the earlier conservative family inventory and all 19 named-example dispositions, augmented with actual rich-assignment counts.
- `cohort_compact.jsonl.gz`: all 10,000 component-value/origin records plus age, registered sex, background and diagnostics. No biography is implied. The uncompressed canonical JSONL SHA-256 is **`5b3454144baa2b81b80093c9e88e965391f0ef524e238eee21b1720510cb4181`**; gzip container bytes need not be identical across runs.

The coverage inventory is a preserved **recipe-0.4 checkpoint**, while the actual run is recipe 0.6. The later changes were writing/review machinery and streaming support, not additional sampling families. Do not relabel the old inventory as a new source audit. Named-coverage `not_assigned_ids_in_this_cohort` refers to literal rich-assignment IDs: it also includes research-only aliases and base-layer concepts that are represented elsewhere. In particular, base background and the selected original health endpoint are not absent merely because they are not rich-component IDs.

## Cohort and implementation controls

There are 7,957 adults aged 18+, 246 people aged 16–17, and 1,797 aged 0–15. The sample contains 5,076 registered women and 4,924 registered men, with 2,050 foreign-born people. These are random cohort outcomes, not forced quotas.

Across the cohort there are **152 distinct operational rich-assignment IDs** and 991,113 assignment instances. The median record has 118 assignments, with a 10–127 range reflecting substantial eligibility differences. These are not 152 independent biographical characteristics: categorical views, derived assets and grouped subtypes remain grouped in the coverage inventory.

The recorded instance origins are 891,944 `empirical_assignment`, 90,804 `model_prior_assignment` and 8,365 `derived`. An empirical-assignment label means an evidence-anchored proposal; it does not certify every cross-component joint. Resource coupling has a separate model-informed dependence receipt even when its underlying item keeps an empirical origin.

Probability-shape controls covered 989,422 assignment instances. The other 1,691 are object inventories whose object-type distribution cannot be treated as a person-level categorical probability. Explicit eligible-target margins were present for 759,570 instances; their absence elsewhere is retained as unknown rather than filled with zero. Production component constraints were checked for every person.

There are 726 displayed component-state controls. Standardized residuals are descriptive, with neither a multiple-testing pass threshold nor a Gaussian claim for rare cells. The largest absolute value, 5.49 for foreign-birth-country code `GD`, is one draw against an expectation of 0.031; another country has three draws against 0.277. A normal approximation is unsuitable for these sparse cells. Restricting to states with expected successes and failures both at least five, the largest absolute draw residual is 2.99 (annual reading to a child: 1,005 observed against 1,096.64 expected). No receipt error or common-cell discrepancy in this run identifies a sampler defect. This does not prove the source or its transport assumptions correct.

The audit rechecks rich-component probability receipts and reports original base demographics. It does **not** revalidate every original SCB table, the base naming distribution, all work-profile behavior, or the original clinical endpoint source calculations. Base selected health observations enter the exploratory health-domain diagnostic, but are not newly counted as rich-component probability controls.

## A distribution of circumstances, without emotional quotas

The following are **proposal diagnostics**, not measured Swedish joint prevalence or a score of suffering. Current resources, mild or severe symptoms, screening results, annual victimisation and historical events have different meanings and time windows. No symptom automatically means trauma; no past legal decision implies current offending. Identity, orientation, origin/ethnicity, religion, childlessness and household type are never adverse markers.

| Diagnostic among adults 18+ | Positive / observed | Share of observed |
|---|---:|---:|
| Any sampled resource constraint, including enforcement debt | 4,650 / 7,957 | 58.4% |
| No sampled resource constraint | 3,307 / 7,957 | 41.6% |
| Any selected symptom/function marker, including light symptoms | 6,052 / 7,957 | 76.1% |
| Positive alcohol/drug screen or PGSI3+ | 989 / 7,603 | 13.0% |
| Reported annual personal victimisation composite | 1,428 / 7,694 | 18.6% |
| Observed childhood/current-age parental loss | 285 / 7,957 | 3.6% |
| Positive bounded recorded lagföring history | 862 / 4,558 | 18.9% |
| Good general-health answer | 5,371 / 7,957 | 67.5% |
| Good mental-wellbeing answer | 6,718 / 7,957 | 84.4% |
| Subjective economic ease | 3,662 / 7,957 | 46.0% |
| Not currently smoking | 7,064 / 7,603 | 92.9% |

Among adults, the number of positive exploratory domains is 0 for 529 people, 1 for 2,494, 2 for 3,296, 3 for 1,384, 4 for 242 and 5 for 12. The denominator of observed domains differs by person. Of the 4,502 adults with all six domains observed, 178 have no positive domain. Missing domains are not negative answers. A zero count is not proof of an easy life, just as a high count is not proof of a tragic one.

The broad health diagnostic deliberately includes ordinary light sleep/anxiety/stress responses as well as other observations. Its high positive rate must never become a rule that most people need a major health storyline. Individual positive-item counts may include an original base observation and a related retained measurement; the six-domain count only marks whether the health domain is present at all.

Every sampled adult has affirmative answers in 10–33 conservative activity families drawn from a bank of 39–42 observed families. Much of this means an activity occurred at least once during a broad reference period; it is **not** 10–33 regular hobbies, passions or expert skills. These answers coexist with every level of the exploratory difficulty diagnostic. The writer must select a few useful, specific threads rather than enumerate the inventory or give each person a balancing positive trait.

The 1,311 children under 12 have no observed leisure-family answers in this component bank. This is a coverage gap, not inactivity. Their rich ordinary routines still require age-appropriate fictional elaboration, with further childhood evidence an appropriate next extension. The adult health and substance tables must not be projected into this group.

## Resource dependence is a consequential modeling choice

The replay holds the same 8,203 eligible people, all nonresource assignments, the RNG stream, and every eligible item target fixed. Only the association-strength parameter changes. Thirteen core cash-margin/affordability items are counted here; subjective ease, paid leisure and enforcement debt are excluded from this particular core total.

| Dependence strength | No core constraint | Three or more | Five or more |
|---|---:|---:|---:|
| 0, independence | 3,251 (39.63%) | 514 (6.27%) | 15 (0.18%) |
| 0.5 | 3,457 (42.14%) | 601 (7.33%) | 32 (0.39%) |
| 1, current proposal | 3,900 (47.54%) | 804 (9.80%) | 85 (1.04%) |
| 1.5 | 4,387 (53.48%) | 985 (12.01%) | 169 (2.06%) |

All four accumulated target-probability dictionaries are exactly equal. Realized marginal counts need not be equal in a finite random draw. The strength-1 replay reproduces the original values for every eligible person. Stronger dependence produces both more zero-constraint cases and more accumulation, despite unchanged expected individual rates.

The profile shapes come from SCB income-group responses; the full age/sex/item joint and latent class membership are modeled. Strength 1 is not an estimated correlation coefficient or a validated Swedish default. These variants are a sensitivity analysis, not survey confidence bounds. The observed difference is large enough that future evaluation must examine clustering and plausibility, not just whether marginal percentages look right. No adversity quota is proposed.

## Eligibility, named examples and remaining priors

- **Crime history:** 4,558 people receive the bounded Brå parent and fraud subset; 862 parent positives and 44 fraud positives occur. All these assignments explicitly retain the Swedish-birth proxy for residence at age 15, a `model_prior_assignment` origin, and an unobserved later-age window. Other people are unavailable, not crime-free. No child under 18 in this 2025-base run has an eligible source cohort. The source supports broad lagföring and nested fraud/bidrag, not all financial crime or all actual wrongdoing.
- **Life history:** 2,517 receive a current-age parental-loss observation and 7,483 an adult childhood-loss prior. Of the former, 294 use a modeled missing-cell fallback; the latter all contain a modeled joint and often cohort transport. Own-child parity, affiliation and religious importance each have 7,957 assignments labeled as priors. These are substantive populated components, not measured complete population joints.
- **Substance/gambling:** 2,306 people are outside the source age universe. Another 91 lack an applicable published sex/gender cell, so these measurements are left unavailable. They are not silently inferred from names, registered sex or another identity category. Symptoms overlapping the original immutable health observation are also not independently redrawn.
- **Pets and boats:** 9,908 people receive a focal-household pet projection; 1,382 have a household-dog positive. Boat ownership is available for 8,717; 1,691 are positive, of whom 187 receive a derived sailboat inventory flag. These remain household/object projections with declared joins, not direct personal ownership estimates. Their absence elsewhere is not a negative ownership answer.
- **Politics:** 412 of 8,203 eligible people are party/association members, against an expected 410.15. Specific party, office and intensity remain unassigned. **Scouting is still count-only**, not a sampled membership state.
- **Origin versus identity:** foreign birth country and migration residence history are assigned to 2,050 foreign-born people. They do not establish ethnicity, citizenship, home language or a refugee life history. A protection-related residence ground is a narrower anchor. Ethnic self-identification and language-repertoire distributions remain explicit gaps.
- **Original capabilities:** this audit generates no biographies or work schedules and cannot certify all eleven fields, style, target-example fidelity, work-task allocation, the old name calibration or populated clinical-condition columns. Those dispositions remain in [COVERAGE_STATUS.md](COVERAGE_STATUS.md).

The [named-example machine inventory](../../artifacts/rich/population_audit_10000_v1/named_coverage.json) keeps every requested example visible, including incomplete family relationships, broader financial wrongdoing, health history, refugee experience, affiliation/practice, dogs, sailboats and economic conditions. Research-only rows superseded by active adapters are counted separately from truly unavailable assignments.

## What this result changes

The implemented proposal sampler is reproducible and its declared probabilities survive a larger run. It can produce ordinary activities, favorable answers, constrained situations and uncommon histories without a per-person requirement for misery or cheerfulness. The remaining concern is **joint realism and narrative selection**, not a need to add mandatory crime, trauma or happiness sections.

The next evidence should be paired pre/post-editor cohorts, with every changed attribute and reason retained; sampling-based reading of complete eleven-field portraits; coverage work for young children and unresolved named examples; and sensitivity to household projection, religion/parenthood/history transport and resource dependence. The model can elaborate daily details and make disclosed plausibility edits, but a population claim must wait for these distributions to be audited after those stages too.
