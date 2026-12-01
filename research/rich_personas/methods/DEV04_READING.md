# Development 04 reading and adjudication

Completed run and initial full-profile reading, 2026-11-28. Codex qualitative
reading, not human validation. Population and release evaluation remain open.
Same four sampled people as dev03; identical earlier requests may be replayed
with explicit receipt lineage. This is development evidence, not fresh evaluation.
Original receipts are retained under `artifacts/rich/dev04_smoke/`.

## Early life-stage observations

- The corrected validator accepts links between existing fictional details. Julia
  and Stig now reach life review after failing the old validator. Their earlier
  model outputs were not silently replaced with new people.
- Julia's reviewer calls *flöjt* versus *blockflöjt* a contradiction. This is a
  broad term versus a specific instrument, not an established contradiction;
  making the wording consistent is optional clarity, not a realism requirement.
- The same reviewer recommends replacing church attendance at midsummer with
  Easter because midsummer is supposedly not a church festival. The
  [Church of Sweden's own explanation](https://www.svenskakyrkan.se/johannes-doparens-dag)
  explicitly describes services on Midsummer Day and the following Sunday.
  Therefore the claimed incompatibility is not established. This source does
  not establish an attendance rate or say that Julia is representative. The
  repair nevertheless follows the suggestion. Preserve this as an example of
  unnecessary normalization by the reviewer/repair pair.
- Stig's frequent political discussion at a monthly lunch conflicts with the
  sampled less-than-quarterly political discussion. The repair reduces the
  lunches themselves to a couple of times a year. A smaller correction could
  preserve monthly contact and vary the conversation. The observed repair is
  coherent but unnecessarily changes a working relationship detail.
- Stig's sleep and long-term nicotine negatives were marked `derived` with empty
  anchors. Review correctly notices that the underlying measures are narrower.
  Provenance validation currently permits an empty anchor list on derived
  ordinary details; this remains a gap, distinct from permission to invent
  ordinary fictional details.

## First prose, before final refinement

Julia has an identifiable school and home life: a brother, friend, dog, Minecraft,
reading, riding and swimming, with small household habits. It is more concrete
than a registry paraphrase and does not require trauma or a moral conclusion.
Several supplementary fields remain very short; the final revision and full
comparison are still pending. Pink accessories and a star-patterned pyjama are
possible details, but should be watched across a larger sample for formulaic
gender/age patterns rather than prohibited in this individual.

## Completed output and full-profile reading

All four original IDs completed; all 44 text fields are populated. Final word
counts are Julia 377, Stig 486, Anton 512 and Martin 509. Only Julia meets the
provisional model threshold. All final fields have now been read by Codex.

- Julia has the clearest connected relationship, through Leo and the household
  routines. Several supplementary fields remain short. The final reviewer objects
  to cycling to activities because it was not stated in the life record and
  assumes parental transport is typical; neither establishes a contradiction.
  It also asks for several school facts to be repeated in the school field despite
  their already appearing elsewhere. Correcting these supposed errors is not
  necessary to preserve the person.
- Stig has adequate breadth but often reads as an activity inventory. There is
  little particularity in his friendships or former archive work. The reviewer
  wrongly treats sending a Valentine card to grandchildren as a cultural problem;
  the revision substitutes the daughter and therefore changes a fixed detail.
  The next review flags that mismatch. Its new-major-attribute list also contains
  a family item whose own reason says it is already recorded and not an error.
  The reviewer compares Stig unfavourably because a v3 example has medical problems
  and friction; neither is a requirement for a rich, comfortable life.
- Anton's arrival age is corrected from 16 to 17, matching the timeline. Job
  applications become slightly more concrete, but descriptions of the relationship,
  cooking and craft projects remain generic. The revision removes a budget app and
  personal motivations after unsupported criticism of fictional causal links.
  The result is coherent but does not yet paint a sufficiently individual person.
- Martin has useful connected work material: early shifts, butchery, home meat
  drying and mentoring. Phrases such as “besitter en hög teknisk skicklighet”
  still sound formal and generic. Volunteer work and political interests are
  abstract. The final reviewer claims the economic situation repeats three times;
  the explicit financial description appears in the main portrait, so that count
  should not be accepted without locating the claimed repetitions.

This reading supports a change to the writing recipe: develop existing ordinary
relations and activities rather than translate many questionnaire positives into
separate sentences. It does not justify adding hardship or insisting that every
ordinary detail be surprising.

## User-selected change after this run

The user rejected a proposed original/revision comparison loop on token cost.
Recipe 0.5 instead gives the assembled base/components one short believability
rating; only the lowest category invokes the component editor. Long life/prose
reviews become diagnostics, not automatic rewrite orders. Dev04 remains intact as
evidence of the previous repair approach; it is not relabelled as a classifier run.

The subsequent Gemma classifier diagnostic read these four complete biographies:
Stig 5, Julia 5, Anton 4, Martin 5. These high plausibility scores do **not** resolve
the richness findings above. The ten authored routing controls matched their
expected behavior; all 14 calls generated 108 completion tokens and used 11,937
prompt tokens. See `artifacts/rich/believability_diagnostic_v1/summary.json`.
