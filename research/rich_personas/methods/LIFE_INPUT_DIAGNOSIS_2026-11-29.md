# Life-stage input diagnosis, 2026-11-29

**Recommendation: prioritize the plan of record's family and activity foundations, and repair the concrete anchor-ID ambiguity documented below.** First-person `details[].text` is recorded here only as a distinct, untested hypothesis, not an intended or authorized experiment for this checkpoint. The current life prompt already asks for concrete, connected material. A further voice instruction would not establish why useful specificity is missing. The anchor-ID clarification addresses observed retries; it must not be credited as a literary improvement.

This note inspects the six completed `gemma_child_health22_check` lives and their actual dispatched requests, current source, and the named prior experiments. It makes no population-quality claim. Ordinary fictional motives, reactions and activities remain legitimate; lack of an individual statistical cell is not a reason to prohibit them.

## What the actual requests show

Receipts are in `artifacts/rich/gemma_child_health22_check/stages/<id>/life.attempt1.json`, at `/receipt/request`; accepted lives are in the corresponding `life.json` at `/result`.

| Person | ID | First prompt tokens | Assigned rows / full fallbacks | Literal `no` rows | Narrative priorities | Accepted notes / words in note texts |
|---|---|---:|---:|---:|---:|---:|
| Wilma, 13 | 23d5a889905fbcc7dfe1b346182894d5 | 15,710 | 34 / 22 | 19 | 5 | 20 / 320 |
| Astrid, 11 | 8ed145e5db645b0ac7766dfd3b5c6652 | 7,327 | 15 / 1 | 7 | 3 | 15 / 217 |
| Elsa, 15 | f88e82c7cfc5e329fe9878ba903afe7e | 16,449 | 44 / 22 | 29 | 5 | 25 / 303 |
| Alexander, 15 | 4d763ba2f88384c9aecb222cb59b71a8 | 16,958 | 45 / 22 | 24 | 9 | 15 / 196 |
| Elias, 11 | 9a6d5a5b0ca0b63a72a004fccdac1211 | 6,873 | 13 / 1 | 6 | 2 | 15 / 249 |
| Saga, 11 | 085455a06529fd344f8671d91933d3eb | 6,785 | 13 / 1 | 7 | 1 | 12 / 215 |

Counts describe representation, not quality. Negative-row count is simply `value == "no"`, not a claim that every such state lacks biographical significance. Note word counts exclude metadata and use whitespace splitting.

All six receive the same **12,338-character life system**, SHA-256 `91e9f8b17b17b51d980117666d50a8443bb911f9233c0eebcc182a10d1b98bf3`. User keys are `base`, `components`, `life_schema_version`, `narrative_priorities`, `established_work`, `material_contract`. `rich_pipeline.life_system(editorial_material=True, ...)` replaces the old material paragraphs with `rich_material.material_prompt()` but retains the subsequent `narrative_priorities`, source, family, ledger and schema instructions. Thus there are already two passages about narrative priorities, explicit permission for ordinary fiction, warnings against praise, and an example of linked actions. Another general instruction to be concrete would repeat this work.

The projected teen inputs still carry 21 full child-leisure assignments plus the scouting fallback. Each repeats distribution, source-cell, uncertainty and eligibility material. Wilma's serialized `components` alone is 40,227 characters out of a 43,213-character user message. There is no life-input separation equivalent to the writer's `endast_kontroll`: all rows appear together before the much smaller priority list. This is a plausible source of survey-shaped generation, **not demonstrated causality**. Astrid and Saga also produce some generic material with much shorter inputs, and the preferred old Stig portrait succeeded with a large writer input. Do not quietly remove unselected facts to improve this number.

## The bottleneck is visible before final writing

The schema makes each note an individually anchored, rated item. That supports traceability, but many outputs answer one survey dimension in one sentence:

- Wilma `/result/details/1/text`: “Tränar regelbundet i en lokal idrottsförening och kämpar med att nå sina personliga mål i sporten.” The final writer cannot recover a particular sport, training situation or goal from that note; it largely repeats unspecified discipline across several fields. Her phone at the pillow and Sami wanting to join her friends are counterexamples: useful specificity is already possible.
- Elsa `/result/details/17/text`: “Spelar inte datorspel under vardagarna, utan prioriterar läxor och ideellt arbete.” `/result/details/24/text` supplies “en bra balans”. Both become the final portrait's impressive maturity and control. The fictional preference is permissible; the repeated evaluative frame is the concern.
- Saga `/result/details/2/text`: “Saga är det enda barnet i hushållet och har därför ingen syskonrivalitet att ta hänsyn till i vardagen.” The model adds an explanatory absence, even though the material instructions explicitly say an absent activity is not itself a story. Household position does not establish lifelong absence of siblings or rivalry.
- All five positive child-health lives elaborate their grouped general self-assessment into being strong/energetic, often illustrated by running. That is a narrow repeated fictional choice, not five independently observed strength measures. Such ordinary elaboration can be compatible; it should not be confused with a proven medical contradiction or banned wholesale.

The final writer also contributes: Astrid's painting, apple picking and parental help provide usable material, yet the finished portrait adds “naturlig fallenhet” and effortless cultural navigation. Improving life notes therefore must be judged through **all eleven final fields**, not only the intermediate material. More notes, words or links cannot pass the experiment by themselves.

## A separate, concrete schema ambiguity

The actual system says “Använd base:-id för grundfakta” and later that anchors can be “base:-id”. No enumerated base-ID list accompanies it. Elias literally emits `base:-id` in first-response `details[0].anchor_ids`. Saga emits `base` in two notes and an empty `component_ids` for an empirical base-background fact. The accepted `life.json/validation_attempts` logs those precise errors; both cases require a second life call. These are not evidence that the stories need another editorial review.

A bounded repair is to supply the valid base-reference IDs from code, or replace the ambiguous placeholder with real examples such as `base:background` and `base:kommun`; keep empty anchors valid for ordinary fiction. The two initial-prompt locations are `src/rich_pipeline.py:79` (major-attribute references) and `:81` (detail references); valid keys come from `base_context` at `:262`, and `validate_life` constructs their `base:` identifiers at `:582`. `src/rich_material.py:29` separately permits links to related detail IDs and does not need to be narrowed. The observed failures are preserved in Elias's `life.json/validation_attempts/0/errors/0` and Saga's `life.json/validation_attempts/0/errors/0..2`, under the stage directories listed above. Suggested initial wording: “Använd prefixet base: följt av den faktiska nyckeln i base, till exempel base:background eller base:kommun. base och base:-id är inte giltiga id.” Never silently repair raw outputs or invent an empirical link. Keep historical prompt reconstruction possible. If later combined with a comparison, apply the same schema clarification to both arms before freezing; it is an operational fix, not a literary treatment.

## What has already been tried

- [Life-material revision](LIFE_MATERIAL_REVISION_2026-11-29.md): action-based passages, two connected examples, family links and v1 final writing. Current concrete notes add connected-thread instructions and seeded openings. First-person notes must not become another version of “connect these actions”.
- [Continuous account](CONTINUOUS_LIFE_RESULTS_2026-11-29.md): four people, fresh paired material and final writing; a **third-person** continuous account instead of indexed notes. Not promoted. Asha lost particular actions; adult praise remained. `src/rich_life_account.py` explicitly says “i tredje person”.
- [Composition](PORTRAIT_COMPOSITION_RESULTS_2026-11-29.md): writer reuse permission and overview-last order; no common winning arm. [Material position](MATERIAL_POSITION_RESULTS_2026-11-29.md): writer story material moved to the end; not promoted. Neither changed the life-stage speaker.
- [Decoding](DECODING_RESULTS_2026-11-29.md): writer temperature/thinking factorial, unchanged life material; no adopted settings. Full writer examples, compact/canonical/adjacent frames and meaning22 also targeted later writing, not a first-person life voice.

A scoped search of `src` and research Python/Markdown/text methods found no executed first-person, jagform or fictional-interview **life-generation** condition. Research references to real interview-grounded agents are not an implementation, and their empirical results do not validate invented interviews. This is bounded novelty evidence, not a claim to have exhausted every historical artifact.

## Untested hypothesis, deferred

Change only the speaker of `details[].text`; do not add an interview stage, Q&A script, required topics, scene slots, emotional target or extra summary. For example:

> Skriv texten i details i jagform, som den fiktiva personens egna minnen och iakttagelser. Detta är påhittat livsunderlag, inte verkliga intervjusvar. Övriga fält och metadata har samma form och betydelse som tidigare.

This changes whose perspective supplies the material, rather than requesting more vividness. The embedded illustrative action currently uses “hon”; either leave it explicitly as a content example or change only its grammatical perspective, with that exact difference declared. Do not simultaneously add new example stories or change note counts. Keep ordinary fictional detail legal, and preserve source/fiction provenance; saying “jag” must not upgrade a model invention to empirical self-report.

**Risks:** first-person self-praise, repetitive “Jag är …”, a caricature of a child's voice, unnecessary invented motives, or unchanged final narration despite improved material. A first-person condition is inappropriate as an automatic universal rule for infants or people whose communication ability is unknown. Start with already verbal-age cases; this is an applicability limit of the diagnostic, not an exclusion from the dataset.

If this hypothesis is revisited after the family/activity work, a minimal falsifiable design would use fixed existing people, fresh paired life calls and unchanged v1 final writing. Three people would require 12 calls, two existing stages per arm/person, not an added pipeline stage. Keep full factual inputs, output schema, selection and sampling settings equal; review material preferences separately from whole-portrait preferences and preserve failures. Neither a cohort nor a dispatch is declared here. Family/activity grounding takes priority; no first-person experiment has been prepared or executed by this note.

## Actual provider settings and budget

All eight recorded life responses, including two schema retries, use `nvidia/google/gemma-4-31b-it`, temperature **0.7**, `max_tokens:8192`, `stream:false`. Requests contain **no top_p, top_k, reasoning_effort or chat_template_kwargs**; provider defaults for omitted options are not established here. Receipts report zero reasoning tokens and all finish with `stop`. First completions use 1,784–3,196 tokens including JSON; no output-length exhaustion explains the sparse notes. Do not raise limits or alter decoding simultaneously with voice. Preserve the full completion allowance and use the existing exact request-budget check before any future dispatch.

## Checked artifact bindings

- `src/rich_material.py`: `40e71134107083238e49e9ed96301be0bcde17930a010dfe1857cc925464875f`
- `src/rich_pipeline.py`: `56bfb764fa35bc42e173e18971d973009d44aefa63f8643bf0d95b1a71b7cb33`
- `src/inference_client.py`: `0dc3d72c6497b62fa9b19b857f158f8ee4beea7c325effc03f9fd7d4be29335f`
- `artifacts/rich/gemma_child_health22_check/profiles.jsonl`: `7822c2c76c575187f504c5c267ae25fa2679eb4cf1311a675afeb22b90905e2e`

No inference, production edits or generated-text edits were performed for this diagnosis.
