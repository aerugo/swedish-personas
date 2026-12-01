# Reusing v3 naming in the rich route

Verified 2026-11-28. Adapter: `src/rich_names.py`, version `rich-names-0.1`.
This is an integration-ready module, not a change to the shared generation pipeline.

## Decision and API

Reuse the repository's municipal first-name factors and regional surname evidence.
Retain a broad name pool and expose every transport assumption. Do not reuse the
handwritten birthplace→name-heritage map as a statistical observation. A name is
a fictional identifier; it is not evidence for ethnicity, faith, ancestry, gender
identity or a relative's identity. Registered-sex conditioning is solely the
available name-table stratification. A later chosen/preferred name can differ,
but must carry its own modeled choice receipt.

```python
import random
from rich_names import RichNameSampler, apply_name

names = RichNameSampler()  # once per run
naming = names.sample(base, random.Random(f"rich-names:{seed}:{base['uuid']}"))
base = apply_name(base, naming)
# Add names.sources/input_hashes/registry_metadata() to the frozen run registry.
```

`sample` consumes exactly two RNG draws; it does not mutate base or other sampling
streams. It returns `first_name`, `last_name`, `name`, two fictional-name
`assignments`, a `receipt`, and the used `sources`. `apply_name` copies a
pre-prose PopulationSampler record, updates the identifier fields and dossier
identity, replaces the two old fictional-name assignments, and changes the
leading old name in already-created base facts, including the education fact's
Swedish genitive. UUID, demographic values, health facts, source probabilities and
their provenance remain unchanged. Previous identifier/assignments are retained
in `naming_receipt`. It rejects completed life/prose records and contradictory
name fields/assignment provenance.

Run this immediately after `PopulationSampler` and before any LLM payload. Keep
`preferred_name` separate from the sampled legal-style identifier; otherwise the
LLM can silently undo this naming stage. No existing profile is renamed by this
module. For a full release, audit the final displayed names after any model choice
as well as the initial sampler output.

`given_distribution(base)` returns normalized model weights plus method metadata;
`surname_distribution(county_code)` returns the corresponding surname weights.
These support source-weighted checks. Do not confuse them with fully observed
all-age municipal probabilities.

## What was actually in v3

`src/structure.py::_load_names/_given_table/names/_local_given` combines SCB
national name counts, birth-cohort counts, mean ages, newborn naming counts,
`KommunNames`, and `SurnameTilt`. It additionally filters through
`data/heritage/name_heritage.csv`, a handwritten country-to-heritage map, a 50%
mixed-parent surname rule and a 7% marriage surname rule. Those are declared
assumptions in the original code, not Swedish estimates. The new adapter does not
activate these filters or rates. It uses all published national names.

The current grounded sampler had retained only national given-name/cohort and
surname lists. The adapter restores local/regional weighting with provenance,
while expanding adult given-name support beyond the 200 names in the national
top100-by-sex cohort table. Available stock: 13,072 male-coded and 14,814
female-coded calling names, and 96,205 surnames. This is truncated publication
support, not the number of names in all Sweden or proof of a diversity target.

## Source receipts and scope

The constructor hashes all 15 input/code files, including the three original
municipal XLSX workbooks. Those hashes belong in the frozen run registry.

| Source/cache | Verified measure and use |
| --- | --- |
| [SCB BE0001](https://www.scb.se/BE0001); `given_names_2020.csv`, `surnames_2020.csv` | Registered residents' names with at least 10 bearers in the historical published tables. Frequencies conditional on retained names, not full name coverage. |
| [SCB BE0001T100](https://api.scb.se/OV0104/v1/doris/sv/ssd/BE/BE0001/BE0001G/BE0001T100); `given_names_top100_by_birth_year.csv` | The 100 most common names per sex among residents on 31 December 2021, broken down by birth year1922–2021. **Not** the top100 names separately selected within each birth cohort. |
| [SCB BE0001T08AR](https://api.scb.se/OV0104/v1/doris/sv/ssd/BE/BE0001/BE0001G/BE0001T08AR); `given_names_mean_age_2020.csv` | Mean age of registered calling-name bearers. The age spread around the mean is not observed here. |
| [SCB BE0001Nyfodda](https://api.scb.se/OV0104/v1/doris/sv/ssd/BE/BE0001/BE0001D/BE0001Nyfodda); `newborn_names_1998_2022.csv` | Named-newborn counts by naming year and registered sex; naming year differs from exact birth year. The cached2020–22 sums are158,256 male-coded and148,573 female-coded published naming counts, not independent complete birth denominators. |
| [SCB municipal workbooks](https://www.scb.se/hitta-statistik/statistik-efter-amne/befolkning-och-levnadsforhallanden/ovrigt/namnstatistik/pong/tabell-och-diagram/nyfodda--tilltalsnamn-per-lan-och-kommun-uppdateras-ej/namn--nyfodda-per-lan-och-kommun-2012-2022/); `newborn_names_kommun_2020_2022.csv`, original `be0001namntab50-{2020,2021,2022}.xlsx` | Annual naming cells of at least3; unreported cells are0–2 **per year**. Spellings are grouped under the displayed spelling. Verified directly from cached workbook shared-string footnotes and primary landing-page links. |
| [SCB surname article](https://www.scb.se/hitta-statistik/redaktionellt/efternamn-som-slutar-pa--son-klart-vanligast/), regional table; `surname_landsdel_2021.csv` | 25 selected spelling groups, 2021 regional bearers per1000, rounded to one decimal. Alternative spellings grouped; protected identities excluded. These are not all surnames or municipality-specific rates. |
| `scb_municipality_2025.csv`, `scb_county_age_sex_marital_2025.csv` | 2025 population shares used as modeling/calibration weights, not measured2020–22 birth/naming counts. Existing grounded source registry supplies their receipts. |

[SCB's quality declaration](https://www.scb.se/contentassets/c14a4b2b07ca49e7975f4af29bf48409/be0001_kd_2022.pdf),
sections1.2.2–1.2.5 and2.1, confirms registered sex/geography, naming-year reference,
and limitations from missing calling-name markers. SCB stopped producing name
statistics in2024; newer releases should investigate Skatteverket's data before
calling this a contemporary name distribution.

## Sampling formulas and honest differences from v3

For birth years1998 onward, use the available national newborn naming-year counts;
after2022, carry2022 forward explicitly as a model prior. This applies without
birthplace filtering, so it is a naming prior for a present-day resident, not a
claim about overseas birth naming. For older cohorts, national top100 names use
their historical cohort count; other names use
`stock_count × NormalPDF(2020-birth_year; mean_age, sd=13)`. Missing mean age uses40.
The SD and combination of stock/cohort units are model choices inherited in form
from v3. Cohorts before1922 use the earliest top100 cohort and an extrapolated tail.

Municipal adjustment directly reuses `KommunNames`: county and municipal
observed/expected ratios with `tau=4`, population-proportional volume proxies,
pooled missing count1, population-weighted per-name rescaling, and clipping0.1–8.
Multiply national candidate weights by `factor ** w`, with
`w=clip((birth_year-1965)/40,0,1)`. The adapter then normalizes the full candidate
table exactly, replacing the old bounded rejection-sampling approximation.
Names absent from the local table use factor1. This deliberately preserves v3's
local recipe as a **model**, including its pooled-missing assumption: over three
years absent cells can contain0–6, so the old comment suggesting only0–2 must not
be treated as an empirical fact. Released municipal totals are also a censored
national-share proxy. Clipping and within-pool normalization mean the original
claim that every national first-name frequency stays unchanged is not guaranteed.

Default surname mode `measured_only` uses the original `SurnameTilt.measured`
regional ratios, applied to exact displayed spellings. Other spellings are not
automatically grouped. For each measured name, the regional rounded rate is
divided by its2025 population-weighted mean. Unmeasured names share the residual
mass needed to keep each region's table total fixed. The regional mixture then
preserves the cached national surname distribution exactly. This is mathematical
calibration to the cached national counts and selected modeled ratios, not exact
recovery of all observed2021 name frequencies. For example, rounded Marklund
rates imply a north/south ratio21, while the article's unrounded ratio is18.

Optional `surname_mode='v3_lookalike'` restores the original half-strength
log-factor generalization to similar-looking nature surnames, explicitly labeled
as an unmeasured model prior. `surname_mode='national'` disables regional tilt.
Missing optional local/regional inputs produce national fallback receipts;
missing core national stock files stop construction. Unknown registered sex is
not inferred from a name or gender identity. Missing exact age/reference data
fails rather than inventing a naming cohort. No uniqueness quota is imposed:
coincidental name duplicates are possible in a population and surname sharing
does not create a family relationship.

## Validation and next release boundary

11 offline tests pass. They verify all96,205 surname national probabilities under
the weighted regional mixture, measured-factor recovery, rounded-rate limits,
default exclusion of look-alike extrapolation, exact municipal normalization,
older-cohort no-tilt behavior, broad name support, missing-data/age fallbacks,
identity-input independence, two-draw reproducibility, and copied-base renaming
with preserved demographic evidence and genitive correctness. Tests validate the
implementation, not the empirical adequacy of the chosen model.

Remaining release work: integrate on a new recipe/run only, freeze metadata,
check actual final-name drift by birth cohort and region, quantify municipal
first-name deviations, and evaluate whether broader spelling-group maps and
newer Skatteverket data are available. Name/origin combinations can be reviewed
as fictional plausibility choices, but no country, ethnicity or faith may be
inferred from the resulting name.
