# Conditional personality tendencies: offline screen passes

Status: research candidate advances to a separately specified persona adapter.
It is **not** a production model, Swedish item norm or demonstrated writing
improvement. No inference call or biography was generated in this experiment.
The [declared plan](ITEM_TENDENCY_PLAN_2026-11-30.md),
[fitted blocks](../../../artifacts/rich/bfas_item_tendency_v1/),
[complete results](../../../artifacts/rich/bfas_item_tendency_v1/results.json)
and source/code snapshots are retained.
The [HTML report](../../../artifacts/rich/bfas_item_tendency_v1/report.html)
shows all 100 conditional response tables. Its desktop/mobile browser checks
verify 202 table/link/layout conditions; both viewports were visually inspected.

## What changed

The prototype samples ordinal questionnaire responses conditionally beneath ten
aspects, with residual variation between people having the same aspect inputs.
It replaces neither the Swedish five-domain model nor the existing ten-aspect
sampler. It does not assign hobbies, occupations, beliefs, crimes or events.
The intended later use is to give the life builder a varied selection of
specific tendencies, rather than expecting it to infer all conduct from ten
numbers. That literary benefit remains a hypothesis.

All 100 regressions converge with no parameter bound hit. The held-out screen
passes all ten declared checks, including positive numerical probability for all
five response levels at the three declared own-aspect contrasts. Three
implementation tests check the analytical gradient, exact exclusion of target
items, probability/ordering behavior, reverse-key round-trip and reproducible
non-deterministic draws. They pass with warnings treated as errors.

## Design and observed result

The [audited Swiss source](ITEM_LEVEL_EVIDENCE_2026-11-30.md) supplies 4,368 complete
100-item records. The other 124 retained baseline participants have missing
answers and are excluded from this first fit; no missing values are filled.
The split is 3,275 training and 1,093 held-out participants, stratified by source
language. Held-out language counts are German728, French189 and Italian176.

Each of five blocks predicts two items per aspect using the other eight items
per aspect as ten predictors. Thus **none of a block's twenty target responses
enters any predictor**. All standardization and fitted parameters use training
participants only. This avoids predicting an item with a score that contains
that item. The five blocks are alternative conditional models, not a single
validated joint model for all 100 responses.

| Held-out measure | Result |
| --- | ---: |
| Mean negative log likelihood, unconditional item-frequency baseline | 1.31670 |
| Mean negative log likelihood, conditional ordinal model | 1.15058 |
| Relative reduction | **12.62%** |
| Participant-bootstrap 95% interval for reduction | 12.10–13.21% |
| Items improving over baseline | **100 / 100** |
| Mean absolute five-category frequency error | 0.00979 |
| Largest individual category-frequency error | 0.04524 |

The interval resamples held-out participants for this fixed fitted model. It
does not incorporate training-sample, language-transport or instrument-bridge
uncertainty and is not a Swedish population confidence interval.

| Language | Relative held-out log-loss reduction |
| --- | ---: |
| German | 12.87% |
| French | 11.94% |
| Italian | 12.36% |

All ten aspect groups improve, from 7.24% for politeness to 17.75% for volatility.
Individual item gains range down to 2.50%; the result does not mean every item
is equally predictable. Central-profile response entropy ranges from1.10 to2.16
bits. This is remaining modeled response uncertainty, not a measurement of
the number or quality of possible life stories.

The default residual model retains half the empirical correlation of conditional
expected residuals and adds half identity. It is an approximate scenario, not
joint maximum likelihood. Forty simulation replicates per block/scenario compare
950 within-block item pairs in total:

| Residual scenario | Mean absolute pair-correlation error |
| --- | ---: |
| Conditional but independent residuals | 0.04111 |
| Declared 50%-shrunk residual model | **0.03218** |
| Unshrunk sensitivity case | 0.02793 |

The default's diagnostic error falls in every block. The unshrunk sensitivity
looks better here, but it does not replace the declared default after inspecting
test results. These point estimates do not establish true causal dependencies,
cross-block coherence or Swedish associations. Shared response style and
language differences may contribute to residual correlations.

## Integrity and implementation

The [runner](fit_item_tendency.py) freezes code, plan, source hashes and
participant split before fitting. Source response rows and IDs are not supplied
to an LLM. Frozen fitted outputs include thresholds, slopes, residual matrices,
training centering/scaling and convergence diagnostics. Held-out per-person
losses are saved for independent aggregation. The original source files and
twenty delivered personas are unchanged.
The [reconstruction verifier](verify_item_tendency.py) re-reads the frozen source,
confirms split disjointness and target exclusion, and exactly reproduces all100
held-out item loss vectors and their aggregate from the saved parameters. This
is reproducibility evidence, not an independent validity study.

The model is implemented in [item_tendency.py](item_tendency.py), using an
isolated research environment; production dependencies are unchanged. During
pre-fit tests, NumPy's matrix multiplication on this host emitted numerical
warnings. The small operations now use explicit `einsum` calculations, and
nonfinite simulated latent values are rejected. The corrected tests passed
before the frozen fit. This was an implementation correction, not a test-set
parameter adjustment. No model was refitted after viewing held-out results.

## What must happen before biography testing

1. **Declare and exercise the bridge.** The current persona scores model
   standardized full-scale aspects. This prototype's predictors are standardized
   eight-item means. Identity, attenuation and measurement-error assumptions
   need explicit sensitivity checks; the held-out gain does not validate them.
   Preserve the original ten scores and unrelated draws exactly.
2. **Implement a reversible research adapter.** Draw one of the five blocks,
   then correlated responses using its frozen model. Store original wording,
   reverse key, keyed and raw response meanings, model hash and random scope.
   Use a varied subset for narrative attention, with no mandatory negative
   tendency, virtue, action or scene. No adult-model extrapolation below18.
3. **Test full portraits.** Use the actual Gemma writer and the preferred Swedish
   guide, with fixed demographics and life facts. Read all eleven fields against
   the complete input, the positive authored material and the user-preferred
   portraits. The comparison must distinguish coherent individual behavior
   from psychological labels or the same story with a different adjective.
4. **Continue Swedish evidence work.** A verified
   [Swedish BFI-2 archive](https://www.psycharchives.org/en/item/743e1be2-39c7-4b0b-85c5-ee2b342f08ab)
   contains three studies with different instrument versions and scientific-use
   licensing. Its data and license need separate review; it is not BFAS and has
   not entered this fit. The scoped searches did not establish representative
   Swedish item-level BFAS norms. Maintain that uncertainty explicitly.

The four mission requirements remain simultaneous. Numerical conditional
variation is a useful mechanism to test, not a substitute for rich, coherent,
distinctive Swedish people and supported population distributions.
