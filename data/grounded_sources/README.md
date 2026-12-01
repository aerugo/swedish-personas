# Source-grounded population inputs

`src/grounded_population.py` creates new statistical seeds. It never reuses the
authored 36-person language pilot. `manifest.json` identifies 14 sources and binds
29 cached extracts, metadata, queries and original retrieval scripts by SHA-256.
The sampler fails closed on altered inputs. Statistical sources are public
aggregates; generated people are fictional and are not reconstructed respondents.

## What is measured

| Assignment | Source and applicable population | Method |
| --- | --- | --- |
| County, age, registered sex, legal civil status | SCB BefolkningCKM, registered population 2025, all ages | Direct draw from the joint county × age × sex × civil-status cell |
| Municipality | Same table, municipality totals 2025 | Municipality share within drawn county; **independent of the other demographics within county** |
| Birth background | SCB UtlSvBakgFinCKM 2025 | Direct county × age × registered-sex conditional cell; foreign country, ethnicity and heritage remain unknown |
| Highest completed education | SCB UtbBefRegionR 2025, age16–95+ | Direct county × age × registered-sex conditional cell; `US` means unknown, under16 stays unknown |
| Employee-register inclusion | SCB YREG51BAS 2024 employee counts divided by national UtbBefRegionR 2024 population counts | Same-year ratio conditional on age band16–69, education and registered sex; **2024 rate transported to 2025** |
| Occupation | SCB YREG51BAS 2024 employees | Direct occupation distribution conditional on education, age band and registered sex; no guessed title or geographic reweighting |
| Industry | SCB YREG54BAS 2024 employees | Direct industry conditional on occupation, age band and registered sex |
| One observed health indicator per adult | FHM Hälsa på lika villkor 2024, age16+, national age/sex cells | Select an available indicator independently, then Bernoulli draw using its rate. Positive self-reports may be narrated; negatives remain in the audit. Confidence intervals and response counts are preserved |
| Fictional name | Historical SCB name lists | Naming aid only: birth-year top100 where available, otherwise 2020 given-name counts; independent surname count draw. **Not a calibrated joint name/origin/geography model** |

The new 2024 education denominator and four FHM survey tables were fetched from
the official APIs on 2026-11-28. Their exact request, raw response and metadata
are included. The other input CSVs came with the repository; their retrieval
queries and original access dates remain recorded. No secret or inference
credential is included in these files.

## Limits that affect interpretation

The model preserves measured conditional distributions, not an unobserved full
joint distribution. Education and background are conditionally independent given
county, age and registered sex. Municipality-specific age distributions are not
available in the cached inputs. Employee/occupation/industry and health inputs
lag the 2025 population by one year. The employee complement cannot distinguish
self-employment, unemployment, study, retirement or other circumstances and is
therefore left unknown. Employment outside age16–69 is also unknown.

2025 SCB population/background cells use disclosure control; their totals differ
slightly. Survey confidence intervals describe sampling uncertainty and do not
eliminate nonresponse or transport uncertainty. The health-survey sex grouping
is applied through registered-sex strata; that is not an identity or pronoun
assignment. Broad age bands must not be presented as exact within-band rates.

The selection of one health indicator is an observation policy, **not a measured
disclosure probability**. It avoids inventing a health comorbidity model from
unrelated marginal prevalences. An unobserved or negative indicator never means
the person is healthy, disabled, untreated or free of other conditions. Exact
care pathways, symptoms beyond the source, daily impact and diagnoses from
specialist-contact counts are not generated.

Legal sex does not determine gender identity or pronouns. Marriage does not
determine cohabitation, orientation or partner gender. A surname is a fictional
identifier and never establishes ancestry. Unsupported majority assumptions are
as prohibited as unsupported minority assignments. No forced trauma, crime,
aspiration, happiness or hobby topic exists in this sampler. `undisclosed`
means no narratable fact was assigned, not a refusal by an actual respondent.

All11 legacy text fields are supported in the dossier schema. This core data
pack normally populates persona, cultural_background, professional_persona and
some healthcare_persona fields; other modules may add genuinely sourced facts.
Missing hobby, skill, career-goal, sport, art, travel or culinary information must
not be completed by the writer. A legal civil status or education does not
establish an emotional state or preferred activity.

## Reproduce and inspect

```sh
python3 src/grounded_population.py --n 12 --seed 20261128 --out /tmp/sourced-seeds.jsonl
python3 -m unittest discover -s tests -p 'test_grounded_population.py' -v
```

Each seed carries raw cell dimensions, numerator/denominator where applicable,
conditional probability, random draw, source IDs, source hashes, sampling code
hash, seed and index. Per-person module-specific streams make cohorts prefix
stable and prevent adding writing/observation steps from changing demographics.
Age100+ stays an open category even though the legacy integer age field retains
100 as its lower bound.

`validation_20000.json` checks a separate20,000-person draw against source base
margins and expected conditional counts, including negative health/employee
draws. The6-standard-deviation gates are regression smoke checks; sparse cells
are descriptive. Passing them proves neither a complete joint population model,
native-Swedish quality nor production release readiness. No release approval is
issued by this module.
