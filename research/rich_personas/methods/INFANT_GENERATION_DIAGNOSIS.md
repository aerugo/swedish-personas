# Infant-generation failure: Inger, age 0

Read-only diagnosis, 29 November 2026. Run: `dev05_connected16`; UUID: `4e13fb67035abc0d855723163671886f`. No inference or production-code edits were performed for this diagnosis. Root began strengthening the timeline feedback during inspection, so the original behavior below is established from the saved request receipts, not assumed from the subsequently edited source.

## Current status: observed age failure fixed; one live regression completed

The historical failure below belongs to the **pre-0.7 requests**. Recipe **`rich-swedish-development-0.7`** now includes immutable base-fact instructions, explicit infant meanings for the eleven fields, a shared `base_context.age_interpretation` for age 0, stronger timeline feedback, and an independent rejection of major-attribute age overrides. Root reports 194 rich tests passing; this review also independently replayed the exact old attempt-3 document in memory against 0.7.

**The empty-timeline bypass is closed for the observed failure:** the old document with `timeline=[]` now returns `major_attributes age override: base:age is fixed at 0...`. Integer `0`, string `"0"` and `"0 år"` are accepted as unchanged age. The new focused test in [test_rich_pipeline.py](../../../tests/test_rich_pipeline.py) exercises age-0 context, an impossible future event and the override with an empty timeline. Caregiver ages remain independently validated.

The same infant completed [infant_regression_v1](../../../artifacts/rich/infant_regression_v1/), whose [source snapshot](../../../artifacts/rich/infant_regression_v1/code_snapshot/src/rich_pipeline.py) preserves the tested0.7 implementation. Both life attempts retained infancy and a birth event at age0. Attempt1 lacked material for interests/ambitions; attempt2 added it, then the writer completed all eleven fields. Three generation requests, no classifier, editor or reviewer: this is a bounded generation regression with unchanged sampled facts, not a population test.

Codex read the complete life and all eleven fields. The adult university history is gone: care, siblings, bottle feeding, emerging movement and accompanied outings remain within infancy. This fixes the observed age failure in one live case, **not the whole richness/grounding problem**. The life still overuses decorative objects and labels ordinary invented family behaviour as derived; chosen parent/sibling ages are not fully exposed in the major ledger. Exact infant months remain unspecified. Preserve the original failed case in dev05 rather than replacing it in that cohort's denominator.

Two narrow observations were fixed in the current source after this run's snapshot was frozen:

- The generic LIFE/WRITER child instructions now distinguish actual school/preschool attendance from care at home for infants. The completed regression snapshot had the earlier generic wording alongside the explicit infant guidance.
- Numeric age `0.0` now passes when exactly equal to the immutable age; booleans and changed ages still fail. A focused regression test covers these boundaries. These two final source edits need no claim of additional live inference; the frozen snapshot records what was actually sent.

No newly introduced timeline range escape was found: the existing bounds are retained. Exact infant months remain unspecified; the current timeline convention accepts age-0 events or an empty list, not invented elapsed years.

## Historical finding

**This is a model age-override failure enabled by insufficient life-stage instructions and incomplete validation, not a lost-zero or incorrect household-age draw.** The model makes its reasoning explicit: it adds `major_attributes` with `attribute="ålder"`, `value="21"`, `origin="model_prior_assignment"`, explaining that `ÖMB25`, child position and 3+ children suggest a young adult living at home. That inference contradicts the supplied exact focal age.

The sampled base and **all three full life requests** contain `age: 0`, `age_is_lower_bound: false`, no health observations and null education, occupation and employment. The selected components are the original ones: the believability classifier returned 5 and the editor was not invoked. The household draw is itself conditional on **exact age 0** and registered sex: `ÖMB25/BBarn` has source count 4,798 of a conditional total 47,535. Its wording “övriga hushåll med barn 0–24 år” describes a household category; it does not replace the focal person's age or imply that this child is a young adult.

Evidence: [sampled row collection](../../../artifacts/rich/dev05_connected16/sampled.json), [selected components](../../../artifacts/rich/dev05_connected16/stages/4e13fb67035abc0d855723163671886f/candidates.json), and [first request and response](../../../artifacts/rich/dev05_connected16/stages/4e13fb67035abc0d855723163671886f/life.attempt1.json).

## What each attempt did

| Attempt | Output and feedback |
|---|---|
| 1 | Invented age 21, university studies, parents aged 48/51, younger siblings, and timeline events at 16 and 19. There were 35 details. Validation returned missing healthcare material and two generic `timeline age outside life` errors. |
| 2 | Preserved the age-21 ledger, university life and both impossible events. Added a 36th healthcare detail about an annual health check and allergy prescription. The next feedback contained only the two generic timeline errors. |
| 3 | Again preserved the same age override, adult activity and timeline. The stage failed; no final `life.json` or biography was produced for Inger. |

The retry request says “Behåll fungerande innehåll” and repeats the previous full adult draft. It never identifies which event is impossible, states the fixed age, or flags the explicit ledger override. That encourages a local patch even though almost the entire life is based on the wrong person. Receipts: [attempt 2](../../../artifacts/rich/dev05_connected16/stages/4e13fb67035abc0d855723163671886f/life.attempt2.json), [attempt 3](../../../artifacts/rich/dev05_connected16/stages/4e13fb67035abc0d855723163671886f/life.attempt3.json), [recorded failure](../../../artifacts/rich/dev05_connected16/failures.json).

The original life prompt says to use the base facts, but the explicit immutable-age instruction exists in the **editor** prompt, not the life prompt. Its child guidance covers school/preschool, with “lektioner” and “skoldag”; the writer similarly maps every child's professional field to school. Neither provides an infant interpretation. The output schema's activity examples are work, study and retirement. These cues leave a gap for age 0 while still requiring all eleven fields and a rich record.

An in-memory check during the original diagnosis, **before the 0.7 age-ledger guard was added**, confirmed an additional gap: removing only `timeline` from attempt 3 made `validate_life(...)` return `[]`, despite its explicit age 21 and unchanged university life. Root's new, clearer timeline error was already present during that check. Better timeline feedback alone did not close the failure path; the current 0.7 ledger guard now rejects this exact case as described above.

## Original bounded recommendations and their scope

The core age-0 prompt/context, retry explanation and age-ledger rejection below are now implemented in 0.7. The broader suggested life-stage boundary fixtures and optional structured activity context are recommendations, not claims about completed work.

1. **Add a derived life-stage context shared by life, writer and optional review.** It must preserve `base.age == 0` explicitly; never use truthiness as an age-availability test. State that age is completed years, age 0 means an infant, and exact age is immutable. Household age ranges, child position, names and null education/work do not authorize replacing it. A small deterministic distinction between infant, preschool, school-age, older adolescent and adult is enough; it is prompt context, not another demographic draw.
2. **Give positive infant-specific field meanings.** Keep all eleven fields and rich ordinary detail: caregivers and siblings; care/day routines instead of employment or school; observed responses and developing abilities instead of expertise; movement and play instead of organised sport; sounds, songs and picture books; being accompanied on outings; feeding routines; ordinary care; and near-term household plans rather than the infant's career ambitions. No mandatory diagnosis, clinic visit, developmental problem or sentimental praise. Do not prescribe exact months or milestones without choosing and labeling a consistent fictional detail. Preserve genuine measured employment for older adolescents rather than making “all under-18s attend school only” a new blanket rule.
3. **Reject explicit base-age replacement independently of timeline.** At minimum, reserved age attributes (`age`, `ålder`, or a typed fixed subject-identity field) must equal the immutable base. Report the conflicting value and its ledger location. A claimed `model_prior_assignment` cannot override a known base fact. The output can contain ordinary caregiver ages; those are not the focal age. Keep the existing timeline rejection and make its error name the event index, event age and fixed base age.
4. **Use structural-failure feedback for an age-wide mismatch.** Tell the retry to rebuild all age-dependent activity, household relations, history and details around the infant, not merely delete the offending timeline entries. Preserve the same sample and valid component values. With the current completed-year timeline convention, age-0 events can use 0 or the timeline can be empty; richer present routines do not require a fictitious adult history. Do not loosen the range check or quietly resample an older person.

No extra reviewer call is required for this fix. Optional semantic review remains useful because a copied age field alone cannot establish that the surrounding free text is age-appropriate. The live regression now underway keeps Inger's same sampled row and preserves the failed receipts for comparison.

## Meaningful regression tests

- Freeze the relevant small input fixture: exact age 0, null education/work, `ÖMB25/BBarn`, `M3+B`, and ordinary household assets. Verify the age/life-stage context appears unchanged in life and writer requests, and explains that the household's 0–24 wording cannot set focal age.
- Use the saved failure's age-21 ledger plus an **empty or all-zero timeline** as a negative validation fixture. It must fail because the age is overridden, so deleting future events cannot bypass the fix. A separate impossible timeline fixture should report the offending event and fixed age 0.
- Provide a plausible rich infant fixture covering all eleven fields, with adult caregiver ages and an empty/age-0 timeline. It must pass; adult household-member ages must not be mistaken for an age override. A fake client returning the failed adult draft then the valid infant fixture can test retry feedback and receipt preservation without inference.
- Check boundary contexts at ages 0, 1, 5, 6, 15, 16 and 18. An older adolescent with an existing measured job must retain it. These tests protect life-stage adaptation without asserting one compulsory childhood biography.

## Other child constraints inspected

- The pilot also contains Julia, 11; Matilda, 16; and Liam, 4. Julia's completed life remains age-appropriate, with school and timeline ages 6/8/10. Matilda's life keeps a teenage timeline, although its school detail says “nian/första året på gymnasiet” while its activity says gymnasieelev; this is a separate unresolved specificity issue. Liam had no stage receipts when inspected, so no success or failure is inferred from his absence.
- The sampling layer correctly omits adult survey-derived health, substance, identity and economic components for the infant and younger children. Age-16 sources remain available where their actual eligible population begins at 16. An infant's null completed education/work is not permission to invent an adult biography.
- The focal child is already included in the resident-child count. Three-plus is a category, not an exact sibling count. “Other household” does not uniquely identify a nuclear family or unrelated roommates. Preserve these distinctions while allowing a labeled fictional household elaboration.
- A direct scan of the cached household table for ages 0–5, both registered-sex groups and every non-total household category found no positive cells for lone-parent, living-alone or cohabiting-partner positions. This check found no infant/adult-role leakage in those published cells; it does not validate every possible household join.
- All-resident Svenska kyrkan membership is active even for infants, with its unresolved age dependence disclosed. Membership does not establish an infant's beliefs or the family's attendance. Current enforcement debt uses age-specific source counts and is negative here. Neither caused the age-21 failure.
- Household pets and boats retain household-level scope, with a parent-age proxy used internally for asset-source eligibility. That proxy is expressly not a biographical parent-age fact and did not replace `base.age` in the request.
- The infant's given name uses the all-age 2020 fallback (`Inger`, count 34,316), rather than a 2025 birth-cohort name cell. This may be an adult-style cue, but the receipts do not prove it caused the failure. It is a separate naming-calibration limitation; changing the name is not a substitute for honoring age 0.
- The population audit found no observed leisure-family answers for under-12s. Rich childhood text therefore needs ordinary age-appropriate elaboration; the absence of those survey anchors is not a reason to age the person up or make every field a list of missing capabilities.
