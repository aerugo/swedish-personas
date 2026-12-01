# Recorded crime histories: evidence, activation and remaining coverage

Evidence checkpoint: 28 November 2026. This work adds a new adapter and its tests; it does not change the shared pipeline or run inference. “Implemented” below means available to wire into the next run, not validated through the writer or accepted for release.

## Result

There is a usable Swedish source for **bounded person-level histories of lagföring, including fraud**. The previous financial-history gap should no longer be described as wholly unsupported. Brå's 2025 birth-cohort publication supplies cumulative person percentages by birth year, registered sex and attained age. Its legal-decision measure is narrower than all wrongdoing and broader than convictions in court alone. [Brå, Födelsekohortstatistik, report 2025:21](https://bra.se/rapporter/arkiv/2025-12-02-fodelsekohortstatistik).

The first implementation samples a broad recorded-history parent and a fraud subset. It leaves the rest of the economic-offence taxonomy visible as an unresolved extension. It adds no “crime section” to the biography and no requirement that a positive or negative outcome be mentioned.

## Primary evidence and receipts

`crime_history_evidence.json` contains **11 cumulative person-history tables and 11,022 published cells**, retaining birth cohort, sex, age cutoff, raw percentage, workbook, sheet/cell coordinates and source hash. `crime_history_sources/receipts.json` preserves the original URLs, download times, SHA-256 hashes and byte counts. `extract_crime_history.py` regenerates the extraction from the cached original workbooks and verifies monotonic cumulative percentages and subset bounds.

| Item | Actual measurement / treatment |
|---|---|
| Brå table 4 | First recorded lagföring; activated as the broad parent. |
| Brå table 8 | First fraud-related lagföring; activated as a subset of table 4. |
| Tables 5–7 and 9–14 | Four-or-more decisions, violence, theft, drug and traffic decisions, and custodial criteria. Extracted, but additional joint distributions are not yet activated. |
| Tables 1–3 and 15 | Cached for research. Offence/decision counts and frequencies are **not** treated as person probabilities. |
| Source frame | Birth cohorts 1958–2007, registered in Sweden at age 15; decisions while registered, observed 1973–2023. Source denominator is cohort size at 15, not today's surviving resident population. |
| Legal meaning | Court decisions, approved penalty orders and prosecution waivers; excludes police summary fines. Age is decision age, not offence age. |
| Fraud definition | BrB chapter 9 §§1, 2, 3, 3a and 3b, plus the Benefit Offences Act. This does not cover all tax, accounting, corruption or other financial wrongdoing. |
| Missing/zero | Missing future cells stay unknown. Published numeric zero is rounded and must not be narrated as impossibility. |

Definitions are documented in the [Brå report](https://bra.se/download/18.121c12819a7bb0f9a5333cc/1773137354685/2025_F%C3%B6delsekohortstatistik.pdf), PDF pages 15–23 and 76. Applying the fixed cohort denominator to living residents is itself a transport limitation, even when residence at 15 is known.

Two concrete source checks illustrate the importance of cohort and follow-up. Men born in 1998 have **17.9%** recorded lagföring and **0.4%** fraud-related lagföring through age 25: table 4 and table 8, sheet `Män`, cell `E43`. Men born in 1958 have **47.5%** and **4.5%** through age 65: the same sheets, cell `M3`. These are different histories, not interchangeable national lifetime rates. [Table 4 workbook](https://bra.se/download/18.77c33f5819a7ba49b1122774/1764147462460/Tabell%204.%20F%C3%B6rsta%20lagf%C3%B6ringen.xlsx), [table 8 workbook](https://bra.se/download/18.77c33f5819a7ba49b1122778/1764147462583/Tabell%208.%20F%C3%B6rsta%20bedr%C3%A4geribrottet.xlsx).

## Sampling recipe implemented

1. Resolve birth cohort from an explicit birth year, or population reference year minus age with that convention recorded. Require a supported registered-sex category. Do not infer it from a name or gender identity.
2. Resolve residence-at-15 eligibility. An explicit observation is preferable. Swedish birth alone is only a labeled model proxy; foreign birth is neither proof of ineligibility nor evidence of arrival age.
3. Select the latest **common published age checkpoint** that is no later than the persona's age and lies within the source observation period. No annual interpolation or multiplication of annual rates is used.
4. Draw `crime_recorded_lagforing_history` with probability `p_any`.
5. Draw `crime_recorded_fraud_history` with probability `p_fraud / p_any` only if the parent is positive; otherwise the subset is negative. This preserves both cumulative marginals and prevents a fraud decision without any recorded decision. The ratio is an exact subset derivation within the same source frame, subject to rounding; it is not a guessed cross-domain correlation.
6. Preserve the observation window in the assignment. For a person born in 1999 and aged 26 in 2025, the latest published checkpoint is age 20. Their ages 21–26 remain unobserved. A negative result is **not** a claim of lifetime innocence, no undiscovered offending, or no foreign legal history.

The two assignments form an atomic bundle. An existing parent or child prevents a partial redraw with a possibly different time window. The generic `parent_conditioning` metadata is compatible with the pipeline's existing parent/subset constraint checks. Source outcomes are optional narrative material; there is no compulsory regret, rehabilitation, trauma or moral lesson.

The model may elaborate ordinary circumstances around a supported event. A choice of specific offence, legal outcome, repeated offending or event year must not masquerade as a measured fact. Significant additions or changes belong in the existing major-attribute/plausibility ledger. Conversely, an unrecorded act is not logically contradicted by a negative recorded-history component.

## API and integration

```python
from rich_crime_history import CrimeHistorySampler

crime = CrimeHistorySampler(root)
registry["sources"].update(crime.sources)
registry["input_hashes"].update(crime.input_hashes)
registry["crime_history_module"] = crime.registry_metadata()
components = crime.enrich(components, base, rng, resident_at_15=None)
```

`sample(base, rng, existing_assignments=(), resident_at_15=None)` returns `assignments`, `unavailable` and `assumptions`. `enrich` returns a copied, extended component result. No network, inference or third-party runtime dependencies are used. Run it after base/household sampling and before the plausibility editor. Keep the output in the frozen component evidence supplied to the life builder, writer and reviewer.

The base record must contain `age`, `sex`, and either `birth_year` or `grounded_dossier.population_reference_year` / `reference_year`. `resident_at_15` can also be supplied as `base['resident_in_sweden_at_15']`. The migration adapter's *cumulative* registered years in Sweden are not an arrival date and do not by themselves prove residence on the 15th birthday.

| Mode | Assignment / omission |
|---|---|
| Exact cohort, observed residence at 15 | `origin='empirical_assignment'`; still carries the fixed-denominator/current-resident limitation. |
| Default Swedish-birth residency proxy | `origin='model_prior_assignment'`; proxy stated in conditioning, notes and assumptions. Disable with `residence_proxy='none'`. |
| Under age 15 | Unavailable, even in transport mode; never a sampled negative history. |
| Birth cohort outside 1958–2007, or false/unknown residence eligibility | Unavailable by default. |
| `transport='nearest_cohort'` | Explicit prior using nearest cohort and same-or-lower observed age, or the existing cohort when only residence eligibility differs. Original source years and projected persona years are both retained. This is not a measured older-person or migrant estimate. |
| `prior_odds_multiplier` | Positive sensitivity parameter, default 1.0; applies only to model-prior proposals and preserves parent/subset order. Raw source percentages remain unchanged. |

Source and projected periods can differ in transport mode. The scalar `reference_period` explicitly describes the **source** window; `distribution.conditioning.persona_history_years` contains the projected persona window. The observation is historical and bounded in either case.

The old `crime_financial_history_gap` entry in the health module now needs a narrower explanation when this adapter is wired: fraud history has an operational component, while other economic wrongdoing and unrecorded perpetration remain incomplete. Do not remove that broader limitation or continue labeling all financial history unsupported. Root owns the shared registry/pipeline change.

## Sensitivity and broader history plan

Use separate audit runs with strict eligibility, the default native-birth proxy, and opt-in cohort/residence transport. Compare *eligible denominators*, expected probabilities, realized outcomes and post-editor retention, broken down by cohort/age and sex. For transported records, odds multipliers such as 0.5, 1 and 2 are useful declared scenarios, **not confidence intervals**. A small prose sample cannot demonstrate population calibration.

The older Stockholm 1953 cohort gives useful independent context but is not interchangeable with Brå's national cohort tables. Carlsson and Sivertsson follow 14,608 people to age 64. Their table 2's combined criminal-justice records give any-record participation of 45.1% for men and 12.9% for women, and fraud participation of 9.0% and 2.7%; denominators in that table are 7,441 and 7,157. The records combine earlier police data and later conviction data. The wider 48.1% / 15.3% figures also involve child-welfare crime records and must not be labeled a pure conviction prevalence. These are historical Stockholm rates, not contemporary Sweden estimates. [Study and methods](https://link.springer.com/article/10.1007/s40865-021-00172-w), [table 2](https://link.springer.com/article/10.1007/s40865-021-00172-w/tables/2).

For the next extension, the already extracted Brå tables can support an additional **four-or-more-decision** flag nested under any lagföring, and selected offence-type or custodial histories. Their relationships to one another need a declared joint model. A maximum-entropy joint constrained to known subset marginals is one transparent starting point; sensitivity should test stronger concentration of multiple types among repeat offenders. Do not independently bolt every type onto the same positive parent and call the resulting joint measured. Exact onset dates can be interval-censored between successive cumulative checkpoints, with an explicitly modeled within-interval allocation; offence dates remain separate from legal-decision dates.

For unrecorded everyday wrongdoing, the earlier evidence gap about undeclared-service purchases can now be narrowed. Skatteverket confirms a 2019 Demoskop panel with **6,874 respondents aged 18–89** and weighted Swedish results: **13%** reported conscious purchase of an undeclared service during the preceding year, compared with 32% in 2005. This is a historical self-report behaviour anchor; it is not a conviction rate or automatically proof that the buyer committed a legally established offence. It could be activated as a 2019-specific history for people then aged 18–89, or as a visibly transported contemporary prior, without multiplying the annual rate into lifetime prevalence. Exact household/person question wording should be retained before final activation. [Skatteverket 2022 tax-gap report, page 57](https://www.skatteverket.se/download/18.48cfd212185efbb440b53b4/1678704377854/skattefelsrapport-2022.pdf), corroborated by [SOU 2020:52, page 57](https://www.regeringen.se/contentassets/4cc2bc5824094c269269db5313d3d88f/rutavdrag-for-aldre-sou-202052.pdf).

Tax-gap money amounts, acquaintances' tax evasion, annual prosecutor decisions and international multi-country fraud surveys do not supply Swedish person-level offending-history probabilities. Tax/accounting histories remain a targeted research gap; a useful next route is Swedish register cohort work or a clearly identified self-report instrument, with opportunity conditions such as business ownership where measured.

## Named-example reconciliation

This is a code/evidence snapshot, not a claim that all modules were in a completed live run. `rich_life_history.py` was present during this checkpoint but had not yet been wired in the inspected `sample_rich` function. Root is coordinating that integration.

| User/POR example | Actual support and remaining distinction |
|---|---|
| Sexual orientation; gender identity | Active `sexual_orientation_self_description` and `gender_identity_self_description`; source scope and partner-gender distinctions remain important. |
| History of financial crime | New parent + fraud adapter above. Other economic-offence histories remain incomplete. Victimisation is a different active family and does not fill this requirement. |
| Lost parent early | New life-history module contains `parental_loss_by_current_age` and `parental_loss_by_age18`, with source/transport distinctions. Integration pending at inspected snapshot. |
| Refugee | Household module has `migration_residence_history`, including latest residence ground. This is not an exhaustive lifetime refugee biography. |
| Very religious; affiliation | Existing belief, prayer and attendance; new life-history module adds personal affiliation and religion's importance. Membership, faith and practice remain separate. |
| Number of children | Active resident-child group and childlessness; new life-history module adds own registered-child parity. Step/adoptive relationships, shared custody and complete nonresident family relationships remain incompletely modeled. |
| Scouting association member | Evidence remains an organisation membership count, not yet an activated person-level membership probability. Sports/other associations and volunteering are active. This named omission remains. |
| Has a dog | Household-assets adapter activates dog/cat/small-pet anchors with household denominator and projection assumptions. It does not prove focal-person sole ownership. |
| Owns sailboat | Boat household ownership/access plus boat-type allocation are implemented; household/object-to-person allocation remains modeled. |
| Ethnicity, origin, language | Birth country, parental background and migration are partly active. Self-identified ethnicity and language repertoire are not equivalent and remain incomplete. |
| Housing/economy | Resource/deprivation components and household composition exist; comprehensive dwelling tenure/type, actual income amounts and detailed debt histories are not thereby established. |

## Checks completed

`python3 -m unittest discover -s tests -p test_rich_crime_history.py -v`: **11 tests passed**. Tests verify exact source cells, parent/subset marginals, negative-outcome semantics, truncation at observed age, eligibility exclusions, explicit priors and sensitivity, missing/nonfinite cells, rounded zero, no name/religion shortcuts, atomic resume, deterministic nonmutating enrichment and birth-year consistency.

No live generation or reviewer pass has been run for this adapter. The next live review must check that bounded legal histories stay bounded in all eleven prose fields and that the writer does not turn every sampled decision into a dramatic criminal identity.
