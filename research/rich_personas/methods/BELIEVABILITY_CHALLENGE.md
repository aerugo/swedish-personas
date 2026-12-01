# Frozen cheap-classifier challenge v2

Authored 2026-11-28 before running inference on this fixture. The chosen production
policy remains one short five-level classification, with only score 1 permitting
the editor. This fixture requests no extra inference stage and no automatic rewrite.

File: tests/fixtures/rich_believability_challenge_v2.json. It is directly compatible
with evaluate_rich_believability.py: each case supplies id, description and
expected_revision. Additional category/reason fields document the authored labels;
the evaluator passes only description to the classifier.

Twenty cases: ten expected no-revision routes, six expected revision routes and
four deliberately unlabelled exploratory cases. No exact score from 2 through 5 is
specified. Low-density social life, contentment, incomplete information and unusual
but coherent biographies should not be forced into revision.

The positive screening case explicitly separates an alcohol risk-screen result
from a diagnosis of ongoing dependence and preserves the past-year window. The
past-dependence case distinguishes medical history from present abstinence. Neither
uses religious identity, a name or a neighbourhood as grounds for a low rating.
The challenge does not add theological rules or estimate any religious group's
prevalence. Other no-revision cases check person versus household child counts,
legal civil status versus cohabitation, orientation versus current partner, and
subjective financial ease versus one specific unaffordable expense.

The six required revision routes use explicit arithmetic or temporal contradictions:
incompatible birth year/age, a future event already completed, simultaneous physical
shifts, a closed cash budget, an exact household count and mutually exclusive
continuous residence histories. These are intentionally clearer than most realistic
ambiguities. They test detection of undeniable contradictions, not general skill at
judging subtle unlikely combinations.

Four incomplete or ambiguous accounts have expected_revision null. Financing,
care logistics, a potentially repeated migration and incompatible-looking housing
labels need context that the fixture does not supply. Do not retroactively choose
their expected route after observing a model score. Report these separately from
the sixteen labelled route controls.

This is a broader authored challenge, not a representative Swedish sample, clinical
instrument, independent human-labelled benchmark or proof of calibrated scores.
The fixture was constructed after seeing the original ten-case prompt-anchor
diagnostic, so it is a new held-out set for the present test, not blind to the
method's design. A high match rate on these cases does not establish a population
error rate, justify every score-1 edit or validate the resulting rich portraits.

Report unnecessary revision triggers, missed required triggers, the four exploratory
scores, failures and token usage. Keep the fixture hash and expectations in the run
manifest before the first request. No inference was run while authoring this file.

## Subsequent measured checkpoint

Root subsequently ran this unchanged fixture using the existing evaluator. The
result is recorded in `artifacts/rich/believability_challenge_v2/summary.json`:
20 completed requests, no failures, all16 labelled routes matched, zero unnecessary
revision triggers among the ten keep controls and zero misses among the six required
revision controls. The four unlabelled cases scored2 (financing),5 (care logistics),
2 (move wording) and4 (housing descriptions); they remain unlabelled and are not
counted as correct predictions. The model was `nvidia/google/gemma-4-31b-it`.
Usage was13,065 prompt tokens and150 completion tokens across20 requests.

The frozen authored fixture byte SHA-256 is
`3b5ee12ba2012a6a8eeef2a28a96f43e64cecdb301e2530a66b33b92be882d6c`.
The evaluator manifest separately records the canonical cases-list hash
`026b1d9ec426722d236d3cd25700be20ae27ee3a04317920f29bd19d8017e75a`;
these hash different serialized objects and are not expected to be identical.
No expectations were changed after measurement. This result supports the narrow
routing behaviour on the authored examples; it does not validate later generated
life details, narrative richness or population joint distributions.
