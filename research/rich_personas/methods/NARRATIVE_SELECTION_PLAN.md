# Retaining character without turning biographies into checklists

Decision checkpoint: **2026-11-29**, following the user's omission audit. This
extends the [research-informed recipe](PERSONA_RESEARCH_DECISIONS.md). It is a
versioned development strategy, not an accepted production recipe.

## Problem and acceptance condition

The [supplied report](../../../reports/omitted-details-2026-11-29/report.html)
identifies 95 entries across the 15 completed dev05 biographies: 38 missing,
25 flattened, 13 present only in the statistical seed, seven requiring
reconciliation and 12 additional observations. Thirty are prioritized. The
[structured findings](../../../reports/omitted-details-2026-11-29/findings.json)
match the frozen run's three recorded hashes. Its editorial judgments are evidence
to test, not 95 instructions to restore every item in every biography.

The intended change is **probabilistic preservation of meaningful character**.
Rare sampled characteristics should generally be expressed somewhere across the
eleven texts. Common characteristics should have a variable chance of being
included. Relationships, formative history and small ordinary frictions also
matter even when no defensible prevalence exists. A daughter buying theatre
tickets can carry more of a person than the name of the theatre.

The result must still be a rich portrait, not a rare-trait inventory. All eleven
fields remain. No field or person gets a compulsory quota of crime, bereavement,
identity, faith, conflict, virtue or achievement. Happy and uneventful lives remain
valid. Selecting Liam's irritation preserves existing ordinary feeling; it does
not require adding irritation to every other child.

## Three separate quantities

1. **Population prevalence:** how common a semantic characteristic is in a
   specified population, with source, denominator, period and uncertainty.
2. **Narrative inclusion probability:** our editorial probability that an already
   assigned characteristic should be carried into prose. This is a recipe setting,
   not a Swedish statistic.
3. **Personal significance:** how much an existing fact or connected episode helps
   explain this particular person's relationships, history, decisions or present
   circumstances. This can outweigh prevalence and is not a measured rate.

Do not use a full county × exact age × sex × civil-status sampling cell as the
rarity of widowhood. Do not use conditional probabilities after a sampler's latent
class or parent-state draw as national prevalence. Do not turn an object-based
boat distribution into the fraction of people who own a sailboat. Do not treat
an exact address, name, invented possession colour or elaborate conjunction as a
rare biographical characteristic merely because it is nearly unique.

Prefer a documented broad Swedish marginal for the characteristic when it
exists, retaining age/eligibility coverage. A sound subgroup estimate can also
be used, explicitly labelled as such; a trait common among its bearers' age group
can still be nationally uncommon. Record both when available rather than silently
changing denominators. Group rounded or overly fine categories into meaningful
events where justified, such as any childhood parental loss; do not multiply
separate marginals to manufacture the rarity of an intersection.

An evidence gap means unknown rarity, not zero prevalence or universal omission.
A model-derived or transported rate may inform selection as a declared estimate;
it must retain that status. Rarity gives neither a source-quality upgrade nor
permission to invent a narrower offence, diagnosis, ethnicity or life event.

## Proposed selection process

### 1. Keep every fact available as a consistency constraint

The selector does not change the population or delete underlying attributes.
Age, education, marital status, household relationships, health scope and all
other assignments remain in the factual record. A detail can be absent from
prose without becoming false. A non-selected fact still constrains invented
material and the writer's claims.

Resolve internal contradictions before treating a connected episode as ready to
write. Anneli/Marianne being married while living alone is possible; specify a
compatible fictional circumstance if the story uses it, without changing the
sampled marriage. Julia Forslund's own-child count and household count must remain
distinct, and her children's chronology needs repair. Do not suppress the marriage
or children merely to make conflicting details disappear.

### 2. Select semantic units, not isolated keywords or output sections

Build candidates from base facts, sampled components, timeline events and the
connected life material. Link an anchor to the relationship or action that gives
it substance. Examples:

- Theatre attendance + the daughter buying tickets is one useful connected unit.
- A child's reading difficulty + the sibling's high-five retains an interaction,
  rather than producing the adjective “patient”.
- Childhood parental loss retains the event and its established timing, without
  inventing lifelong trauma or an inspirational resolution.
- Postsecondary education and current retail work can be narrated together
  without diagnosing the combination as failure or inventing regret.
- Political interest + discussions with old friends + labour-market topics can
  form a coherent thread rather than three checklist sentences.

Candidates may span fields, but selection assigns no mandatory destination or
fixed order. Connected facts should not each win an independent rarity bonus.
Keep surrounding facts needed to understand a selected relationship. Where a
selected unit contains both measured and invented parts, preserve that distinction
in provenance instead of calling the whole episode “derived”.

Implement this as two inexpensive code passes around the existing calls: select
characteristic anchors from the full sampled record **before** life construction;
then select their connected elaborations and other substantive episodes **after**
life construction, without re-drawing the anchor decisions. Seed-only facts remain
eligible even if the life model neglects them. Otherwise the 13 seed-only findings
would remain invisible to a selector operating only on generated details. Record
an undeveloped selected anchor explicitly instead of silently removing it.

### 3. Draw a variable emphasis plan with reproducible randomness

Use a separate seed derived from person ID, recipe version and a narrative-variant
seed. It must not consume the demographic sampler's random stream. Changing this
seed changes emphasis, not the person's facts. Store draws and decisions.

Give uncommon substantive characteristics a high, but generally not absolute,
chance of inclusion. Give common characteristics a lower, variable chance. Use a
smooth bounded rarity contribution rather than a sharp threshold that makes 4.9%
and 5.1% behave differently. Meaningful history and relationships receive an
additional salience contribution; incidental decoration receives little weight.
Rarity alone is not the ranking.

For the first offline experiment, explore settings yielding roughly **85–95%
selection for well-supported rare positive characteristics** and **30–60% for
ordinary common characteristics**, before personal-significance adjustments.
These are provisional editorial settings, not source estimates or validated
retention targets. Record their exact definitions and freeze them before inference.
Use modest person-level and candidate-level random variation, with bounded
weights so noise cannot regularly erase the important features of a life.

Here “positive” means an affirmative state of a characteristic, not desirable
sentiment: a conviction history or parental loss can qualify. Negative or absence
states do not automatically receive emphasis because their category is rare.
They can still matter to this person. Missing, unasked and declined responses
are not affirmative identities or traits.

Do not select a fixed number of topics for every person or allocate one item per
field/domain. Do not use fixed random opening templates. De-duplicate overlapping
facts and select related material coherently. If many rare characteristics occur
in one life, they can be stated briefly together where appropriate, leaving room
for ordinary life; do not change the person's traits to meet a writing budget.
Track overloaded cases rather than silently truncating the last selected items.

### 4. Let the writer compose, while protecting selected substance

Provide a compact emphasis plan alongside the connected life material and factual
constraints. Selected material should usually survive somewhere across all eleven
texts, with varied wording, placement and prominence. It need not become the
opening, a separate sentence or a defining explanation of the whole personality.
A rare characteristic can receive one matter-of-fact mention.

The writer can use non-selected common material when it supports a selected
episode or continuity. It should not systematically restore every omitted common
fact. Preserve actions, relationship links and mixed feelings when using an
episode. An adjective such as helpful, resilient or patient is not equivalent
to retaining the action that prompted it. No automatic positive resolution is
required. This is a content-preservation contract, not a list of moral qualities.

Selection receipts are produced by code. No extra model critic, paired biography
generation or automatic style-rewrite loop is introduced. Use the existing life
call for any semantic grouping/significance metadata that cannot be derived
reliably in code; do not rely on crude sentiment keywords to identify valuable
friction. Its metadata is a model judgment to evaluate, not a semantic oracle.
The user's short believability classifier and **score 1-only component editor**
remain unchanged.

## Evaluation and diagnostics

Keep four states distinct for each candidate: **exists in the record → selected
for emphasis → represented in prose → represented faithfully and concretely**.
Selection alone is not success. Count flattening separately from omission and
distinguish valid implicit expression from a missing characteristic. Audit all
eleven fields together; a fact need not be in its original field tag.

The provisional 85–95% range above concerns selection, not achieved mention.
Before freezing an inference recipe, specify a separate faithful-mention target
among bearers of uncommon characteristics and inspect its numerator/denominator.
A selector that chooses 90% followed by a writer that realizes only half does not
satisfy “generally reflected in the biography”. Report uncertainty and case
counts; a six-person development panel cannot estimate rare-group rates precisely.

1. **Offline, many variant seeds:** hold the same persons fixed; measure inclusion
   rates for rare/common/unknown-rarity candidates, variation in selected sets,
   overload, redundancy and stability of the factual record. Measure each domain
   and evidence tier; make sure many adverse components do not dominate merely
   because the catalogue contains more of them. No calls are needed for this.
2. **First generation comparison:** freeze the plan, inputs and same six existing
   development people. Compare complete output with the retained failed recipes.
   Read relationships, history, ordinary feeling, Swedish idiom and factual scope;
   do not optimize only the 30 prioritized findings.
3. **Named omission challenge cases:** separately include Martin, Liam, Alva and
   Julia Forslund because they are absent from the fixed six. Repair the supplied
   chronology/provenance conflicts first. Report this selected panel separately
   from the population sample.
4. **Small emphasis-variant check:** for a bounded subset, hold the exact life and
   statistical facts fixed and vary only the selector seed. Verify real variation
   without identity drift or a common rhetorical template. This is a development
   test, not multiple alternatives generated for every production person.
5. **Fresh cohort after development passes:** inspect sampled prevalence,
   selection rate, actual mention rate among bearers, non-bearer false mentions,
   repeated exposure across fields, and concrete versus flattened realization.
   An unusually rare characteristic need not appear in a tiny random cohort.

Report observed trait prevalence and text mention rates separately. Preferential
mention of rare traits intentionally changes what readers notice; text-derived
counts must not be advertised as population prevalence. Do not relabel unmentioned
traits as negatives or assume a nice coverage score proves natural writing.

For the initial panel, preserve or improve meaningful substance without increasing
unsupported major claims or generic padding. Failure includes: a different
opening followed by the same topic list; every rare trait becoming a dramatic
identity; all ordinary relationships disappearing; small irritation being replaced
by praise; or restoring a known contradiction verbatim. Population and full-portrait
acceptance remain open until these checks support them.

## Progress evidence

- Supplied findings SHA-256:
  `cd3477eb606d0267438c9d94a26fd9d289ae3678df1e34d9d565c6cea3b27bb0`.
- Source `profiles.jsonl`, `registry.json` and `manifest.json` hashes match the report.
- Independent readback checked all 370 raw/anchor pointers and quoted final passages.
- Recipe 0.10 implements the two code passes in
  [rich_salience.py](../../../src/rich_salience.py), integrated into the real
  generation path. [Implementation notes](SALIENCE_IMPLEMENTATION.md) record the
  precise versioned policy; none of its editorial probabilities are new Swedish
  population statistics.
- The [offline replay](../../../artifacts/rich/narrative_selection_audit_v1.json)
  covers 16 fixed records × 300 narrative seeds. Source-based positive events with
  adapter prevalence at most 10% were selected in 6,774/7,800 opportunities (86.85%);
  source-based events at least 20% in 51,964/129,000 (40.28%); primary absence/negative candidates
  in 7,921/264,600 (2.99%). Conditional and transported evidence retain their labels;
  model-prior rates are counted separately. This is repeated editorial selection
  on a development panel, not an estimate of population or prose-mention rates.
- Facts were unchanged and input-order reversal preserved all decisions. Selection
  counts varied from 0 to 43, median 24. There were 756/4,800 plans above the
  diagnostic threshold of 30 anchors. No selected items were silently truncated;
  overload and ordinary-detail retention need actual reading.
- The repository suite passed 358 tests at implementation checkpoint, with 20
  selector tests and nine report tests also checked on the frozen implementation.
  The [fixed-six experiment](CONNECTED_SELECTION_EXPERIMENT.md) is the next gate;
  technical success does not close portrait or population acceptance.
- The [independent audit](NARRATIVE_SELECTION_AUDIT_V1.md) identifies remaining
  issues: all-missing household composites can receive a significance floor;
  grouped facts can carry additional negatives beyond the primary-candidate rate;
  combined anchor/passage priorities can be long; prevalence conditioning needs
  clearer separation from sampling conditioning. These are explicit next-version
  tasks, not reasons to silently alter the frozen run.
- The six-person run completed but failed full-profile acceptance. Reading all
  66 fields found recurring origin-first structure, abstract writing and scope
  errors despite restored widowhood, education and parental loss. The next
  diagnostic must hold the earlier rich life material fixed to isolate loss
  during writing. No rare-trait retention or style success is claimed from the
  offline selection rates.
