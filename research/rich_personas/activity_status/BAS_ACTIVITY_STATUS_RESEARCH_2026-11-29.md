# Activity status: verified BAS candidate, not yet an adapter

Research checked 2026-11-29. No production code, registry, assignments or model calls changed. **Decision: retain this numerical candidate inactive until the existing YREG employment draw is reconciled. These are whole-population distributions, not distributions conditional on `employee_register_member=false`.**

## What the existing base establishes

`src/grounded_population.py:127–145,276–290` divides national 2024 YREG employee counts by education/population denominators, conditional on age band, registered sex and education, then transports the draw to 2025. A false draw expressly leaves activity status unknown. Coverage is 16–69; geographical and birth-background conditioning are absent.

The crucial universe mismatch is stronger than simply “employees versus all workers.” SCB's current 2024 YREG description **includes entrepreneurs employed in their own limited companies (AB)** and excludes Nordic income recipients. It uses November employment and December 31 registration. Thus BAS `ANST` is not the old numerator, and BAS `EGAB` is not an entirely new group to add to its complement. [SCB YREG 2024 definition](https://www.scb.se/hitta-statistik/statistik-efter-amne/arbetsmarknad/utbud-av-arbetskraft/yrkesregistret-med-yrkesstatistik/pong/tabell-och-diagram/30-vanligaste-yrkena/).

## Suitable source and exact scope

The operational candidate is **December 2025, revised preliminary monthly BAS**, table `TAB6260`, release updated 2026-10-27. Exact GET queries and original JSON-stat responses are cached. The extraction covers Sweden plus all 21 counties, registered sex 1/2, age bands, and total/Swedish-born/foreign-born. These birth categories are not ethnicity. Municipality tables exist but were not extracted. [Monthly table](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__AM__AM0210__AM0210A/ArbStatusM/); [API metadata](https://statistikdatabasen.scb.se/api/v2/tables/TAB6260/metadata?lang=sv).

BAS allocates six disjoint statuses in priority order: employed, registered unemployed, student, pensioner, sickness-benefit status, other. A second pass moves some residual “other” people into employment using earlier Nordic income. Employment takes priority over studying or receiving pensions. In 2025 unemployment uses ages 16–65 and Arbetsförmedlingen registration; it is not ILO survey unemployment. “Sjuk” means specified Försäkringskassan benefits after earlier statuses have been excluded, **not a diagnosis**. “Övrig” is a register residual, not evidence of idleness, destitution or homemaking. Student classification uses specified payments and age rules, with July/August exceptions; it does not cover every person who studies. [2025 methodology, printed pp. 5–8](https://www.scb.se/contentassets/592dcafe2a3b4e65b8e5434796bab0af/am0210_staf_2025_prel_man_20250331.pdf).

Monthly status concerns registered occurrences within the month, not a permanent identity. Preliminary BAS's frame is residents at the end of the preceding month: here 2025-11-30, not the base's year-end frame. Annual preliminary values are averages of monthly stocks, not annual unique people. The revised series changed entrepreneur classification; these downloaded values are not the originally published 2025 release. [2026 methodology, pp. 3–8](https://www.scb.se/contentassets/592dcafe2a3b4e65b8e5434796bab0af/am0210_staf_2026.pdf); [revision note](https://www.scb.se/contentassets/f7fc10dacfef4075a98be3b56724f7e6/revidering-i-preliminar-bas-statistik.pdf).

## Verified numerical extract

Example: Sweden, all birth regions, ages 20–24, December 2025. Counts below are source counts, not conditional rates for the old complement.

| BAS status | Men | Women |
|---|---:|---:|
| Employed | 194,212 | 182,317 |
| Registered unemployed | 15,789 | 10,049 |
| Student | 45,966 | 53,580 |
| Pensioner | 0 | 0 |
| Sickness-benefit status | 7,274 | 6,342 |
| Other | 46,635 | 40,535 |
| Sum of six states | 309,876 | 292,823 |
| Independently published total | 309,872 | 292,822 |

The source's disclosure protection can make totals differ from their parts. Candidate probabilities normalize the six observed disjoint counts, while retaining the separately published total and discrepancy. Across **1,848 vectors / 12,936 raw cells**, **1,320 vectors are complete** and **528 are incomplete**; complete-vector discrepancies range from −11 to +13 people. JSON-stat dimension order and category indices determine coordinates; original flat positions remain attached.

Complete vectors cover 16–19 and five-year bands 20–64. Published unemployment is missing (`..`) in the extracted 15–19, 65–69, 70–74 and 15–74 vectors. It remains null: no zero substitution or five-state renormalization. Separate 16–64/16–65 counts were downloaded for future boundary analysis, but no derived age-specific closure is asserted. Under-15 and 75+ status is not covered. National and regional totals, aggregate age bands and birthplace totals overlap and must not be summed together.

The companion `TAB2606` has **528 worker-type vectors / 2,112 cells**, distinguishing `ANST`, own-AB entrepreneurs `EGAB`, and other entrepreneurs `EGFÖR`. Residence-based counts were selected. For national men 15–74 these are 2,377,615 / 205,274 / 141,033; the published employed total is 2,723,918 (parts differ by four). Worker-type age bands are broad: 15–24, 25–54 and 55–74. [Worker-type table](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__AM__AM0210__AM0210B/YrkStallningM/).

## Integration choice and prerequisites

Prefer a future versioned **activity status → worker type → occupation** base model. Preserve the present base and current portraits until that change has been evaluated. If keeping existing worker draws instead, explicitly estimate a compatible conditional residual within common strata; do not subtract `ANST` from the old draw, double-count `EGAB`, independently sample the full BAS vector into false draws, clip negative residuals, or hide a mismatch by renormalizing.

Before activation:

1. Align YREG's employee/own-AB universe, Nordic exclusions, age bands, source year/month and population frame. Quantify disagreement in shared cells. Cached annual final BAS metadata `TAB3200` has 2024 and is a possible alignment source; its cells have not yet been downloaded.
2. Declare remaining joint assumptions. The education BAS table `TAB6666` has broad 20–64/65/66 bands and aggregates non-labour-force states; it does not supply fine age × education × all six statuses. Register sex, birthplace and county are available source axes, not proxies for unobserved ethnicity or personal motivation.
3. Keep sampled measurements and elaboration separate: a one-month register state must not become a permanent career narrative, poverty claim or medical diagnosis. Resolve missing older-age and child coverage explicitly; age alone must not force retirement.

This is a real evidence gain, but deeper base reconciliation is a prerequisite. Integrating independently grounded child-family roles first is compatible with retaining this candidate for the next foundation change.

## Reproduction and receipts

Run `.venv/bin/python research/rich_personas/activity_status/build_candidate.py`. It reads only cached files and recreates `bas_2025_candidate.json`; it does not sample people. `source_inventory.json` binds primary URLs, downloads, queries and hashes. `candidate_validation.json` records repeat-build equality, count checks and limits. Missing statuses and source-frame mismatches are deliberate retained limitations, not acceptance failures hidden by the builder.
