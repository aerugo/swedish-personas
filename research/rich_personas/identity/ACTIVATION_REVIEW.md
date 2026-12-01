# Identity and life-course activation review

Reviewed 2026-11-28. The deliverable is `src/rich_life_history.py`, backed by `activation_evidence.json`, with source downloads and query receipts in `raw/activation/`. This is a source-anchored enrichment adapter, not evidence that the resulting prose or population has passed the full release evaluation. No inference was run for this package.

The purpose is richer lives: adult children who live elsewhere, childhood events that may or may not still matter, religious people with different levels of involvement, and people for whom religion does not matter. None of these creates a mandatory prose section or a requirement to mention hardship. Fictional elaboration can supply dates within compatible windows, relationships, habits, memories and ordinary scenes. It must retain the distinction between the sampled evidence anchor and the invented detail.

## Activation decisions

| User-named aspect | Concrete disposition | Measurement and model boundary |
|---|---|---|
| Lost a parent early | Enable current-age stock for ages 0–21; enable an adult history of loss by age 18 using historical SCB cohorts. | Current stock is measured in age bands. Adult mother/father joint dependence and transport between cohorts are modeled. Absence of early loss says nothing about later bereavement. |
| Number of children, including those who have left home | Enable own registered-child count group at ages 18+, preserving any existing childlessness draw. | Current age/sex childlessness anchors plus historical positive-parity shape; age interpolation, younger-age tilt and out-of-scope transport are explicit models. Household children do not measure own lifetime children. |
| Religious affiliation | Enable an adult personal-affiliation category anchored to Pew's Swedish 2024 sample. | Swedish-language telephone survey, not a census; minority coverage and precision are limited. Institutional membership and religion are distinct. |
| Very religious | Enable stated personal importance, jointly modeled with affiliation from published Swedish conditionals. | “Very important” is not a diagnosis of fundamentalism, a guarantee of attendance, or adherence to every religious rule. Existing belief/prayer/attendance remain. |
| Refugee / origin | Keep already implemented birth-country and latest-residence-ground components. | A latest permit category is not a complete lifetime displacement history. Birthplace and parental birthplace are origin variables, not ethnicity. No redraw here. |
| Ethnic self-identification | Do not invent a complete mutually exclusive Swedish ethnic census. Allow optional, explicitly fictional self-description; minority-specific estimate ranges are feasible next anchors. | Multiple identities and no stated identity must be allowed. Neither name nor country of birth establishes an ethnic identity. Some usable broad minority estimates exist, with serious definition and vintage limits below. |
| Sexual orientation / gender identity | Keep the earlier SRHR components separate from registered sex and relationship arrangement. | No new draw here. Same-sex cohabitation does not identify the orientation distribution, and registered sex does not identify gender identity. |

## Parental loss: current stock and adult early-life history

The new strongest source is [SCB LE0102T37 / TAB4521](https://www.statistikdatabasen.scb.se/pxweb/en/ssd/START__LE__LE0102__LE0102Q/LE0102T37/), updated 2026-06-25, reference year 2025. It counts resident children and young adults whose mother, father or both parents died during the child's life, measured at 31 December. The published age bands are 0–5, 6–12, 13–17 and 18–21; registered-sex cells are available.

For both sexes combined, any-parent-loss stock is 1.7, 8.1, 17.9 and 28.5 per 1,000 in those bands. It totals 33,372 people aged 0–21. These are lifetime-to-date stocks, not annual death probabilities. The separate [LE0102T36 annual table](https://www.statistikdatabasen.scb.se/pxweb/en/ssd/START__LE__LE0102__LE0102Q/LE0102T36/) reports 4,175 during 2025 and is retained as a comparison, not sampled independently. The JSON metadata's generic `measuringType: Flow` does not override the table question.

The mother and father count columns are treated as exclusive mother-only and father-only categories because `mother + father + both = any` in every complete extracted cell. This avoids subtracting the both-parent group twice. The probability of any loss comes from the per-1,000 column; positive states use count shares, preserving small nonzero groups even when their published rate rounds to zero. The girl 0–5 both-parent cell is null/suppressed, so the adapter uses the pooled-sex conditional partition and labels this fallback. It never imputes the null as zero.

Adults use [SCB, *Fyra generationer och deras demografiska händelser*, table 8, printed page 50](https://www.scb.se/contentassets/1fddfb9a88f34226ae5bfa34278013d7/be0701_2025a01_br_be51br2505.pdf). At age 18, mother/father survival is 99%/97% for the Sweden-born 1975 and 1985 cohorts, and 99%/98% for 1995 and 2005. These are rounded marginal survival values; the source does not identify the both-parent-loss joint. The adapter uses nearest cohort and an explicit independence prior for the joint. It calls the result `parental_loss_by_age18`, because the source does not establish a strict pre-eighteenth-birthday cutoff.

Default `allow_scope_transport=True` also permits older and foreign-born adults to receive this Sweden-born cohort baseline, marked **outside observed scope**. It is a sensitivity prior, particularly weak for cohorts far older than 1975 and migration histories with different mortality exposures. It must not be presented as measured prevalence for those groups. Turning transport off yields an explicit unavailable record. Replacing distant-cohort and foreign-born baselines is a priority before claims about population-level early bereavement are made.

An event window accompanies each assignment: age 0 to current age for a child/young adult, or 0–18 for the adult early-life history. The model may choose compatible timing and context. Nothing in these tables supplies cause of death, caregiving quality, emotional consequences, a traumatic disorder, or current functioning. An adult “none by 18” can have lost both parents later in life.

## Own children: preserve the zero anchor, model the positive count

[SCB *På tal om kvinnor och män 2026*, “Andel personer utan barn vid olika ålder”](https://www.scb.se/hitta-statistik/statistik-efter-amne/befolkning-och-levnadsforhallanden/jamstalldhet/jamstalldhetsstatistik/produktrelaterat/rapporter/kvinnor-och-man-2026) gives 2025 childlessness percentages for Sweden-born people:

| Age | Registered female | Registered male |
|---|---:|---:|
| 25 | 90 | 95 |
| 30 | 60 | 75 |
| 35 | 29 | 45 |
| 40 | 18 | 29 |
| 45 | 14 | 23 |
| 50 | 13 | 20 |

The table explicitly withholds foreign-born estimates because they are too uncertain. Existing `childlessness_by_age` assignments from the earlier 2023 source are preserved with their original reference period. When no prior assignment exists, the new adapter uses the 2025 anchor, linear interpolation between anchors, a declared logit extrapolation of the 25–30 slope for ages 18–24, and an age-50 carry-forward for older adults. Foreign-born transport is a model assumption, not a reported SCB rate. No parity is sampled below 18 by this adapter.

Positive count shape comes from [SCB *Migration, barnafödande och dödlighet*, diagram 54, printed page 77 / PDF page 78](https://www.scb.se/contentassets/554ae88527f64c6796513b37f7f38444/be0701_1970i2018_br_be51br2002korr20200915.pdf). The source describes Sweden-born cohorts 1970–74 and 1975 at age 43, by registered sex and parental birthplace. For the 1975 cohort with both parents Sweden-born, published 0/1/2/3/4+ percentages are 13/14/50/19/5 for women and 22/15/43/16/4 for men. The library preserves all six 1975 parent-origin/sex rows and the preceding cohort for sensitivity work.

The adapter normalizes positive cells, replaces their zero share with the preserved/current childlessness anchor, and tilts younger positive-parity shapes toward one child using `exp(-max(0,43-age)/tilt_years * (group_index-1))`, default `tilt_years=8`. This is an explicit developmental approximation, not a measured age-specific conditional. Known parental-birthplace strata are used as given; unknown/foreign-born source strata use an explicitly modeled equal mixture rather than silently declaring parents Sweden-born. Rounded source cells sum 99–101 and are normalized transparently.

The output is `registered_own_child_count_group`: zero, one, two, three, four or more. Four or more is not converted to exactly four. The chart measures registry childbearing, and the accessible report does not fully resolve adoption coverage for this particular parity chart; do not claim that it measures every social/legal parent-child relationship. It does not establish that children are alive or living at home, nor that younger adults will have no more children.

Household counts are compatibility context. A resident child may be the focal person, a stepchild or an adult child. A childless person can live with children. A parent can have children living elsewhere. Any expansion into exact ages, relationship type, custody, residence and contact must respect these distinctions. If a later life record already establishes a precise own-child relation, that fact should constrain the count; a raw household child count alone should not.

## Religion: usable Swedish evidence, imperfect coverage

[Pew's Swedish survey methodology, printed page 5](https://www.pewresearch.org/wp-content/uploads/sites/20/2024/06/SR_24.06.03_views-of-eu_methodology.pdf) documents 1,017 adults aged 18+, interviewed by telephone in Swedish from March 7 to May 15, 2024. Landline/mobile shares were 26%/74%; weights cover gender, age, education, region and selection probability. Full-sample margin of error is 4.0 percentage points; design effect is 1.66. Recent migrants unable to interview in Swedish and very small minority cells are consequential coverage/precision limitations.

[Current affiliation topline, page 3](https://www.pewresearch.org/wp-content/uploads/sites/20/2025/03/PR_2025.03.26_international-religious-switching_topline.pdf) reports Christian 45%, Muslim 2%, Jewish/Buddhist/Hindu/other each rounded 0%, unaffiliated 52%, and don't-know/refused 1%. This is a Swedish sample, not a US or pan-European rate. It is also not a precise statement that exactly 2% of all Swedish residents are Muslim, and says nothing equivalent to “2% are actively practicing Muslims.” Its coarse Christian category does not identify denominations; the country response options are on page 13.

For displayed zero categories, nearest-integer rounding supplies a point-estimate interval `[0,0.5)` percent. The adapter's default assigns each 0.25%, subtracting 0.25 points from each of the four positive categories so the distribution still totals 100 and every cell rounds to the published figure. This midpoint is **modeled**, not observed. `rounded_zero_percent=0`, `.10`, `.25`, or `.49` provides explicit sensitivities. These rounding intervals are not population confidence intervals; actual minority uncertainty is much larger.

[Importance topline, Q23, page 2](https://www.pewresearch.org/wp-content/uploads/sites/20/2025/05/PR_2025.05.06_spirituality-around-the-world_topline.pdf) reports very/somewhat/not-too/not-at-all/unknown percentages 7/14/30/49/1. These sum to 101 from rounding and are divided by 101. Christian respondents have 12/26/42/19/1 (`n=492`); unaffiliated respondents 1/3/19/76/1 (`n=496`). No Swedish minority-faith conditional is published there.

The adapter seeds an affiliation×importance joint from those conditional rows, starts unreported minority rows from the national importance shape, and uses iterative proportional fitting to preserve the adjusted affiliation and normalized importance marginals. The result is a modeled reconciliation of rounded, incomplete data, not a newly observed cross-tab. Existing importance or affiliation, if supplied, is preserved and the other variable sampled conditionally. A preserved faith with zero mass in a sensitivity scenario uses a disclosed fallback rather than being deleted.

The existing SOM belief, weekly prayer and monthly attendance draws, and Church of Sweden membership, remain untouched. Their cross-survey relationship is not identified by this package. The plausibility reviewer may retain or edit unusual combinations with a logged reason; it should not treat membership as compulsory belief, unaffiliation as atheism, or importance as perfect adherence. Food, festivals, private practice and family disagreements may be fictional details. None warrants inferring faith from an Arabic name or a neighbourhood.

The earlier GFS affiliation candidate remains unsuitable as an uncorrected national marginal because its foreign-born share was around 7%, versus roughly 21% in SCB. SST's 2019 report is useful context but its SOM observations are from 2007–2016; a new hosting URL does not make them 2025 data. Novus's 2023 Swedish-speaking panel has additional scope and inconsistent presentation issues. None silently replaces the default here.

## Ethnicity and origin: feasible next evidence, not a complete invented census

The implementation keeps country of birth, parents' countries of birth, migration grounds, nationality, language and self-identification conceptually separate. [SCB's guidance on gender-disaggregated statistics](https://www.scb.se/contentassets/048c2c293c404f3e899e91b844b6b9c2/handledning-konsuppdelad-statistik_2023-02-21.pdf) discusses why ethnicity categories are not directly interchangeable with birthplace proxies. A Sweden-wide, modern, mutually exclusive ethnic self-identification distribution was not found in the consulted sources.

This is not a reason to write cultural blank slates. Two concrete routes remain:

1. Allow an optional fictional self-description with multiple identities or none, tied to the life record and labeled as model elaboration rather than empirical prevalence. Plausibility judgment may account for family and migration history without asserting that a birthplace determines identity.
2. Add specific national-minority anchors as estimate ranges, leaving majority and other identities open. These must be nonexclusive and separate from religious affiliation or language proficiency.

Useful primary/officially published range candidates were checked:

| Candidate | Published estimate | Important boundary |
|---|---|---|
| Jewish minority identification/background | [Kunskapsguiden](https://kunskapsguiden.se/omraden-och-teman/arbetsmetoder-och-perspektiv/nationella-minoriteter/judar-och-jiddisch/) says about 20,000–25,000. [Minoritet.se](https://www.minoritet.se/judar) reports 15,000–20,000 and about 6,000 congregation members, attributed to Stockholm's congregation. | Estimates conflict and lack a common reference date. Jewish cultural/ethnic identification includes secular people; it is not the Pew Jewish-religion category. Use a documented sensitivity range, not a blended “measured” rate. |
| Roma self-identification | [Forum för levande historia](https://www.levandehistoria.se/undervisningsmaterial/nationella-minoriteter/nationella-minoriteter-elevsida) gives 50,000–100,000 people identifying as Roma in Sweden. | Broad estimate, not a survey confidence interval; no age/geographic joint. Multiple identity is possible. Do not impose a lifestyle, occupation or hardship. |
| Sámi identification/background | [FHM, *Hur mår samer i Sverige?*, 2023, pages 17–18](https://www.folkhalsomyndigheten.se/contentassets/c5f23f317c4040e5adef075d7d4a0c26/hur-mar-samer-sverige.pdf) explains the often repeated 20,000–40,000 estimate. | FHM traces it to the 1975 inquiry and 1972/73 reindeer-owner records and explicitly calls current demography uncertain. This is a weak historical range, not measured modern prevalence; not every Sámi owns reindeer or speaks a Sámi language. |

These are research candidates, not assignments emitted by this adapter. A future range-based sampler can convert an explicit selected count to a population probability using a matched population denominator and retain low/mid/high sensitivities. The selection of midpoint and unknown dependence are model assumptions. Estimates of language users, organisational members and ancestry must not be relabeled as self-identification counts. Tornedalian and Sweden-Finnish identities still need a clearer modern population definition before a default numeric anchor is chosen.

## Integration, constraints and validation

```python
from rich_life_history import LifeHistorySampler, validate_life_history_constraints

sampler = LifeHistorySampler(root, population_year=2025)
enrichment = sampler.sample(base, rng, assignments=existing_assignments)
all_assignments = existing_assignments + enrichment['assignments']
errors = validate_life_history_constraints(all_assignments)
```

Merge `sampler.sources` and `sampler.input_hashes` into the run receipt. Retain `enrichment['unavailable']`, `['assumptions']` and `['preserved_assignment_ids']`. Sampling per stable person ID preserves root's cohort-size stability. The adapter performs no network access, inference, or input mutation.

The constraint helper rejects parity inconsistent with an existing childlessness value, invalid categories, duplicate IDs and simultaneous competing parental-loss adapters. It deliberately does not reject unusual faith/practice combinations. A deterministic zero-parity derivation is `editable=False`; root's editor should honor that. Edits to linked fields must be checked together, not allowed to leave old derivations inconsistent.

`tests/test_rich_life_history.py` covers the source count partition, suppressed cells, stock-versus-annual boundary, adult event window, scope transport switches, existing-value preservation, household/parity distinctions, rounding bounds and fitted joint margins, deterministic/idempotent behavior, and 8,000 seeded adult draws. These are sampler/constraint checks. They do not establish narrative richness, style, realism, subgroup calibration after model edits, or release readiness.

Population audits should compare source-eligible cells to the relevant source targets, and compare modeled cells to their recorded modeled probabilities separately. Do not present transported foreign-born parity or distant-cohort childhood loss as validated Swedish subgroup rates. Religion audits should report its survey frame and rounded-zero sensitivity. Final review must inspect rich portraits, check life-record/prose consistency, and quantify how plausibility edits change marginals and joint combinations.

Exact cached provenance is in `activation_evidence.json`: PDF SHA-256 values, all source URLs and page/table locators, SCB table metadata/query/data/receipt files, and the cached 2026 report HTML. `LE0102T37_receipt.json` retains query SHA-256 `57332b7f83bfdafde110328d8d1d6c52e79a072fa57715dc949be74f87acaaa1` and response SHA-256 `c261097fe3053f0c90d0f3c20a6ae9c2959d50b5e7bd50ed555e6046446ab219`.
