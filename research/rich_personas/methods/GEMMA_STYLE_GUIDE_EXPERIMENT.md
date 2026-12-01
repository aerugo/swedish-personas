# Gemma Swedish style-guide pilot — prospective contract

Recorded 2026-11-29 before inference. Read alongside [the source review](SWEDISH_STYLE_GUIDE_RESEARCH.md) and [the full writer prompt](writer_styleguide_sv_v1.txt).

The primary Swedish editorial guide is [Arbetarhistoria's author instructions, printed page 7](https://www.arbetarhistoria.se/wp-content/uploads/2025/01/01-Svenska-Arbetarhistoria-Skrivanvisninga-WEBB.pdf). Its substantive, accessible narrative advice is combined with Isof's concrete vocabulary and sentence rhythm, and A4's person-portrait advice. The full prompt adapts the separate 351-word style block; it adds the input-authority contract and exact existing eleven-field schema. These are editorial grounds for an experiment, not evidence of model performance.

## What changes

- Return to `nvidia/google/gemma-4-31b-it`, as requested. Keep a 32,768-token response ceiling; actual usage is recorded.
- Replace the old writer instructions with a compact researched style guide and an explicit distinction between fixed facts and editable fiction.
- Put narrative material before the factual constraints. Preserve every component and its measurement semantics exactly once; routine absent states are in an explicitly silent checking section.
- Recompute narrative selections under the revised absence policy, using the same seeds and unchanged sampled people. The selector retains the old keyed draw stream, so unrelated positive draws are not rerolled; suppression and removed passages still change the resulting priorities.
- Make explicit absent states ineligible for narrative priorities. A pure absence passage cannot become compulsory merely because an upstream model labeled it central. Mixed passages remain a limitation, as do unsupported/unlinked absence sentences.
- Remove Stig's two user-rejected invented holiday gestures. Replace the unsupported exact job title with the broad fictional administrative career already implied by the old material. The former career is still a model invention, not an SCB assignment. Preserve both the old inputs and an exact correction log.
- Retain the family and life-history spine, while allowing ordinary drafted scenes to be omitted, replaced or developed. Meaningful rarity protects a sampled circumstance, not every old model wording or gesture.

## Test boundaries

Run the same deliberately chosen Stig and Julia Abied development cases. Generate all eleven fields plus the two lists in one writer stage per person, allowing only format repair. No style judge, multi-candidate ranking, model comparison call or routine rewrite loop.

The old life records were reconciled in the previous Gemma diagnostic. Several inputs now change together. Any improvement cannot be attributed to the guide alone. These cases have been repeatedly examined; neither a population conclusion nor a holdout claim is justified. Production writer/export integration is not accepted by this test.

## Read before counting success

Read all twenty-two fields in full. Compare with the user's Fredrik target and the earlier Gemma portraits. Record separately:

1. Natural Swedish and accurate, established occupational language.
2. Personal substance: developed relationships, actions, history, preferences and small reactions; length alone is insufficient.
3. Whether the writer replaces weak provisional fiction rather than preserving it mechanically.
4. Absence inventories versus legitimate negations expressing an actual situation.
5. Repetition across fields, habitual openings and forced emotional conclusions.
6. Continuity, selected substantial characteristics and exact source scope, including frequency and household/person distinctions.

The earlier six-detail retention test included a user-rejected Valentine's gesture. It is not reused as a success metric. An invented detail can survive faithfully and still be poor writing.

All raw receipts, generated files, failures, code and prompt hashes are preserved. Criticism is appended as a reading record; generated text is not hand-polished and presented as model output. The next step after a promising result is a separate, broader development test and then a frozen recipe evaluated on fresh people.


## Configuration correction before successful generation

The initial `gemma_styleguide_v1` requests returned HTTP 400: this serving endpoint
reported a 32,768-token total context window, so reserving 32,768 output tokens
left no room for input. Both failures remain archived. No completion usage was
returned, so usage is unknown rather than reconstructed.

The new `gemma_styleguide_v1_8k` run uses 8,192 output tokens. Its cases, sampled
rows and prompt files are byte-identical to the rejected arm; only the response
budget and run manifest/script version differ. The old experiment script is
archived under the failed run's `code_snapshot` as well as its original hash.
This endpoint limitation is not claimed as Gemma's general model specification.

## Second development iteration, specified before inference

The first completed Gemma arm still failed the Swedish target: bureaucratic
ability labels, positive explanatory gloss, an origin-first background and
measurement drift survived. That failure is preserved in `gemma_styleguide_v1_8k`.

`gemma_styleguide_v2` retains the same people, corrected life, selections, Gemma
model, temperature and 8,192-token ceiling. It changes three things together:

- A lossless column representation retains every component key/value and all
  shared semantic rules, while removing duplicate prose descriptions of priorities.
- The writer receives only selected draft material, in a reproducible shuffled
  order, so the old home-first sequence is no longer an implicit outline. The
  complete old drafts remain in the archived life record.
- The guide includes the user's Fredrik target and an explicitly authored
  fictional child paragraph as demonstrations of connected, concrete prose.
  Their events are not demographic inputs or universal plot requirements.

This is a second coupled development experiment, not a causal test of prompt
examples alone. Read all 22 fields again. Meaningful omissions caused by selection
must be distinguished from writing losses. Reject generic praise, unnatural
Swedish and altered facts even if length or detail counts improve.
