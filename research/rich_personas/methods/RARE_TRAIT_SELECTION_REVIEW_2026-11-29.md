# Rare traits: selection is not the same as faithful narration

## Assessment

The two reported omissions do **not** establish a defect in the stochastic
selector. Keep its probabilities unchanged for now. Fredrik's unselected alcohol
anchor is an intended possible outcome; Yvonne's sometimes missing religious
practice was already selected and protected. The latter is a writing/realization
failure, not insufficient selection probability.

This follows POR requirement R20: uncommon sampled traits should generally
survive, common traits should vary, and neither all facts nor all topics are
mandatory. The POR explicitly rejects rarity based on arbitrary joint cells.
`rich_selection.py` selects original versus edited *component records* under
cohort controls; its low-count diagnostics are not population rarity or narrative
selection. Narrative emphasis is implemented by `rich_salience.py`.

## Exact traces

Source profiles below are in
`artifacts/rich/gemma_continuous_life_v1_four/arms/notes/profiles/`.
Candidate records are at `/narrative_selection/anchors/candidates`, identified
by `id`. Assignments are at `/selected_components`, also identified by `id`.

**Fredrik, `19a83db5769a9e637dd6ada04fcb4f97.json`:**

- `alcohol_use_and_screen=weekly_screen_positive` has a modeled state mass of
  0.0542257296. The frequency × screen joint is explicitly unmeasured; it was
  constructed assuming independence among drinkers. Calling 5.42% a measured
  Swedish prevalence would be wrong.
- `_rarity()` deliberately combines both screen-positive frequency states. Their
  sum is **12.38%**, the recorded source marginal for men aged 30–49, not the
  whole population. This is the relevant supported screen event for salience.
- At seed 0, inclusion probability is **0.6912167232**, draw
  **0.8645971871**, so `selected=false`. The decision is consistent with the
  declared policy and “usually, not always”; no probability or provenance was
  silently dropped.
- Life `/details/13` (`d14`) says: “Fredrik dricker ett glas vin eller en öl varje
  vecka, ofta i sällskap med vänner eller sin rumskamrat, för att varva ner.” It
  links to the whole alcohol component but expresses only drinking frequency,
  not the positive screen. Its supporting-passage probability is .62, draw
  .9817755530, also unselected. It still reaches the writer as editable material
  with `prioriterad=false`; unselected does not mean removed from the payload.

**Yvonne, `b5aff478f73fa113f523f4fd1abc0d88.json`:**

- Monthly religious attendance has an 8% recorded source marginal, distinct from
  affiliation, belief and weekly prayer. At seed 0 its probability is
  **0.8378301798**, draw **0.3032960047**, and `selected=true`.
- Life `/details/1` (`d02`) explicitly says she visits a free church in Falun at
  least monthly. The passage is protected with selection probability 1.0.
- Both material-position requests carry the exact monthly-practice priority and
  the whole selected d02. The fresh control retains general faith/church
  connections but loses the monthly practice; material-last states it in
  `healthcare_persona`. Raising the selector probability would not fix the
  control because it was already selected.

The current six-person run is
`artifacts/rich/gemma_material_position_v1_six`: exact inputs are at
`requests/{control,material_last}/<id>.json`; finished fields are at
`arms/{control,material_last}/profiles/<id>.json`. Both Fredrik outputs omit the
positive-screen facet. The candidate mentions weekly drinking; the control
mentions a drink at monthly pub visits, without ruling out other drinking.
Neither omission establishes a false explicit assertion that he has no problems.

## Offline check

[Audit JSON](../../../artifacts/rich/rare_trait_selection_audit_2026_11_29.json)
replays the complete actual assignments and life records through
`anchor_selection()` and `passage_selection()` for seeds 0–1999 for each person:
4,000 complete anchor/passage-plan pairs, no demographic resampling, edits or
inference. Seed-0 target candidates exactly match the archived plans. Input
records remain unchanged; source/code hashes are recorded.

| Anchor | Selected across 2,000 seeds | Mean declared probability |
|---|---:|---:|
| Fredrik positive alcohol screen | 71.15% | 70.20% |
| Yvonne monthly attendance | 82.65% | 82.78% |
| Yvonne belief in God | 39.65% | 40.33% |
| Yvonne religion very important | 38.85% | 39.97% |

Religious importance has no reviewed rarity adapter and therefore no automatic
rarity bonus. Its available conditional model distribution must not be relabeled
as population prevalence. Personal significance remains a separate possible
policy consideration, not an error proven by these cases.

Fredrik's d14 is selected in 89.10% of replays and whenever the alcohol anchor is
selected. Yvonne's d02 is selected in 99.00%. These are **selection/link coverage**
rates, not faithful semantic realization rates or population statistics.

## Bounded next step

Do not change the rarity curve or force the missing topics into these particular
biographies. First add a small explicit realization review beside the existing
selection audit: separate **not selected**, **selected but no meaningful
material**, **linked but only partly expressed**, and **faithfully expressed
somewhere in all eleven fields**. Use these two actual records plus varied
positive/common/absence controls, with exact source meanings and quotations.

The concrete boundary is `passage_selection()`: it protects a passage based on
anchor IDs, not semantic entailment. Fredrik's d14 demonstrates why an anchor
link cannot certify all facets of a compound state. Existing diagnostics already
say selection is not achieved mention, so this is an audit gap to make visible,
not a proven erroneous implementation claim. A later writing intervention must
improve this measured realization without turning every selected fact into a
required section, inventing symptoms, or sacrificing the portrait's prose.
