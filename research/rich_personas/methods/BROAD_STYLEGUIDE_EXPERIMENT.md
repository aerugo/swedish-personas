# Broader Swedish style-guide development test

Recorded before inference on 2026-11-29. This follows the user's assessment that
`gemma_styleguide_v1_8k` improves the prose and detail. Preserve that direction.

## Cohort and intervention

Use every completed person in `dev05_connected16` except Stig Nilsson and Julia
Abied, the two already used for style-guide tuning. This yields 13 people in the
original sampled order. Account separately for the original failed infant case;
do not replace it or count it as a success. This is development reuse, not a new
population sample or a holdout. No person is selected for expected writing quality.

Keep each person's sampled base, component assignments and saved life record
exactly. Existing life conflicts are recorded separately in the input review.
They are neither silently repaired nor attributed to the new writer. Freeze new
narrative selections with seed 0: dev05 did not have these selector receipts.

Use the actual `src` writer implementation with the exact successful v1 guide,
Gemma `nvidia/google/gemma-4-31b-it`, temperature 0.7 and an 8,192-token output
budget. The writer gets all non-excluded fictional passages, including those not
selected for emphasis. Keep absent traits as constraints. Preserve whole fixed
life fields; do not introduce person-specific corrections into production code.

No new classifier, component editor or life generation is run in this controlled
writing experiment. The production classifier remains score-1-only. One writer
stage per person, with existing JSON/schema retries only; preserve every outcome.
No style judge or automatic revision follows. The new writer is opt-in in the real
generation CLI while the broader evidence is being assessed.

## Review before claiming improvement

Read all eleven fields of every completed person and compare with the old portrait
and underlying material. Review prose quality and richness as outcomes in their
own right: scenes, relationships, actions, particular preferences, continuity and
enough development to imagine the person. Length and retained terms are diagnostic
measurements, not substitutes for this reading.

Distinguish clear Swedish errors, factual scope loss, new contradictions, inherited
conflicts, omissions and editorial preferences. A warm or interpretive sentence
does not fail a portrait. Ordinary competence labels should not routinely replace
the actions that establish them. Check for inventories of absent traits, mandatory
positive endings, repeating origin/religion backgrounds and repeated field material.

For richness, revisit the existing omission report: childhood parental loss,
political discussion, education before retail work, family arrangements, named
friends, practical volunteering, and small irritation. Inclusion is selective;
the review does not demand that everyone mention every characteristic. Distinguish
an unselected common detail from a selected uncommon trait that vanished. Do not
reward an invented offence for merely matching a broad conviction-history anchor.

Archive the frozen inputs, prompts, current source, full responses, all resulting
biographies, failures, token receipts and per-person reading. The HTML report must
show complete biographies, explain the pipeline changes and distinguish production
code integration from population/quality acceptance. Follow with fresh life-and-text
generation and export/work-profile checks once the writer direction is supported.
