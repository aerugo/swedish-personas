# Family grounding and a fresh development checkpoint

29 November 2026. Recipe 0.23 adds a bounded child-family component while
preserving the preferred Gemma v1 writing guide. The user's emphasis on prose
and personal detail remains the acceptance standard. This is progress in factual
inputs and diagnosis; it does not establish an improved writing recipe.

## What changed

`rich_child_family.py` uses SCB LE0102T17 counts for 2025, exact ages 0–17,
registered sex and Swedish/foreign background. It distinguishes original parents,
mother/father with a step-parent, lone mother/father and another person. Original
parents include biological or adoptive parents. Background is a statistical
birthplace classification, not ethnicity.

Activation is restricted to supported registered child positions in couple or
lone-parent households, with a recognized current-age parental-loss assignment
of none. Other ages, households, missing cells and unresolved parental-loss
crosswalks remain unavailable. They do not become negative outcomes. Restricting
and renormalizing the family distribution to compatible household types is an
explicit `model_prior_assignment`, not an observed joint. Applying the all-child
weights to the no-loss subset is a further unmeasured transport. The complete
source counts and denominator remain separate from the modeled draw probabilities.
Rarity uses the full source vector.

This information does not establish custody, contact, nights in each home,
parental orientation, separation circumstances or trauma. Compatible fictional
relationships and actions remain welcome. The adapter adds no compulsory scene,
extra model stage or writer prompt change. Its dedicated RNG preserves earlier
assignments exactly in the frozen 30-person baseline. Production sampling,
context, optional salience, archive/export guards and report explanations include
the component. [Source review](../family_followup/FAMILY_ROLE_INTEGRATION_2026-11-29.md).

## Declared cohort and actual execution

The [plan](CHILD_FAMILY23_PLAN_2026-11-29.md) selected the first six people from
300 draws at seed 2026112933, then the first eligible original-parent, step-parent,
lone-parent and other-person child cases if present. The pool had no eligible
other-person case; it was not expanded or rerolled. The resulting nine IDs are
new relative to 71 previously completed canonical IDs. The first six happened
to be adults. The combined sample is development evidence, not representative.

- Eight of nine complete: **88 original text fields and 16 lists**, median 667.5 words.
- **36 fresh responses:** 9 classifier, 11 life, 9 writer, 4 work and 3 editor.
- **628,162 input + 47,082 output = 675,244 tokens.** All saved responses stopped normally; no replay, unknown dispatch or truncation.
- Three life retries and one writer JSON retry recovered. One editor case exhausted three attempts and remained failed.
- **676 rich tests pass.** The execution audit has 597 passing checks out of 598; its failed check is full nine-person completion.
- The complete-cohort exporter correctly refuses the incomplete cohort. No replacement person or partial export was produced. All eight completed profiles separately pass production lineage validation and preserve the raw writer's fields/lists exactly.

Ellen, 17, received the lowest input plausibility rating. The editor then attempted
to change fixed base `occupation` / `occupation_code`, which are not editable
component IDs. All three attempts were rejected. It did not try to edit the new
family assignment. The editor's assertion that her age and occupational group
were impossible is model judgment, not an established statistical impossibility.
This exposes a mismatch between what the classifier can flag and what the editor
can change. Do not silently relabel her job or replace her to complete the sample.

See the [execution audit](../../../artifacts/rich/gemma_family23_check/execution_verification.json),
[HTML report](../../../artifacts/rich/gemma_family23_check/report.html) and
[complete-portrait readings](../../../artifacts/rich/gemma_family23_check/cross_portrait_reading.json).
All 88 fields and 16 lists were read; nine case reviews (one failure-only) and a
cross-portrait reading contain 46 findings with 163 verified references. The
[reading audit](../../../artifacts/rich/gemma_family23_check/editorial_review_audit.json)
checks exact excerpts and source hashes, not literary quality.
The report retains every generated word, including errors. The input classifier
does not assess the final prose. Codex editorial readings are separate from both
the classifier and mechanical checks.

## What the portraits show

Useful personal actions survive: Jenny dances with Sami; Robin draws Doris onto
the sofa with a toy mouse and argues with his sister over car seats; Erik helps
his mother with technology and runs workshops. Work profiles supply concrete
tasks. These strengths deserve preservation. Robin and Erik's family arrangements
appear without compulsory separation or suffering stories. No finished step-parent
portrait was produced, so that path's prose realization remains untested.

The whole portraits still fall short of consistently reproducing the preferred
Stig/Julia sample and the user's Fredrik paragraph. Many passages explain balance,
strength, belonging and competence. Meals and some friendships remain generic.
Some weakness starts in life material; some is added or amplified during writing.
Jenny's older daughter Lina and their regular contact disappear. This is useful
lost relationship information, not a reason to make every relative mandatory.

Clear errors include `socialtt`, `Det främsta drivkraften`, `inteB resat` and
`påfrestandat`. Some health passages make unsupported blanket assurances of
good health. Robin's life metadata incorrectly labels the model-prior family
assignment as directly empirical, despite correct source provenance in the input.
These are distinct from subjective editorial judgments about warmth or imagery.
Compatible invention is not an error merely because no survey measured it.

## Decisions and next work

Retain the bounded family adapter and unchanged v1 guide as development code.
Do not promote the new portraits as a successful writing recipe or close any
acceptance requirement. Different people and inputs prevent causal conclusions
about the family addition's effect on prose.

The [coverage inventory](../COVERAGE_STATUS.md) now records 250 items, 132
conservative families, 111 active, 11 numerically researched but inactive, 15
partially unresolved families and 70 source records. Existing items and sources
were preserved. Counts are not evidence of comprehensive coverage.

Parallel [BAS research](../activity_status/BAS_ACTIVITY_STATUS_RESEARCH_2026-11-29.md)
has a real numerical candidate for activity status and worker type. It remains
inactive: the existing YREG worker universe includes own-AB entrepreneurs and
differs in frame and timing. Independently assigning full BAS proportions to the
old nonemployee complement would double-count or distort statuses. Reconcile a
versioned activity-status → worker-type → occupation foundation first.

Next priorities are the fixed-field classifier/editor routing gap and provenance
validation; activity-status reconciliation; ordinary childhood and language
coverage; and a distinct, evidence-led approach to upstream specificity and
writer explanation. Preserve the preferred prose and everyday invention. Do not
respond with more compulsory topics, a routine rewrite loop or a ban on warmth.
Later acceptance still needs a frozen fresh broad sample, separate challenges,
population/source-sensitivity checks and complete-cohort export. The goal remains active.
