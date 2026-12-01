# Connected material and stochastic selection: development experiment

Specified 2026-11-29 before inference. Recipe candidate: `rich-swedish-development-0.10`.
This is a combined interface intervention, not an isolation of each contribution.

## Fixed and changed

Use the same six sampled people from dev05, indices 0, 1, 2, 7, 11 and 15.
Keep Gemma 4 31B, sampling parameters, demographic/component assignments and all
eleven final export fields. Turn off classifier/editor for this fixed-input
generation comparison as in dev06; the production score-1-only policy is unchanged.

Change the generation interface:

- Full semantic component projection retains all IDs, values, origins, periods
  and units. Statistical source sidecars remain untouched.
- A seeded code selector first chooses characteristic anchors; selected anchors
  absent from generated life material remain visible rather than disappearing.
- Life construction produces connected passages without an eleven-field agenda
  or an 18-detail quota. Household, chronology and provenance checks remain.
- A second code pass chooses connected material without re-drawing anchor choices.
  Model-provided significance is an editorial judgment, not measured prevalence.
- The writer receives the complete factual constraints and life plus selected
  priorities, using Swedish field meanings. The former few-shot examples are
  omitted because their shared opening structure may prime the failure; this is
  a hypothesis, not a proven cause.
- The model returns Swedish keys. A strict versioned adapter maps raw responses
  to the original export schema after validation; raw receipts are preserved.

There are still only two generation calls in the normal path, aside from existing
format retries. No style critic, pairwise winner selection or automatic rewriting
has been added. Schema validity never certifies narrative quality.

## Offline gates before the six-person run

Check sampler/selector independence and no mutation of input facts. Verify
reproducibility, input-order stability and variation across narrative seeds.
Inspect rarity adapters and unknown-prevalence coverage: a demographic joint cell,
latent-class probability, absence category or object distribution must not be
silently interpreted as a rare person characteristic.

Replay the selector on the frozen dev05 records and several hundred variant seeds
without inference. Read the actual selections, including candidate counts, rare
and common selection rates, ungrounded rarity, duplicates and overload. This
checks the editorial mechanism, not actual prose mentions or Swedish population
calibration. Record the policy before starting inference; do not tune it to obtain
attractive selections for individual named people.

The exporter must still verify raw receipts, all selected factual components,
life identity, canonical text equality, writer-interface version and the selection
sidecars. Old run formats remain readable with their explicit older contracts.

## Reading and rejection criteria

Read all 66 fields against their full life and assignments. Compare with dev05
and the failed dev06, keeping valid ordinary fictional changes distinct from
fact drift. Assess:

1. Main and background openings and topic progression across people. A new first
   sentence followed by the same origin/religion/holiday list is not a solution.
2. Rich concrete relationships, history and practical action. Word count is a
   diagnostic; longer text full of general benefits or praise fails.
3. Assigned → selected → developed → faithfully narrated material, across all
   fields. A relational action replaced by a positive adjective counts as loss.
4. Uncommon selected traits expressed matter-of-factly without dominating every
   field. Common material should vary without erasing comfortable ordinary lives.
5. Chronology, family/household distinctions, scope of health/crime measures,
   exact frequency windows, and substantial invented additions/provenance.
6. Swedish idiom and grammar; all eleven fields with age-appropriate substance.
7. Input/output tokens, number of calls, validation retries and model version.

For this development panel, every selected uncommon or high-significance anchor
needs an explicit reading disposition: faithfully retained, flattened, missing,
unsupported, or needing reconciliation. This is a diagnostic record, not a mandate
to automatically rewrite. As a provisional development screen, aim for at least
90% faithful realization of selected uncommon anchors; report actual case counts
and the rate among all uncommon bearers too. Small denominators do not certify a
population-level rate. No countervailing increase in unsupported major claims,
formulaic structure or loss of ordinary detail is acceptable.

The supplied omission challenge cases outside these six (Martin, Liam, Alva and
Julia Forslund) follow after a usable result, with family chronology reconciled.
Fresh random evaluation, emphasis-variant checks, broader population behavior and
work-task integration remain separate open requirements in the POR.

## Status

Implementation and offline verification completed; recipe 0.10 was frozen before
the six-person run at `artifacts/rich/connected_dev07`. All six completed with 66
populated final fields. Thirteen saved responses used 229,437 prompt tokens and
18,472 completion tokens (247,909 total); one format retry is included. No
classifier, component edit, style judge or automatic rewrite was used.

Full Codex reading of all 66 fields and 32 life passages **rejects this combined
candidate**. All six portraits retain name/age/place openings and all six
backgrounds begin with origin. Widowhood, education and parental loss become more
visible, but much of the new life material paraphrases assignments rather than
developing relationships or action. Meaning also drifts: source year becomes
event year, a negative obesity indicator becomes absence of overweight, and a
below-threshold substance screen becomes assurance of unproblematic use.

The richer old life records and failed new run remain preserved. A writer-only
diagnostic using frozen old life material is specified separately; no result from
that diagnostic is claimed here. Richness, faithful realization and population
acceptance remain open. The selection mechanism is not accepted simply because
its probability draws or export checks pass.
