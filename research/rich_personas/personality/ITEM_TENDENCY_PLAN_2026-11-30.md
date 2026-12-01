# Declared offline screen: conditional BFAS response tendencies

Status: declared before fitting. PoR v1.84's preceding turn made progress by
completing the focused-material comparison and acquiring/auditing the Swiss
item-level source. It did not establish a literary solution. No inference call,
production activation or new biography is authorized by this experiment plan.
The broader user authorization and mission remain in force.

## Question and scope

Can a conditional ordinal model preserve variation within the ten aspects,
predict held-out item responses better than unconditional item frequencies, and
retain useful residual relationships between items? This is a measurement-model
screen, not evidence that questionnaire responses describe observable acts or
improve Swedish prose.

Use the frozen Swiss baseline and author cleaning procedure from
`ITEM_LEVEL_EVIDENCE_2026-11-30.md`. Restrict this first fit to the 4,368 people
with all 100 answers; report the 124 excluded incomplete records. No imputation,
new exclusion based on outcomes or pooling of repeated waves. This complete-case
restriction is a limitation, not an assumption that missingness is random.

A fresh Swedish search found the Zakrisson et al. 2025 Swedish BFI-2 validation
archive, with three instrument versions and datasets. It is a useful separate
lead, not interchangeable with BFAS aspects and not incorporated in this fit:
https://www.psycharchives.org/en/item/743e1be2-39c7-4b0b-85c5-ee2b342f08ab
The targeted BFAS searches also found Swedish thesis use, not a verified
representative item-level BFAS norm. This is a search-scoped gap, not an absence
claim. Swiss-to-Swedish transport remains an assumption.

## Frozen design

- Participant split: 75% train / remaining test within each of German, French
  and Italian, with NumPy RNG seed2026113010. Persist participant ID hashes,
  source-order indices and train/test disjointness. No hyperparameter search.
- Five fixed item blocks: within each aspect, items (1,2), (3,4), (5,6), (7,8),
  (9,10). Each block predicts 20 items, two per aspect. Its ten predictors are
  reverse-keyed means of the *other eight items* in each aspect. None of the
  target block enters any predictor, for any participant.
- Standardize predictor means using training data only. Score the 20 targets
  in the positive aspect direction, retaining the original wording and key in
  the dictionary. A high keyed score on a negative item indicates disagreement
  with that negative statement; never present it as agreement.
- Fit one ordered-probit regression per target with ten slopes and four ordered
  thresholds, unit residual variance and no intercept beyond thresholds.
  Minimize mean negative log likelihood plus `0.001 * sum(beta**2) / 2`.
  Use analytic gradients and L-BFGS-B, max300 iterations, fixed starting point
  from training item frequencies, gap log-parameters bounded[-5,3], first
  threshold[-6,3] and slopes[-5,5]. Record convergence, bound hits and gradients;
  no automatic refit after test results.
- Baseline: training-only item frequencies, Dirichlet0.5 per category. This
  predicts responses independently of traits. A separate conditional model
  uses the same fitted marginals but independent residuals.
- Joint candidate: infer each training response's conditional expected standard
  normal residual within its ordinal interval. Estimate their correlation
  within a block and shrink 50% toward identity. This is an explicit approximate
  residual model, not joint maximum likelihood or a measured behavioral copula.
  Evaluate shrinkage100% (identity) and0% as declared sensitivity cases; do not
  select a winner post hoc. All marginal ordinal probabilities stay identical.
- Generate 40 seeded replicates on held-out predictor rows per block and residual
  scenario. Compare the mean pairwise target correlation matrix with held-out
  observed correlations; report Monte Carlo variation. Report item probability
  calibration and log loss separately from this joint simulation diagnostic.

## Meaningful implementation checks and measures

Before fit: finite-difference gradient agreement; probabilities sum to one;
monotonic response expectations; absent target-block values cannot affect
predictors; reverse-key conversion round-trip; reproducible varied sampling;
positive-definite shrunk residual matrix. Tests use synthetic inputs, not a
test set used to tune the model.

Fit diagnostics: all100 fits converge; no boundary hits; finite ordered
thresholds and probabilities; baseline/test splits and item exclusions exact.
Report overall, per-language, per-aspect and per-item negative log likelihood;
participant bootstrap interval for aggregate improvement; five-category
frequency calibration. No fixed fit or source term is estimated on test rows.

Report tail conditional probabilities at own-aspect z=-2,0,+2 with other aspects
zero, and entropy at the central profile. The other-aspect-zero diagnostic is
not a claim that those profiles have Swedish population frequency. Check that
all five categories retain positive numerical probability there and that
repeated draws of a fixed profile are not deterministic.

To advance to a separately planned persona adapter, require: all fit/integrity
checks pass; overall held-out log-loss reduction at least3% with bootstrap95%
lower bound above0; positive average reduction in each language and at least75
of100 items; mean absolute category-frequency error below0.025; and the declared
50%-shrunk joint model does not increase aggregate pairwise-correlation error
by more than0.005 versus conditional independent residuals. Record all partial
gains and failures. These are engineering screening criteria, not established
psychometric validity cutoffs. Do not retry until they pass.

## Bridge and remaining work

Existing persona aspect z values model standardized full-scale BFAS scores.
Training predictors here are standardized eight-item proxies. Treating them as
the same latent input is an unvalidated bridge and must be studied before an
adapter. This screen does not prove that bridge, Swedish item frequencies,
age-conditional validity, measurement-error separation or true behavior. No
adult-source application under18; the observed sample ends at90.

A future persona receives at most one randomly selected 20-item block per draw,
not an incoherent concatenation of five conditionally fitted blocks. Any further
attention subset must be probabilistic and must not guarantee a flaw or event.
Retain all original ten aspects and demographics unchanged; reversibility,
provenance and independent RNG scope are required. No trait deterministically
assigns an occupation, religion, crime, hobby or scene. Even a numerically useful
model still requires full eleven-field writing comparisons and multi-context
perspective tests before any production change.
