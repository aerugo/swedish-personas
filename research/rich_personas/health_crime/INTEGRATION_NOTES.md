> Historical research note. Its proposal counts and extraction commands predate the assigned-field cleanup. Current inputs are the versioned JSON definitions, checked by `validate_catalogue.py` or `validate_findings.py`; obsolete extraction builders are preserved only in the cleanup evidence archive.

# Bounded Swedish health and crime evidence package

Research completed 28 November 2026. This package changes no production code and has run no inference. It provides 25 component families from nine source records, with raw files, cell locators, queries and SHA-256 receipts in `findings.json`. Component readiness describes research usability, **not activation or validation in the personas pipeline**.

| Disposition | Families | Meaning |
|---|---:|---|
| Usable with scope | 18 | Numerical evidence can anchor a component within its age, timeframe and measurement limits. Joint sampling still needs implementation decisions. |
| Derived conditional | 1 | Reduced work capacity conditional on self-reported disability, derived from rounded SCB joint and base rates. |
| Household adapter required | 1 | Property victimization is measured per household, sometimes conditional on ownership. |
| School scope only | 1 | Self-reported offending in year 9; not an adult lifetime history. |
| Rare measure review | 1 | Doping estimates include tiny cells and an implausibly precise stored value. |
| Historical scope pending | 1 | Conscious undeclared-service purchases in 2019; panel age and denominator need checking. |
| Explicit gaps | 2 | Unique-person annual convictions and lifetime financial wrongdoing. Counts found do not establish these probabilities. |

The useful distributions include no recent alcohol use, occasional use, former smoking, good general health, good mental wellbeing and no recent victimization. No person needs a problem, a crime or a traumatic event. A managed illness can be a small practical detail in an otherwise ordinary, enjoyable life.

## Recommended integration order

1. Reuse existing health rows, preserving the measured endpoints. The CSV at extraction time contains **11 distinct endpoints**, including five physical conditions, two pain measures, BMI obesity and three mental-health measures. Do not describe it as 16 active indicators. The new FHM query adds good mental wellbeing and light/severe sleep and anxiety symptoms, stress, and the explicitly verified depression timeframe. Sample one severity state within a symptom family; do not independently sample its total, light and severe rows.
2. Add CAN alcohol frequency, cigarette/snus/vape status and money gambling as ordinary behaviour families. CAN covers ages **18–84**. Table 5 gives a full sex-specific alcohol-frequency distribution; tables 3 and 4 give age-by-sex any-use and weekly-use totals, but not the full age-by-sex frequency joint. Any allocation within those totals must be labeled a model assumption.
3. Add disorder-screen severity with correct wording. CAN's alcohol DSM-5 result is **10.39% at two or more self-reported criteria**, including mild cases. Severe six-or-more criteria are **0.83% overall**. Neither is a clinician-confirmed diagnosis. The corresponding drug screen is **1.22%**. Positive screens must be coherent with recent use; do not multiply population screen rates by user prevalence again.
4. PGSI gives a particularly useful complete age-by-sex severity distribution. Overall, **3.47%** have score 1–2, **1.61%** score 3–7, and **0.56%** score 8+. Calling the combined 5.64% “gambling addiction” would be wrong. Derive five coherent states from participation and severity: no gambling, gambling with score zero, low risk, moderate risk, problem-range score. Document the small denominator/rounding differences between tables.
5. Add annual personal victimization using NTU age-by-sex rates and confidence intervals. The eight-offence composite is **18.79% for calendar 2025**; harassment is outside this composite. Subtype tables overlap. The source does not supply their full joint distribution: use a declared calibrated multilabel allocation, or begin with a subset of non-overlapping decisions. Never sample the composite and every subtype independently.
6. Keep the bounded gaps disabled until their missing denominator or longitudinal definition is supplied. They are documented evidence gaps, not instructions to remove wrongdoing from the entire fictional population.

## Measurement boundaries that must survive prose generation

- **FHM depression:** the target variable is a respondent saying a doctor diagnosed depression **during the past 12 months**. The questionnaire also asks about earlier diagnoses, but that answer is not included in this published indicator. It is neither lifetime prevalence nor proof of present symptoms. [FHM question background, question 19](https://www.folkhalsomyndigheten.se/publikationer-och-material/publikationsarkiv/s/syfte-och-bakgrund-till-fragorna-i-nationella-folkhalsoenkaten/?pub=138817).
- **Wellbeing:** the seven SWEMWBS items concern the past two weeks. Raw scores are converted to metric scores; the good-wellbeing classification uses a metric score above 21. Good wellbeing can coexist with disease and some mental symptoms. It does not prescribe an upbeat narrative voice.
- **Self-perceived disability:** SCB's 2025 measure is a respondent identifying a physical, psychological, cognitive or intellectual disability. It does not select a wheelchair, a particular diagnosis, inability to work or a tragic life. The prevalence is 11.9% at ages 16–65, with age-by-sex cells available. [SCB 2025 report](https://www.scb.se/hitta-statistik/statistik-efter-amne/arbetsmarknad/utbud-av-arbetskraft/situationen-pa-arbetsmarknaden-for-personer-med-funktionsnedsattning2/produktrelaterat/rapporter/situationen-pa-arbetsmarknaden-for-personer-med-funktionsnedsattning-2025/).
- **CAN sex/gender:** the questionnaire asks respondents to choose woman, man or another gender identity. Published tables provide women, men and totals; treatment of the third category is not fully documented here. Applying those conditionals to registered sex is an explicit mapping assumption, not a verified equivalence.
- **Nicotine history:** the questionnaire's “never” category permits having tried the product a few times. Former use includes both former daily and occasional use. Snus type is the main type used: white, brown, or both about equally often. “Mainly white” is not “white only.”
- **Intensive drinking:** the 2025 CAN question changed its quantity threshold; it is not directly comparable with the earlier waves. Table 9 omits abstainers from its rows while retaining the population denominator. Its displayed rows therefore sum to roughly 85%, not 100%.
- **NTU household measures:** car theft is conditional on having a car during the year; bicycle theft is conditional on bicycle ownership. Burglary and theft from vehicles use all households. Sample once per household, retaining the relevant denominator.
- **Justice statistics:** Brå's 119,227 lagföringsbeslut in 2025 are decisions, not 119,227 unique people. EBM's 3,243 lagförda personer means prosecutor decisions to bring charges or issue penalty orders, **not convictions**. Neither establishes a lifetime probability of financial crime.

## Dependencies, plausibility edits and unknowns

Measured joints include age-by-sex alcohol use, drug use, nicotine use, gambling severity and victimization; SCB supplies disability and disability-with-reduced-capacity population rates. NTU also supplies victimization comparisons by disability, orientation and other characteristics. These are alternative conditional views of the same people, not independent causal effects that can be multiplied together.

No Swedish religion-by-alcohol-disorder joint was verified in this bounded package. Do not present the user's illustrative numbers or a model's impression of that relationship as established evidence. The model may still make an expressly logged plausibility judgment. Names and neighbourhoods are weak proxies; unusual combinations should not automatically be erased. Audit the before/after frequencies and the affected subgroups, and preserve the uncertainty of the edit.

Health comorbidity, substance-use overlap, offence-type overlap, onset age, duration, remission and adult lifetime offending remain incompletely identified by these sources. They can be modeled with stated assumptions and plausibility review; they cannot be advertised as measured joints. A period of experimentation, a single regretted act, a condition managed without much disruption, or no such history can all be narratively plausible without forcing a dramatic label.

## Source discrepancies and quarantines

| Source | Finding | Disposition |
|---|---|---|
| CAN table 1A | 9,691 analysed; response 36.4%; paper 36.8%, web 63.2%. Methods prose says paper 38.8% and muddles nonresponse totals. | Use the internally consistent appendix counts. |
| CAN table 29 | Young men's drug-disorder screen is 4.12%, women's 2.50%, all 3.35%; summary text attributes about 3.4% to men. | Retain table value and flag discrepancy. |
| CAN table 58 | Older-age all-sex daily-vaping cells exceed both constituent sex-specific values. | Quarantine those aggregate cells; do not silently fix. |
| CAN table 31 | Women's lifetime doping cell stores 0.0002%, is italic, and is displayed with zero decimals. | Do not treat storage precision as an exact probability. Rare-measure review required. |
| SCB work-capacity tables | Overall “not at all reduced” is 27.1% in one table and 29.2% in another; unknown/missing responses do not reconcile transparently. | Quarantine detailed severity. Use the separately published binary joint/base ratio with a rounded-estimate caveat. |

CAN italic cells are retained with a warning that fewer than ten respondents selected the answer. `source_number_format` preserves the published display precision as distinct from the Excel stored number. Brå confidence intervals are retained; missing/suppressed cells are not zero-imputed.

## Reproduction and QA

Run `python3 research/rich_personas/health_crime/build_findings.py` from the repository root. It reads cached source extracts and the existing health CSV, writes only this research directory and checks unique component IDs and source references. `qa.json` records extraction checks. The raw files are source evidence; the generated registry and these notes are the interpretation layer.

The package is ready for the research/activation/validation inventory in the POR. It does not establish that any new component is activated, statistically calibrated or narratively accepted in production.
