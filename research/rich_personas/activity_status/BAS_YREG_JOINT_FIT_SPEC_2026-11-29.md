# Feasible2024 activity/occupation-coverage joint: research prototype

**Implemented and numerically feasible; not activated.** The prototype fits the largest presently supported component: national ages16–64, registered sex1/2, eight education categories including unknown, and seven activity/occupation-coverage states. It preserves population and broad-age education–occupation margins while correcting the excessive youth employment caused by the old16–24 transport. It does not claim an observed full joint distribution.

Run `.venv/bin/python research/rich_personas/activity_status/validate_bas_yreg_joint_fit.py`. This reads cached primary sources, fits the model twice, checks numerical and failure cases, and writes `bas_yreg_joint_fit.json` plus `joint_fit_validation.json`. No production files, sampled people, registry entries or inference are changed.

## Newly recovered age boundary

The BAS annual worker table actually publishes both16–64 and20–64. Subtracting these nested cells provides16–19 main-worker counts, with source disclosure perturbations retained:

| Derived2024 ages16–19 | Men | Women |
|---|---:|---:|
| ANST | 65,302 | 83,339 |
| EGAB, own limited company | 107 | 28 |
| ANST + EGAB, coverage candidate | **65,409** | **83,367** |
| EGFÖR | 816 | 206 |
| Sum of worker classes | 66,225 | 83,573 |
| Direct BAS status: employed | 66,219 | 83,576 |

The last differences,+6/−3, remain recorded. We use ANST+EGAB as an **approximate YREG-coverage crosswalk**, supported by the previously demonstrated annual aggregate agreement. This is a declared modeling assumption, not proof of identical people. It is sufficiently concrete for this offline prototype without requiring an inaccessible microdata joint. [Annual worker table/TAB3205](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__AM__AM0210__AM0210F/ArRegYrkStallning/).

The15–24 worker versus16–24 occupation gap is now checked explicitly. BAS employed15–19 minus16–19 gives2,981 men and3,882 women aged15. Worker ANST+EGAB15–24 minus YREG16–24 gives2,972 and3,882. The remaining9/0 difference is compatible with a small noncovered employment group plus cell perturbation; it does **not** identify an exact age15 ANST/AB split. The underlying74 queried numeric cells, URLs and hashes are in `joint_fit_raw/`. [Annual status table/TAB3200](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__AM__AM0210__AM0210F/ArRegArbStatus/).

## Observed constraints and explicit model choices

Observed inputs are the2024 exact-age×sex×education population, BAS six-state age-band×sex counts, and YREG broad-age×sex×education occupation counts. Unknown education`US` and occupation`0002` remain included. The new covered targets are65,409/83,367 for16–19;20–24 is the existing YREG16–24 count less that target. Older five-year source bands already align.

The seven fitted states are YREG-covered employed, employed outside that coverage, registered unemployed, student, pensioner, sickness-benefit status, and other. **Residual employed is not automatically EGFÖR**, and covered employed is not automatically salaried ANST.

Three model choices are separate from the observations:

1. For youth, iterative proportional fitting finds the minimum-information-change adjustment of the old education-conditioned coverage prior, preserving population×education, covered age-band totals and broad-age×education coverage. Exact feasible intervals for the unknown young education cells are also reported; the solution is not uniquely identified by the data.
2. Among people outside YREG coverage, remaining states are distributed independently of education conditional on the source age band and sex. This is an explicit prior where the corresponding joint was not observed.
3. Exact ages within each source age-band×sex×education cell share the fitted probabilities. Expanding by the population cells preserves the margins; it does not establish an empirical exact-age activity or job distribution. Zero-population cells retain null conditionals rather than inventing a distribution.

Each complete BAS six-state vector is proportionally adjusted to the corresponding sum of education/population cells. Every original count, factor and adjustment is retained. The maximum absolute change is4.885 people in a state cell; published zeros stay zero. This reconciles independently perturbed margins and is not an alteration of the source records. Iterative fitting stops below`1e-7` person absolute error; the independent validation threshold is`1e-6`.

## Actual numerical result

| Source group | Old implied YREG coverage | Fitted coverage | Adjusted BAS all employed |
|---|---:|---:|---:|
| Men16–19 | 80,702.95 | **65,409** | 66,220.55 |
| Men20–24 | 174,277.05 | **189,571** | 192,914.37 |
| Women16–19 | 88,900.75 | **83,367** | 83,577.04 |
| Women20–24 | 171,666.25 | **177,200** | 178,884.13 |

Both young subsets now fit inside total employment. The16–24 occupation×education totals remain unchanged. Applying the existing occupation conditional to the fitted covered group reconstructs **44,910 cached occupation source cells** within`1.26e-8` persons. This is algebraic expected-count reconstruction, not a Monte Carlo result.

The output contains160 source-age-band×sex×education cells and784 exact-age×sex×education cells, covering6,475,919 source-population persons and5,488 estimated state cells. All are finite and nonnegative. Population, activity and coverage margins reconstruct with maximum error below`9.1e-8` persons. The two youth fits converged in71/91 iterations. The validation script passes811 checks, including impossible-margin rejection, zero support, unknown education, retained missing statuses, source hashes and byte-identical repeat fits.

Ellen's illustrative covered probability changes29.3273%→28.2781%. Her occupation5221 conditional remains124/60264; the corresponding joint modeled probability changes0.060344%→0.058185%. **This does not solve the exact17 occupational-distribution gap or change Ellen's record.** Even the observed margins allow a wide range for women16–19 with education2:37,401–60,264 covered persons; the chosen fit gives51,642.92. The degree of identification is visible rather than hidden behind a single estimate.

## Concrete integration boundary for a later version

Prepare a new `population-foundation-bas-yreg-0.1` sampler that consumes the frozen fit and source/fit versions. Select the activity/coverage state **before** occupation; the current independent employee Bernoulli must be replaced for that version. Then use the existing YREG occupation conditional only for the covered state, retaining unknown occupation. Keep employment wording broad enough to include own-AB entrepreneurs until a separate worker-type draw is supported. A returned assignment must record observed margin references, model-prior status, source period and any temporal transport.

This prototype is2024-only. Transport to the2025 base, where education/population composition differs, needs a declared conditional transport or a new calibration and its own marginal check. It must not be presented as exact2025 calibration. Archived cohorts, names and source receipts stay unchanged; this is a new-version foundation change.

Keep the remaining scope visible: ANST/EGAB individual splits and residual employment causes are not assigned; fine-age occupational distributions remain unknown; no county/background employment joint is fitted;65–69 has two incomplete unemployment vectors retained as null and unfitted; under16 and70+ are outside this fit. The seven states describe source register activity, not income, diagnoses, hours, all-time career, concurrent study or personal motivation. These omissions need separate sources or transparent priors, without blocking use of the component that has now been fitted.
