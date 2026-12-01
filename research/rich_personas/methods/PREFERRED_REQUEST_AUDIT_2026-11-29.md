# Preferred and recent writer requests: what actually differs

Fourteen archived requests were read and hashed: the two preferred Stig/Julia
outputs, six control/enriched outputs from the successful authored-material
diagnostic, and six outputs from the recent worked-example test.
The [structured audit](../../../artifacts/rich/preferred_request_audit_v1/audit.json)
binds every result to the exact original request. Nothing was regenerated or
rewritten.

All fourteen use **exactly the same system prompt**, model identifier
`nvidia/google/gemma-4-31b-it`, temperature 0.7 and 8192 output-token allowance.
Every receipt reports zero reasoning tokens. The older requests omit the explicit
thinking flag; recent ones set it false. The receipts do not support a claim
that a switch from reasoning caused the change. A shared model ID does not
establish an immutable provider model revision.

The preferred material was already a list of short notes. Stig's writer received
25 notes/456 words, Julia's 35/448. Recent writers received 29–30 notes/558–692
words. Thus short notes are not inherently incompatible with the preferred
prose, and more material has not solved the problem. The current life prompt
suggests 20–35 notes and one or two sentences each; all six recent life outputs
landed on thirty. This is a pattern to record, not proof that note count caused
the literary failure. A prior action-format change copied its alternate format
without earning whole-portrait gains.

The preferred adult request has 112 statistical rows and 19,435 input tokens;
the recent adult requests have 121–122 rows and 22,834–23,506 input tokens.
Julia has eleven rows and 7,172 input tokens. These are different people and
life stages, so the differences do not identify a context-size effect. The
positive authored-material comparison also worked in adult requests around
20,000–22,700 tokens, with the same source frames and writer.

Priority flags and field hints differ. Preferred Stig has 16 of 25 notes marked
as priorities; Julia 24 of 35. Recent inputs have 22–27 priorities among 29–30
notes and use opening candidates instead of the older field tags. These are
observations, not a reason to repeat indiscriminate thinning: the completed
[low-pressure comparison](LOW_PRESSURE_SELECTION25_RESULTS_2026-11-29.md) lost
valuable relationships and did not improve either complete portrait. The
successful authored comparison retains the newer metadata while changing only
five note texts per person; old field tags are not a necessary condition for
those gains.

The traceable loss remains substantive. Recent Emelie's hamster and monthly
games reach the writer but disappear; invented paradox/lesson framing survives.
Sofia's games similarly disappear. These failures are documented with complete
texts in the [worked-example report](MATERIAL_EXAMPLES_RESULTS_2026-11-29.md).
Generic explanation is already abundant in the life drafts, and the final
writer often amplifies it. All-source prose truth, selection and literary
quality remain distinct checks.

## Consequence for execution

This audit does **not** identify a new prompt alteration with sufficient support
for another local test. Retain the preferred guide and the established
source/fiction distinctions. Do not repeat reasoning, thinning, compression,
permission or larger-example sweeps on the same familiar people.

Return to the [acceptance-gap review's integrated development checkpoint](ACCEPTANCE_GAPS_2026-11-29.md#concrete-next-work-order):
inspect the current real-generator configuration, freeze it and a new random
development cohort, then read complete outputs and trace meaningful material
through the actual stages. This is a broader failure-discovery checkpoint, not
final acceptance; its people become development cases once inspected. Preserve
separate later confirmation and challenge samples. Current source/family/work
limitations and imported personality assumptions must remain visible. This
change of next action avoids treating another prompt change as a prerequisite
for learning whether the integrated pipeline produces believable varied people.
