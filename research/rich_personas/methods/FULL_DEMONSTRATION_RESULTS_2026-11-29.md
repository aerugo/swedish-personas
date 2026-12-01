# Full examples and thinking prefix: executed development results

2026-11-29. This records outcomes separately from the immutable predeclared
[example experiment](FULL_DEMONSTRATION_EXPERIMENT_2026-11-29.md) and
[thinking diagnostic](GEMMA_THINKING_DIAGNOSTIC_2026-11-29.md).

## Decision

Keep the user's preferred `gemma_styleguide_v1_8k` portraits as the reference for
prose and detail. Neither new experiment demonstrates a consistent improvement.
No production writer default, source assignment, selection rule or output
allowance changes. The authored examples remain research material.

The goal is still a rich individual portrait. Relationships and actions with
continuity matter more than a count of mentioned characteristics. Warmth is
welcome; generic praise should not replace what someone does. Comfortable lives
need no added adversity, and each text field need not contain a miniature scene.

## Paired complete examples

[Report](../../../artifacts/rich/gemma_full_examples_v1_same8/report.html): eight
fixed people, a fresh v1 control and v1 plus two complete authored examples.
All sixteen responses complete with `finish_reason=stop`, one attempt each.
All archived user-message bytes, source assignments, life details, work,
selection and entrypoints remain identical. Both fresh arms use temperature 0.7
and 4096 output tokens because the examples do not fit the observed endpoint
limit with the original 8192 allowance. Production retains 8192. The two
examples add 2619 actual prompt tokens per person.

| New calls only | Prompt tokens | Completion tokens | Total |
|---|---:|---:|---:|
| Fresh v1 control, eight | 140,712 | 10,329 | 151,041 |
| With full examples, eight | 161,664 | 9,999 | 171,663 |
| Combined | 302,376 | 20,328 | 322,704 |

The longest-person preflight is included once, as that person's demonstration
response. There were no extra classifier, editor, life, work or judging calls.
Historical receipts are excluded from these totals.

The two complete readings cover all 176 text fields and 32 lists, with 48
source-bound findings. Gains include Martin reading with Leo, Yvonne's faith and
congregation, Christoffer's education, Fredrik's cooperative and Rickard's tower
falling. Asha's impatience at pancake-making is useful ordinary variation.
These are worthwhile observations, not a general prose improvement. Much of the
writing still explains activities through stability, usefulness or competence;
adult food passages remain thin. Definite language errors include “fåt luft”,
“Yvones”, “rörelse glädje” and “besökte våras”. Some originate in weak source
material, which remains unchanged by design.

Source fidelity is a separate concern: diagnosis windows, activity frequencies,
food-measure equivalence, unassigned weight and generic child-health reassurance
remain problematic. Rickard gains an unsupported steady-growth assertion.
Examples do not reconcile contradictory fictional paraphrases with the correct
measurement statements elsewhere in the input.

The independent input/contamination audit passes 388 technical checks and reads
both complete arms. No distinctive example identity, circumstance or plot
transfer was identified. The single six-word match about Erik's health reflects
his existing assignment. This bounded reading cannot establish population-wide
absence of copying or contamination.

The renderer validates reading/profile/source hashes. The delivered report
preserves all text and lists exactly; Chrome checks pass 227 assertions at 1440
and 390 pixels, with working person/field/version filters and no page errors or
horizontal overflow. All four screenshots were visually inspected. Static
verification checks 171 bound files and ten local links. These checks establish
faithful presentation, not literary acceptance.

## Separate thinking-prefix diagnostic

[Report](../../../artifacts/rich/gemma_thinking_v1_probe2/report.html): Martin and
Asha, selected before inference, retain their original full v1 requests and
8192 output allowance. Only `<|think|>` and a newline are prepended to the system
message. There are no authored examples in this diagnostic.

Both responses complete on their first attempt: 28,829 prompt and 2,422
completion tokens, 31,251 total. Both report zero reasoning tokens and no
separate reasoning-content field. **Activation is unestablished.** The documented
prefix does not demonstrate what the endpoint executed; these outputs cannot
support a verdict that verified thinking mode fails or succeeds at Swedish.
Only final output was reviewed and rendered; internal reasoning is not exposed.

The comparison uses the historical 8192-budget outputs, not the new paired
4096-budget controls. Full reading finds no demonstrated prose improvement.
Martin's concrete work opening is useful, but “mest fulländat” and “expert”
strengthen the reassuring narrator. Asha retains some actions but loses
relational development and gains an odd preschool-as-workplace framing. Her
unassigned healthy/adequately cared-for assertion persists. The report retains
both pairs without repairs or a further inference call.

## What this changes in the next work

Do not keep appending more general writing instructions or examples based only
on a plausible mechanism. The preferred v1 guide already produces useful
prose in the original two-person sample; the whole input and upstream material
need examination together. The successful original action sequences remain the
qualitative reference, without requiring their plots or a scene quota.

The next bounded implementation should change only `statistiska_ramar` in the
writer payload. This is different from the canonical-brief experiment, which
left those frames unchanged. It is also important not to claim that Swedish
source meanings are missing: `rich_context.py` version 0.3 already supplies
precise statements, including diagnosis periods, food equivalence and frequency
bounds. The genuinely new intervention is to put the applicable boundaries
beside each observation instead of making the writer resolve shared rules and
repeated metadata. Preserve IDs, values, origin, period, uncertainty and the
content/silent partition; keep full provenance in the record.

Unknown or unsupported renderers must fall back to the complete current frame.
This is material for children: Liam has 21 full-assignment fallbacks among 32
observations, about 31,600 of the frame's 37,200 characters. Adults have no such
fallbacks in these samples. Unsupported child meanings cannot safely disappear
without additional semantic review. Silent negative constraints remain available
to prevent contradictions, without becoming sentences about absent traits.
Preserve every other payload section, including all fictional material and
selection; do not repeat the v2 loss of meaningful unselected drafts.

First verify every supported state and boundary offline, unchanged non-frame
payload sections, and recovery of original assignments from archived provenance.
Education has an existing duration note outside this frame; the new intervention
must not claim to fix it directly. Only then run a bounded same-person writer
comparison with the unchanged v1 guide and original allowance. Brevity alone is
not the success criterion.

Upstream contradictions need a separate general remedy; no person-specific edits
may be smuggled into a representation comparison. Broad statistical coverage,
joint-distribution uncertainty, a fresh 48-person evaluation and post-writing
prevalence audits remain open in the plan of record. These development samples
do not close the overall goal.
