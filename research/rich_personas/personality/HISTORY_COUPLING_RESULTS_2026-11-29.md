# Personality/history joint sampler: numeric development result

**Decision:** the numerical mechanism passes its declared development checks.
Advance to an opt-in pipeline/export integration design; do not promote the
foreign association, measurement mapping or writing recipe as validated.
[HTML report](../../../artifacts/rich/history_coupling_numeric_v1/report.html),
[frozen plan](HISTORY_COUPLING_PLAN_2026-11-29.md),
[complete results](../../../artifacts/rich/history_coupling_numeric_v1/results.json).

## Implemented mechanism

`src/rich_personality_history.py` conditions the existing occupational
five-domain draw on a fixed lagföring history using one calibrated likelihood.
The current occupation/domain covariance remains the proposal distribution.
The five observed-score domains connect to a noisy HEXACO conscientiousness
proxy through a study-derived conditional Gaussian mapping. The logistic
history likelihood integrates the proxy residual; its intercept is calibrated
to the existing Swedish component probability in each applicable group.

The posterior draw uses rejection sampling. It changes personality, not history,
occupation, education, family or other base facts. Source and transport receipts,
target rate, calibration, proposal count and accepted conditional probability
are recorded. Strength zero returns the exact original profile. Unsupported
scope retains the baseline; a proposal-cap failure cannot silently return a
typical or unchanged person. No production CLI flag or exporter activates this
research module yet. The real generator, crime adapter and domain/aspect samplers
were exercised by the audit.

## Numerical evidence

50,000 actual generated bases produce **19,310 eligible employee cases** aged
20–64 with unique occupation/education mappings and a history bundle. All their
histories retain `model_prior_assignment` from the existing residence/cohort
adapter. That label is material: the exercise does not establish measured
residence at 15, survival selection or contemporary individual history.

| Check | Result |
| --- | --- |
| Fixed base/history changes | 0 across all eligible paired cases |
| Exact zero-link profile changes | 0 |
| Actual fallback calls checked | 322; all unchanged |
| Frozen histories | 20.580% parent history and 1.150% fraud subset, identical across arms |
| Mean assigned parent target | 20.248%; observed count is 1.204 sampling SE above expected |
| Largest calibrated expected-rate error | 6.94 × 10⁻¹⁴ across the candidate cells |
| Largest paired five-domain first/raw-second-moment discrepancy | 2.57 Monte Carlo SE; below the predeclared investigation threshold of five |
| Integration against 96-point reference | Maximum probability difference 2.85 × 10⁻¹⁴ |
| Ten-aspect propagation | First 1,000 eligible cases per arm; all ten dimensions and full covariance reported |
| Shared coefficient scenarios | 100 draws, six selected groups each; maximum calibration error 6.53 × 10⁻¹⁴ |

All 30 focused personality tests pass, including eight new tests for independent
numerical integration, rare/common targets, Bayes-mixture moment recovery,
measurement covariance reconstruction, deterministic draws, exact zero-link and
scope fallbacks, fixed-record preservation, ten-aspect compatibility, inconsistent
history rejection and proposal-cap failure. These are implementation checks,
not tests of the truth of imported associations.

Within-history conscientiousness SD remains about 9.4–9.7 T-score points across
arms. The Kandler reference scenario changes 5,646 rounded profiles; its mean
proposal count is 2.01, maximum 98. The half-strength and alternate mapping
also retain broad variation. Their changed-profile counts are **not effect
sizes**: ordinary rejection sampling can redraw a profile even when the added
relationship is weak. The strength-zero fast path is exact, but individual
counterfactual profiles are not continuous as a nonzero strength approaches zero.

The report's conditional probability illustration selects the **first** saved
eligible record after the run, with no outcome-based selection. It is an
explanation, not an extra acceptance test. For that fixed group/window, the
Kandler reference scenario gives 13.30% at C two group SD below its mean and
9.69% two SD above, against an integrated target of 11.4%. Most low-C cases
therefore lack that history and some high-C cases have it. These are assumed-
model probabilities, not observed Swedish conditional rates. Aggregate trait
quintiles also vary with age/sex/occupation composition; they must not be read
as an isolated personality effect.

## Measurement and transport remain unresolved

The source rows supply two complete 11-score observed correlation blocks. Their
conditional mappings retain residual variances of .501 and .558 rather than
equating the instruments. Numerical extraction/reconstruction is established;
Swedish full-BFI-2-to-XS equivalence, Gaussian shape, age invariance and transport
of the conditional residual remain assumptions.

The included reference list ties `kandler2019` to the German SPeADy twin-family
paper. That paper's reported wave has N=1,962, whereas the meta-analysis block
codes N=2,288; the correspondence is unresolved. `schäfer2019` is a manuscript
in preparation with an unverified original sample frame. Neither mapping is
claimed to be representative of Sweden. [Included references](https://osf.io/download/a95qt/),
[SPeADy primary paper](https://doi.org/10.1017/thg.2019.62),
[public correlation data](https://osf.io/download/zv7mb/).

The Danish coefficient concerns nontraffic convictions, while our history is
broader Brå lagföring through a cohort-age checkpoint. Background adjustment
sets differ. A standard-error draw does not cover these uncertainties. No
separate fraud or BFAS-aspect effect is estimated. See the
[source extraction](crime_relationship_extraction_2026-11-29.json) and
[measurement scenarios](history_measurement_mappings_2026-11-29.json).

## Next work

1. Specify an opt-in pipeline/export contract carrying the exact history window,
   mapping, coefficient scenario, calibration and source labels. Unsupported
   cases must keep the existing path. Preserve the complete history bundle and
   new broad/aspect assignments through replay and export.
2. Treat rejection-induced individual redraws explicitly in evaluation. A
   difference in a paired portrait cannot all be attributed to the weak
   association. An index-preserving coupling could reduce this noise, but is a
   prospective method, not a result of this run. Avoid selecting whichever
   numerical scenario makes characters more conspicuously different.
3. Keep writing work independent: fixed inputs and all eleven fields against
   preferred Stig/Julia and Fredrik examples. No increase in association
   strength is justified by generic prose. The prior writing review still
   requires a materially new mechanism rather than another shortening or
   note-format sweep.

The HTML's numeric cells and links were checked in Chrome at 1440 and 390 px;
both overview screenshots were inspected. The report and result hashes are in
the saved QA receipts. This run used no inference calls and made no production
default change. Rich prose, broader component/evidence coverage, source transport,
age scope, classifier/editor drift and fresh acceptance remain open.
