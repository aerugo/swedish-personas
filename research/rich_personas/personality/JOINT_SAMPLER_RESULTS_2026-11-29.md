# Common education and conditional personality: numeric development result

**Implemented and tested as an inactive research sampler.** This closes a
classification gap and demonstrates moment calibration with individual
variation. It does not establish a better population joint distribution or
better biographies. No new model inference was run, no production recipe was
enabled, and the previous six-category fit remains intact.

## 1. Education alignment now uses actual classification keys

The [SCB SUN page](https://www.scb.se/dokumentation/klassifikationer-och-standarder/svensk-utbildningsnomenklatur-sun/)
links both the [SUN-to-ISCED workbook](https://www.scb.se/contentassets/aeeedec0e28c465aa524429407dcd5ba/nyckel-sun-2020_isced2011_isced97.xlsx)
and the [seven-group key](https://www.scb.se/contentassets/aeeedec0e28c465aa524429407dcd5ba/nyckel_sun_2020-sun_niva_old.xlsx).
The first workbook's **second sheet is ISCED97**, which matches the PIAAC
variable. Its first sheet is ISCED2011 and is not interchangeable. SCB documents
that SUN2020 retained SUN2000's level structure.

The [audit](education_crosswalk_audit_2026-11-29.json) verifies all 47 known
detailed SUN codes in the seven-group key, preserving workbook hashes and row
references. Conservative unions for the unspecified 3C short/long and 5A
bachelor/master divisions stay within these common groups:

| Common model group | SCB population education codes | PIAAC EDCAT6_TC1 codes |
| --- | --- | --- |
| 0: below postsecondary, merged | 1–4 | 1–2 |
| 1: ISCED97 4 and 5B, merged | 5 | 3–4 |
| 2: ISCED97 5A and 6, merged | 6–7 | 5–6 |

Missing education remains unmapped. This does not assign unobserved degrees or
erase survey/register measurement differences. The original six-category model
still cannot be applied directly to the seven SCB categories.

## 2. Separate source fit, similar weak predictive result

The [predeclared specification](COMMON_EDUCATION_PLAN_2026-11-29.md),
[fit code](fit_common_education.py) and
[new fit](piaac_common_education_fit_2026-11-29.json) use the same 2,204 complete
Swedish current employees. The 15 predictors are intercept, nine age/sex cell
indicators, two common-education indicators and three occupation indicators.
The occupation-only ridge penalty again selects .01 from the fixed grid.

The **reused** 426-person test partition has already been inspected in the
original analysis. It is a diagnostic, not fresh acceptance. Adding occupation
increases average five-domain MSE by **0.274%**, versus 0.279% in the original
six-category fit. No overall predictive benefit is demonstrated. The fit retains
the 80 Fay BRR coefficient matrices, their full 75×75 covariance and the residual
five-domain covariance. No aspect-specific coefficient is estimated.

Source extraversion contrasts against occupation group 1 are −.256 (SE .064),
−.310 (.071) and −.225 (.124) for groups 2–4, on the source standardized scale.
These adjusted associations are small compared with individual spread. The
elementary group still has only 59 respondents, effective n≈49.7. Fixed-penalty
BRR does not cover instrument, selection, missingness or transport uncertainty.

## 3. What the prototype actually does

[rich_personality_joint.py](../../../src/rich_personality_joint.py) retains the
existing demographic, education and occupation facts. For an eligible employee
it samples personality using the fitted education/occupation contrasts plus a
correlated individual residual. A population-level parameter draw optionally
represents coefficient uncertainty. It is shared across people; person-level
variation uses independent ID-keyed streams.

Within each age/sex cell, contrast means are centered under the **supplied target
mixture**. Their between-group covariance is subtracted from the existing total
trait covariance. The resulting conditional Gaussian mixture preserves the
first two latent moments. A non-positive residual covariance is an explicit
failure, not a trigger for hidden effect attenuation. Strength 0 returns the
exact existing sampler; .5 and 1 are declared sensitivity scenarios.

This calibration preserves the current assumption that eligible employees have
the all-adult age/sex trait marginal. It does **not** estimate a personality
difference between employees and non-employees, and it need not preserve higher
moments. It is an explicit transport model, not an empirically observed full joint.

Only unique mappings from the official SSYK key are used. Ambiguous, military,
unknown, missing-education and out-of-scope cases retain the baseline. The
initial adapter covers ages 16–64 because the SCB 65–69 bin cannot isolate 65;
age 65 and older receive the existing baseline, not a newly inferred effect.
This boundary is a data-scope limitation. A caller can inspect `resolve()` to
record fallback reasons without changing historical baseline profiles.

## 4. Structured simulation and aspect propagation

The [audit code](audit_joint_sampler.py) and
[machine-readable results](joint_sampler_audit_2026-11-29.json) use a fixed
100,000-person numeric cohort sampled from the SCB 2024 eligible-employee mix.
The same cohort and individual residual streams are used at strengths 0/.5/1.
This is not a representative whole-population persona sample or the exact
2025 generator mixture. Eligible source counts total **4,243,514** employees.
Exclusions by first reason are 168,224 outside the complete 16–64 bins; within
the remaining scope, 491,325 ambiguous occupation mappings, 13,974 military,
19,522 unmapped occupation and 70,083 unknown education.

At full strength:

- Analytic cell means and full covariance recover the targets to floating-point
  precision. Maximum observed cell mean error is .026 source SD; maximum cell
  covariance error is .029. Mean deviations are at most 2.51 simulation standard
  errors. These checks verify implementation, not empirical transport validity.
- At least **96.9% of each domain's cell variance** remains individual residual
  variance. Both the weak source effects and calibration contribute to this.
- Compared with the identical unlinked cohort, the largest change in a rounded
  domain mean is .007 T points and the largest marginal tail-frequency change
  is .054 percentage points. Rounded/clipped scores are measured separately
  because the exact moment guarantee is for latent scores only.

Modeled extraversion in this particular target simulation:

| Coarse occupation group | Numeric n | Mean T | SD T | T≤35 | T≥65 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1: skilled | 51,745 | 51.18 | 9.92 | 5.66% | 9.05% |
| 2: semi-skilled white-collar | 26,724 | 49.23 | 9.96 | 8.41% | 6.24% |
| 3: semi-skilled blue-collar | 16,117 | 48.56 | 9.56 | 8.71% | 4.72% |
| 4: elementary | 5,414 | 49.62 | 9.89 | 7.76% | 6.61% |

These are **synthetic outputs**, including differing education/age/sex mixes,
not official Swedish occupation norms or isolated causal effects. Uncommon
combinations emerge from the same sampling process; no exception quota is used.

The first fixed 5,000 people in each arm pass through the existing Swiss BFAS
conditional bridge. All ten aspects, their covariance, score boundaries and
tails are retained in the audit. Full strength changes the largest aspect mean
by .053 T points and the largest marginal tail frequency by .4 percentage
points against the paired no-link arm. Of 5,000, 57 combine industriousness≥60
with orderliness≤40, while 289 score≥60 on both. These illustrate remaining
within-domain variation, not validated Swedish aspect prevalence. The imported
BFAS bridge itself has not become a Swedish measurement or passed a new
cross-instrument sensitivity evaluation.

All 100 preselected population-level coefficient draws yield positive residual
covariances. The smallest retained variance fraction across these draws is
92.2%. This finite exercise does not guarantee feasibility for every possible
Gaussian parameter draw; the sampler still fails explicitly if incompatible.

## 5. Verification and remaining decision

**19 personality tests pass**, including seven new tests for actual key rows,
known multivariate regression recovery, exact total-covariance recovery,
unchanged fallback behaviour, fact preservation, correlated population
uncertainty and rejection of incompatible calibration. The sampler does not
touch the main recipe defaults.

Before integration, build calibration weights from the actual target cohort or
the generator's implied distribution; the SCB2024 exercise is not that target.
Retain explicit fallback and transport coverage. Then connect receipts through
the component ledger, run a linked-versus-independent complete-portrait
comparison, and assess whether these modest associations add value without
stereotyping or flattening prose. Crime/personality coefficients remain absent.
Writing quality, the aspect bridge sensitivity, fresh population validation and
the overall PoR remain open. Do not treat these numeric results as permission
to force occupational personality differences into every biography.
