# Adjacent statistical rules: executed result

**Later review correction:** the original reading's claim that Fredrik's weight
was unassigned is withdrawn. His base record contains self-reported BMI 30 or
higher. See the [source-bound correction](REVIEW_CORRECTION_FREDRIK_BMI_2026-11-29.md).
The original review is retained as historical evidence; this correction supersedes
that specific finding and does not change the overall result below.

**Decision: retain as an experimental input option; do not adopt it as a prose improvement.** The user's preferred Gemma v1 portraits remain the benchmark for rich prose and meaningful detail. Warmth, comfortable lives and compatible fictional actions remain welcome. Generic praise is a problem when it replaces the particular person.

The [complete paired report](../../../artifacts/rich/gemma_adjacent_statistics_v1_same8/report.html) preserves all eight new biographies, their historical counterparts, all eleven fields and both lists. The [frozen plan](ADJACENT_STATISTICS_EXPERIMENT_2026-11-29.md) records the intervention before inference. These are reused development people and historical controls, not a fresh population evaluation or a controlled estimate of the method's effect.

## What ran

The actual production writer now supports the opt-in `--writer-brief adjacent` under recipe 0.15. It places existing interpretation rules beside contiguous groups of statistical observations. It keeps every value, definition, period, uncertainty, silent constraint and unknown-format fallback. It changes no life note, relationship, work assignment, chosen detail or writing instruction.

Eight NVIDIA inference responses used `nvidia/google/gemma-4-31b-it`, the exact v1 system prompt, temperature 0.7 and an 8192-token output allowance. Every response completed normally on its single attempt. There were no new upstream calls, model judges or quality-repair calls. Martin's preflight response is one of those eight, not an additional candidate.

The [independent actual-request audit](../../../artifacts/rich/gemma_adjacent_statistics_v1_same8/input_receipt_usage_audit.json) passes 574 checks and binds 224 files. It accounts for 642 observations, 21 full-assignment fallbacks and 180 unchanged draft details. All non-frame payload sections and fixed life/work/selection records match. The smallest observed context headroom, after reserving 8192 output tokens, is Martin's 1496 tokens. No transport errors are recorded. New usage is 139,626 input plus 10,976 output tokens: **150,602 total**. Historical inference is excluded.

Serialized user input grows from 422,013 to 423,827 characters, while provider-reported prompt tokens fall from the historical 140,712 to 139,626. Eight complete profiles contain 512–789 whitespace-counted words, median 719.5. Neither size measure, length nor completion establishes portrait quality.

## What the complete reading found

The two Codex reading records cover every field and list, with 45 findings. They are development readings, not human literary review or an added automatic assessment stage in the generation pipeline. Exact quotes, paths and hashes are in [first four](../../../artifacts/rich/gemma_adjacent_statistics_v1_same8/reading_first4.json) and [last four](../../../artifacts/rich/gemma_adjacent_statistics_v1_same8/reading_last4.json). A separate mechanical check verifies 45 bindings and 214 references, including 166 quoted excerpts and 42 exact values. [Browser QA](../../../artifacts/rich/gemma_adjacent_statistics_v1_same8/visual_qa/qa.json) passes 503 checks covering source bindings, exact displayed text/lists, links, controls and desktop/mobile layout. Six screenshots were inspected; presentation checks do not establish literary quality.

- Martin retains concrete care-work actions, but loses his evening reading with Leo. General descriptions of dependability and service replace that relationship. His work skills also become inflated claims about expertise and being able to repair most things.
- Yvonne's living-apart marriage and family contact survive. Her enacted religious practice disappears from the texts, while the health paragraph turns current tobacco nonuse into never-use. Playing a phone game becomes evidence of general technological adaptability.
- Asha retains help with boots, a Lego disagreement, painting and cooking with her mother. These are useful ordinary details. Added developmental explanation and an unsupported growth/care assessment do not make them richer.
- Christoffer gains a coherent link between an ancient monument and archive research, and his financial history becomes more visible. Anxiety still shapes many unrelated activities. The diagnosis window is broadened, and borrowing his cohabiting partner's car is not reconciled with the household-access assignment.
- Rickard's father, boat, gulls, blocks and blanket remain recognizable. New speaking and pointing are permissible everyday invention. Broad claims about development, full parental attention and health overwhelm some of that substance.
- Fredrik retains his nonresident son and practical work. His selected cooperative involvement and explicit faith disappear. The food-affordability measure is still narrowed, and the introduction becomes an extended account of his virtue.
- Erik retains Sami, their calls and board games, his migration history and technical work. The text loses explicit Christianity/church membership and still turns less-than-quarterly nature-reserve visits into quarterly visits. Mild symptoms are again treated as proof of no functional impact.
- Liam retains his mother, Buster, school and games. Much of the remaining prose interprets his abilities and stability. The food field adds an unsupported absence of dietary restrictions, while health becomes an unsupported assurance that he is healthy.

The representation is technically faithful, but the writer does not consistently preserve that meaning. Some problems already existed in the life material. This experiment deliberately leaves those conflicts unchanged, so it cannot prove that the representation caused them or repaired them.

## Production consequence and next work

The full input remains the default. The adjacent option is implemented, reconstructable and export-aware, but is not a recommended release recipe. [149 focused source checks](adjacent_statistics_source_qa.json) and [four wrapper checks](adjacent_statistics_wrapper_qa.json) cover implementation, scope, replay, export compatibility and failure preservation; they do not validate prose. The research wrapper permits one attempt per person. Production's existing attempt policy is unchanged, and this writer-only run is not a complete newly generated production population.

The next writing intervention should address the connection between life material and narrative selection, rather than treating metadata rearrangement as the main route to a better portrait. In particular, investigate why a supplied relationship action such as reading with Leo loses to abstract character assessment, and how to produce richer upstream material without repeating the earlier connected-material experiments. Specify that difference before another run. Keep the v1 guide and its creative room; do not add compulsory scenes, friction or trauma, and do not make every characteristic a mandatory paragraph.

Source contradictions need a separate mechanism that gives fixed facts priority over provisional fiction. The recurring child-health and ambition filler is also a candidate interface problem, not a demonstrated causal finding from this frame-only test. Preserve all eleven fields while distinguishing ordinary invented care or wishes from unsupported health and developmental conclusions.

Statistical breadth remains part of the mission. A separate [scouting evidence update](../everyday/SCOUTING_EVIDENCE_2026-11-29.md) identifies an explicitly approximate Swedish prior for ages 8–25. It is documented, not activated in this frozen run. Missing exact population cells limits its precision without automatically disqualifying approximate use. The fresh 48-person evaluation, conditional uncertainty and post-writing population/retention audits remain open.
