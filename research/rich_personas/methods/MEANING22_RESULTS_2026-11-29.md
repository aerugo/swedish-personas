# Keeping the content of a chosen detail: result

2026-11-29. Writer-only development screen; **not production recipe 0.22**.

**Decision: do not promote or continue this prompt variant. Preserve the user's preferred Gemma v1 guide.** All three complete comparisons show local strengths, but none earns a clear whole-portrait improvement. The [predeclared requirement](MEANING22_EXPERIMENT_2026-11-29.md) of useful gains in at least two portraits without material richness loss is not met. These are Codex editorial judgments of three historical/new pairs, not population estimates or a causal test of a repeatable model effect.

The user specifically values the **prose and personal detail** in [Gemma v1_8k](../../../artifacts/rich/gemma_styleguide_v1_8k/report.html). That remains the reference: developed sentences, relationships, practical actions, compatible invention and warmth. More facts, more words or mechanically correct fields cannot compensate for weaker characterization. Occasional imagery is not itself a defect.

## Complete portraits

The [paired HTML report](../../../artifacts/rich/gemma_meaning22_screen/report.html) contains all eleven fields and both lists for each new portrait and its exact historical baseline. Generated text is unchanged. Each reader read the complete new portrait first, its baseline second, then the underlying material and reference portraits.

| Person | Useful local result | Whole-portrait judgment |
|---|---|---|
| Max, 26 | Boat non-use now refers to Max himself rather than the whole household. The education wording no longer explicitly claims a civilingenjör qualification completed in under three years. Concrete technical work remains. | No clear gain; weak preference for the baseline. Luna still lies on the keyboard, but the connection to writing installation guides and the resulting pause disappears. Leo remains an abstract statement of importance. Prioritized youth volunteering is still absent. Health wording adds unsupported certainty. |
| Elias, 11 | The protection context of the family's arrival now survives. Homework friction, forgotten glasses and building with Omar remain. | Mixed, without a clear whole-portrait gain. The father's gesture of buying korv and Layla explaining difficult words recede. New silent-strength and reassurance language adds little individuality. The unsupported general-health assurance remains, and local Swedish errors change rather than disappear. |
| Olof, 23 | Factory actions, the worn sofa, monthly games with Linn and friends, faith and volunteering survive. The blanket assurance of no addiction problems disappears. | Modest loss of social detail and opening voice. Political discussion becomes only the list item “politik”; a balance/stability summary replaces the concrete opening. The unchanged upstream relationship interpretation remains unresolved, while both finished versions avoid explicitly claiming romance. |

Sixteen findings have **113 verified references: 83 quotations and 30 values**. All 33 new fields, six new lists and their historical equivalents were read. The [reference audit](../../../artifacts/rich/gemma_meaning22_screen/editorial_review_audit.json) verifies exact evidence and declared coverage; it does not prove that an editorial judgment is correct. Omissions are not automatically violations: common material may disappear, and weak fictional actions may be replaced. The concern is the resulting portrait, not compulsory preservation of every gesture.

## What actually changed

The full system prompt is the preferred v1 guide with one two-sentence passage replaced. The replacement allows omission and compatible reinvention, but asks the writer to retain participants and the substance of actions it uses rather than substituting an interest label or personality judgment. It adds 338 characters. The [prompt provenance](writer_meaning22_sv.provenance.json) records the exact old/new text and hashes.

All three accepted recipe 0.21 writer requests were reconstructed exactly before dispatch. The user-message bytes, base records, sampled components, shared life, work profiles, narrative selection, opening choice and relationship context are unchanged. Only the system passage differs. Earlier prompts had related instructions; this screen tests their isolated substitution in v1, not a wholly new principle.

- Model: `nvidia/google/gemma-4-31b-it`, existing NVIDIA endpoint, temperature 0.7, output limit 8192, two workers.
- Three planned people, three completed responses, **33 fields and six lists**, all ending with `stop`; no retries or replacement people.
- New usage: **52,651 input + 4,339 output = 56,990 tokens**. Historical responses and their costs are excluded.
- No new classifier, life, work, editor, judge, comparison or repair calls. All upstream records are reused.
- Four focused offline runner tests passed. The 74 production source hashes remain identical to recipe 0.21, whose 644-test result is prior evidence, not a newly rerun suite.
- Lengths are 742, 708 and 676 words versus 702, 734 and 664 historically. These are descriptive counts, not quality scores.

The first process launch timed out during input validation before a stages directory or dispatch existed. The subsequent launch produced the three preserved receipts. No uncertain request was repeated. The [execution audit](../../../artifacts/rich/gemma_meaning22_screen/execution_audit.json) and raw receipts record the actual run. This is an inspectable writer-only artifact, not a new full production export.

## Consequence for the plan

Reject this particular permission change. Do not turn the mixed result into a stricter checklist, force every relationship into a scene, or add a routine evaluator/rewrite loop. Preserve the original v1 writer and the failed comparison as evidence. The broader goal remains open: consistent rich Swedish and grounded distributions have not been established.

The next source-grounding work has a concrete evidence gap: current active health assignments do not cover children under 16, yet child prose sometimes declares general good health. A separate [six-cell candidate](../health_crime/child_health_candidate_2026-11-29.json) records Swedish school-survey self-rated health for ages 11, 13 and 15, with its [source review](../health_crime/child_health_followup_2026-11-29.md). It remains **inactive** and was not used in these biographies. Historical period, school sampling, rounded percentages, missing item denominators and age/sex crosswalk assumptions are explicit; ages 12, 14 and under 11 remain unfilled. Self-rated health cannot establish absence of illness.

Evaluate that bounded evidence and the source-to-fiction boundary before activation. Do not silently fill the age gaps or retrospectively use a newly found rate to justify an already generated claim. This is a parallel grounding task, not a substitute for the user's prose requirement. Any later writing experiment needs a distinct, supported hypothesis and complete-portrait assessment against the preferred v1 output; repeating this instruction with stronger wording is not justified by this result.
