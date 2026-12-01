# Two-order joint sampling: numerical checks pass

2026-11-29. The [predeclared experiment](HISTORY_ROUTE_PLAN_2026-11-29.md)
compares the existing fixed-history sampler with a research forward draw from
the same calibrated joint. **The declared numerical screens pass.** This advances
the implementation contract; it does not validate the foreign association for
Sweden, activate production, or establish better biographies.

[Complete HTML report](../../../artifacts/rich/history_route_numeric_v1/report.html)
· [results](../../../artifacts/rich/history_route_numeric_v1/results.json)
· [frozen manifest](../../../artifacts/rich/history_route_numeric_v1/manifest.json)
· [every paired draw](../../../artifacts/rich/history_route_numeric_v1/cohort.jsonl).

## What ran

The actual population generator produces 50,000 bases with seed 20261129101.
There are **19,345 eligible current employees aged 20–64** with a unique
occupation/education mapping and an available history bundle. Every eligible
case is retained. All 19,345 history assignments carry the adapter's existing
`model_prior_assignment` label; they are not direct observations of present-day
individual histories or residence at age 15. All excluded scopes are counted.

Four previously declared scenarios run on the same bases: zero added history
link, Kandler half/reference strength and Schaefer reference strength. Each uses
the existing occupational domain covariance and the same source-defined parent
and nested-subset marginals. Coefficients are scenario-wide constants, not new
per-person draws. This run adds no new estimate or parameter-uncertainty model.

The reverse route uses the real `CrimeHistorySampler` and
`HistoryPersonalitySampler`. The research forward route draws unrounded q0
domains, a parent outcome using the calibrated conditional likelihood, and its
fraud subset using the existing nested source ratio. It accepts only an
unassigned marginal specification. It never changes the reverse route's fixed
base/history or claims production/export compatibility. Independent streams
separate outcomes from domain and aspect draws; the two routes share the first
domain proposal, which the paired standard errors account for.

## Results and limits

| Check | Observed result |
| --- | --- |
| Fixed base/history changes | 0 |
| Exact zero-link rounded domain/aspect differences between routes | 0 / 0 |
| Largest independent-quadrature parent-rate error | 7.06 × 10⁻¹⁴ |
| Largest paired or reference-moment discrepancy | 3.03 Monte Carlo SE; declared investigation threshold 5 |
| Largest paired rounded-moment discrepancy | 2.95 Monte Carlo SE |
| Largest paired joint-CDF discrepancy | 2.52 Monte Carlo SE |
| Largest paired ten-aspect discrepancy | 2.85 Monte Carlo SE |
| Ten-aspect propagation | All ten aspects, first 2,048 eligible cases in every route/scenario |
| Within-history conscientiousness spread | SD about 9.46–9.78 T-score points before rounding/clipping |
| Reproducibility | First four eligible cases in all four scenarios reproduce exactly |
| Runtime / inference | About 54 seconds; zero inference calls |

The checks include all five latent means and raw second moments, parent/domain
and subset/domain joint moments, rounded scores, joint CDF masses, and
conditional means. Ninety-six-point quadrature and conditional-normal identities
supply a reference independent of the rejection sampler. Aspect covariance and
quantiles are retained, with paired checks for their means, raw second moments
and outcome/aspect joint means. The aspect prefix is a development diagnostic,
not representative Swedish aspect validation. Numerical agreement is bounded by
these tested scopes and tolerances; it is not proof of universal equivalence.

The mean parent target is 20.156% and subset target 1.137%. The fixed reverse
history sample has 20.770% and 1.184%, respectively; its parent discrepancy is
2.21 Monte Carlo SE. Forward parent rates range 20.072–20.196% across scenarios,
with 1.179% for the subset. Exact totals are not expected from independent draws.
Identical forward subset totals conceal individual changes: the full reference
scenarios each change eight subset outcomes relative to zero link. The half
scenario changes none in this sample. All remain nested correctly.

An explanatory calculation uses the first eligible base, with no outcome-based
selection: a 53-year-old woman whose source-adapter history covers ages 15 through 50.
The target is 11.2%. Under the Kandler reference scenario, conditioning on
conscientiousness two within-group SD below/above its mean gives probabilities
13.07% and 9.51%, integrating the other domains. Most lower-score people therefore
still lack this history, and some higher-score people have it. These are
**assumed-model probabilities, not measured Swedish conditional rates**. No
exception quota or deterministic assignment is needed.

## A concrete requirement for the next interface

The saved rounded/clipped T scores are not a sufficient replacement for the
unrounded joint draw. In this run, substituting displayed scores into the
likelihood changes a probability by up to 2.637 percentage points. The largest
difference occurs with clipping; without clipping the maximum is 0.165 points.
These are maxima over the four-scenario comparison, not average effects.
[Diagnostic](../../../artifacts/rich/history_route_numeric_v1/rounding_diagnostic.json).

Retain the latent values in an authoritative joint-state record or reconstruct
them exactly from versioned receipts before sampling another linked outcome.
Keep public rounded scores separate. A future interface must also retain which
outcomes were fixed or newly drawn, the source windows and subset constraints,
parameter scenario, individual RNG streams, calibration and source hashes.
No new production state format is claimed here; define and test that contract
before exposing the forward route through generation/export.

## Verification and next action

The eight preflight checks cover real q0 agreement, reproducibility, unchanged
inputs, independent expected rate, structural targets, invalid/assigned input
rejection, parameter extraction independent of sampled values and scope
rejection. The complete run preserves source/code snapshots and hashes. First
four cases include complete receipts; all outcomes/domains are saved. No new
production code or defaults changed, so no fresh full production-suite pass is
claimed for this research-only addition.

All 89 displayed numeric values match their saved calculations. Chrome checks
pass evidence links, navigation, desktop/mobile layout and page errors; selected
screenshots were inspected. Tables scroll within their container on narrow
screens. Report hash:
`6c69c415fa2cf120237d41e908db5e600a41fffdc0bcf6bec8f627a13cb51b5f`.

J4 gains actual two-route evidence. Its next statistical deliverable is the
versioned joint-state contract above, followed by compatible multi-outcome
evidence and dependencies; do not concatenate unrelated effects. The Danish
nontraffic-conviction/Swedish-lagföring mismatch, imported instrument mappings,
age coverage and model-prior transport remain unresolved. Strengthening effects
to make the prose look more different remains unjustified.

The broader goal still requires rich natural Swedish across all eleven fields.
Return to the observed writing losses rather than treating this numeric pass as
portrait progress. The source implementation's two final-writing stages are a
concrete architecture to inspect against the current single final-writing call;
their quality and cost are untested in the new recipe. Source fidelity, linked
anchor editing, whole-portrait quality and fresh release acceptance remain open.
