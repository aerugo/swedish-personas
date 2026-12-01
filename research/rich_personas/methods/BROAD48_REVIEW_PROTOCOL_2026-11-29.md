# Whole-person reading for the fresh 48

This offline preparation supports the frozen pipeline checkpoint. It does not
generate, revise, score or approve biographies. The user’s preferred Stig/Julia
portraits remain positive style references: connected actions, relationships and
history, warmth and useful detail. Their known language/factual errors are not
targets. Older baseline restrictions on fictional elaboration are historical;
the current request permits compatible invented everyday detail. No quota of
hardship, scenes, topics, length or emotional resolution is a quality criterion.

## Build and divide the reading

From the repository root:

```sh
.venv/bin/python research/rich_personas/methods/broad48_review_bundle.py \
  --run artifacts/rich/gemma_v1_broad48_checkpoint
```

Add `--person ID` for an early single-person packet before `profiles.jsonl` exists.
This writes `RUN/review_bundle/early/ID/`; the final full bundle writes to
`RUN/review_bundle/`. An explicit `--output` can preserve a later snapshot.
Different contents never overwrite a prior reading snapshot. The helper checks
the existing report's diagnostics/reading hashes, rejects conflicting individual
and indexed profiles, and does not write pipeline outputs or issue model calls.

The index assigns sampled ordinals round-robin to three reviewer slices. A
48-person complete run gives each reader 16 people. Failed and pending people
keep their places rather than being replaced by convenient completed portraits.
Each readable Markdown packet starts with all eleven texts and both lists,
then displays the life record, shared work, entrypoint, base facts and component
summary. The corresponding JSON preserves the complete profile context, original
sampled row, source catalogue and selection/provenance records. Receipt links and
hashes are included; private reasoning is not copied into the reading packet.
`references.json` carries both full preferred portraits and the user’s Fredrik
target, with their source hashes and the limits on how to use them.

## Read the portrait, then trace what matters

Read every field and both lists for the same person before judging the result.
Record whether the whole portrait is specific, coherent, believable and written
in natural Swedish. Look for relationships and actions that connect across
fields, significant history, and details that tell us something about the person.
Comfortable lives and warmth are valid. Separate genuine errors from moderate
editorial preferences; concise writing is not automatically sparse, and more
words or more notes are not proof of richness.

Then compare the final portrait with its own base facts, component assignments,
life material, work and narrative selections. Trace significant uncommon traits
through original assignment → editor → life → priority → final text. Keep
omission, flattened realization and changed meaning distinct. A common fact may
be omitted; a selected priority is not a demand to repeat every fact. Preserve
compatible ordinary fiction, including small frictions, without treating every
unsourced detail as an error. Major invented attributes and causal claims need
separate scrutiny.

Pay attention to the known consequential boundaries: education duration versus
age, diagnosis/screening and observation periods, frequency bins, food equivalents,
current versus lifetime states, own versus resident children, explicit linked
family arithmetic, established work and registered housing. PGSI does not assign
diagnosis status; a generic health reassurance is unsupported where health is
unassigned, but does not establish illness. Registered property categories do not
prove personal ownership, homelessness or a reason for special housing. Family
validation only checks the relationships and arithmetic it actually represents.

For each person retain a small number of meaningful strengths and problems, with
exact quotes, legacy field names, JSON pointers and source hashes. Record the
six baseline dimensions in prose—richness, individuality, continuity, plausibility,
Swedish and emotional framing—without inventing a validated numeric score.

## Denominators and interpretation

The bundle reports expected, sampled, saved, complete, failed and pending counts
separately. Completeness requires eleven nonempty text fields and two string lists
(an empty list is a valid list); it is not quality acceptance. For all 48 complete
profiles, field/list totals are 528/96. Early packet counts describe files at read
time, not terminal execution status. A saved complete profile can still have a
failure record, which remains visible.

`selected_components` means post-editor assignments, not narrative-selected
content. Component counts therefore distinguish sampled assignment, post-editor
assignment and saved anchor selection, each with its own denominator. Generic
eligibility and semantic mention counts remain null: absence of an assignment is
not evidence of a negative state or an eligible denominator. For a targeted
retention finding, obtain the denominator from that component's saved evidence
and explicitly state which assigned/selected cases were read. Neither mention
rates nor a 48-person sample certify population prevalence. Challenge cases and
the separate large structured-draw audit must remain separate.

## Save readings and display the result

Individual reading files can use:

```json
{
  "id": "persona-id",
  "method": "agent editorial reading; no new model judge",
  "source_sha256": {"review_bundle/early/ID/people/ID.json": "..."},
  "coverage": {"fields_read": ["all eleven legacy field names"], "lists_read": ["skills_and_expertise_list", "hobbies_and_interests_list"]},
  "summary": "Whole-portrait judgment, with material strengths and limitations.",
  "findings": [{"classification": "strength or source_error or editorial_reservation or omission", "field": "persona", "comment": "...", "references": [{"binding": "packet", "json_pointer": "/biography/texts/persona", "quote": "exact excerpt"}]}]
}
```

After terminal generation, consolidate the readings into `RUN/editorial_reading.json`
with `profiles_jsonl_sha256` (the raw final file's SHA-256), `summary`, `scope`, and
`findings: [{title, description}]`. Extra fields should preserve reviewer identity,
coverage/denominators, original reading-file hashes and unresolved disagreement.
The existing `rich_report.py` renders this as a distinct editorial-reading section
and rejects a stale profile hash. These are agent judgments, not independent human
validation or an automatic production-quality certificate.

The report's pipeline section now recognizes recipe 0.16 and explains housing,
PGSI wording, context budgets and dispatch recovery only when the saved registry
or manifest declares their corresponding contracts. It describes implemented
behavior, not achieved writing quality. `audit_rich_narratives.py` remains the
separate mechanical assessment: field/phrase counts, saved usage and material
diagnostics, including limitations. Do not replace whole-portrait reading with
those counts or imply that the pre-prose plausibility classifier approved prose.
