# J3 instrument-bridge sensitivity: completed

The weaker-link sensitivity audit completes on **19,345 archived fictional
employees**, ages 20–64. It keeps their original five-domain scores, conditioning
cells, 4,018 assigned histories and 229 subset histories fixed. All ten aspects
are retained. No inference calls, source-cohort changes or production changes
occur. [Report and chart](../../../artifacts/rich/aspect_bridge_sensitivity_v1/report.html),
[complete results](../../../artifacts/rich/aspect_bridge_sensitivity_v1/results.json),
[predeclared method](ASPECT_BRIDGE_SENSITIVITY_PLAN_2026-11-29.md).

## Finding

The current exact-composite bridge is a consequential modeling assumption.
Weakening it can substantially change individual aspect values while the
marginal distributions remain broadly similar. In the Kandler-reference
research scenario:

| Assumed link | Mean absolute change per displayed aspect score | Individual scores changed |
| --- | ---: | ---: |
| 1.0, current exact mapping | 0.00 T points | 0.0% |
| 0.8 | 4.39 T points | 92.6% |
| 0.5 | 6.92 T points | 95.4% |
| 0.0, diagnostic independence | 9.77 T points | 96.8% |

These values are simulation sensitivity, **not fitted bridge strengths**. The
zero case is a diagnostic. A scalar across all five domains, independent
Gaussian instrument discrepancy and transferred covariance are explicit
assumptions. At weaker links the BFAS composites intentionally differ from the
Swedish BFI-2-XS inputs; the original Swedish scores themselves do not change.
Forcing exact equality afterward would undo the sensitivity mechanism.

The source is a [Swiss BFAS validation study](https://journals.sagepub.com/doi/full/10.1177/27000710251391609),
whose population and instrument do not establish Swedish BFI-2-XS-to-BFAS
conditional norms. The current turn rechecked that source. The linked 2017
repository page was bot-blocked on reinspection; no newly verified numerical
claim from it is used here. In particular, .8 is not treated as an estimate
extracted from that study.

History-group aspect differences weaken as specified by the bridge, with
finite-simulation noise. These are unadjusted synthetic group contrasts; they
include age, occupation and other compositional differences, and are not causal
effects of criminal history or measured Swedish aspect associations. All four
archived history-effect scenarios, rather than only the displayed one, remain
in the results. No external evidence is created by a successful simulation.

## Verification

The model checks its independent domain mapping, residual null space and
positive-semidefinite covariance. At link 1, **1,024 comparisons** reproduce the
existing aspect adapter's public scores exactly. At link 0 the aspect draw for
a person is identical across history-effect scenarios. All sixteen numerical
conditions pass the declared innovation mean, covariance, domain cross-moment
and history-conditional-mean screens. The largest absolute discrepancy is
**2.637 Monte Carlo standard errors**, below the predeclared six-error screen.
This verifies computations under the specified model, not empirical validity.

Latent and rounded results separately retain means, covariance, quantiles, both
tails, clipping, within-pair gaps and history-group spread. The original cohort
hash is unchanged; a compressed copy, code/model/plan snapshots and runtime
identity are archived. Python 3.13 matches the source run. The current adapter's
rounded-domain input boundary remains explicit rather than silently replaced.

## Decision

J3's planned weaker-bridge numerical sensitivity is now delivered. It does not
choose a new default, close Swedish aspect evidence or age-transport gaps, or
demonstrate better prose. Keep the instrument assumption visible in model and
export receipts. A future calibrated bridge needs joint instrument evidence;
its acceptance must examine individual conditional structure as well as marginal
means and tails. Broader dependencies, linked-anchor editing and downstream
distribution checks remain open.
