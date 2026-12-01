# Preferred v1 writer on 48 fresh sampled people

The preferred Gemma v1 prose and detail remain the reference. This checkpoint
kept its exact system prompt, full writer input, temperature 0.7 and 8,192-token
output allowance. It generated new life/work material from the real pipeline,
rather than reusing the original Stig/Julia material. It does **not** establish
equally rich results across new people or an accepted production recipe.

## Execution and delivery

- Seed 2026112931, narrative seed 0; 48 sampled people, no replacements or response
  replay. The recorded prior inventory finds no overlap with its 54 canonical IDs.
- 37 complete portraits, 407 nonempty text fields and 74 lists. Median length is
  658 whitespace-separated words across the eleven fields. Length is not a
  richness score. All text/list values match saved writer responses exactly.
- Eleven people have no finished biography: eight life-repair requests and one
  initial writer request were blocked before dispatch by context checks; two
  life requests were interrupted at the first local command's 30-minute limit
  without saved responses. The continuation did not resend them. Every completed
  profile from the first invocation retains its original bytes.
- 167 received responses report 3,172,173 input and 269,650 output tokens,
  3,441,823 total. Provider work/cost for the two missing responses is unknown.
  The append-only failure log keeps all 16 events, including repeated resume
  errors for the same people; these are not additional provider responses.
- All 48 input-component classifiers returned scores 2–5: no component editor
  was invoked. The 576 classifier output tokens are a cost observation, not
  evidence that all combinations were correct. These scores precede writing.
- All 23 assigned workers received work responses; 16 occur among the completed
  biographies, with 76 task assignments shared by life and writing. The completed
  subset is not a replacement population sample.
- The real `rich_export.py --allow-development` correctly refuses an incomplete
  sampled cohort. No Parquet delivery is claimed and no sample is narrowed to
  force one. The HTML and original JSONL are inspection artifacts.

The [execution audit](../../../artifacts/rich/gemma_v1_broad48_checkpoint/execution_audit.json)
verifies frozen code/source/tokenizer/work assets, request guards, saved usage,
resume preservation and exact writer fidelity. Its passing integrity checks do
not approve literary quality or source interpretation. The
[export refusal](../../../artifacts/rich/gemma_v1_broad48_checkpoint/development_export_attempt.json)
is retained separately.

## What survives, and what still fails

Codex reviewers read all eleven fields and both lists before consulting the life
and source records. Exact quotations, values and file bindings are verified;
the judgments remain Codex editorial readings, not independent human validation
or a new model-judge stage in production. Findings distinguish clear errors,
unresolved circumstances, omissions, compatible fiction and editorial preferences.

Useful specificity is present. Johanna's care work, museum visits with Erik,
babysitter-enabled meals and audiobooks during laundry connect activities with
people. Simon's procurement materials, pets beside his computer and motorboat
awaiting repair give him ordinary substance. Children and infants have shared
reading, songs, sibling irritation and small actions; they do not need an adult
history or manufactured hardship. Unusual combinations of religious practice,
belief, health and finances are often compatible and were not treated as errors
just for being unusual.

The wider output is uneven. Some overviews and ambition fields describe calm,
balance, resilience or competence instead of developing particular actions.
Some difficult lives make almost every hobby a coping mechanism. Several food
fields contain little food. The underlying notes often already summarize an
activity rather than supply an interaction. Preserving the v1 writer therefore
does not guarantee preservation of the original examples' richness. Neither
more notes nor more words solves this selection/material problem.

Concrete source defects also remain. In Oscar Kalkan's text, the defined
14,000-kronor cash margin becomes a few thousand; his recent holiday shifts into
earlier years. Meal affordability can lose its vegetarian alternative and become
a preference to spend less. Barbro Sandberg's rare reserve visits become weekly,
and a no-library-visit assignment becomes library errands. Other reservations
are narrower: compatible fictional motives or histories are permitted, while
claiming them as statistically derived is a provenance problem. Positive
self-rated health or wellbeing must not be counted as Pollyanna bias when it
was actually assigned.

Family checks catch some errors but miss object-valued `timeline.event` entries
whose links should be in `family_event`. Christer and Camilla have inconsistent
birth arithmetic in the life records; the finished text does not necessarily
repeat those wrong ages. Other households retain correct child counts but leave
social parenthood or a married/sambo arrangement unresolved. A diagnostic with
zero linked events is not a complete chronology check.

## Selected uncommon details

The separate inventory includes every narrative-selected anchor with a saved,
reviewed-adapter event probability at or below 10%, retaining its population,
period, conditioning and empirical/model-assumption basis. This is not a
whole-person likelihood or always an all-Sweden marginal. Unknown-prevalence
salient details are kept separately, not added to this denominator.

Across the 37 completed portraits, 46 eligible selected anchors occur in 24
people. Reading finds 39 retained and seven partly retained in life material;
the biographies retain 33, partly retain ten and omit three. The omissions are
Anders's clothing-affordability constraint, Oscar Kalkan's May Day participation
and Malin's demonstration. Oscar's separate no-demonstration assignment also
creates an unresolved same-window input conflict; blindly restoring the missing
event is not the solution.

These are semantic reading outcomes, not an automated mention score or an
acceptance threshold. Partial realization does not require survey wording in a
biography. Common attributes may be omitted, and not every selected fact must
be repeated. The result nevertheless shows losses between source, material and
writing that a selection log alone cannot detect.

## Next changes, bounded by this evidence

1. Preserve the preferred writer, warmth and ordinary invention. Do not reopen
   the already unsuccessful ordering, example, continuous-account or decoding
   variants as prerequisites for progress. Improve consistency without making
   every sentence plain or demanding a scene in every field.
2. Version and test JSON serialization that removes whitespace outside strings
   without dropping facts, changing values or reducing output allowance. An
   offline probe makes seven earlier blocked requests fit; it is not live prose
   validation and was not applied to this run. Retest all blocked shapes, then
   use a small explicit development check before another fresh cohort.
3. Close the demonstrated typed-event validation gap. Keep unknown ages, null
   links and unusual valid families possible; do not silently repair ages or
   pretend that unlinked free prose has been checked.
4. Resolve source meanings before expanding the prompt. Preserve affordability
   versus behaviour, current versus lifetime states, screening versus diagnosis,
   and actual activity versus ability to afford it. Declare target periods and
   detect the May Day/demonstration subset conflict; do not invent a measured
   joint from mismatched marginals. Keep household-role issues visible.
5. Keep the separate richness requirement open. Use complete portraits and
   meaningful retained relationships/actions to assess changes to material or
   selection. Do not count every ordinary invented detail as an error or solve
   omissions by compulsory topic coverage. No routine second writer or costly
   revision-comparison loop is justified by this checkpoint.
6. Require a complete real export and later fresh evaluation of the changed
   recipe. The separate 10,000 structured-draw audit tests implementation and
   declared dependence sensitivity, not post-writing distributions. These 48
   observed people are now development evidence and cannot be reused to claim
   untouched confirmation.

The [HTML report](../../../artifacts/rich/gemma_v1_broad48_checkpoint/report.html)
contains the untouched biographies, source/life/work records, pipeline changes,
failure ledger and consolidated reading. The [plan of record](../../../docs/RICH_PERSONAS_POR.md)
keeps production, population and richness acceptance open.
