# Concrete life notes and sampled background openings

Status: implemented as an opt-in method; narrative improvement requires a fresh paired reading. This note does not claim that more notes by itself produces better biographies.

## What this experiment changes

The preferred Gemma v1 inputs for Stig and Julia contained 32 and 35 short notes. Useful material included Stig's daughter buying theatre tickets, the chain from walks to photographs to emailing family, Julia helping Leo read and giving him a high-five, and the friend she sits beside at lunch. Those inputs also contained repetitive absence statements and decorative object colours; they are examples of useful material, not a wholesale target to copy.

The later `gemma_life_material_v1_fresh8` inputs instead had roughly 4–9 thematic passages. Some were coherent but already resembled topic summaries. Splitting material into actual small observations gives the final writer more useful choices and lets connected actions survive without requiring the whole thematic passage. It does not require a scene, conflict, trauma, eccentricity or reassuring conclusion for every person.

`src/rich_material.py` supplies replacement material-method guidance. Root integration must replace the old initial material paragraphs and their instruction to make every detail a connected passage; source limits, family accounting, timeline and provenance requirements remain in force. The existing method stays available as the `connected` alternate. The new method is `concrete-notes`.

The prompt suggests about 20–35 distinct notes and approximately 600–1000 words when there is enough material. Both are directions, not validation thresholds or quality scores. Infants and limited daily lives can need less material. Some notes can be independent; some can form action chains. Age, a quiet life, and the available story determine the useful amount. No topics receive a fixed allocation.

## Opening choice

The generator may mark a detail with the optional boolean `entrypoint_candidate`. A few genuine alternatives should come from that person's actual material. The marking means there is substantive content to begin with, not positive sentiment: an established bereavement or separation can qualify. Pure negative survey answers, narrator praise and instructions should not be marked.

`choose_entrypoint(life, person_id, seed)` selects only explicitly marked notes with `origin == "fictional_elaboration"` and nonempty text. It assigns each candidate ID a deterministic hash priority using the method version, person ID and seed, and chooses the lowest. It never chooses a predefined topic or uses demographic, prevalence or sentiment weights. Reordering notes or adding an ineligible note does not change the choice. Adding an eligible alternative can change it. The full life hash is separately recorded, along with candidate IDs, priorities, chosen ID, text, anchors and exclusion reasons. The function does not mutate the life record.

`prompt_entrypoint(plan)` returns a compact Swedish writer instruction for `redaktionell_ingang`. Bakgrund och sammanhang should begin in the selected note's content, using its own wording, then develop relevant context and history. The selected opening is not permission to lose education, important relationships or previous experiences. Those can appear naturally in that field or elsewhere. If there is no eligible note, the plan explicitly records no choice and the writer remains free to find a natural beginning.

The full selection plan belongs in the receipt. The compact writer projection omits the hash priorities and excluded candidates. Replay validation should recompute the plan from the recorded life, person ID and seed, or compare against the corresponding recorded inputs; the projection alone is not an integrity check.

## Contract and validation limits

- `MATERIAL_VERSION`: `rich-life-material-notes-0.1`.
- `ENTRYPOINT_VERSION`: `rich-background-entrypoint-0.1`.
- `material_contract()` records both versions and the exact material prompt SHA-256.
- `validate_material_annotations(life)` checks optional boolean annotation types. Existing pipeline validation still owns the life-record shape.
- No count threshold, negation regular expression, emotional classifier, inferred demographic correlation or extra model call is added.

Annotation quality remains a model judgment. A wrongly marked, fictional-labelled absence can still be selected; a regression test explicitly preserves visibility of this limit rather than pretending semantic validation occurred. The scheme also cannot guarantee that the writer follows the selected opening or writes good prose. Those are reading checks, not facts established by the deterministic selection tests.

Fourteen focused tests cover exact note preservation and nonmutation, deterministic replay, variation across seeds and people, order stability, demographic independence, source-only absence exclusion, bereavement eligibility, explicit no-choice, content hash changes, annotation errors and writer guidance. The tests use short useful excerpts from the preferred Stig/Julia material as fixtures; they do not require local inference artifacts.

## What to read in the next sample

Compare all eleven fields with the actual new life material and with the preferred v1 control. Check whether concrete relationships and linked actions survive, whether the background openings actually differ, whether important history remains somewhere, and whether ordinary behaviours still inflate into praise. Check source scope and family chronology independently. A larger count of notes or a greater number of different opening IDs is not by itself evidence of a better portrait.

## Pre-inference integration review, 2026-11-29

Independent inspection covered `rich_pipeline.py`, `rich_generate.py`, `rich_styleguide.py` and the new material module. Seven integrated pipeline tests, seventeen style-guide tests and fourteen material tests passed. No inference was used for this review.

The preferred v1 system prompt remains exactly SHA-256 `14b5407150c870be2730ecad7b686dda39e292abe7227de21263bd43d7e6e16b`. The new life method replaces the competing passage guidance while retaining the source, ledger, timeline and family instructions. Work precedes life and prose, with the same canonical work context supplied to both stages. Unknown occupation makes no work inference call; an explicit catalogue mismatch is retained without dropping the person. A transport interruption after work resumes without generating work again.

A direct concrete-notes-only check made exactly two calls through an offline client, life and prose, then resumed without further calls. The projected opening matched its recorded choice and the returned contract declared context version 0.3. All 642 selected assignments across the preceding eight-person sample preserved their required raw fields and order under the precise context projection. This checks transport of constraints, not model obedience.

Review found one API-only contract inconsistency: direct `write_person_prose(..., precise=True)` without either work or an entrypoint could declare the older generation context despite sending the new payload. Root fixed this by rejecting that unsupported combination before inference and deriving precise context from the presence of work or an entrypoint. The new regression test passes. The planned CLI combinations were unaffected.

The opening plan is verified against the actual life and declared seed before writer inference. Export must independently verify that same relationship when replaying the plan; merely calling the compact prompt projection does not establish it. No remaining integration blocker was found in the reviewed route. Work-role meaning, annotation quality, preservation of important history and resulting portrait quality remain sample-reading questions.
