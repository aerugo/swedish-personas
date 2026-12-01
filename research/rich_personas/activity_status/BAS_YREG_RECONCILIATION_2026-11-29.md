# BAS/YREG reconciliation: numerical evidence for a new foundation

Research only, checked 2026-11-29. No production source, registry, sample, biography or inference changed. This follow-up resolves part of the prerequisite in `BAS_ACTIVITY_STATUS_RESEARCH_2026-11-29.md`; the earlier candidate and its recorded status remain unchanged.

**Finding: use the aligned 2024 annual register as the first reconciliation anchor. The current YREG numerator closely matches BAS employees plus own-AB entrepreneurs, but the current allocation within ages 16–24 cannot simultaneously match BAS's finer youth employment counts.** Adding a nonemployee-status sampler to the unchanged old draw would retain this inconsistency.

## 1. The employment-universe match is numerical, not merely conjectured

These four national cells share reference year, published age boundaries and registered sex. YREG sums every disjoint occupation and education category, including unknown occupation `0002` and unknown education. BAS uses residence-based worker counts, not workplace geography.

| 2024 shared cell | Existing YREG count | BAS ANST | BAS own-AB EGAB | ANST + EGAB − YREG |
|---|---:|---:|---:|---:|
| Men 16–64 | 2,467,112 | 2,263,734 | 203,379 | +1 |
| Women 16–64 | 2,371,306 | 2,304,436 | 66,870 | 0 |
| Men 25–54 | 1,718,488 | 1,576,759 | 141,730 | +1 |
| Women 25–54 | 1,625,743 | 1,579,417 | 46,322 | −4 |

The original ANST-only subtraction would miss 46,326–203,378 people in these cells. The corrected sums agree to a few persons, compatible with the tables' independently perturbed cells; this is **aggregate agreement, not proof of identical individual membership**. SCB explicitly includes own-AB entrepreneurs and excludes Nordic income recipients in YREG. BAS also has an annual Nordic-income classification step. These aggregates do not identify a separate Nordic residual or prove that the universe difference is zero. [YREG definition](https://www.scb.se/hitta-statistik/statistik-efter-amne/arbetsmarknad/utbud-av-arbetskraft/yrkesregistret-med-yrkesstatistik/pong/tabell-och-diagram/30-vanligaste-yrkena/); [YREG table/TAB4447](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__AM__AM0208__AM0208E/YREG51BAS/); [annual BAS worker table/TAB3205](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__AM__AM0210__AM0210F/ArRegYrkStallning/).

The denominator also aligns: annual BAS totals for ages16–64 are 3,309,019 men and 3,166,896 women, versus sums of the existing 2024 education population of 3,309,022 and 3,166,897 (differences −3/−1). `bas_yreg_reconciliation.json` preserves all source coordinates and the full counts.

## 2. Month, frame and release family matter

Annual BAS uses November activity with December31 registration; it is **not** an average of monthly counts. Final monthly BAS uses reference-month-end residents; preliminary monthly BAS uses the previous month-end. Main worker type selects a principal activity, not all jobs held. Status is hierarchical, so employment can coexist with studying or receiving a pension; benefit-based `sjuk` is not a diagnosis. [Annual2024 methodology, printed pp.4–9](https://www.scb.se/contentassets/592dcafe2a3b4e65b8e5434796bab0af/am0210_staf_2024_slutlig_ar_20251128.pdf); [final monthly2024 methodology, p.4](https://www.scb.se/contentassets/592dcafe2a3b4e65b8e5434796bab0af/am0210_staf_2024_slutlig_man_20251128.pdf); [preliminary methodology, p.4](https://www.scb.se/contentassets/592dcafe2a3b4e65b8e5434796bab0af/am0210_staf_2026.pdf).

Observed `ANST+EGAB−YREG2024` differences illustrate why the previously downloaded December2025 preliminary series cannot be pasted into the current base:

| Source series / month | Men 16–64 | Women 16–64 |
|---|---:|---:|
| Annual register2024 | +1 | 0 |
| Final monthly2024 November | +2,185 | +1,974 |
| Final monthly2024 December | −4,433 | −3,834 |
| Revised preliminary2024 November | −17,171 | −17,637 |
| Revised preliminary2024 December | −20,927 | −16,397 |
| Revised preliminary2025 November | −9,197 | −7,298 |
| Revised preliminary2025 December | −13,866 | −7,929 |

These are combined observed differences across frames, timing and production methods, **not an estimate of each factor's causal contribution**. The downloaded JSON includes all28 comparisons across four age×sex margins. Source table metadata also records the2024 entrepreneur-method change. [Final monthly worker table/TAB3163](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__AM__AM0210__AM0210E/ZYrkStallningM/); [preliminary worker table/TAB2606](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__AM__AM0210__AM0210B/YrkStallningM/).

## 3. A concrete youth-allocation incompatibility

Current code assigns the same employment probability within each16–24×sex×education cell. Apply those probabilities to the **2024 source population by exact age and education**, without drawing any synthetic people:

`expected YREG(a,s) = Σeducation population(a,s,education) × YREG(16–24,s,education) / population(16–24,s,education)`

| Published age band | Model-implied YREG men | BAS all employed men | Model-implied YREG women | BAS all employed women |
|---|---:|---:|---:|---:|
| 16–19 | 80,702.95 | 66,219 | 88,900.75 | 83,576 |
| 20–24 | 174,277.05 | 192,915 | 171,666.25 | 178,886 |

For16–19 the implied employee/own-AB subset exceeds **all** BAS employment by14,483.95 men and5,324.75 women. This is far beyond cell-rounding discrepancies. Preserving the existing fine-age allocation while matching these BAS margins is therefore infeasible under the intended subset crosswalk. This calculation is a diagnostic model implication on2024 data, not an observed count, not the current sample's composition and not a2025 prediction. The broader16–24 totals alone hide the problem. [Annual status table/TAB3200](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__AM__AM0210__AM0210F/ArRegArbStatus/).

## 4. Ellen's occupation: what is observed and what was transported

Ellen Rockström,17, ID`5e6796c4314fd859f227f284093c52db`, is pool index44 in `gemma_family23_check`. Exact source pointers and unchanged draws are in the artifact's `ellen_trace`:

- Completed education: county05, women17, education2,2594/2684 in2025.
- YREG inclusion: **national women16–24 with education2**,60264/205488 =29.3273% in2024, transported to her17-year-old2025 record.
- Occupation5221, “Säljande butikschefer och avdelningschefer i butik”:124/60264 =0.205761% in that same broad group. A new primary API query reproduces124.
- Industry: separate occupation×age-band×sex margin,438/590 for trade; it is not conditioned on education.

The table does not establish how many of those124 were17. Under the current within-band allocation, applying124/205488 to the2024 population would allocate34.95 to age17 and83.71% to ages16–18. **Those are model implications, not observed managers.** The source establishes neither hours, career length, concurrent education nor individualized managerial authority. The assignment is unusual; this evidence does not establish impossibility.

The two other current national SSYK4 age tables were checked directly: industry×occupation `YREG54BAS/TAB4442` and education-orientation×occupation `YREG52BAS/TAB4446`. Both also start at16–24; neither supplies16–19/20–24. Metadata and ordered age codes are frozen in `reconciliation_raw/alternative_age_table_inspection.json`. No finer SSYK4 age margin was found in these inspected tables; that is a bounded source gap, not a claim about every possible SCB extract. [Industry table](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__AM__AM0208__AM0208E/YREG54BAS/); [education-orientation table](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__AM__AM0208__AM0208E/YREG52BAS/).

## 5. Recommended versioned implementation

Prepare `population-foundation-bas-yreg-0.1` for **new cohorts**, anchored initially to the aligned2024 annual sources, with a separately declared2024→2025 transport. Keep legal employment, principal worker type, occupation-register coverage and occupation code separate. Do not label everyone in the YREG universe as an ordinary salaried employee.

Fit a nonnegative age×education×activity/worker joint against the available population, BAS age/status and compatible YREG education margins. Use the current education-conditioned distribution as an explicit prior where the joint is unobserved. A minimum-change or maximum-entropy fit is a modeling choice, not a newly observed table. Resolve cell perturbations with a logged tolerance/reconciliation policy; never clip negative residuals. The four shared-cell matches above justify an aligned starting point, not silent individual equivalence.

Assign occupation after the reconciled covered-worker draw, retaining unknown occupation. First fix total youth employment with the observed16–19/20–24 margins. Seek a bespoke finer-age occupation margin before claiming calibration of17-year-old job types. Until then, retain the broad-age transport as uncertainty; do not use a blanket age-based role ban. Preserve all old cohorts and receipts.

Remaining bounded gaps: no fine-age×education×six-status joint in the inspected extracts; worker-type15–24 does not directly match YREG16–24; unemployment remains null in the65–69 status cells; no automatic under15 or75+ status. A register student state is not every form of study, and the complementary states must not invent income, illness, permanence or motivation. These are implementation requirements, not reasons to discard the verified source evidence.

## Reproduce

Run `.venv/bin/python research/rich_personas/activity_status/reconcile_bas_yreg.py`.

It reads only cached data and writes `bas_yreg_reconciliation.json`:1,345 newly retrieved primary numerical cells;28 worker-series comparisons;168 status vectors,14 incomplete and retained; four exact archived Ellen-assignment traces; full input/code/query/download hashes. JSON-stat coordinates use the source dimension order and category indices. `reconciliation_validation.json` records repeat-build equality and source-bound checks. No dependency, source-library or production changes are involved.
