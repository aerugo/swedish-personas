# Linked-history edit transaction: implemented and numerically exercised

2026-11-29. The [declared transaction](RECONDITION_TRANSACTION_PLAN_2026-11-29.md)
is implemented in [rich_personality_recondition.py](../../../src/rich_personality_recondition.py).
Seven focused tests pass. The real sampler supplies 128 development records;
46 are within the linked research scope. **All 103 constructed transactions
pass reconstruction and invariance checks.** No inference runs, biography
changes, production activation or claim of improved prose follows.

The [saved audit](../../../artifacts/rich/recondition_transaction128_v1/summary.json)
and [transaction index](../../../artifacts/rich/recondition_transaction128_v1/transactions.json)
retain originals, decisions, proposals, before/after draws and source/code hashes.
The classifier scores and edits in this exercise are deliberately constructed
test inputs, not judgments returned by Gemma or evidence of implausibility.

## What the implementation does

Only integer classifier score 1 can authorize a nonempty edit, and an editor's
ordinary/unusual-credible classification cannot authorize one. Each actual
change needs an explicit model-judgment reason. The current scope is the parent
lagföring history and its nested fraud subset. There is no automatic edit,
seed search, most-typical replacement or repeated review loop.

The transaction verifies the original linked state, validates the proposal,
reconditions the five domains and regenerates all ten aspects using the same
model and seed. It returns a separate atomic research object. Untouched
assignments remain exact, including their provenance. A same-value request is
an effective no-op: it does not invent an edited origin or invalidate material.
An incompatible subset proposal fails; code does not silently amend a second
fact to make it work.

Actual edited assignments retain `model_plausibility_edit`, their original
assigned value and the proposed reason. The numerical conditioning calculation
separately retains the unchanged source marginals, definitions and transport
assumptions. Its outcome values are explicitly marked as conditioning inputs;
old random draws and outcome-dependent sampling probabilities are excluded.
The edited-provenance personality bundle and source-model calculation must
produce identical scores. Neither turns the model's judgment into a sourced
population fact.

Every effective linked-history change invalidates reuse of temperament, work,
life material, narrative selection, prose and assessment. This is a declared
invalidation result, **not yet an enforced generator/export integration**.
Existing recipes still lock linked history anchors. The research object cannot
be passed off as a completed profile with old material attached.

## Numerical exercise and limits

| Exercise | Cases | Result |
| --- | ---: | --- |
| No action for unusual-credible records | 46 | Entire assignment set preserved exactly |
| Flip parent history, explicitly remove subset if needed | 46 | Valid reconstruction in all; latent and aspect scores change in 27 and remain unchanged in 19 |
| Change only subset under a positive parent | 11 | All five domains and ten aspects remain exact; no invented separate fraud effect |
| Outside linked scope | 82 | Recorded explicitly, with no imputed state or replacement participant |

The 82 excluded cases comprise 49 outside the 20–64 research age scope, fourteen
without a history bundle, eleven not current employees, seven ambiguous coarse
occupation mappings and one unknown/nonunique education mapping. This small
eligible subset is not a representative Swedish validation sample.

The unchanged numeric profiles in nineteen parent-flip cases are permissible:
the same first proposal can be accepted under both histories. The algorithm
does not force a visible personality change to dramatize the intervention.

**Reconditioning is not population recalibration.** Deliberately reversing every
parent outcome moves the positive rate from 11/46 (23.9%) to 35/46 (76.1%).
Mean conscientiousness changes by −1.935 T points and agreeableness by −2.326
in this stress exercise. These are finite-sample changes under constructed edits,
not estimated empirical effects. Correlated residuals and newly accepted draws
can move domains besides the domain in the imported coefficient. Changing all
eleven eligible subset outcomes moves that subgroup from zero to eleven
positive subset histories, even though personality scores stay exact.

An actual model-edit policy must therefore be evaluated for prevalence,
associations, tails and edit rates before acceptance. Internally consistent
records alone cannot certify it. Rare plausible combinations must not be erased
merely to improve model approval scores or simplify the prose.

## Verification and next integration

Tests cover score/classification gates, model-edit provenance, exact no-op
preservation, independent reconstruction, wrong subsets, out-of-scope inputs,
unrelated assignments, stale original states and rehashed tampering. All audit
transactions serialize and reconstruct exactly; original rows and global RNG
state stay unchanged. Source definitions and all fifteen scores remain available.
The audit freezes 105 source-code files plus its runner and protocol.

Reproduce with Python 3.9 in the repository environment:

```sh
PYTHONPATH=src:tests .venv/bin/python -m unittest test_rich_personality_recondition -q
.venv/bin/python research/rich_personas/personality/recondition_transaction_audit.py
```

Next add an explicit generation/export contract before unlocking linked edits.
It must bind the actual classifier/editor receipts, carry both source and edited
provenance, reject stale downstream material and preserve no-action replay.
Then exercise both an edit and a legitimate keep decision through the real
generator and export. Measure drift under the actual policy separately from
these stress interventions. Rich eleven-field portraits and fresh acceptance
remain independent requirements. No new inference expense was incurred here.
