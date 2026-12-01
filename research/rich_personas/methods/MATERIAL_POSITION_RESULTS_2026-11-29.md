# Story material position: six complete paired portraits

**Decision: do not promote or extend this candidate.** Moving the existing story
material to the end of the writer's input does not meet the predeclared improvement
screen. The preferred Gemma v1 prose and detail remain the reference; this result
does not justify stripping ordinary fiction or warmth from the portraits.

[Read all twelve biographies](../../../artifacts/rich/gemma_material_position_v1_six/report.html)
or the [source-bound reading](../../../artifacts/rich/gemma_material_position_v1_six/editorial_reading.json).

## Actual experiment

The [protocol](MATERIAL_POSITION_EXPERIMENT_2026-11-29.md) fixed six previously used
development people. Each received a fresh control and a fresh candidate response.
Only the top-level position of `berattelsematerial` changed: first to last.
All nested values, other input order, system guide, source meanings, selection,
work, output schema and settings were preserved. The model was
`nvidia/google/gemma-4-31b-it` at the authorized NVIDIA endpoint, temperature 0.7,
with an 8,192-token output allowance. No life, classifier, editor or API-judge
calls were added. This is a research option, not a new production default.

All twelve responses completed with `stop`, eleven text fields and both lists.
No failed cells, transport errors or retries were recorded. New usage was
233,784 input and 17,261 output tokens: **251,045 total**. Historical receipts are
excluded. The minimum context headroom, after reserving the complete output
allowance, was 972 tokens. The
[receipt audit](../../../artifacts/rich/gemma_material_position_v1_six/input_receipt_usage_audit.json)
confirms actual inputs and usage. Six runner tests passed before inference. The HTML report
passed 159 display/UI checks, including exact text and list preservation, local
links, filters and desktop/mobile overflow. The saved screenshots were visually
inspected; these checks certify presentation, not prose quality.

## Whole-portrait judgments

| Person | Preferred arm | Main reason |
|---|---|---|
| Martin | Control | Leo's bedtime reading has more space; the candidate still replaces actions with broad judgments. |
| Yvonne | Control | The candidate restores monthly religious practice but adds language errors and narrows an imprecise health category to a specific rating. |
| Asha | Tie | The candidate fixes clear language errors but uses adult bureaucratic language and loses some ordinary irritation. Both preserve many vivid details. |
| Fredrik | Tie | The candidate improves work sequence and a time boundary, but increases flattering characterization. Shared source-meaning and selection losses remain. |
| Caroline | Material last | More useful relations, knitting and work detail; it also fixes a move-date arithmetic error. Reassuring interpretation and omissions remain. |
| Matilda | Control | The candidate improves one relationship scene but adds an unsupported broad physical-health claim and an evaluative integration gloss. |

Only one candidate is preferred, against the predeclared requirement of at least
four, including a gain in the two added cases and no material Asha/source-fidelity
regression. Three controls are preferred and two comparisons have no clear winner.
All 132 text fields and 24 lists were read by Codex and its collaborating agents.
The aggregate contains 41 findings with 80 verified exact quotations and 34 source
hash bindings. These are qualitative development readings with visible arm labels,
not independent human judgments or an automated stage in the production pipeline.

One response per cell cannot separate a small position effect from stochastic
variation. The cases are neither untouched nor population-representative. The
first four and last two use different historical upstream recipes; the controlled
comparison is within each person. This supports rejecting the candidate for this
development screen, not a universal claim about input order.

## What the result changes

The next writing mechanism must address the recurring replacement of particular
actions with character praise. More length, more facts and the mere presence of a
detail do not establish a better portrait. Preserve the original v1 Stig and Julia
as positive examples, including relationships, gestures, ordinary preferences and
compatible fictional elaboration. Do not impose hardship or a topic checklist.

Source realization needs its own review: Yvonne's religious practice can return
while her health meaning deteriorates. Fredrik's positive alcohol screen is absent
from both drafts and unselected in their shared priority plan. It is a shared
selection loss, not evidence that moving material caused an omission. His assigned
BMI must not be misreported as an invented weight detail. Caroline's registered
and resident child counts require their inherited family context to be read;
different counts alone are not a contradiction.

A separate production fix removes the old inference that a positive PGSI band
means absence of a clinical diagnosis. The new labels describe the screening
class; clinical status remains unassigned. See the
[PGSI scope correction](PGSI_SCOPE_CORRECTION_2026-11-29.md). It passed 143 focused
tests, 1,838 distribution comparisons, 30 same-seed checks and 16 archived-context
comparisons. Rates and selection are unchanged. These experiment inputs remain
historical and unchanged, so no improved writing effect is claimed for that fix.

The [hosted-mode audit](GEMMA_HOSTED_MODE_CAPABILITIES_2026-11-29.md) identifies two
distinct, untested possibilities: an explicit thinking-mode switch and a writer
temperature above 0.7. Official documentation for another NVIDIA endpoint does not
prove that this hosted route implements the switch. Any next mode experiment must
first establish that the requested mechanism actually operates; do not treat a
textual thinking prefix or different wording as that evidence. A temperature trial
would be a separate bounded comparison. Neither is promoted or executed by this
checkpoint.

Fresh 48-person evaluation, post-writing rare-trait realization, broader component
dependencies and final production/work/export coherence remain open in the
[plan of record](../../../docs/RICH_PERSONAS_POR.md). A valid JSON response or a
completed experiment does not close those requirements.
