# Independent review of the BAS–YREG joint prototype

Reviewed 2026-11-29 by `writer_revision_review`. **No material arithmetic defect found in the frozen 2024 result. Keep it inactive at this checkpoint.** It is a feasible modeled foundation, not an observed joint distribution or an already calibrated 2025 sampler. No production code, result file, sampled person or inference was changed in this review.

## What was independently checked

I read `fit_bas_yreg_joint.py`, the fit specification, the reconciliation notes and the supplied validator. Separate read-only Python checks decoded the raw JSON-stat coordinates using dimension indices and flat-array strides, without using the supplied source decoder.

- The nested worker counts reproduce covered candidates **65,409 men / 83,367 women aged 16–19**. The men's three worker classes sum to 66,225, while the separately published nested total is 66,224 and direct employed status is 66,219. All three numbers are correctly retained separately. Women's class sum and nested total are 83,573, versus direct status 83,576. No discrepancy is silently converted into a person-level classification.
- All **140 annual-status coordinates** used by the 20 fitted age/sex vectors match the raw source. Their normalization factors equal the population total divided by the six reported status counts.
- Independent population, activity, YREG-coverage and exact-age aggregation checks reproduce the saved maximum errors: respectively `5.82e-11`, `9.04e-8`, `7.75e-8` and `1.46e-11` persons. The 160 grouped cells and 784 exact-age cells sum to **6,475,919** people; all estimated counts are finite and nonnegative.
- As a separate check of the youth KL projection, the fitted difference in coverage log-odds between the two age groups is constant across each sex's six interior education cells, as the constrained optimum requires. Maximum spreads are `2.34e-15` and `4.50e-15`. This supports the stated fitting method; it does not establish the unknown association empirically.
- All **14 bound source/helper files** match the result's hashes. The seven reconciliation receipt files and two new download receipt files match their original hashes. The saved validator reports **811/811** checks; its bound result and validator-script hashes also match. I did not rerun its writing entrypoint.

## Material boundaries before integration

1. **The coverage crosswalk remains assumed.** BAS `ANST + EGAB` is a defensible approximate target given the aggregate comparisons. Agreement of totals does not prove that the underlying people match YREG. The fit correctly preserves that distinction. In particular, `yreg_covered_employed` must not become “salaried employee,” and residual employment must not become “self-employed,” “Nordic worker” or a known occupation by subtraction.

2. **Numerical feasibility does not identify the missing joint.** The youth education allocation is a KL choice; the wide feasible intervals are consequential, not merely technical metadata. Remaining activities are independent of education *conditional on being outside coverage*, age band and sex. Exact ages inherit their band's conditional rates. These choices can still create implausible-looking individual combinations. The fit does not solve the exact-age occupational gap behind the 17-year-old retail-manager example, and cannot justify deleting that occupation as impossible. Keep the assignment labeled model-prior and retain the observed margins separately.

3. **2025 transport is an unresolved integration step.** The checked calibration is entirely 2024. Applying its conditional probabilities to the 2025 age/sex/education composition changes the implied aggregate counts. Declare the transport and measure its expected margins on the actual 2025 base before activation; do not claim that the small 2024 fitting error is a 2025 calibration result. Reusing preliminary monthly 2025 BAS as if it were the aligned annual source would also change the source frame.

4. **Status is a register classification, not a complete biography.** Annual BAS uses November-based activity with its documented second pass and December 31 registration. Its hierarchical classification is not a mutually exclusive list of everything the person does. Employed people may also study or receive pensions. Registered unemployment is not all survey-defined unemployment; student status is not every form of study; sickness-benefit status does not establish a diagnosis; “other” does not establish idleness or poverty. These meanings need to reach the base record, work-profile eligibility and writer payload together. Natural fictional routines remain welcome, but should not be presented as deductions from a register label.

5. **A future adapter must replace the old coverage draw, preserve missing support and fail explicitly.** Stacking this activity draw onto the existing employee Bernoulli would lose the fitted joint. The current research inputs are hash-verified and complete in fitted cells, but a production loader should explicitly check the expected source-cell support instead of relying on `Counter`'s missing-key zero or Python `assert`. Keep 65–69, under 16 and 70+ outside this fit unless a separately declared fallback is available; no silent retirement or zero-unemployment fill. Neither county nor birth-background employment conditionals have been fitted.

## Recommendation

The prototype is suitable to carry forward as an **inactive, versioned candidate**. The next useful step is a bounded production-adapter design and offline 2025 expected-margin check, with activity/coverage selected before occupation and source meanings preserved through the public work fields. This review does not establish improved prose, realistic individual careers, validated unobserved associations or population accuracy beyond the stated fitted 2024 margins.

Reviewed bindings:

| Artifact | SHA-256 |
|---|---|
| `fit_bas_yreg_joint.py` | `6005417fc56b670ec25fdd08ed4da119129e84f6c03dfcb1c6dba73e94b934d4` |
| `bas_yreg_joint_fit.json` | `d85060415a96fe2333bbb82cedc537642510af48b0c50f689e540474da85d6ac` |
| `BAS_YREG_JOINT_FIT_SPEC_2026-11-29.md` | `2686f0c37efc162b6570d6724483879f8aa7a8cbbfa4758fc998f58e4114e208` |
| `joint_fit_validation.json` | `d8586e8230efa885f5ab43353a90b29409a744ffb857fcdd709e5b24b267ff19` |
