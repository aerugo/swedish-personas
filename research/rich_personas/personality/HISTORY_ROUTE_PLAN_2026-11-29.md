# Two sampling orders, one joint distribution: numerical development plan

Declared before execution, 2026-11-29. No inference, newly fitted effect,
production activation or claim of literary acceptance in this experiment.

## Question

Does the implemented fixed-history personality sampler recover the same joint
distribution as drawing occupational personality first and then drawing a new
history from the same calibrated likelihood? Check the history's nested fraud
subset too, without inventing a separate fraud/aspect association. The two
routes need not produce the same individual; they must agree in distribution.

Use the exact existing Swedish occupation/domain model and source-history
adapter, including its explicit residence/cohort model-prior labels. Retain
the extracted Danish single-conscientiousness coefficient and both archived
measurement mappings solely as declared sensitivity scenarios: zero link,
Kandler half/full reference strength and Schaefer full reference strength.
No new empirical claim is made by numerical agreement. Domain-to-aspect
transport and country/outcome/window/instrument uncertainty remain unresolved.

## Implementation boundary

The forward function is a research implementation, not a generator switch or
an edit to established records. It receives a declared marginal specification
without assigned yes/no values. It draws unrounded domains from the same q0,
calculates the integrated likelihood, and samples parent history. Given parent
history, fraud is drawn from the existing source ratio P(F)/P(H), with no extra
personality effect. Negative parent history forces the subset absent; this is
a structural subset constraint, not a typicality rule.

The reverse route uses the actual CrimeHistorySampler and
HistoryPersonalitySampler. Already assigned bases/history bundles are hashed
before and after both calls and must remain unchanged. Forward results carry
source/model hashes, seed streams, probability and calibration receipts; they
cannot masquerade as existing production/export records. Unsupported base
scopes retain the current path, outside this new-outcome comparison.

Use separate reproducible streams for domains, outcome uniforms and aspects.
One scenario's coefficient is shared by the population, not redrawn per person.
Retain all five residual dimensions and all ten aspects. Check the latent draw
matches the real q0 profile after its normal rounding/clipping. Do not evaluate
the history likelihood on rounded T scores: that would change the joint model.

## Cohort, checks and stopping rule

- Generate 50,000 bases, seed 20261129101, with the real PopulationSampler.
  Include every uniquely mapped current employee aged 20–64 with an available
  source-history bundle. Record all fallback counts and base/input hashes.
- Freeze source, coefficient/mapping inputs, code and this plan before the run.
  Store per-person forward/reverse outcomes, five latent domains, rounded scores
  and receipts needed to reconstruct draws. No case replacements or outcome
  selection. This is numerical development, not a fresh-biography evaluation.
- Compare parent/subset rates, five-domain means and all raw second moments,
  history/domain and subset/domain joint moments. Check the rounded scores,
  joint CDF masses at fixed latent thresholds -2,-1,0,1,2, and conditional means.
  Report covariance, quantiles and within-history spread, not merely averages.
- Use paired Monte Carlo standard errors for route differences, including the
  covariance induced by the shared first domain proposal. For conditional
  means use the ratio estimator's paired influence functions. Any |z|>5 or a
  nonzero difference with zero estimated SE requires investigation; do not
  silently relax the threshold. These are development diagnostics, not proof
  of source transport or universal statistical equivalence.
- Independently integrate expected parent/domain and subset/domain first and
  second moments with 96-point Gaussian quadrature. Use conditional-normal
  identities for all five domain dimensions, not the production rejection
  sampler. Require expected parent-rate error <1e-8. Compare each simulated
  route against these expected moments with its Monte Carlo uncertainty.
- Propagate the first 2,048 eligible cases in each route/scenario through the
  actual ten-aspect sampler. Compare all aspect means, raw second moments and
  history/aspect joint means; report covariance and tails. This prefix is a
  development diagnostic, not representative Swedish aspect validation.
- Require unchanged fixed records, valid subset constraints, reproducibility
  and exact zero-link rounded-domain/aspect equality between routes. Retain
  individual outcome draws at zero link; equality of two independently drawn
  histories is not required.
- Demonstrate that uncommon outcomes remain possible through model probabilities
  and within-history overlap; no forced exception percentage. Do not reject
  ordinary sampling noise merely because a small tail cell has no event.

If numerical checks fail, preserve all results, investigate and rerun only with
an explained correction. Agreement permits designing a general conditional
interface and compatible outcome blocks. It does not justify new production
links, higher effect strengths, additional inference stages or a prose claim.
