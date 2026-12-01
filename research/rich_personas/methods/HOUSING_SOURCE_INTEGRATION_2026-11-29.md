# Housing: a usable person-level source, with bounded meaning

Research only. No production sampler, profile, prompt or inference was changed.

## Recommendation

Add a separate `HousingSampler` using SCB HushallT21B counts, conditional on
the existing person's **county, age band and registered legal sex**. Give the
assignment a new ID, `person_registered_housing_form`, rather than silently
changing the unit of the existing `household_housing_form` catalogue entry.
The latter is a partial 2024 household distribution; the new table supplies
2025 person counts. This fills a concrete housing-form gap without pretending
to reconstruct a full joint household distribution.

The [SCB table](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__HE__HE0111__HE0111A/HushallT21B/)
describes registered housing at 31 December 2025. Its eight non-total categories
include unknown housing. The table's unknown category is not homelessness;
special housing does not identify a particular resident's age, diagnosis or
student status. Counts have disclosure-control perturbation, so component sums
can differ from published totals.

SCB's [quality declaration, sections 1.2 and 2.2.3](https://www.scb.se/contentassets/866982b77909451caf1adfc01409ee79/he0111_kd_2025_260417.pdf)
explains the crucial measurement limit: tenure classification uses property
ownership, not the resident's actual legal control. A person in the ownership
category need not own the home; cooperative housing can include tenants, and
second-hand contracts cannot be distinguished. Registration also differs from
actual residence in some cases. Age is age at year-end; sex is legal sex.
Asylum seekers and undocumented people are outside the target population.

## Cached evidence and availability

Exact API metadata, POST query and JSON-stat2 response, plus the table page and
quality PDF, are in [housing_2025/raw](../housing_2025/raw/).
[source_manifest.json](../housing_2025/source_manifest.json) records URLs,
retrieval time and SHA256 hashes. The API path is
`https://api.scb.se/OV0104/v1/doris/sv/ssd/HE/HE0111/HE0111A/HushallT21B`;
the request uses `ContentsCode=HE0111AA`, `Tid=2025` and `json-stat2`.

[table_audit.json](../housing_2025/table_audit.json) checks the actual response:

- 13,662 queried cells: Sweden plus 21 counties, all housing/sex/age codes,
  including published aggregates. None is missing.
- A disjoint sampling subset contains 4,032 cells: 21 counties × 2 legal-sex
  categories × 12 age bands × 8 housing states. All 504 conditional slices
  have complete, nonnegative counts and a positive denominator.
- Use age codes `-5`, `6-12`, `13-19`, `20-24`, `25-29`, `30-39`, `40-49`,
  `50-59`, `060-64`, `065-69`, `70-79`, `80+`. They partition ages 0 upward.
  Do not also include the overlapping ten-year bands or duplicate aliases.
- All six duplicate age-code pairs have identical values in all 594 queried
  region/housing/sex combinations. Both code variants contain 2025 data;
  these are not missing-year alternatives. `SAMAB`/`SAMA` are totals, not ages.
- The sum of the eight states differs from the published slice total in
  466/504 slices, between −14 and +13 persons; maximum relative difference
  is 0.414%. Normalize the state counts themselves and preserve both totals.
- The national eight-state sum is 10,605,522 versus published total 10,605,529.
  Unknown housing is 245,909, or 2.319% of the state sum. These are calculations
  from the cached count table, not a fitted distribution or uncertainty bound.

Retain these eight state codes exactly: `SMAG`, `SMBO`, `SMHY0`, `FBBO`,
`FBHY0`, `SPBO`, `OB`, `ÖVRIGT`. `OB` means other housing; `ÖVRIGT` means
missing housing information. Neither is an aggregate and neither should be
discarded before normalization. `TOT` is an aggregate and must be excluded.

## Minimal adapter boundary

Reuse `JsonStatTable` in `src/rich_households.py`, with explicit coordinates
`Region=base.county_code`, `Kon=base.registered_sex_code`, mapped `Alder`,
`ContentsCode=HE0111AA`, `Tid=2025`. Validate all eight cells first; do not let
`draw_counts()` silently omit a missing cell and condition on the remainder.
Unsupported county, age or legal-sex values should produce an explicit
unavailable result, not an undocumented national fallback.

Proposed assignment fields:

```text
id: person_registered_housing_form
label_sv: Registrerad boendeform
origin: empirical_assignment
unit: person
reference_period: 31 December 2025
value: original SCB code
value_sv / value_labels: original category label(s)
conditioning: county_code, age_band, registered_sex
distribution: all eight counts, state-sum denominator, selected count/probability
source_ids: scb_person_housing_form_2025
draw: actual uniform draw
notes: property-based classification; age-band transport; unmeasured joins
```

Store the published slice total and its difference from the state sum in the
receipt, alongside exact query coordinates and source hashes. Hash metadata,
query and data in the registry, as the existing household module does. The
empirical label applies to the published conditional count distribution;
transporting a band rate to an exact age and joining other characteristics are
declared assumptions.

In `rich_pipeline.sample_population`, append the assignment through a new
independent stream, for example `rich-housing:{seed}:{persona_uuid}`, after the
existing household call. Do not add a draw to `HouseholdSampler.sample`'s
existing RNG: that would shift children/migration draws. Do not insert the new
component into the generic component RNG. A versioned source/module record
should make the added data visible without changing historical receipts.

Carry the measurement distinction into life and writer payloads. A short
ID-specific rule could read:

> Boendeformen bygger på folkbokföring och fastighetens ägarform. Den visar
> inte om personen själv äger bostaden eller har ett förstahandskontrakt.
> Uppgift saknas fastställer ingen viss bostadssituation. Specialbostad anger
> inte vilken målgrupp bostaden tillhör eller någon diagnos.

Ordinary compatible details remain available for fictional elaboration. The
source does not determine villa versus row house within small houses, number
of rooms, rent, mortgage, move date, décor or relationship to a landlord.
Unknown housing must not trigger a compulsory story about housing insecurity.
The component need not appear in every finished biography.

## Remaining joint limitations and bounded checks

County/age/sex conditional housing is not conditional on household composition,
income, origin, education, disability or work. The existing municipality draw
is also independent within county. Do not describe the result as a measured
municipality-level or full household joint distribution. Housing and household
register definitions differ somewhat, so apparent inconsistencies need source
review before any rejection rule or LLM repair. A future generated family must
share one housing assignment; independently drawing its members would add a
different modeling error.

Before implementation is accepted, check state normalization and age-boundary
coverage, distinguish unknown/other/special states, reject missing cells, and
confirm a fixed sample's pre-existing base and component values remain exactly
unchanged after removing only the new housing assignment and metadata. Audit
all 504 conditional slices, then read a small unselected cohort for ownership
overstatement, household compatibility and useful everyday detail. This source
improves factual coverage; it does not by itself establish better prose.
