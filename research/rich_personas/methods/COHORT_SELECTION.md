# Candidate cohort selection, implementation checkpoint

`src/rich_selection.py`, version `rich-candidate-selection-0.1`, performs no
inference. It chooses one complete original or edited component record per person.
It never changes IDs, invents a replacement person, reweights observations, or
silently changes a target to obtain a feasible answer.

## Callable interface

```python
from rich_selection import build_candidate_bank, build_controls, select_candidates

bank = build_candidate_bank(sampled, candidates_by_id)
controls = build_controls(bank, [
    {"id": "orientation_heterosexual", "component_id": "sexual_orientation_self_description",
     "value": "heterosexual", "target": {"kind": "expected_marginal"}},
], registry)
result = select_candidates(bank, controls, policy=None)
```

`sampled` is the existing `sampled.json` list. `candidates_by_id` maps every sampled
ID to its existing `stages/<id>/candidates.json` object. Extra/missing IDs, changed
source metadata and broken edit origin are input errors. Actual
`component_constraints` are the only hard feasibility rules. The editor's
`incoherent` classification does not exclude an otherwise valid original.

Save the bank, compiled controls and result beside the run manifest. They contain
their own hashes and reference hashes; manifest the module and constraint code as
well. Candidate selection must occur **before** life construction and prose.
Use `result['selection']` in its original ID order. A usable result requires
`control_feasible`, `all_requested_controls_available`, no unresolved IDs and,
when claiming tested alignment, `alignment_tested`. A diagnostic infeasible result
still contains every ID but must not silently become an accepted cohort. Obtain
additional candidates or explicitly change the experiment and retain its history.

## Explicit controls and uncertainty

Controls are never automatically created for every source or topic. Each declares
one component/state, optional fixed `scope_ids` / `base_equals`, and a target:

- `preserve_original`: exact original count. This is a **tiny-cohort editor-drift
  experiment**, not proof that the original sample represents Swedish prevalence.
- `expected_marginal`: sums the eligible assignments' explicit supported marginal
  probabilities. By default the count band is the expected count plus/minus two
  conditional sampling standard deviations, rounded outward. This is a declared
  engineering tolerance, not a source confidence interval or simultaneous coverage
  guarantee. `sampling_sd`, `min_count_slack` and `integer_policy` are configurable.
- `count_band` or `rate_band`: caller-supplied bounds with source IDs, description,
  matching unit and reference period. The adapter checks provenance structure,
  not whether a caller's interpretation matches the publication.

Missing measurement uncertainty is explicitly unknown. A complete supplied
`measurement_probability_intervals` map can widen the expected-mean envelope;
its own `measurement_provenance` is required. Partial maps are saved but not
silently combined with zero-width intervals for missing people. Sampling tolerance
and measurement uncertainty are separate output records.

Default supported targets use `target_probabilities` or an exact source-cell
`state_counts / denominator`. Latent resource or other model-conditioned proposal
probabilities are not relabelled observed joint evidence. An explicit
`probability_basis='realized_proposal'` experiment may target them, with that origin
retained. Nested independent-parent probability products are not accepted as an
observed joint control. Household/object measurements are excluded visibly from
person-count controls. These need a separate unit-aware design.

Strict integer bounds may be infeasible in a small cohort. For example, exactly
12.5% of four people is impossible. `strict` keeps that impossibility visible;
`outward` explicitly reports the widening caused by integer rounding.

## Preference and search

The default declared preference awards 1 per person with a proposed edit and
subtracts 0.1 per changed component. This is an engineering preference for useful
minimal changes, **not** a calibrated likelihood or an independent demonstration
that the edit improves the person. Classification bonuses default to zero.
Policy values are configurable and saved. Equal utility retains the original.
The original is always a candidate; active edits can survive when supported
controls permit them, including compensating changes across people.

Small banks use exact enumeration (default at most 65,536 complete selections).
Larger banks use deterministic bounded beam search. The report records discarded
prefixes and whether a branching budget forced greedy completion. A bounded search
that misses a feasible answer reports that fact, not proven joint infeasibility.
The implementation is intended for development cohorts; its in-memory candidate
records and copied choice prefixes have not been benchmarked for a 100,000-person
release. A larger optimization backend can retain this control/report contract.

Reports retain unweighted before/editor/selected counts, every person's acceptance
or rejection reason, single-person counterfactual control violations, source and
target provenance, declared unusual combinations, and low-count original states
that disappeared. Low-count means rare **in this observed cohort**, not empirically
rare in Sweden. Rare states are not silently hard-protected by a new quota; an
explicit control can protect a particular count, and all other erasures remain
visible. No fixed hardship or emotional cap is introduced.

## Offline validation

Fourteen focused tests pass: active compensating edits; minimal edits; rare-state
retention and visible erasure; fallible `incoherent` judgments; actual logical
constraints; exact joint infeasibility; integer rounding; supported versus latent
proposal probabilities; partial measurement uncertainty; excluded units; bounded
search misses; deterministic budget completion; changed hashes; fixed eligibility
and source tracing.

The adapter also loaded all four actual `dev03_smoke` candidate records and
compiled a supported orientation control with source tracing, using all 16
original/edited combinations. All four real editor proposals contained no component
changes, so this compatibility check does not demonstrate useful active editing.
The synthetic offline tests demonstrate that selection can retain active changes;
live editorial benefit and fresh population validation remain open.

Matching these controls does not certify Sweden's unmeasured joint distribution,
the writer's downstream additions, or biography quality. The most recent action-
bias concern also means that a proposed edit's declared utility needs separate
validation; selection feasibility is not a revision-quality judge.
