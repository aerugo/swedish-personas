# Scouting membership: evidence update, 29 November 2026

**Implemented: an explicitly approximate model prior for ages 8–25.** New component `scouts_membership_youth_prior` uses nominal 0.025 with `model_prior_assignment`. The existing `scouts_membership` component records only the 2025 total and remains inactive. The accompanying [JSON](SCOUTING_CANDIDATES_2026-11-29.json) separates source observations from the activated assumption. Earlier frozen runs are unchanged.

| Observation | Scope and potential use |
|---|---|
| **86,203 members in 2025** | National organisation count, already catalogued; not an age-specific population probability. [Scouterna, 2025 membership announcement](https://www.scouterna.se/aktuellt/pressmeddelande/rekordokning-for-scouterna-vaxer-med-over-30-procent-pa-tolv-ar/). |
| **“Knappt 2,5% av alla barn och unga mellan 8–25 är scouter.”** | Direct statement in the national organisation's 2024 strategy background, p. 9, under membership development. Observation year, underlying counts and resident-register definition are unspecified. [Strategy background](https://admin.scouterna.se/app/uploads/2024/09/Bakgrund-och-forklaring-till-Scouternas-strategi.pdf). |
| **5,594 members aged 6–25, among 7,871 members, 31 December 2025** | Södra Skåne scout district reports 71%. This describes members' age composition, not residents' probability of joining. District geography cannot be assumed to equal Skåne county or members' residence. [District annual report, p. 4](https://web.cdn.scouterna.net/uploads/sites/74/2026/03/verksamhetsberattelse-2025-sign.pdf). |

**Implemented use:** 2.5% is a rounded nominal *model-prior assumption*; the source says slightly below it. Publication year is 2024, observation year unknown, with no claim of an observed 2025/2026 rate. An optional, inactive 2.0% sensitivity scenario is a chosen alternative, not a sourced lower bound or confidence interval. Missing exact cells limits precision, not this approximate use. Other ages remain unassigned; negative outcomes do not establish former nonmembership.

**Semantic limits:** the component should mean scout membership/affiliation, not attendance frequency. Scouterna's grant guidance includes someone who left during the year; membership can mean paying or affirming membership during that year. Age is evaluated on 31 December. Those rules need not equal the national headline's rules. [Membership-association guidance, pp. 2–3](https://media.scoutcontent.se/uploads/2025/12/Sa-har-fungerar-medlemsforeningar-2025.pdf).

Scoutnet uses personnummer and checks existing records when adding a member, but the reviewed support page does not establish national deduplication across affiliations or Swedish-resident coverage. [Scoutnet membership instructions](https://support.scouterna.se/support/solutions/articles/75000028011-karens-sida-underfliken-medlemmar).

The 2025 annual report distinguishes membership from school/day-camp participation and describes Scoutnet coverage of directly affiliated and NSF groups. Qlik can combine membership statistics with, for example, SCB socioeconomic data. This identifies a route to better cross-tabulations, not published conditional rates. [Annual report, pp. 28–29 and 46–47](https://media.scoutcontent.se/uploads/2026/06/Scouternas_arsberattelse_2025.pdf).

**Precision upgrade, not a prerequisite for that prior:** locate aggregate unique-member counts by age/residence, period, affiliate coverage and deduplication; match same-year SCB population counts. This is necessary before constructing precise current age/geographic rates from the raw totals. No organisation has been contacted.

Age, local availability and family participation are plausible dependencies to investigate; the reviewed sources do not provide coefficients for them. Membership must not automatically imply religious affiliation, competence, health, temperament, camping frequency or a parent who volunteers. Preserve these as separate facts or clearly identified fictional details.

**Verification limit:** claims above were checked against the official web/PDF text on this date. PDF screenshot retrieval failed; no visual table verification is claimed. No complete national age-by-residence numerator or associated denominator was found in the sources reviewed here.

Implementation checks: nine scouting tests cover age bounds, rate/origin separation, inactive raw count, source-cache hash, absence handling, model-prior rarity and lossless writer fallback. The existing 22 component and 28 salience tests pass. An isolated catalogue rebuild matches the saved JSON; the archived registry reproduces the frozen sampler at seven ages. The official PDF is now [cached](raw/scouts_strategy_2024.pdf) with a [retrieval/hash receipt](raw/scouts_strategy_2024_receipt.json). No biographies or archived run files were modified.
