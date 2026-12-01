# Executable architecture proposal

Research recommendation, 2026-11-28. Not yet implemented. The user's authorization for active LLM component editing is incorporated. All thresholds below are proposed engineering settings, not observed Swedish statistics.

## 1. Component registry and epistemic contract

Use a normalized registry, not one JSON file with an unexplained probability per trait. Separate `component`, `measurement`, `parameter_set`, `dependency` and `narrative_affordance` records.

```json
{
  "component_id": "example.household_pet_dog",
  "label_sv": "hund i hushållet",
  "states": ["yes", "no", "unknown"],
  "unit": "household",
  "eligible_population": {"country": "SE", "age_min": null},
  "measurement_kind": "current_state",
  "reference_period": {"year": null, "window": null},
  "concept_distinctions": ["household dog presence is not personal legal ownership"],
  "evidence_ids": [],
  "parameter_set_id": null,
  "dependency_ids": [],
  "source_status": "awaiting_verified_measurement",
  "activation_status": "disabled",
  "narrative_affordances": ["routine", "relationship", "cost", "travel arrangement"],
  "hard_constraints": [],
  "model_editable": true
}
```

The example intentionally has no invented probability. A measurement stores publisher, original URL, table/page/cell, accessed date, geography, fieldwork dates, questionnaire/definition, numerator, denominator, weighting, mode, age bounds, uncertainty, missingness, raw-file hash and reuse terms. A parameter set stores any transformations, smoothing, extrapolation and justified conditioning variables. Never overwrite an observed measurement with its modeled conversion.

Origins on each instantiated fact:

- `empirical_assignment`: sampled from an inspectable source-derived parameter;
- `model_plausibility_edit`: changed by the editor, with original assignment retained;
- `model_prior_assignment`: important attribute proposed without a measured target;
- `fictional_elaboration`: ordinary contextual invention;
- `derived`: deterministic consequence of other facts.

Keep `source_assigned_value` and `final_value` separate. A model-edited final value must not retain an evidence badge implying that the original sampling distribution directly generated it.

Missing, not asked, refused, ineligible and observed-negative are distinct. Model invention may fill a narrative gap, but must not silently convert an unknown statistical attribute into a supposedly observed majority value.

## 2. Broad registry, modular activation

Research a broad catalogue, but activate each module only with a defined sampling/approximation policy. Separate counts of researched families, extracted measurements, executable components, activated components and narrative mentions.

Use a sparse graph of modules:

- identity/demography and geography;
- household composition and kinship;
- upbringing, origin and migration history;
- education, current activity, employment and resources;
- housing, transport and assets;
- health, functioning and care;
- faith, values, civic and political participation;
- social ties, leisure, pets, food, culture and travel;
- life events and current unresolved circumstances.

Within a module, use compatible joint data or a fitted conditional model. Between modules, document each link as empirical, logically necessary, qualitative, or model heuristic. A graph edge is not automatically causal. Avoid demographic determinism: observed group differences still leave variation inside groups.

Sample households/relationships once and derive members' compatible views. Do not independently give every person a partner, children, pets and housing and then ask prose to conceal contradictions. Match person-level and household-level totals separately; membership counts can overlap and need not be unique individuals.

## 3. Sampling with unknown dependencies

Priority order:

1. Compatible Swedish joint microdata or published cross-tabulation.
2. Swedish conditional model fitted with weights and partial pooling; validate held-out cells.
3. Swedish marginal evidence plus documented weak/qualitative dependence.
4. A clearly labeled model-informed prior or dependence proposal.
5. Explicit unresolved/disabled component where even an approximate assignment would be misleading.

This order is about evidential strength, not a ban on creative detail. An ordinary dinner or a person's dislike of a noisy dishwasher does not need a population estimate. A new diagnosis, criminal history, ethnic identity or household child count changes the modeled biography and should enter the typed life record as a sourced, heuristic or edited assignment.

Where only marginals exist, acknowledge partial identification. For two binary traits with probabilities `pA` and `pB`, the possible overlap lies between `max(0, pA+pB-1)` and `min(pA,pB)`. Their product is one independence assumption, not a fact. Do not apply a precise likelihood penalty to a joint cell with no evidence.

Draw source-parameter uncertainty at the cohort/scenario level, then individuals conditional on that draw. Drawing a fresh prevalence for every individual can hide shared epistemic uncertainty. Distinguish source uncertainty, sampling fluctuation, definitional mismatch and model-choice sensitivity in the audit.

## 4. Life history representation

Store events with dates or age intervals, participants, durations and current consequences. Separate current prevalence, annual incidence, ever-experienced events, recurring behavior and accumulated exposure. These cannot be interchanged.

Prefer directly measured retrospective probabilities by cohort for early parental loss or prior conviction when available. Otherwise use an explicit life-course model with competing events, exposure time and historical rates. Never sum contemporary annual rates across a lifetime without an assumption.

Do not use a universal trauma count. A real history may be uneventful, fortunate, difficult or mixed. Dependence and resource constraints can produce clusters; an arbitrary per-person adversity cap can erase real compounded hardship. Flag extreme accumulation for review and track what the model changes.

## 5. Active model editing as candidate construction

Input: anchored skeleton, sampled components, life chronology, dependence evidence, uncertainty and edit permissions. Output: classification (`incoherent`, `very_unlikely`, `unusual_credible`, `ordinary`), concise rationale, references to relevant fact IDs and one or two minimal alternative patches where useful. Ask the model what specifically conflicts, not merely whether the person feels typical.

Keep the original as candidate 0 unless it violates a real hard constraint. Keep the same person ID and skeleton. Candidate 1 may be an active component correction; candidate 2 can retain the unusual traits while adjusting the timing, intensity or fictional context when this is a credible alternative. This is not a requirement to explain away every unusual combination with a dramatic backstory.

Model confidence is an ordinal judgment, not a calibrated probability. Do not pass a model's guessed rate off as Swedish survey evidence. Direct joint observations take precedence over an editor's unfamiliarity. Editorial reasoning can use full context but may not manufacture a citation or convert a name into measured religion/ethnicity/behavior.

Edits should be reversible and inspectable, including additions as well as removals. Permit changes to important components, not only wording. The user has explicitly authorized this stage.

## 6. Cohort alignment after editing

**Preferred pilot:** candidate selection with fixed person IDs and known cohort targets.

For each person `i` and candidate `k`, define binary choice `z[i,k]`; require `sum_k z[i,k] = 1`. Disallow candidates with hard contradictions. For each supported control `c`, constrain the selected feature total:

`L[c] <= sum_i,k z[i,k] * feature[c](candidate[i,k]) <= U[c]`.

Use exact rounded totals only where the target genuinely warrants it; uncertainty intervals and small-sample integer feasibility often require bands. For the tiny showcase, preserving the initial sample's supported counts can isolate editor drift without forcing it to match national percentages. Release-scale controls should use source targets and declared calibration policy.

Minimize a documented cost combining logical validity, model plausibility judgment, number/severity of changes and distance from supported distributions. The weights are engineering choices; run sensitivity variants. No objective term may pretend an unsupported intersection has an empirical frequency.

A small mixed-integer solver can choose candidates. A simpler initial implementation can perform within-stratum exchanges of editable component assignments while preserving controls, then re-review the affected people. Pair swaps preserve only the features included in their stratum/control design; validate all other supported joint controls afterward.

If the candidate bank cannot satisfy constraints, generate targeted alternatives or explicitly report infeasibility. Do not silently drop people, erase a rare category, widen a source bound, or regenerate attractive replacements. Every final record must point to its selected candidate and all earlier proposals.

**Avoid:** repeated one-way rejection until every person feels typical. This changes inclusion probabilities, can erase tails and turns model familiarity into a hidden selection mechanism.

## 7. Rich fictional life record

After structural edits and cohort selection, create a shared life record before writing any of the eleven fields. It can contain household interactions, work/school tasks, routines, abilities, preferences, friendships, ordinary memories, current practical decisions, material context and plans. Let different people have different amounts of salience in each domain.

Ordinary specificity is valuable: who does a task, where it happens, which object is involved, what recurs, what the person ignores or postpones. A single useful detail can connect several fields; repeated sentences are not continuity. Avoid mandatory 'flaws', obligatory goals, forced adversity and compulsory inspirational recovery.

The model may introduce major new attributes while world-building, but must emit them in the typed record with their origin. Re-run consistency and distribution-drift checks for those additions. Prose should not smuggle in an extra child, relationship identity, diagnosis or financial crime that never appeared in the record.

Creative additions can be revised freely for coherent dates, household roles and realistic time/resources. They remain fictional, not population measurements. Maintain a persistent record so later paragraphs cannot contradict earlier ones.

## 8. Eleven-field writing

The writer receives the life record and writes contemporary Swedish. It should not receive source confidence intervals or statistical category labels as prose material. Keep audit information out of the reader-facing portrait.

All eleven fields should contain age-appropriate substance. Professional material may concern school, care routines, previous work or current daily activity. Career goals can describe a modest practical preference or an unresolved choice; it need not manufacture ambition. Sports, arts and travel can describe ordinary consumption or routines without making everyone a participant or enthusiast. Healthcare prose should not require a clinic visit or invent a diagnosis.

Use lexical variety and small authentic details, but do not turn every immigrant background into food/festival stereotypes. Avoid mandating a person's name at the start of every field. A name is an identifier, not a psychometric variable.

## 9. Auditing stages separately

Save `sampled`, `edited_candidates`, `selected`, `life_record`, `written`, and `reviewed` artifacts. Compute attribute distributions at every transition, and narrative mention rates separately from attribute prevalence. Include initial failures and retries in receipts.

Use the same development people across recipe iterations. Freeze registry/recipe before the fresh evaluation cohort. Run a separate rare/coherence challenge panel. Test an editor-off ablation and at least one alternative editor setting/model on identical inputs; useful plausibility improvements must outweigh measurable stereotyped deletions or population compression.

The deliverable can be rich useful fiction while its unmeasured high-dimensional joint distribution remains uncertain. State that boundary directly. Matching margins alone does not justify claims about real Swedes' causal behavior or downstream survey accuracy.
