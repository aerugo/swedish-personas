# Common education and calibrated occupation/personality prototype

Recorded before fitting the common-education model. Research only; no default
recipe or prior source-fit artifact is replaced.

SCB's two official keys connect detailed SUN codes to both the seven population
education groups and ISCED97. Their common grouping is: SCB 1–4 / 5 / 6–7 and
PIAAC EDCAT6_TC1 1–2 / 3–4 / 5–6. Retain the keys, hashes and every contributing
row. The short/long ISCED3C distinction and bachelor/master ISCED5A distinction
do not cross these merged boundaries. Use the ISCED97 sheet, not ISCED2011.
This aligns classification categories; it does not eliminate differences between
register attainment and survey reporting, dates or missingness.

Fit the same 2,204 complete Swedish employee records with ten age/sex cells,
three common education categories and four occupation groups. Use the existing
weighted estimator specification, occupation-only ridge grid and identical
hash-based split/folds. This is a mapping-driven respecification. The test
partition has already been examined in the six-category analysis and is now a
reused diagnostic, **not a new independent acceptance sample**. Keep both fits.
Save the 80 fixed-penalty replicate coefficient matrices as well as their full
Fay BRR covariance, residual covariance and group support.

Implement an experimental numeric sampler that takes explicit target weights
by age/sex, common education and uniquely mapped occupation. Do not infer
weights for ambiguous SSYK codes from their listed alternatives. A missing or
ambiguous link uses the existing personality baseline. Restrict the initial
SCB table exercise to ages 16–64: its 65–69 bin cannot isolate age 65. This
scope choice is not evidence that personality changes discontinuously at 65.

For eligible employees in each age/sex cell, let f(E,O) be the fitted education
plus occupation contrast, excluding intercept and age/sex coefficients. Let
delta = strength * (f - weighted_target_mean(f)). Set conditional personality
means to existing PIAAC cell mean + delta, and residual covariance to existing
cell covariance minus weighted_target_covariance(delta). This exactly preserves
the **first two latent moments under the supplied mixture**, if the residual
covariance is positive definite. Fail if it is not; do not silently attenuate or
clip covariance. Strength scenarios 0, .5 and 1 are explicit sensitivity choices,
not empirical estimates. Zero preserves the exact existing baseline draw.

This is moment-calibrated transport, not a fitted joint Swedish population
distribution. It preserves the current assumption that eligible employees have
the all-adult age/sex marginal; no employment/non-employment contrast is learned.
It need not preserve higher moments or rounded/clipped score distributions.
SCB 2024 employee weights are a diagnostic target, not the exact 2025 persona
mixture. Actual integration must build weights from its cohort or its generator.

Coefficient uncertainty is shared across a population. Use the stored BRR
replicate deviations to generate a correlated normal parameter draw with the
reported covariance, using a population-level seed. Individual Gaussian
residuals use separate ID-keyed streams. Record both. This approximation does
not include selection, instrument or transport uncertainty.

Check analytic moment recovery, exact no-link fallback, source hashes,
determinism, scope/ambiguity fallbacks, positive residual spread and meaningful
contrasts. Simulate a preselected 100,000 numeric employees from the explicit
SCB target; audit means, covariance, score tails and occupation overlap for all
three strengths. Propagate a documented subsample through the existing ten-aspect
bridge and inspect induced shifts, clipping and tails. Also check multiple
population parameter draws; retain covariance failures. Do not amplify effects
to make portraits obviously different. No new inference is needed for this
numeric milestone. Full biographies and fresh acceptance remain separate work.
