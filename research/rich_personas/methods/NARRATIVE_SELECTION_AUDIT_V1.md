# Independent reading of narrative selection audit v1

2026-11-29. Read-only review of
[`narrative_selection_audit_v1.json`](../../../artifacts/rich/narrative_selection_audit_v1.json),
the audit code, the frozen selector, original sampled assignments and 15 old life
records. The audit's four recorded hashes match their files. No source code or
live generation was changed by this review.

## What the result establishes

Across 16 fixed people × 300 emphasis seeds, selection varies without changing
the supplied facts or depending on assignment order. Source-based p≤.10 events
were selected 86.85%; p≥.20 events 40.28%; primary absence-state candidates 2.99%.
There are only **26 source-based rare person-events and three model-based rare
person-events**, repeated across seeds—not thousands of independent rare people.
These comprise 19 distinct ID/state pairs. The test establishes editorial draw
behavior for this panel, not Swedish prevalence, subgroup coverage or faithful
realization in prose.

Anchor count: median 24, mean 21.35, 95th percentile 34, maximum 43. The overload
diagnostic fires in 756/4,800 plans (15.75%). Adult seed-zero counts still range
from 19 to 39; sparse child surveys account for the lowest counts. A low child
anchor count does not require a sparse portrait: ordinary relationships and
history remain eligible in the life stage.

## Source scopes checked

No reviewed example receives rarity from a full demographic joint cell, exact
compound value, boat-object rate or volunteer-parent conditional. Examples:

- Anton/Martin's theatre/LARP uses 5% **annual participation**, not the smaller
  frequency-bin probability. Their actual frequency remains in the content.
- Political-movement volunteering uses the 8% source marginal, not the much
  larger conditional share among volunteers.
- ULF hardship items use their original person marginals, such as E216=3.7%,
  rather than the sampler's resource-state conditional draws.
- Martin's higher stress severity uses a 1.8% conditional/derived source cell;
  this is labelled accordingly, not described as a national rate or diagnosis.
- Alva's 4.8% registered-history event retains its bounded cohort/reference
  window and transport status; it does not establish a specific offence.
- Childhood parental loss uses the modelled **any-parent** probability 3.97%,
  rather than a tiny both-parent intersection. Wilma's Buddhist affiliation uses
  a declared 0.25% model prior, not an observed national estimate. The unresolved
  affiliation-conditioning caveat remains explicit.

One provenance presentation issue remains: a `source_eligible_marginal` result
also copies the sampler's `conditioning` object. For example Stig's photography
prevalence is .73 from raw national bins, while the copied age cell is .63.
The calculation is correct, but future receipts should distinguish
`prevalence_conditioning` from `sampling_conditioning` to avoid implying that .73
is that age-cell estimate. The current field/basis already identifies raw input.

Unknown prevalence is deliberately common: negative responses, composites,
objects and unreviewed families share that status. Therefore 1,058/1,552 unknown
candidate prevalences should **not** be presented as 68% unsupported factual
assignments. Lack of a reviewed narrative-rarity conversion is a different issue
from lack of source evidence.

## Actionable issues for a subsequent revision

1. **Entirely missing composite gets a family floor.** Johanna's household
   position is `{household_type: SAKNAS, position: Bovri}` and both displayed
   labels say `uppgift saknas`. It receives the .72 family-context floor and is
   selected at seed zero. Suppress narrative priority for this known all-missing
   combination while preserving the original constraint record. Do not suppress
   genuinely mixed-known/missing household records or invent a household.

2. **The negative-rate summary excludes negatives inside selected groups.**
   Seed zero has 37 primary negative candidates but 50 selected underlying
   negative assignments: seven grouped units carry 13 additional negatives.
   Boat nonownership or nonuse can be essential to distinguish use from ownership.
   In contrast, selecting Julia's dog also carries `no cat` and `no small pet`;
   those absences usually add no substance. Audit underlying facts separately and
   distinguish an essential scope-preserving negation from an incidental sibling
   absence. This is not a rarity inflation bug; it is extra writer payload that
   should not become a list of compulsory denials. Wilma's childlessness and zero
   own-child count also merit exact-overlap review, while own-child versus resident
   child counts must remain distinct.

3. **Old-life replay is larger and weaker than the anchor summary alone suggests.**
   It selects 384/529 old details (72.59%). The combined writer priority list has
   29–70 objects after anchors, details and timeline are included. Of 357 selected
   anchors for people with old lives, 174 (48.74%) have no linked passage. These
   facts remain visible, as intended; many old records lack links even when prose
   content is related. This is not evidence that 48.74% of facts were absent, nor
   proof that the new life call will develop them. Count the combined payload and
   inspect its realization in the new run before treating median 24 as a compact
   writer workload.

4. **Audit domain concentration without imposing an emotional quota.** Of the
   29 rare person-events, nine concern resources, six health/screens, two parental
   loss and one registered offending; six are cultural/civic and five religion/
   holiday. This is a property of the fixed panel and catalogue. Preferential
   mention could accentuate adversity even with correct probabilities. The next
   reading should distinguish matter-of-fact retention from dramatization, while
   checking that ordinary relationships and comfort retain substance. Do not
   delete sampled adversity or impose a fixed misery cap to improve this count.

## Immediate reading gates

Keep the frozen six-person run intact. Check all eleven fields for selected
facts, connected actions, concrete relationships, ordinary history and faithful
scope—not just their mention count. Inspect high-load cases, selected rare facts
with no passage, and the difference between selection and prose retention. The
old-life replay's single unresolved `base:health_observations` reference is visible
in the audit; it should be explained as an unavailable selection anchor, not a
missing medical fact. No additional inference or automatic rewrite is justified
by this offline audit alone.
