# Focused v1 revision, 2026-11-29

The preceding goal turn made progress: the real optional writer, complete
13-person comparison and editorial reading exist. The v1 direction remains
the user-valued reference; completion of the full persona goal remains open.

## Before inference

Compare the full thirteen-person `gemma_styleguide_broad13` cohort with a new
`swedish-guide-v3` writer response for each person. The new run uses exactly
the same payload, assignments, life material and archived narrative selections.
No person is removed for quality, and no input contradiction is silently fixed.
The two previously tuned cases and original infant failure stay accounted for.

Only two prompt passages change: a paragraph about allowing concrete actions
to stand without grading the person, including age-appropriate language for
children; and the disposition paragraph offering a substantive relationship,
choice or present circumstance as a possible background entrypoint. Warmth,
interpretation and birth/upbringing openings remain legitimate choices.
The exact v1 prompt remains available unchanged. The weaker v2's selected-only
projection, compressed inputs and extra examples are not adopted.

Use the same Gemma model, temperature 0.7 and 8,192 maximum output tokens.
Call the real `write_person_prose` stage. One answer per person, with existing
format retries only; no extra planning, grading or prose-revision model call.
Archive prompts, code, unchanged-payload checks, raw requests, usage and errors.
This is a stochastic development comparison, not a causal-effect estimate or
independent validation cohort.

## Complete-portrait reading

Read all eleven fields and both lists. Record separately the quality of the
portrait, useful creative details, retained relationships/history, language
errors, narrator habits, absent-trait inventories and factual scope. Length,
first-word diversity and lack of forbidden phrases cannot establish quality.
One interpretive phrase does not invalidate an otherwise good portrait.

Pay particular attention to Liam's irritation, sibling play and who reads;
Martin's father-loss, skilled work, political conversation and cooking for
others; Alva's education/history without moral uplift; Patrik's comfortable
life and practical work; Caroline's family and client relationships. Read the
other eight just as fully. Keep Stig and Julia Abied's valued v1 texts as a
separate reference rather than adding them to this cohort after outcomes.

If the background structure remains uniform, the result is evidence that a
general instruction to vary is insufficient across independent calls. The next
candidate may use a logged seeded entrypoint drawn from each person's actual
material, without another model call or fixed demographic templates. It is
not implemented or assumed successful in this experiment.

## Separate integration work

New-style export support is developed independently, retaining full lineage
checks. A concise age-coordination clarification is added to LIFE_SYSTEM for
later fresh end-to-end generation. It applies age subtraction to birth, not
adoption or joining a household. Neither change affects the fixed-life writer
comparison. Current source-scope instructions are audited separately in
`LIFE_SCOPE_READINESS_2026-11-29.md`; prompt coverage is not proof of compliance.

Fresh end-to-end generation, actual export/task profiles, larger fresh-sample
acceptance and population validation remain outstanding gates.
