# Canonical writer brief: predeclared comparison

Status: specified before canonical-brief inference. This is a writer-input experiment, not an accepted production recipe or a new population model.

## Question and fixed comparison

Can a shorter, clearer representation of the same source constraints, established history and editable material improve both source precision and rich Swedish portraits? Merely shortening the request, eliminating flagged sentences, or passing format checks is not success.

Baseline: `artifacts/rich/gemma_notes_work_v1_replay8`. Run all eight people, in this order, with the same selected components, complete life records, work records, priorities and seeded entrypoint choices:

| Person | ID |
|---|---|
| Martin De Geer | `6ae817a8c3c32d8710723db306e19254` |
| Yvonne Grufman | `b5aff478f73fa113f523f4fd1abc0d88` |
| Asha Persson | `efb5ebbcacb7983850909e61fd81a7e4` |
| Christoffer Benneborg | `33658f56824a4c6838be9d8328b11537` |
| Rickard Vilson | `a5e15371091a6fa53da2b57ed7183d46` |
| Fredrik Pettersson | `19a83db5769a9e637dd6ada04fcb4f97` |
| Erik Pehrsson | `a3aa90d1d12ede6e4624d8fee800dc47` |
| Liam Avasalu | `ed32b463cbbd3a0914b255ddb9de0151` |

Keep the exact `swedish-guide-v1` system text (SHA256 `14b5407150c870be2730ecad7b686dda39e292abe7227de21263bd43d7e6e16b`), Gemma 4 31B, maximum output 8192 tokens and temperature 0.7. Change only the opt-in writer payload representation. Do not rerun the classifier, editor, life generator, work generator or selection. Default production behavior remains unchanged. No person-specific correction instructions, corrected life notes, extra judge calls or cherry-picked reruns are part of this comparison.

The compact representation may remove repeated metadata/hierarchy and use shared defaults or dictionaries. It must preserve every source item and its semantics, including negative constraints, source periods, person/household scope, measurement boundaries, model-prior status and exceptions. Keep all supplied draft details and their priority/origin distinctions, established relatives and timeline, major-attribute ledger, work and chosen opening. Verify lossless reconstruction where a codec is used. Any unsupported contract or lossy transformation is an experiment failure, not a prose result.

## What the baseline actually tells the writer

The correct constraints already reach the writer. For example, Martin's request contains `duration.upper_exclusive: 9` and explains completed education duration, while a prioritized editable note says he stopped after ninth grade. Christoffer receives the explicit last-twelve-month diagnosis boundary alongside a note saying “never”. Adding another general warning alone is therefore not a demonstrated solution.

Read these from `stages/<ID>/prose.attempt1.json`, decoding `/receipt/request/messages/1/content` as JSON. The adult requests inspected have 63,964–72,461 payload characters; their statistical sections alone have approximately 43,000–48,000 characters. Martin has 119 statistical rows and 44 shared rules, alongside repeated priorities and drafts. These are measured character counts, not token estimates or proof that length caused the errors.

| Baseline issue | Exact evidence in baseline profile and decoded writer payload | Interpretation to preserve |
|---|---|---|
| Education duration | Martin `/life_record/details/26/text`: “inte gått i skolan efter nionde klass”; `/texts/cultural_background`: “gick ut ur skolan efter nionde klass”. Writer `/givna_forhallanden/base/measurement_notes/0` says highest completed education below nine years; draft is `/berattelsematerial/22`. | Finished duration is not exit age. Attending ninth grade without completing it is not automatically impossible; the prose must not quietly imply completed nine-year schooling. |
| Diagnosis period | Christoffer `/life_record/details/27/text`: “aldrig haft någon depressionsdiagnos”; `/texts/healthcare_persona`: “inte har någon klinisk depressionsdiagnos”. Writer `/statistiska_ramar/endast_kontroll/50` explicitly limits the negative report to twelve months and leaves earlier history unknown; draft is `/berattelsematerial/25`. | Neither lifetime absence nor absence of an ongoing earlier diagnosis follows. The negative fact need not appear in prose. |
| Activity frequency | Yvonne `/life_record/details/8/text` gives a TV episode each week; writer `/statistiska_ramar/innehall/10` says monthly but less than weekly. Erik `/life_record/details/19/text` and `/texts/travel_persona` give a reserve visit each quarter; writer `/statistiska_ramar/innehall/10` says at least once but less than quarterly. | Assess each activity separately. Yvonne's definite TV conflict is upstream; do not confuse weekly film with TV series. Erik's conflict reaches the final prose. Do not invent exact annual visit counts from verbal survey bins. |
| Food equivalence | Fredrik `/life_record/details/7/text` and `/texts/culinary_persona` narrow affordability to fresh fish/meat; writer `/statistiska_ramar/innehall/27` retains meat, chicken, fish **or vegetarian equivalent**, every other day. | This is a weakened measurement, not proof that he can afford vegetarian meals. Occasional restaurant visits are not thereby impossible. |
| Unassigned health/BMI | Fredrik's same d08 introduces weight struggle, then `/texts/healthcare_persona` asserts overweight. No BMI component or logged major health addition supports it. Asha, Rickard and Liam's `/texts/healthcare_persona` assert healthy children despite no child-health components. | Separate everyday care scenes from newly asserted health states. A plausible detail is not a statistically sampled health fact. No illness should be invented to counterbalance the positive claim. |
| No functional impact | Erik `/life_record/details/26/text` and `/texts/healthcare_persona` say symptoms do not affect work; the writer has only mild symptom reports and no self-reported disability, not a full impact history. | Do not treat a threshold or lack of reported disability as evidence of no consequences. Nor assume severe consequences. |
| Current versus lifetime | Yvonne `/life_record/details/27/text` and final healthcare text say never smoked/snused; `/statistiska_ramar/endast_kontroll/63` explicitly means no current smoking, earlier use unknown. | A current negative is not a biography-long absence. |

The complete baseline field readings are `reading_first4_vs_previous.json` and `reading_last4.json`; these distinguish upstream conflicts, final errors, compatible fiction and editorial judgments. Do not automatically label every unusual combination a contradiction.

## Fixed history and provisional elaboration

“Origin” and “must stay consistent” are different properties. A name chosen for a fictional relative can be a continuity commitment without being an observed Swedish statistic. Conversely, an empirical component ID attached to a free sentence does not prove everything in that sentence.

| Material | Boundary |
|---|---|
| Assigned age, education category, source-defined health states, household counts, affiliation and selected major history | Canonical source meaning takes precedence. Selection changes emphasis, not the fact. Rare defining history must not disappear merely to avoid a difficult paragraph. |
| Chosen people, names, present ages, residence, relationships; explicit compatible births/adoptions/household events | Preserve continuity within this portrait. Family arithmetic is checkable; event semantics and prose assertions are not thereby certified. Nonresident children still matter. |
| Compatible fictional milestone intentionally established in the ledger/timeline | Keep the event's substantive role while permitting better expression. Preserve provenance. Do not promote an unsupported source interpretation just because it occupies `timeline` or `major_attributes`. |
| `current_activity`, household description, free event wording and explanations | Mixed fields: preserve the underlying established situation, but their phrasing, motives and assessments are not all immutable facts. The current implementation puts all non-`details` life fields under `givna_forhallanden`; this is broader than evidential authority. |
| Everyday actions, dialogue, meals, gestures, tastes, scenery and narrative transitions | Editable fiction. Develop, connect or replace them compatibly. A recurring person/action chain can carry identity without becoming a compulsory scene. |
| “Never”, precise frequencies, diagnosis/BMI, treatment, financial security, no functional impact or causal health conclusions added in drafts | A substantive new claim, even if written casually. It cannot override the source boundary or acquire statistical authority from an anchor ID. Future structured claims should distinguish a deliberate model prior from incidental invention. |

For this experiment, retain the original records and questionable drafts; test whether the clearer representation improves selection and expression. Do not silently repair them while building the brief. A future claim schema is a separate change: canonical typed measurements; explicit compatible continuity commitments; editable notes with claim references. It should validate structured claims where possible, without regex inference from free prose or an extra rewriting model on every person.

## Editorial criteria fixed before results

Read all eleven fields and both lists for all eight people, comparing full portraits, not only the targeted sentences. Bind findings to profile and request hashes and quote exact fields. Record meaningful gains, regressions, unresolved ambiguity and failures. Report new inference usage separately from replayed receipts. Preserve failed outputs and do not change the acceptance criteria after seeing them.

Evaluate jointly:

1. **Portrait quality:** recognizable relationships, history, action, specificity, natural Swedish and useful development across fields. Comfortable lives can be interesting. Shorter or longer is not inherently better.
2. **Source fidelity:** retain person/household distinctions, time windows, thresholds, frequency limits, alternatives and measured versus unmeasured claims. Report whether a conflict disappeared, remained, changed form or moved elsewhere.
3. **Content survival:** retain distinctive and rare characteristics where selected; retain relational actions instead of replacing them with praise. Losing a supported parent, child, faith, education or important experience is a regression even if the prose becomes smoother.
4. **Variety:** follow the selected substantive opening without reverting to household–birthplace–religion inventories. Do not require every bio to have all components, an unusual opening, a flaw or a dramatic episode.
5. **Creative room:** allow compatible, specific meals, interactions and motives. Do not mistake useful fiction for an error merely because the statistic did not supply the exact meal or friend's name. New major claims still require honest provenance.

The preferred two portraits are qualitative references, not exact templates or a mandatory action list: `artifacts/rich/gemma_styleguide_v1_8k/profiles/`.

- Julia (`e27c54f48a2e00c1ad7f26a76d3e7f60`), `/texts/cultural_background`: points out letters for Leo and gives him a high-five when a difficult sentence works. `/texts/professional_persona`: lunches with named friend Saga. `/texts/persona`: plays with Buster and has to find the tennis ball in the bushes. These connect people and actions rather than listing possessions or praise.
- Stig (`095f7fa94d2cfc625caef9e793c87902`), `/texts/persona`: photographs something, transfers the pictures and emails them to children/grandchildren. `/texts/arts_persona`: the daughter provides theatre tickets. The relationships survive through what people do. Retain the reference's strengths while recognizing its known language errors and reassuring commentary.

No compulsory scenes, sentiment quota, fixed number of detailed notes or blacklist of literary language is introduced. Acceptance requires a convincing qualitative improvement without sacrificing source meaning or rich character. A mixed result remains mixed; a clean format/export audit cannot certify that this problem is solved.

## Executed result

The frozen run is `artifacts/rich/gemma_canonical_brief_v1_same8`. All eight writers
completed with one response each and no format retry. There are 88 texts and 16
lists, with median length 694.5 words. No new upstream or judge calls occurred.
The saved usage is 131,260 prompt tokens and 10,851 completion tokens, 142,111 in
total. Historical source receipts are excluded. The preceding eight accepted
writer requests used 140,712 input tokens; the reduction is 9,452 tokens. This
does not establish a quality effect or a production cost forecast.

The independent input audit preserves 642 component assignments, all 180 draft
details, 143 selected priorities, family/history, work, entrypoint choices and
source definitions. Seventy-eight provably repeated priority texts are replaced
by references; 65 remain because exact reconstruction was not demonstrated.
Serialized user input falls from 422,013 to 387,573 characters (8.16%). Statistical
frames still occupy 72.56% of that input, so this is modest compaction.

**Do not adopt this as a prose improvement.** Full-portrait reading finds
recurring abstract praise and source-scope errors. Martin reverts to an upbringing
opening; Erik loses his son's name and their relationship through calls and board
games. Fredrik's unsupported weight claim is strengthened to “obesitas.” There
are also surviving concrete actions and local wording improvements; those do not
amount to a consistent gain in rich, believable portrait writing.

The [paired report](../../../artifacts/rich/gemma_canonical_brief_v1_same8/report.html),
[input audit](../../../artifacts/rich/gemma_canonical_brief_v1_same8/projection_audit.json)
and [usage record](../../../artifacts/rich/gemma_canonical_brief_v1_same8/usage_and_output.json)
preserve the complete result. The unchanged full input remains default and the
original preferred v1 portraits remain the qualitative reference. A controlled
test of concrete prose demonstrations is a next hypothesis, but examples were
already included in the earlier v2 experiment alongside compaction and removal
of unselected drafts. That experiment also produced generic prose; it is not
evidence that more examples will solve this. A new test must isolate what differs
and protect useful material. State-specific source rendering is a separate
input-design task. Neither is claimed as implemented or validated by this run.
