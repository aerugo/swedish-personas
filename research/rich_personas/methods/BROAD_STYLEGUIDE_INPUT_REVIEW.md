# Broad style-guide reuse: input readiness and review plan

2026-11-29. **Ready for the locked writer-only development test of the 13
remaining completed people.** Stig and Julia Abied are excluded because both
were already used for repeated writer tuning, not because of a new quality
selection. Root locked this cohort after the initial all-15 feasibility review;
the preparation entry point is `broad_styleguide_run.py`. This is not a new
population sample, a holdout, or evidence
that the earlier life-construction stage is sound. This review reads the saved
records and prior omission audit; it makes no inference calls or code changes.

## Deterministic cohort

Use `artifacts/rich/dev05_connected16/sampled.json` as the ordering authority.
It contains 16 rows. Match against `profiles.jsonl` by `id`, never by name or
list position. The complete old success set has 15 people. The **locked new
writer cohort** is original indices `2,3,4,6,7,8,9,10,11,12,13,14,15`, in that
order: Anton, Martin, Wilma, Johanna, Anneli, Matilda, Julia Forslund, Marianne,
Jacob, Patrik, Alva, Liam and Caroline. Original indices 0/1, Stig and Julia
Abied, remain explicitly reported as already-tuned cases outside this run.
Do not choose further examples on the basis of apparent writing quality or
interesting traits.

Index **5, Inger Olausson, age 0**, ID `4e13fb67035abc0d855723163671886f`, has no
accepted life record. Its three saved life attempts fail chronology validation;
the first also lacks one field's material. Preserve this as an **inherited
life-stage failure**, alongside the 13 new writer cases and two already-tuned
exclusions. Do not call it a
new writer failure or silently retry it in this experiment. The report should
account for all 16 original people: 13 eligible for this run, two already-tuned
exclusions, and this inherited failure. Separately account for every new
success/failure within the eligible 13.

Verified for all 15 successes:

* `profile.base == sampled_row.base`.
* `profile.initial_components == profile.selected_components ==
  sampled_row.components.assignments`.
* The row/profile registry digest agrees with the saved registry.
* `profile.life_record == stages/<id>/life.json.result`.
* Every `editor_invoked` is false; saved classifier scores range from 2 to 5.
  Neither an editor nor a new classifier is required to reuse these records.

The original generation seed is **2026112803**. Preserve every row's original
`id`, `index`, `seed`, `base`, full `components` bundle and `registry_sha256`.
The bundle includes more than assignments; do not rebuild it from a flat list.
Copy the complete saved registry, including sources, gaps, module metadata and
input hashes. Do not rerun current population/name/household samplers.

## Reconstruction contract

The old run predates saved narrative-anchor/passages receipts. Its life request
contains `base`, `components` and `field_names`; there is no historic narrative
variant seed to recover. Declare **new narrative variant seed 0**, matching the
two-case style-guide test, and record the current selector version/hash.
Changing the narrative selector is an editorial intervention, not resampling.

The current selector accepts all 15 original legacy life records offline. I
called `anchor_selection` and `passage_selection` twice per person at seed 0;
the resulting objects were identical. This verifies deterministic shape
compatibility, not that every selected passage is well written or true to its
anchor. The original lives contain 32–38 details each.

Recommended frozen case shape:

```python
{
    'id': row['id'],
    'source_index': row['index'],
    'row': deepcopy(row),
    'base': deepcopy(row['base']),
    'initial_assignments': deepcopy(profile['initial_components']),
    'selected_assignments': deepcopy(profile['selected_components']),
    'original_life': deepcopy(profile['life_record']),
    'life_record': life_after_declared_existing_overlays,
    'baseline_texts': deepcopy(profile['texts']),
    'reconciliation': explicit_before_after_log,
    'inherited_input_findings': [...],
    'narrative_seed': 0,
    'anchors': frozen_anchor_plan,
    'passages': frozen_passage_plan,
    'source_receipts': {'life': ..., 'accepted_attempt': ..., 'profile': ...},
    'payload': exact_writer_payload,
}
```

Keep these diagnostic cases separate from the original saved artifacts. Hash
the source profile file, sampled rows, registry, failure file, each accepted
life receipt and its matching `life.attemptN.json`; the latter holds the actual
request, response and usage. `life.json` is the normalized accepted result and
input signature, not the full API receipt. The initial sample registry hash is
a normalized-object digest; file-byte hashes differ legitimately.

The methods agent has supplied this integration interface (its implementation
is being completed separately; this review does not certify its code):

```python
write_person_prose(
    row, selected, life, output, client,
    narrative_seed=0, writer_style='swedish-guide-v1', reuse_run=None,
    anchors=anchors, passages=passages,
)
```

It returns normalized eleven fields/lists and narrative-selection/style
metadata, without classifier/editor/life calls. The announced lower-level API
is `rich_styleguide.build_payload(base, assignments, life, anchors, passages)`.
Freeze the actual implementation and prompt before inference. Fresh writer
stages must not accidentally reuse old prose receipts; format retries remain
visible. Keep old classifier/editor/life provenance distinct from new calls.

For **v1-style** input, retain all non-excluded eligible draft passages, marking
which are priorities. Do not copy v2's selected-only passage reduction: it
removed Stig's woodwork and Julia's friend/connected sibling scene before the
writer could use them. Record suppression separately from writer omission.
Every statistical assignment remains an unchanged constraint, including silent
absence states. The guide may replace ordinary draft fiction, so verbatim
retention of every old action is not the success criterion.

## Explicit inherited issues

Stig and Julia Abied's **already logged** overlays in
`gemma_styleguide_v1_8k/cases.json` belong to the prior two-case experiment;
they are not inputs to this new 13-person run. That experiment removed the
user-rejected title/card/newspaper and repaired other scope/wording problems.
The 13 new cases should retain their original lives unless a specific new
correction is declared before inference, with exact before/after paths. No
silent repair. Do not merge previous two-case outputs into a claim that all
15 were generated with identical input preparation.

| Person / paths in original profile | Inherited issue and treatment |
| --- | --- |
| Wilma: `/selected_components` ID `household_person_position`, `/life_record/household` | The sampled position is child in a cohabiting household with children; fiction instead places her with her co-resident husband and dog. This is an unresolved input composition conflict. It cannot be scored as newly introduced by the writer. Married status alone would permit living separately from a spouse. |
| Julia Forslund: `/life_record/household/members/1/age`, `/life_record/timeline/3`, `/life_record/timeline/4` | Julia is 33, Leo is 6, but the timeline says first birth at 28 and second birth, Leo, at 31. Definite incompatible chronology. Own parity two versus one resident child is a separate compatible distinction; no custody explanation is established. |
| Patrik: `/life_record/household/members/1/age`, `/life_record/timeline/2` | Patrik is 59, Johan is 21, while fatherhood at 34 implies about 25. Definite inherited arithmetic conflict. |
| Liam: `/life_record/household/members/2/age`, `/life_record/timeline/2` | Liam is 4 and Saga 2; the timeline instead has her born when Liam was 3 (“Sagan” also misspelt). Inherited chronology defect. |
| Caroline: own-child component `two`, resident-child group `M3+B`, `/life_record/household` | The three resident children need not all be her registered own children. Calling them her children can be socially compatible. The exact relationships are unassigned; this is an unresolved relationship, not proven biological contradiction. |
| Anneli/Marianne: `/base/marital_status`, `/life_record/household` | Married and living alone is compatible. Anneli's “ensamstående” wording is ambiguous. Do not invent separation, widowhood or a spouse in care as a statistical consequence. |
| Martin: `/life_record/timeline/2`, details d10/d11 | Fatherhood at 30 makes his son about 21. Read-aloud/animated-film scenes seem younger, but an adult may enjoy them. Flag intended relationship/coherence, not impossibility or inferred disability. |
| Julia Forslund: detail d09, selected `som_drawing_painting` | Monthly painting in the draft conflicts with quarterly-but-less-than-monthly participation. A new text copying this inherits the scope error. |
| Several adults: current tobacco, general health, holiday and food-budget details | “Never” cannot be inferred from current non-use; a negative good-health indicator excludes both good and very good; the holiday question means at least one week; food affordability includes vegetarian equivalents. Earlier A/B readings give person-specific paths. These are source/life issues, not reasons to narrate negative inventories. |
| Anton, Anneli, Matilda: migration timeline | Exact arrival ages and arrival grounds are modeled history. Cumulative registered years and latest residence ground do not by themselves establish first arrival or its ground. Compatible fiction may remain, with honest provenance. |
| Julia Forslund/Alva: crime timelines | Sampled lagföring histories have bounded age windows. Particular offence, exact age, motive and punishment are additional model choices; no automatic recidivism or lifetime-clear implication. |

The original omission report contains **95 findings**: 38 missing, 25 flattened,
13 seed-only, 7 reconcile and 12 additional. Its absent topics are not a list
that every new writer must insert. Its seven reconcile entries identify
important context, but not all seven are definite contradictions: marriage
with separate residence and past travel with current unaffordability can
coexist. Preserve those distinctions in the new assessment.

## Compact high-value review across the cohort

Read all **143 new fields** and both lists per person. The independent subagent
reading is assigned the first six new cases (Anton, Martin, Wilma, Johanna,
Anneli and Matilda), all eleven fields each; root coordinates coverage of the
remainder. Use a per-person ledger with
`available_to_writer`, `prioritized`, `retained/developed`, `replaced_by_compatible_fiction`,
`flattened`, `unmentioned`, `new_conflict` and `inherited_issue`. Avoid collapsing
those into one noun-retention score. The following are anchors for reading,
not compulsory scenes or an instruction to mention every topic:

| Original index / person | Particularly useful fidelity and portrait checks |
| --- | --- |
| 2 Anton | Own/parent education contrast; protected migration-history scope; sewing and a relationship that has actions, without inferring ethnicity or faith from Kosovo. |
| 3 Martin | Father's death before 18, without compulsory present trauma; friends from gymnasium; cooking for homeless people and concrete volunteering. |
| 4 Wilma | Actual driving tasks and training; Buddhist affiliation already in assignments; financial constraints without an obligatory misery story; household conflict separately labelled. |
| 6 Johanna | Distinguish reported disability from reduced work capacity; the modeled work-break history; concrete ordinary life beyond domestic virtues. |
| 7 Anneli | Early parental loss, married/living alone, major opera expense and overcommitted volunteering; no screening-to-no-impact leap. |
| 8 Matilda | Migration and origin scope; Omar and siblings as relationships; anxiety and activities without reducing her to refugee hardship. |
| 9 Julia Forslund | Own versus resident children; bounded lagföring and arrears if prioritized; poems and volunteers as lived content; chronology/painting defects labelled inherited. |
| 10 Marianne | Married/living alone, daughter and colleague; Church participation distinct from belief; constrained cash margin alongside workable finances. |
| 11 Jacob | Postsecondary education; environmental membership without inferred activism/intensity; money and home repairs; no ethnicity/religion inference from parents or holidays. |
| 12 Patrik | Concrete selling work, woodworking and son relationship with both affection and independence; inherited age defect separately tracked. |
| 13 Alva | Three-plus-year education, bounded lagföring history, youth/movement volunteering, stress alongside good general health; no forced moral redemption. |
| 14 Liam | Anger when Saga breaks the tower may coexist with affection; calls for attention and bedtime interaction; membership applies to Liam, not his entire family. |
| 15 Caroline | Own/resident-child distinction, practical client work and household planning, education and sleep trouble; holiday affordability is distinct from past travel. |

Across fields, inspect everyday Swedish, incorrect words/compounds, abstract
praise, repeated opening/order/ending structures, filler and whether people
actually do things with one another. Preserve the user's positive calibration
of v1: clearly label editorial preferences separately from actual language or
source errors, rather than treating every phrase the reviewer would change as
a failure. A happy ordinary life is fully acceptable;
absence of adversity is not a failure. Negative inventories should remain
suppressed, while meaningful losses and constraints may appear. New ordinary
fiction is welcome; it must be judged for plausibility and expression, not
rejected because no survey measured that particular scene.

## Source receipts

Raw-file SHA-256:

* dev05 `profiles.jsonl`: `a74f91bdf2e045b76cd664a8ac98a1cff8474a22ecb2e822f8f87de3f7fc0a9e`
* dev05 `sampled.json`: `3852e73ce9d19790498047106b0d9f7275efb9e38784e34b8d2b2d382e53808a`
* dev05 `registry.json`: `1be405d44a7c6f518f3385b84e69ef9b4853852b69dbff415cad1c1760dbc8be`
* dev05 `failures.json`: `1b9f814ce4250f674cfb0ae80e747d5582923ad23b306b5a5cc8748a8aad12be`
* dev05 `manifest.json`: `8ef77a25550e292235e4af1526ad4ad846e8f0595cbd0b1149609d5805fe7362`
* omission `findings.json`: `cd3477eb606d0267438c9d94a26fd9d289ae3678df1e34d9d565c6cea3b27bb0`

The normalized registry digest, matching the original manifest/rows/profiles,
is `51ed8b59270c95ed6c9f42d05a7b782fcfaa90c7e3b51e2336c9c9e52e58bb41`.
