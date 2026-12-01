# Timeline shape: future bounded correction

Proposal only, while `gemma_v1_broad48_checkpoint` remains frozen. No source,
receipt, life record or biography has been changed; no model call was made.

The declared life shape already uses `timeline[{age,event:"prose"}]`, with an
optional separate `family_event` for machine links. In `src/rich_pipeline.py`
(`validate_life`, around lines 592–599), current timeline validation checks the
focal age but never requires `event` to be a string. In `src/rich_family.py`
(around lines 155–157), arithmetic deliberately skips entries without a
non-null `family_event`. Consequently an object placed under `event` bypasses
linked-event arithmetic.

## Saved cases

The source-bound fixture is
[`fixtures/nested_family_event_broad48.json`](fixtures/nested_family_event_broad48.json)
(SHA256 `9067a3e83dcdc0c56128e325839f8e123a2fc193f7abe408a2248bda30d3acdf`).
It contains unchanged family/base excerpts and the minimal relevant assignment
values from three actual records, plus two explicitly authored shape controls.
The present family validator was run against all three excerpts.

- **Christer, index 11:** age 72, daughter Karin age 41, birth recorded at his
  age 22. The birth object is under `timeline[1].event`, with the prose under
  `description`. Current family validation reports no errors and zero linked
  events. The implied birth age is 31, not 22 (nine years apart). The final
  biography does not print either age, so this is an upstream error and missed
  validation coverage, not a visible final-text age contradiction.
- **Fredrik, index 8:** a birth object is also under `timeline[1].event`; its age
  happens to match the sister's current age. A separate real role error was
  caught: sampled `ÖMB24/Bbild` is changed into `self.household_child_position=true`.
  Simply flipping the flag would leave one child position where the sampled
  household has two. Future correction must keep the source role/count and
  reconcile fictional relatives, not merely make the validator quiet.
- **Anneli, index 9:** her family links are in the correct field, so the existing
  validator catches three seven-year discrepancies: 65 minus child ages
  42/38/35 implies 23/27/30, while birth events say 30/34/37. A separate `derived`
  detail has no anchor. Her blood pressure is supplied in base fact `f006`;
  the invented monitoring visits and missing provenance link are the problem,
  not an unsupported diagnosis.

## Minimal deterministic change to test later

For a new validation policy, require `timeline` to be an array of objects and
`event` to be a nonempty prose string. An empty timeline remains allowed. For an
object-valued event, return a targeted error such as:

> `timeline[1].event must be a prose string. Put the structured family link in
> timeline[1].family_event and reconcile it with the existing relatives' ages.`

Keep the current absent/null `family_event` behavior and all existing count and
arithmetic checks. Do not automatically move the object, repair ages, infer links
from Swedish sentences, or add family-history requirements to biographies.
Moving Christer's object would reveal the numerical conflict, but choosing which
fictional age changes is a separate revision decision.

Test that the new shape guard rejects Christer and Fredrik's misplaced objects;
that Anneli's existing three arithmetic errors still remain; that ordinary prose
with an absent/null link passes; and that a properly linked, coherent birth uses
the existing one-year tolerance. Preserve unknown relative ages and top-coded
focal ages as uncheckable, and do not impose stereotyped parental-age limits.

Version the changed policy and use a new run directory. Current stage signatures
already bind recipe/source hashes and revalidate cached results. Export dispatch
also needs explicit historical policy handling: changing the active
`LIFE_VALIDATION_VERSION` alone would otherwise alter expected contracts for old
runs. Historical acceptance is not a claim that these records are error-free.

This guard only closes the demonstrated typed-field bypass. It cannot certify
chronology asserted solely in free prose. Reports should retain `linked_events`
and `checkable_linked_events`; `status="checked"` with zero links does not mean
that every family event or every sentence was verified.

The separate blocked-retry analysis in
`artifacts/rich/gemma_v1_broad48_checkpoint/editorial_reviews/blocked_retry_analysis.json`
records why the two caught cases could not retry within the context guard and
measures a lossless previous-response compaction option. That remains a future,
versioned request-representation change, not a repair to this frozen cohort.
