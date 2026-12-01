# Joint state preserved and replayed without resampling people

2026-11-29. J4 now has a versioned [repository interface](../../../src/rich_personality_joint_state.py)
for exact unrounded domain state, with both fixed-history and new-history routes.
The [predeclared audit](JOINT_STATE_PLAN_2026-11-29.md) passes under the original
cohort's runtime. This is numerical and persistence progress, not evidence of
better Swedish prose or validated Swedish history/personality coefficients.

## Delivered behaviour

`JointHistoryState.fixed` retains a supplied history and recovers the existing
conditional personality draw. `new` accepts only an unassigned, versioned source
specification and samples outcomes from the same calibrated joint. The
specification excludes sampled values, uniforms and probabilities conditional
on an old parent outcome. It preserves source cells, observation windows,
population/denominator, measurement notes, model-prior labels and target rates.

Each state records all five **unrounded** domains with their named scale/order,
displayed T scores, all ten aspect scores, model/parameter/calibration hashes,
source definition, fixed/new status, nested-subset rule, seed, random-stream
identifiers, implementation hashes and Python runtime. Later probability checks
use the unrounded domains. A fixed outcome is already known; its stored model
likelihood does not authorize redrawing it.

`restore` requires external base/seed and either the original fixed history or
unassigned specification. It reconstructs the whole draw, rejecting changed
values, aspects, source windows, models, route or anchors even if a checksum has
been recomputed. The checksum alone is not treated as evidence of correctness.

The existing aspect adapter conditions on rounded domain scores. This bridge is
explicitly retained, not silently changed to unrounded conditioning. No new
aspect/outcome coefficient is introduced. The interface covers the existing
eligible employee/history scope; an occupation-zero fallback needs a separate
latent-state contract. History-zero strength within the supported occupation
model is covered and reproduces the unchanged scores and aspects.

## Executed checks

| Check | Result |
| --- | ---: |
| Focused state/history/integration/occupation/aspect tests | 29 passed, Python 3.9 |
| Eligible archived people, unchanged prefix | 512 |
| Relationship scenarios / routes | 4 / 2 |
| Exact archived draw comparisons | 4,096 passed |
| Exact JSON serialization/reconstruction checks | 4,096 passed |
| States containing a clipped domain | 38; repeated scenarios/routes, not 38 unique people |
| Full saved specimens read back and reconstructed | 32 |
| Actual freshly sampled generation rows checked | 64, with 22 recoverable linked states and 42 existing fallbacks |
| Fixed source/base/history changes | 0 |
| Inference calls | 0 |

The replay compares each unrounded domain vector, displayed score vector,
parent/subset outcome, conditional likelihood and proposal count against the
previous cohort. All ten aspect values round-trip. The largest error from
substituting public scores in this **512-person prefix** would be 0.209 percentage
points; it is not the earlier full-cohort maximum of 2.637 points.

[Audit results](../../../artifacts/rich/joint_state_v1_py313/results.json) ·
[manifest and hashes](../../../artifacts/rich/joint_state_v1_py313/manifest.json) ·
[per-state checks](../../../artifacts/rich/joint_state_v1_py313/checks.jsonl) ·
[full specimens](../../../artifacts/rich/joint_state_v1_py313/specimens.json).

The first run under Python 3.9 stopped **before cohort comparison** because the
recomputed calibration hash differed from the old Python 3.13 audit. Other
receipt fields and frozen source/code hashes matched. That
[failed attempt](../../../artifacts/rich/joint_state_v1/manifest.json) is retained.
The exact comparison was rerun in a new directory using the original Python
3.13 runtime. The state binds runtime identity; cross-version bitwise equality
is not promised. A development test also exposed the generation layer's extra
aspect provenance; the adapter now rebuilds and checks that enrichment exactly.
No fresh full repository-suite pass is claimed.

## Existing complete biographies recovered

The [recovery command](recover_joint_state_run.py) verifies original manifests,
source/code snapshots, registry, sampled records and completed profiles. It
reconstructs states into a separate directory without changing the old run.
On `history29_pilot3`, Emma Petersson and Johan Andersson recover their linked
state. Martin Eriksson retains his original `baseline_fallback`; no unsupported
history/personality state is imputed. The
[recovery receipt](../../../artifacts/rich/history29_joint_state_recovery/receipt.json)
and [states](../../../artifacts/rich/history29_joint_state_recovery/states.jsonl)
bind each record to its original profile and sampled-row hashes. All three
biographies and their eleven fields remain byte-for-byte unchanged.

```sh
PYTHONPATH=src .venv/bin/python research/rich_personas/personality/recover_joint_state_run.py \
  --run artifacts/rich/history29_pilot3 \
  --output artifacts/rich/history29_joint_state_recovery
```

The command intentionally refuses an existing output directory. Use a new
directory to reproduce it; the recorded output above already exists.

## Consequence for the plan

The state/reconstruction contract is implemented and tested. It is an explicit
research API and recovery artifact; automatic persistence in a future recipe,
export integration and forward production routing remain separate work. A
later integration must preserve original recipe compatibility and require the
state's runtime/model identity or an explicit migration. Additional outcomes
still require compatible evidence and joint assumptions; this state is not a
generic permission to concatenate unrelated regression effects.

Return the immediate writing work to source meaning and semantic coverage:
the staged-writing failure remains unresolved. Audit which exact source
constraints the writer needs while preserving fictional material, selection,
all ten aspects and silent negative constraints. Do not strengthen relationships
to make personalities more conspicuous or claim that a shorter prompt by itself
improves prose. Production and whole-portrait acceptance remain open.

## Subsequent delivery: opt-in generation/export persistence

The [persistence integration](JOINT_STATE_PERSISTENCE_RESULTS_2026-11-29.md)
now closes the automatic fixed-history persistence step for recipes 0.29 and
0.30 through an explicit flag. It passes 79 focused tests and four exact-response
generation/export replays. All 44 text fields and eight lists remain unchanged,
and the delivered archives reconstruct their states. This extends the research
contract above; forward production routing and the remaining acceptance
conditions are still open.
