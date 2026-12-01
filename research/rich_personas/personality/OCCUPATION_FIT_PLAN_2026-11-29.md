# Swedish occupation/personality fit: predeclared analysis

Purpose: estimate a coarse Swedish association with uncertainty before designing
the production adapter. This does not activate a new sampler or prove that
personality causes occupational choice.

The downloaded OECD international codebook identifies `C2_D05=1` as currently
employed, `D2_Q04=1` as an employee and `ISCOSKIL4=1..4` as skilled, semi-skilled
white-collar, semi-skilled blue-collar and elementary occupations. Use their
intersection to match the present persona base's employee scope and avoid
interpreting last-job codes as current work. Require complete five-domain
scores, age/sex, positive finite weights, and `EDCAT6_TC1=1..6`. Preserve the
number and reasons for exclusions; do not impute personality or occupation.

Fit five simultaneous weighted least-squares outcomes OPEM/CONS/EXTR/AGRE/EMOS,
with age-by-reported-sex cell indicators, the six source education categories
and three occupation-group contrasts relative to group 1. Fit an age/sex/education
baseline without occupation too. Retain the residual five-domain covariance,
not only predicted means. No aspect-specific effect is estimated.

Hold out records whose `sha256('occupation-test:'+SEQID)` modulo 5 equals zero.
Within the remaining records use five folds from the independently prefixed
`occupation-fold:` hash. Select occupation-only ridge penalty from
`[0, .001, .01, .1, 1]` by average weighted five-domain squared prediction error;
ties choose stronger shrinkage. The objective normalizes weights to sum to one.
No penalty is applied to intercept or age/sex/education coefficients. Assess
the chosen candidate once on the held-out partition, alongside the baseline.
Retain per-domain errors and group counts; a weak or absent predictive gain is
an outcome, not a reason to try alternative partitions until it improves.

After this assessment, refit on all eligible records with the selected fixed
penalty to obtain a descriptive model. Refit with all 80 supplied replicate
weights and estimate full coefficient covariance using Sweden's Fay BRR factor
`1 / (80 * (1 - .3)^2)`, verified in OECD's analysis manual Table 5.1 and raw
`VEMETHODN=4`, `VENREPS=80`, `VEFAYFAC=.3`. Uncertainty is conditional on the
chosen model/penalty and complete-case selection; it does not cover all model
selection, measurement or missingness uncertainty. Cognitive plausible values
are not included as outcomes or covariates in this first model.

Freeze source/codebook hashes, extracted row/cell references, fitted features,
coefficients, replicate covariance, residual covariance, effective sample sizes,
held-out errors and warnings. Test the estimator with analytic toy data and
normal-equation residuals. Source fit does not validate the SCB–PIAAC education
crosswalk or the target occupation mixture. Those require a separate adapter,
calibration and sensitivity audit before integration. Retain this model as
research evidence even if it provides too little support to activate a link.
