# Concrete notes, shared work and varied openings

Predeclared development experiment · 2026-11-29 · before inference.

The preferred Gemma v1 writer prompt remains exact (SHA-256
`14b5407150c870be2730ecad7b686dda39e292abe7227de21263bd43d7e6e16b`).
This experiment changes the upstream material and its projection. It does not
claim a pure prompt A/B or an untouched population evaluation.

## Cohort and execution

Generate all eight sampled people at seed `2026112901`, narrative seed `0`, into
`artifacts/rich/gemma_notes_work_v1_fresh8` using recipe 0.12, the same Gemma model,
`--writer-style swedish-guide-v1 --life-material concrete-notes --work-before-life`.
Compare them against every person in `gemma_life_material_v1_fresh8` and the fixed
old-life v1 control. Initial and selected factual assignments must remain equal;
replay only byte-identical classifier requests from the prior run. Report any
component edits or failures; no quality-based dropping or replacement.

The original work catalogue/taxonomy are frozen. Four established workers receive
one initial work call each before life generation; all others get an explicit
no-established-occupation record with no work call. Raw, bounded schema retries
remain saved. Life and writer share the same canonical work, whose precise title,
workplace and schedule remain model-origin fiction. Export never regenerates it.
A declared catalogue mismatch remains visible with null work, retaining the person.
This restores work-before-prose ordering used by original v3, now also before life.
It adds no judge call; the complete workflow previously also required work calls.

Life construction now asks for short concrete notes and connected actions, with
flexible 20–35-note/600–1000-word guidance and no enforced count or per-field topic
quota. Some real material may be marked as possible background openings. Code
chooses from those notes by a reproducible hash draw and supplies a concise writing
instruction; no planning model is called. Missing candidates remain a logged
no-choice. Negative inventory mislabelled as fiction/candidate remains a potential
model error, not a mechanically solved semantic problem.

Precise context 0.3 adds measured duration versus age for education and clarifies
selected car-access, meal-affordability, health and screening meanings. All assigned
values, origins, units and periods remain unchanged. Old context 0.2 projections
and archived requests stay readable. Family 1.1 accounting stays in place.

## Assessment and decision

Read all eleven fields and both lists for all eight people, against original facts,
new life material, entrypoint selection, and all four work outputs. Reviewers are
Codex and its agents, not independent humans; do not insert this assessment into
the production inference chain. Keep observations separate from preferences.

For every person record useful details gained and lost, connected relationships,
Swedish phrasing, recurring praise or benefit explanations, source-scope errors,
family continuity, negative inventories and cross-field repetition. Check whether
the chosen material actually determines the background opening and whether useful
history survives elsewhere. A changed opening alone is insufficient if the rest
of every background reverts to the same checklist. Retain ordinary/comfortable
lives and do not count inserted friction or hardship as automatic improvement.

For workers, inspect the meaning of each task and compatibility of title, workplace,
industry and the whole biography. Correct task IDs and shares do not prove this.
Christoffer is a known role/specialism regression; other workers are controls.
No worker or uncertain occupation may disappear to make a success rate look better.

Mechanically verify frozen sources/inputs/receipts, complete cohort, exact text/list
export, shared work context, no downstream regeneration, classifier replay usage
and all new response costs separately. Report actual detail counts and lengths as
diagnostics only. Browser-check complete HTML output and comparison at desktop and
mobile sizes, preserving the exact saved prose.

Adopt only if the full portraits show meaningful, sufficiently consistent gains in
richness/prose and source/work coherence without losing defining information. Keep
the original two preferred v1 portraits as the stylistic reference. Do not use this
repeated development cohort to claim population calibration or fresh reliability;
the separate fresh 48-person evaluation remains after a recipe is frozen.

## Executed result and validation recovery

The original 0.12 run is retained in `gemma_notes_work_v1_fresh8`: six complete
portraits and two context-limit failures during unnecessary validation retries.
Known household/work references were rejected as unknown anchors, and optional
null family-event links were treated as malformed objects. The endpoint admits
32,768 context tokens; the failed repair requests plus the unchanged 8,192-token
allowance exceeded that budget. This is separate from assessing the prose.

Recipe 0.13 changes the validator policy to `context-references-0.1`; it does not
change the life or writer prompts, their allowances, or the sampled facts. Valid
family/context links remain fictional links, never empirical source aliases or
rarity evidence. Unknown/ambiguous references, malformed actual event objects,
counts and impossible linked ages still fail. Null means no structured link and
is not counted as checked chronology. The frozen old and new validators were
run over all eight original first responses: four previously rejected responses
are recovered; all eight now validate without text changes. See
[`validation_recovery.json`](../../../artifacts/rich/gemma_notes_work_v1_replay8/validation_recovery.json).

The recovery run `gemma_notes_work_v1_replay8` completes every person. It replays
eight classifier, four work, eight life and four writer responses and generates
four new writer responses. This is explicit development replay, not independent
fresh generation. No person is replaced and no quality-based rewrite is used.
All 88 texts, 16 lists and four work profiles survive local export, including
19 task assignments using 14 distinct original catalogue task IDs.

The [paired report](../../../artifacts/rich/gemma_notes_work_v1_replay8/comparison.html)
contains the complete reading. Openings and work coherence improve; more notes
do not consistently improve full portrait quality. Generic praise, thin meals,
local Swedish errors and source-period/frequency/health drift remain. Retain
the preferred original v1 as the stylistic reference; do not promote this life
material recipe as accepted. The original run used 368,616 tokens in 20 new
response receipts and recovery used 78,370 in four. Combined retained new usage
is 446,986 tokens, excluding replays; context-error calls lack usage receipts.
