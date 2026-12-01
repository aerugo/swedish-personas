# Calibrated personality/history coupling: bounded development experiment

Declared before numerical results. No inference or production promotion in this
experiment. The previous turn advanced J4 by extracting Danish source effects;
the larger rich-Swedish-portrait goal remains open.

## Question and assumptions

Can one compatible joint model condition personality on an already assigned
history while retaining the occupation/domain distribution, Swedish history
rates, all ten aspects and broad within-group variation? This tests a numerical
mechanism and consequences of declared transport assumptions, not whether those
assumptions are true or whether portraits improve.

Use the extracted single-HEXACO-conscientiousness/background-adjusted coefficient
`b=-.15`, printed SE `.03`, as a **source-scale sensitivity reference**. Do not
concatenate the six separate models. The Danish source excludes traffic-law
offenses; applying this effect to the existing broader Swedish cumulative
lagföring component is an unvalidated outcome/window/adjustment transport.
The Swedish marginal comes from the existing Brå adapter, never Danish prevalence.

Construct candidate measurement mappings from two complete self-report
correlation blocks in the public Thielmann et al. meta-analysis data:
`kandler2019 / sr sample` (Germany, reported N=2,288) and `schäfer2019 / 0`
(Germany, N=275). Both code full BFI-2 and HEXACO-60. These are alternative
study-based scenarios, not two independent estimates of Swedish norms.
The included-reference list identifies Kandler's SPeADy twin-family paper and
Schäfer's manuscript in preparation. The SPeADy paper describes N=1,962 in its
reported wave; the correspondence to the meta-analysis's N=2,288 remains
unresolved. Do not substitute those denominators or claim a verified representative
frame. No sampling-error interval for the mapping is estimated from these blocks.
[Public source data](https://osf.io/download/zv7mb/),
[included references](https://osf.io/download/a95qt/),
[SPeADy paper](https://doi.org/10.1017/thg.2019.62).

Use observed correlations, preserving all original rows and instrument labels.
Reject incomplete, nonfinite or non-positive-definite blocks rather than silently
repairing them. Derive `Z | D ~ Normal(L D, s²)` for the HEXACO conscientiousness
score Z conditional on the five observed Big Five scores D. This Gaussian
conditional shape, transfer to Swedish standard units, full-BFI-2-to-XS mapping,
age invariance and transfer of the residual variance are explicit assumptions.
The mapping is not a directly fitted Swedish instrument conversion. No BFAS
aspect-specific crime coefficient is inferred.

## Joint model and calibration

For each eligible demographic/education/occupation group, use the existing
opt-in occupation model `q0(D | X,O)`, including its individual covariance.
Define `P(H=1 | Z,X,O) = logistic(alpha + strength*b*Z)` and integrate Z's
conditional residual. Solve alpha so the expected H rate under q0 equals the
existing Brå component probability for the exact source cohort/sex/age window.
Calibrate separately by education/occupation to retain the current history
sampler's absence of a direct occupation/education effect conditional on its
source cell. That absence is a modeling assumption, not a measured independence.

For fixed H, draw D from q0 and accept with `P(H | D,X,O)`. Rejection sampling is
Bayes conditioning, not a plausibility editor: it changes only the latent
personality draw, never H, job, education or demographics. Its mixture over H
must recover q0. A new H could instead be drawn after D from the same joint.
The fraud subset remains fixed; using `D independent of F | H,X,O` preserves
the existing nested construction and can induce an indirect fraud association.
Do not claim a measured fraud/personality effect.

Use independent deterministic streams for proposals and acceptance. Strength
zero returns the exact original personality profile. Unsupported scope retains
the original profile with an explicit fallback reason. Impossible target/history
pairs fail, never silently flip history. Record target, alpha, source/mapping
hashes, strength, proposal count, probability and assumptions. No routine LLM
call, judge, personality sketch or biography rewrite is added.

## Predeclared checks and stopping rule

- Compare numerical integration against higher-order quadrature and independent
  dense integration. Require absolute probability error <1e-8 and calibrated
  expected-rate error <1e-10 over the bounded tested parameter grid.
- Verify Bayes-mixture recovery analytically by weighted quadrature and by
  simulation. Test p near 0/1, coefficient zero, reproducibility, invalid input,
  unchanged fixed records, and failure rather than fallback at a proposal cap.
- Draw 50,000 actual bases with seed 2026112997. Scope the prototype to uniquely
  mapped current employees aged 20–64 with an available Brå history bundle.
  Use the existing born-in-Sweden residence proxy and nearest-cohort policy;
  preserve their labels. These are model-prior transports where the adapter says
  so, not newly observed residence histories.
- Freeze histories once. Compare baseline, Kandler half strength, Kandler full
  reference strength and Schäfer full reference strength on the same people.
  No selection of whichever scenario makes the most conspicuous biographies.
- Report all-person and subgroup moments, covariance, quantiles, score clipping,
  conditional history probabilities, history rates by trait quintile, within-
  history spread, changed scores, and proposals. Expected probability curves
  and sampled frequencies are distinct. Assess finite-sample differences using
  Monte Carlo uncertainty; do not require exact equality in one realized cohort.
- Propagate the first 1,000 eligible cases through all ten aspects per arm and
  report all aspect moments/covariance. This is a development diagnostic, not
  a representative aspect validation sample or a new aspect/crime estimate.
- Draw 100 shared population-level b values from a Normal(-.15,.03²)
  approximation, recalibrating selected cells. Record that the printed SE is
  rounded and neither transport nor bridge uncertainty is covered by this draw.

If calculations or invariants fail, fix the implementation, retain the failure
and rerun the same numerical experiment. If assumptions produce problematic
distributions, report them and do not promote. A numerical pass only advances to
an explicit pipeline/export integration proposal and full-portrait experiment;
it cannot close writing, source-transport or fresh acceptance requirements.
