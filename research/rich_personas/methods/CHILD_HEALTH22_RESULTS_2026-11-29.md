# Child-health integration and six new portraits

29 November 2026. Production development recipe 0.22, distinct from the rejected
writer-only meaning22 prompt. The preferred Gemma v1 writer remains unchanged.

The [declared plan](CHILD_HEALTH22_PLAN_2026-11-29.md) was followed: first six
people aged 11/13/15 in pool order, from 300 draws at seed 2026112932. Indices
0,17, 61, 63, 81,91; none overlaps 65 previously completed canonical IDs. One lower
health rating and five positive ratings arose naturally; no case was replaced.
This is a new age-targeted development sample, not broad release confirmation.

## What changed

`rich_child_health.py` adds one component from six Swedish HBSC 2021/22 cells.
Published good/very-good percentages are 96/92/93 for boys 11/13/15 and 96/84/85 for
girls. Their rounded complements form the fairly-poor/poor group. Both groups
are substantive self-assessments, with no assigned exact subcategory, diagnosis
or absence of illness. Other ages and unavailable/conflicting category mappings
remain unavailable. Historical school-to-register and survey-category transport
is explicitly `model_prior_assignment`; the source rates retain their empirical
provenance. Source wave, current self-report and 2025 target population are separate.

A dedicated RNG preserves previous sampling exactly. The real pipeline, compact
measurement context, optional narrative priority, export/archive guards and HTML
pipeline explanation include the new component. The original candidate evidence
is preserved. A frozen 30-person preintegration comparison verifies that all prior
records, assignments and receipts are unchanged after removing only the child
additions. Registry additions are limited to the new module and bound evidence.
No extra model stage, writer prompt change or compulsory health narrative was added.

The [coverage refresh](../COVERAGE_STATUS.md) now reports 248 items, 132 families,
110 active, 10 numeric inactive, 14 partially unresolved and 67 source records.
It also corrects the inventory's omission of already-integrated person-level
housing. All 246 prior item records are preserved; these counts do not establish
coverage of every age or consequential life situation.

## Actual execution

- Six of six complete; 66 text fields and 12 lists; median 540 words across text fields.
- 20 fresh model responses: 6 classifier, 8 life (including 2 schema retries), 6 writer.
- 186,363 input plus 24,126 output = 210,489 tokens. All responses ended normally.
- No prior response replay, terminal failure, unknown dispatch, component edit or new model-judge call.
- Both canonical and hub-compatible development exports preserve all texts and lists exactly; no dropped records. Children have no work profile, as expected.
- 660 rich software tests pass. The execution audit passes 611 checks; all 75 frozen production sources and source inputs are checked by the saved loader/audit.

See the [execution audit](../../../artifacts/rich/gemma_child_health22_check/execution_verification.json),
[full HTML report](../../../artifacts/rich/gemma_child_health22_check/report.html),
and [reading audit](../../../artifacts/rich/gemma_child_health22_check/editorial_review_audit.json).
All 66 fields and 12 lists were read as complete portraits before source comparison.
Six individual Codex readings plus a cross-portrait reading contain 29 findings
and 114 verified references. These are editorial judgments with traceable evidence,
not independent human scores or a new automated model assessment.

## What the portraits show

Personal actions survive: Wilma's brother intrudes when friends visit; Astrid
sketches garden plants and gets mathematics help from her father; Alexander and
his brother compete for the computer while cats obstruct the hall; Elias teaches
Maja to use the compass. Astrid's art/garden/family connections are especially
useful. Compatible invention and warmth should remain possible.

The whole portraits are nevertheless uneven. Wilma's unnamed sport repeats as
ambition and discipline across several fields; this is already vague in the life
material. Elsa often reads as a maturity and leadership assessment. Four school/
work fields start `Vardagarna präglas`, and one uses `Vardagen präglas`. Food fields
mostly repeat family routines rather than distinguishing preferences or actions.
More words and populated fields have not recovered the preferred sample's quality.
Local errors include `en konsertbesök` and `öppnK himmel`; generated text is preserved.

Health wording often shifts general self-assessment toward physical fitness.
Wilma's tiredness and other children's strength/energy are compatible fictional
elaborations, not measured symptoms or proven causal effects. No specific diagnosis
or explicit blanket absence of all illness was demonstrated in this reading.
Wilma's source group is less precisely rendered as `inte särskilt bra`. All five
positive cases receive a positive health section although only one such anchor
was prioritized. Priority randomness therefore does not establish mention-rate
variation in this sample. Do not turn these findings into a ban on ordinary
fiction, a mandatory medical formula, or a demand for adversity in every child.

## Decision and next work

Retain the bounded data adapter and unchanged preferred v1 guide. Do not claim
consistent prose quality, population calibration, empirical joint validity or
release acceptance. Different people and inputs prevent attributing these prose
weaknesses causally to the health addition. The earlier preferred sample remains
the reference; this is not a replacement writing recipe.

The [acceptance-gap review](ACCEPTANCE_GAPS_2026-11-29.md) and POR retain the larger
work: nonemployee activity/income and family distributions, ordinary childhood
and language coverage, conditional/source sensitivity, a fresh broad cohort and
separate challenge cases. Upstream specificity and formulaic realization remain
central. The next evaluation must read whole people and preserve every outcome,
not optimize a few familiar portraits or use technical checks as quality scores.
No overall requirement is closed by this checkpoint; the goal remains active.
