# Portrait composition: fixed-life 2×2 diagnostic

Status: predeclared development experiment; no result is claimed here. Freeze this plan with the inputs before requests. Record outcomes in a separate results file.

## Question and reason

Can the overview use the person's concrete material more successfully if it is allowed to develop material that also appears in other fields, or if it is written after those fields?

The adjacent-statistics experiment preserved the complete input but did not improve the portraits. Martin's reading with Leo was still supplied early, marked central and prioritized, yet disappeared. Several overviews instead announced a flattering general character before the model wrote the concrete fields. The preferred Stig and Julia also used the original overview-first instruction and anti-overlap wording, so neither factor is a sufficient explanation. Richer connected source material, soft field routing, sampling and other differences remain possible causes.

This tests two composition choices. It does not create new life material, compress statistical inputs, add examples, demand scenes or change the population. Previous v3 instructions retained the anti-overlap clause. The inspected prior examples kept the overview first. These changes therefore differ from the earlier connected-material, concrete-note, canonical-brief, adjacent-rule and full-demonstration experiments.

## Fixed material and people

Use the complete successful writer payloads and source profiles from `artifacts/rich/gemma_notes_work_v1_replay8`. Do not use the adjacent projection. Keep every life detail, selected and unselected flag, statistical observation, rule, fixed family/history/work fact and sampled background entrypoint exactly unchanged in all arms.

| Person | ID | Why included |
|---|---|---|
| Martin De Geer, 40 | `6ae817a8c3c32d8710723db306e19254` | A comfortable adult life; concrete work and reading with Leo compete with abstract praise. |
| Rickard Vilson, 2 | `a5e15371091a6fa53da2b57ed7183d46` | Ordinary early childhood; father/boat/gull and mother/blanket details compete with developmental filler. |
| Fredrik Pettersson, 40 | `19a83db5769a9e637dd6ada04fcb4f97` | A life with constraints, a nonresident son and selected cooperative involvement; preserve character without redemption or compulsory adversity. |

This is a deliberately small mechanism cohort, not representative of Sweden or all writing situations. It has no elderly person and no woman. Those limitations must remain explicit. If a method looks promising, extend the comparison to the other five existing development people before planning fresh evaluation.

## Four arms

All arms use `nvidia/google/gemma-4-31b-it` at the established NVIDIA inference endpoint, temperature 0.7 and maximum output 8192. No new reasoning mode, decoding parameter or model change.

1. **control:** the exact v1 system prompt, SHA256 `14b5407150c870be2730ecad7b686dda39e292abe7227de21263bd43d7e6e16b`.
2. **reuse_permission:** replace only these exact two sentences, retaining all other v1 wording:

   `Porträtt ska inte referera\nde tio andra fälten. Fylligheten ska komma från nytt innehåll, inte upprepning.`

   with:

   `Porträtt får använda samma stoff som de andra fälten och utveckla sambanden\nmellan det. Undvik att upprepa meningar ordagrant.`

   The `\n` notation above represents actual line breaks. This permits development of shared material; it does not demand a summary, a fixed scene or repeating every fact.
3. **overview_last:** retain all v1 prose instructions, move only the `Porträtt` entry to the end of the output template's `texter` object, and insert immediately before the template: `Skriv textfälten i JSON-exemplets ordning, med Porträtt sist.` The other ten fields keep their original order. Background therefore comes first, with its existing sampled substantive entrypoint; work is not forced to the front for children.
4. **combined:** apply both replacements above and nothing else.

The order factor includes a matching execution instruction and reordered template. It is not a claim about JSON order alone. Normalization keeps the public eleven-field schema unchanged. Record the actual raw key order as an outcome. Failure to follow the requested order is not permission to generate another answer.

## Execution and preservation

Twelve fresh writer responses maximum: one per arm/person, including fresh controls. No upstream calls, draft-plan calls, model judges, candidate selection per person, quality rewrites or JSON-format retries. Existing transport handling may retry a request that failed before a received completion; preserve those errors and do not invent usage for responses without receipts.

Use the real production `StageRunner`, JSON validator and normalizer, with explicit research-only contracts. Do not add a production option before this test shows value. Each call receives the identical complete user message for its person. Archive raw requests/responses, normalized profiles, exact prompt variants, configuration, source/code/plan hashes and failures. Do not alter generated wording by hand.

Martin's fresh control is the first context-budget preflight and counts once among the twelve. It runs alone. Inspect the provider's actual count plus the full 8192 allowance against the observed 32768 context limit. The original full request had 1007 tokens of headroom; the small prompt edits must not be assumed safe solely from character counts. Subsequent actual counts and any rejection remain visible. If the preflight fails, stop this version rather than lowering the allowance or deleting material. The remaining calls can use up to three workers, with the manifest recording submission order and actual receipts.

Restart must not query an already received response again, including a received orphan whose accepted stage was not written. Preserve terminal failures and stop on altered frozen inputs. Do not hide a failed arm or person. A one-response observation is noisy; the small factorial structure does not establish statistical effect sizes or interactions.

Before inference, verify exact prompt diffs, identical user messages, all three case identities, unchanged source data and safe one-attempt/resume behavior. Reuse already tested pipeline validation rather than adding a new quality gate. The concurrent scouting-library change is unrelated to these frozen historical assignments; finish and snapshot source changes before preparation.

## Reading and decision

Read all eleven fields and both lists in every completed answer against its fresh control, common source life and the preferred Stig/Julia portraits. If practical, present condition-masked copies in the common public field order for the initial editorial reading, then reveal conditions for the source audit. Any such masking is a development aid, not a claim of independent human review. Codex readings add no production judge call.

Assess whole portraits rather than an attractive opening:

- Does the person become more recognizable through connected actions, relationships, history and ordinary preferences? Is there useful new elaboration rather than a moral attached to an activity?
- Do reading with Leo, the nonresident son, cooperative involvement, boat/father/gulls and mother/blanket material survive or develop where appropriate? These are readout examples, not person-specific instructions or mandatory checklists.
- Does permission to reuse material produce a richer connection or just duplicate sentences and lists? Does writing the overview last produce a particular person or merely a compressed inventory?
- Are unusual or personally important sampled facts retained, while common details can vary? Are positive, uneventful lives allowed without forced friction?
- Does the change preserve meaning across education, family roles, food affordability and other sources? Does it avoid new unassigned health/growth claims, unsupported consequential motives, skill inflation or imposed redemptive explanations? Compatible ordinary motives and preferences remain legitimate fictional elaboration.
- Is the Swedish natural and vivid? Credit warmth and compatible fiction. Distinguish clear language/source errors from editorial preferences. A single ordinary metaphor is not a failure.

A variant is worth extending only if the complete reading finds a useful portrait improvement in at least two of these three contrasting lives, without a material loss of defining substance or new consequential factual distortion in the third. This is a provisional operational screen, not a statistical acceptance threshold. Mixed or inconclusive findings remain so; do not promote the best-looking individual answer from each arm as a recipe.

If no variant clears that screen, retain the results and return to the source-material/selection problem with evidence from the test. Regardless of this result, the full mission still requires broad Swedish statistical support, conditional uncertainty, source/family/work coherence, a successful frozen recipe, fresh 48-person evaluation and post-writing population/retention audits.
