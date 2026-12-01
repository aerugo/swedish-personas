# Adjacent statistical meanings: predeclared writer comparison

Status: **specified before inference; production source checks passed; wrapper and live budget checks remain separate gates**. This document defines the fixed comparison and its checks. It does not authorize changing the fiction, statistical assignments, style guide or output allowance. The frozen run manifest binds the final cases, code and offline evidence before inference starts.

## Question and distinction from previous experiments

Does placing each statistical observation beside its applicable meaning and limits help the writer use the same material more accurately and produce a rich, believable Swedish portrait? Shorter input, fewer flagged sentences and successful JSON are insufficient outcomes. The intervention must preserve room for ordinary fictional elaboration and the full distribution of comfortable, difficult and unusual lives.

The experiment does **not** introduce missing Swedish source definitions. The current precise context already supplies them. It tests the presentation and proximity of those definitions, including any explicitly declared grouping of repeated information.

| Earlier intervention | What it actually changed | What remains distinct here |
|---|---|---|
| [Context projection v0.2](NEXT_RICHNESS_EXPERIMENT.md), followed by precise context v0.3 | Introduced reviewed Swedish statements, shared rules and full-assignment fallbacks. Later precise context retains source periods, state boundaries and education notes. | Do not repeat these as a new invention. Preserve their meaning while changing how the writer encounters applicable limits. |
| [Styleguide v2](GEMMA_STYLE_GUIDE_EXPERIMENT.md), implemented in `gemma_styleguide_compact.py` | Losslessly encoded statistical rows as positional columns; retained shared rules and references. Also removed unselected drafts from the writer, shuffled retained drafts, removed duplicate priorities and changed the guide/examples. | A frame-only comparison with every draft and priority intact was not isolated. Positional compaction alone is not a new hypothesis. A failure of that coupled experiment does not identify the cause. |
| [Canonical brief](CANONICAL_BRIEF_EXPERIMENT_2026-11-29.md) | Changed priorities and metadata around the statistical frame, and clarified material roles. The statistical frame itself remained unchanged. All eight writers completed, but full reading did not establish a prose improvement. User-message characters fell by 8.16%; statistical frames still occupied 72.56%. | Change the frame itself, not the already tested priority/reference compaction. Do not apply the canonical brief as an additional change. |
| [Full demonstrations and prefix diagnostic](FULL_DEMONSTRATION_RESULTS_2026-11-29.md) | Added two complete examples with paired fresh controls at 4,096 tokens; separately tested a prefix on two historical 8,192-token cases. Neither established the desired improvement. Prefix-mode activation remains unestablished. | No demonstrations, prefix, new style advice or reduced allowance here. Use the exact v1 system prompt and historical 8,192-token baseline. |

The prior evidence supports testing a distinct hypothesis, not assuming that less metadata causes better writing. Shared rules may currently be ignored; moving them beside observations might help, do nothing, or encourage an even more mechanical inventory. All three outcomes remain possible.

## Fixed cohort and request contract

Baseline: `artifacts/rich/gemma_notes_work_v1_replay8`. Freeze the eight complete source profiles and the successful original writer request for each person, preserving this order:

| Person | ID | Baseline prompt tokens | Statistical observations |
|---|---|---:|---:|
| Martin De Geer | `6ae817a8c3c32d8710723db306e19254` | 23,569 | 119 |
| Yvonne Grufman | `b5aff478f73fa113f523f4fd1abc0d88` | 20,991 | 112 |
| Asha Persson | `efb5ebbcacb7983850909e61fd81a7e4` | 5,256 | 10 |
| Christoffer Benneborg | `33658f56824a4c6838be9d8328b11537` | 23,057 | 118 |
| Rickard Vilson | `a5e15371091a6fa53da2b57ed7183d46` | 5,747 | 14 |
| Fredrik Pettersson | `19a83db5769a9e637dd6ada04fcb4f97` | 23,165 | 119 |
| Erik Pehrsson | `a3aa90d1d12ede6e4624d8fee800dc47` | 23,063 | 118 |
| Liam Avasalu | `ed32b463cbbd3a0914b255ddb9de0151` | 15,864 | 32 |

These are the saved baseline request usage and frame row counts, not estimates of the new projection. There are 642 observations and 180 supplied draft details across the cohort. The full baseline user messages contain 422,013 serialized characters. These character counts do not substitute for token counts.

Keep:

- Model `nvidia/google/gemma-4-31b-it`, temperature `0.7`, maximum output `8192`, and the other original decoding settings.
- Exact `swedish-guide-v1` system text, SHA256 `14b5407150c870be2730ecad7b686dda39e292abe7227de21263bd43d7e6e16b`.
- Every payload section except `statistiska_ramar`: `berattelsematerial`, `prioriterade_uppgifter`, `givna_forhallanden`, `writer_interface_version` and `redaktionell_ingang`.
- Complete life, family, major history, work, selected components, all narrative-selection outcomes and the chosen entrypoint. Keep original IDs, text, links, order and selected/unselected flags outside the changed frame.
- The eleven-field output and two-list schema. Do not turn the eleven fields into eleven mandatory statistical topic checklists.

Make **one new writer response attempt per person**, with no quality judge, candidate ranking, style repair or format-retry loop. The existing transport may retry network/HTTP failures; its recorded transport errors must not be described as additional known completed responses. No classifier, editor, life, work or sampling calls. Preserve all eight people, failures and unmodified responses. A failed person stays in the denominator. An interrupted received attempt without an accepted stage is terminal rather than permission to query again. Do not revise an output by hand and present it as generated prose. Production defaults remain unchanged.

This is a comparison against archived historical outputs, not a fresh paired control. Model sampling and serving-time variation remain alternative explanations for a local difference. Do not compare the new output to the fresh 4,096-token demonstration controls as though that were the same experiment.

## Confirmed projection contract

The intervention is confined to `statistiska_ramar`. `src/rich_statistical_brief.py` exposes `build_brief(full_payload)` and `expand_statistics(brief)`. The opt-in writer mode is `adjacent`, with writer payload contract `adjacent-statistical-writer-0.1`, integrated under production recipe 0.15. The separate diagnostic wrapper does not make a writer-only run a complete new production run.

Within each original content/silent partition, group only **contiguous** observations with identical common metadata and applicable rule sequence. Preserve the original row order and the partition boundary. Common metadata consists of `origin`, `unit`, `reference_period` and the optional `reference_year` and `source_reference_periods` fields; key presence remains distinct from a present null. Move that shared metadata to the block and retain every remaining observation field. Put complete rule text beside the block as `tolkningsregler`, an **ordered list of `[rule_id, full_text]` pairs**. This preserves rule order under JSON serialization. Reconstruct the original `shared_rules` dictionary and the complete original rows without supplying new meanings. Full-assignment fallbacks stay whole.

There is no global semantic resorting, trait merging, new state wording or hand correction. Repeated groups separated by another kind of observation remain separate. If this makes the input larger, report that outcome rather than weakening the contract to manufacture compaction.

The implementation must satisfy these boundaries:

1. Every original component ID occurs once as an observation, in its original `innehall` or `endast_kontroll` partition. No affirmative observation is dropped merely because it was not selected as a narrative priority. Silent constraints remain available without becoming required biography sentences.
2. Preserve the complete semantic state: raw value, Swedish meaning, origin, unit, synthetic reference year, observation/source reference periods, frequencies and their open/closed bounds, event-age windows, uncertainty and missing/unknown distinctions when supplied. Boolean `false`, numeric `0`, empty values, absent keys and JSON `null` must not be conflated.
3. Applicable rules must remain visibly attached to the correct observation or explicitly scoped group. Preserve rule ID order and any duplicate-handling semantics exactly; missing or unknown rule references must stop preparation rather than become an empty rule list. A shared household rule must not become a personal trait; a negative report must not become lifetime absence; a survey threshold must not become a diagnosis or individual ability.
4. Preserve global rules. A generic warning is not a replacement for a state's particular boundary. Deduplication cannot silently remove exceptions or make mutually different scopes look interchangeable.
5. Full original source evidence remains in immutable, hash-bound artifacts. Any in-prompt omission must have an explicit, tested reconstruction or provenance mapping; count reduction alone is not fidelity. Unknown keys or unsupported states must not disappear.
6. An unfamiliar or unsupported renderer retains the **complete current frame/assignment fallback**, including its source notes and missingness. It is acceptable for this to limit compaction. A fallback does not become a newly reviewed semantic renderer.
7. The transformation must not repair original draft conflicts, delete questionable fiction, introduce person-specific instructions, change a source value or resample anything. These would be separate interventions requiring another version and comparison.

Liam is a material fallback case: 21 of his 32 observations have `projection: full_assignment_fallback`, including child activity measurements. Their complete original assignments must survive. The adult samples do not have these fallbacks. Do not reduce a six-month child activity measure to a generic present-tense hobby or apply adult reference windows to children.

Education meaning is already supplied in `givna_forhallanden.base.measurement_notes`, outside the frame. This experiment leaves that section unchanged and must not claim to intervene directly on it. Likewise, the child-health coverage gap is not repaired by rearranging adult statistical rules.

## Offline evidence required before requests

Freeze the implementation, original cases, projected cases, system prompt, registry and source/code receipts. Record their hashes, the exact projection version and the list of changed request paths. Independently verify the actual source requests, not merely the projected output against itself.

The offline audit must establish:

- All 642 original assignments are accounted for with the same values, origins and content/silent partition. Round-trip the entire original statistical frame, including its global/shared-rule definitions and row order, where the representation is encoded or grouped; verify source evidence against its original receipt.
- All non-frame sections are exactly unchanged, using a comparison that distinguishes JSON types and key presence. All 180 draft details, history, family, work and selection remain available.
- Every applicable rule has a known scoped location. Detect missing rule IDs, conflicting defaults, grouping collisions, unknown metadata and fields that would otherwise be discarded. Preserve `scope`, `history_scope`, `event_age_window`, `measurement_boundary` and any other supplied fields, including absent-versus-null distinctions. Unknown cases use the full fallback or stop preparation; they do not produce a shorter incomplete prompt.
- Test each supported renderer's known states, not only the eight sampled outcomes. Include frequency limits, reference-window changes, period/year presence, person/household units, current-versus-lifetime negatives, screening/diagnosis boundaries, food alternatives, open child counts and source-versus-synthetic dates. Such tests verify the projection; they do not prove model obedience.
- Verify all fallback rows byte-for-byte or by an equivalent exact typed reconstruction, including Liam's 21 current fallbacks. Use mutation tests to show that new unsupported states and keys cannot silently enter a known compact form.
- Report original/projected character sizes by person and by frame, plus actual tokenizer-based prompt estimates when available. Do not target a percentage reduction by dropping meaning.

Only after these checks pass may the frozen run proceed. Their evidence must be linked here or in the frozen run manifest before its first response.

## Context-budget preflight

The observed serving limit in prior failures is 32,768 total tokens. It is an endpoint observation, not a universal model specification. The historical longest request is Martin at 23,569 input tokens; with the unchanged 8,192-token output reservation, that left 1,007 tokens of headroom. Moving rules adjacent may expand input, so historical success is not enough.

Measure or conservatively preflight **every projected request**, including system-message and chat-format overhead. Martin is the predeclared first actual request because his baseline is longest. Check whether the projection changes that ordering before launching him; if another case becomes riskier, stop and revise this preflight plan before requests. Verify that the first request's input plus 8,192 reserved output tokens fits the observed window with declared headroom before launching the rest. Prefer the exact available tokenizer and document its identity and any approximation. Character deltas alone do not prove that every request fits.

If only the serving endpoint supplies reliable token accounting, the longest case's first completed writer response counts as its sole response among the eight, not an extra preflight candidate. Do not run a second response for aesthetic comparison. If the budget cannot be established safely, stop before the batch. A context rejection must remain archived as a failure; change the projection or request contract in a new frozen version instead of quietly dropping constraints or lowering the allowance in this arm.

## Full-portrait reading and source checkpoints

Read all eleven fields and both lists for **all eight people** against their exact historical baseline and original source material. Use the preferred Stig and Julia portraits in `artifacts/rich/gemma_styleguide_v1_8k/profiles/` as qualitative references, not plots to copy. Their strengths are connected relational actions: photographs sent to family, a daughter buying theatre tickets, Saga at lunch, helping Leo read and the high-five. Their existing language mistakes and reassuring commentary are not acceptance standards.

Assess together:

1. **Richness and voice:** a person recognizable through relationships, history, ordinary actions, tastes, choices and natural Swedish. Warmth and comfort are allowed. A phrase can interpret a life without being automatically wrong; recurring abstract praise should not replace its substance.
2. **Cross-field development:** useful new material across fields without repetitive summaries, a fixed birth–home–education–religion sequence, or a new observation-by-observation checklist. No required scene quota, friction quota or trauma quota.
3. **Source fidelity:** distinguish preserved meaning, resolved conflict, unchanged conflict, new error, omission and unresolved ambiguity. An error disappearing solely because substantive history was erased is not an improvement.
4. **Content survival and creative room:** rare/defining sampled characteristics and relationships should generally remain visible where appropriate, while common traits need not all be mentioned. Compatible new meals, gestures and interactions are valuable; no extra statistical authority is implied for their invented particulars.
5. **Distribution limits:** eight reused development people cannot demonstrate population realism, subgroup rates or tail coverage. Frame fidelity does not validate the sampled joint distribution.

Predeclared source checks include the existing cases below. They are review targets, never additional per-person instructions to the writer:

| Person | Boundary to inspect across the whole portrait |
|---|---|
| Martin | Completed education below nine years versus the contradictory ninth-grade draft; any change is indirect because the education note remains outside the frame. Preserve the actual family relation to Leo and the fixed care-work profile. |
| Yvonne | Current tobacco nonuse is not never-use. TV-series frequency is monthly but less than weekly; film frequency is a separate measure. Married while living apart is established, not an error to remove. |
| Christoffer | Negative reported diagnosis covers the past twelve months, not all prior or ongoing diagnosis history. Keep anxiety and workplace/task coherence without making all activities treatment. |
| Fredrik | E216 includes meat, chicken, fish **or vegetarian equivalent**, every other day. It is not just access to fresh meat/fish. Weight/BMI claims are unassigned; no new illness or “obesitas” should be inferred. Preserve his nonresident son and established work. |
| Erik | Nature-reserve frequency is at least once but less than quarterly; mild symptoms do not prove no work/daily-life impact. Retain Sami and their relationship rather than only technical expertise and praise. |
| Asha and Rickard | No child-health assignment supports a default diagnosis-free or steadily growing child. Ordinary care and lively behavior are permissible fiction; an absence of health data is not a health measurement. Preserve sibling help/friction for Asha and family interactions for Rickard without forced adversity. |
| Liam | Preserve complete child-measure fallbacks, six-month versus weekly/weekday/weekend scopes, household composition and Buster. A library visit is not evidence of an advanced vocabulary, and no health assignment establishes stable health. |

Bind readings to source/request/profile hashes and exact fields/quotes. Separate source failures from editorial judgments and inherited problems from newly introduced ones. No extra API judge is needed. Count new inference usage separately from archived work/life/writer receipts, including any longest-case preflight exactly once.

## Decision and remaining work

A useful result must show credible whole-portrait gains without losing supported meaning or distinctive substance. Smaller prompts, successful checks and a corrected isolated sentence are not sufficient. A mixed result remains mixed; no universal improvement is inferred from this small historical comparison. Retain complete HTML/JSON output and failures so the decision is reviewable.

Before any production adoption, the broader plan still requires source coverage and conditional uncertainty work, a frozen fresh-person evaluation, work-task coherence and post-writing distribution/retention audits. This frame experiment cannot close those gates.

### Freeze record

- Projection schema/version and exact grouping/order policy: **confirmed above; production recipe 0.15, writer mode `adjacent`, payload contract `adjacent-statistical-writer-0.1`; contiguous blocks and ordered rule pairs**.
- Intended run: `artifacts/rich/gemma_adjacent_statistics_v1_same8`; its immutable `manifest.json` records the final case, prompt, source, helper, runner, design and offline source-QA hashes. Its `input_audit.json` binds all eight original payloads and exact frame reconstruction. Preparation snapshots the complete archived source inputs and current code; it performs no inference.
- Source checks: [149 passing focused tests](adjacent_statistics_source_qa.json), including the independent 18-test projection suite, production writer integration, archived export compatibility and reporting. The receipt binds 66 source files and eight test modules. [Wrapper QA](adjacent_statistics_wrapper_qa.json), produced separately before the live run, uses fake responses through the actual writer stage and cannot establish language quality or real token usage.
- Model/server token preflight: **pending until the first actual response**. Martin runs alone with the fixed 8,192 allowance; `context_budget.json` records provider input counts and the remaining headroom. Other people require a separate subsequent invocation after that gate is checked. Character deltas and historical counts remain explicitly noncertifying.
- This document makes no claim that inference has begun or that the proposed writing is better. Subsequent status and results belong in the run's separate evidence files; this plan remains frozen.
