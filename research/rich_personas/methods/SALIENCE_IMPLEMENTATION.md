# Narrative selector: first implementation

2026-11-29. `src/rich_salience.py`, version `rich-narrative-salience-0.1`.
This is an editorial selection experiment, not demonstrated prose improvement.
No model calls, demographic draws or biography edits occur in this module.

## Contract

`anchor_selection(row, assignments, variant_seed=0)` accepts a sampled row
(`id`, `base`) or original base record (`uuid`). It returns `version`, `kind`,
`person_id`, `variant_seed`, the complete policy, `candidates`, `selected`, and
diagnostics. Each candidate has an ID, underlying `anchor_ids`, `detail_ids`,
content, origin, prevalence interpretation, salience, inclusion probability,
draw, decision, reasons and source-assignment hashes. `selected` contains complete
copies of the selected candidates. Base joint-cell probabilities are never used.

`passage_selection(person_id, life, anchor_plan, variant_seed=0)` preserves the
anchor decisions exactly. It selects whole details, resolves detail-reference
paths, protects an existing connected passage for each selected anchor, and keeps
the surrounding dependencies. It also carries every selected anchor into the
writer plan, including undeveloped ones. The plan records its anchor-plan hash,
unbridged selected anchors, unresolved references and `anchors_rerolled: false`.
Invalid cyclic references or inconsistent selected/candidate records fail.

`prompt_selection(plan)` returns the archived selected candidates as compact
objects with exactly `id`, `anchor_ids`, `detail_ids`, `content`, `reason`.
It does not recompute selection. Export lineage can compare this projection with
the exact life/writer request and the archived sidecar.

All randomness uses SHA-256 streams keyed by version, person, variant seed,
decision type and candidate ID. Reordering the assignment or detail lists does
not change results. A changed variant seed cannot mutate facts or consume the
population sampler's RNG. Full original assignments remain separate consistency
constraints; the compact selection list is not a replacement for them.

## Editorial policy and measurement scope

Common affirmative candidates start at q=.40, with modest bounded person and
candidate variation. Reviewed uncommon events add a smooth rarity contribution
`.55 * exp(-(p/.16)^2)`, capped at .96. Negative responses start at .03; missing
responses receive zero. These settings are editorial probabilities, not Swedish
statistics. Meaningful adult education, family and history facts can have a
separate salience floor. An unmarried child's marital status receives zero
emphasis; minors receive no adult education/history floor.

The reviewed adapters are deliberately narrow. Activity frequency uses **any
participation during the year**, not a tiny exclusive frequency bin. Household,
object and composite distributions acquire no automatic person-rarity bonus.
Source raw marginals take precedence over downstream age/latent/parent-state
draw probabilities where the sampler preserves both. Identity subgroup estimates
remain labelled conditional. Screens remain screens, cumulative register history
remains bounded history, and childhood parental loss uses the explicitly modelled
any-parent event within its recorded window rather than multiplying two risks.

Religious affiliation is labelled **model assignment distribution, conditioning
unresolved**: existing receipts do not distinguish a marginal draw from one
conditioned on pre-existing religious importance. Its rounded-zero minority priors
are not observed rates. Missing source traces, unreviewed periods, unsupported
families and invalid vectors yield unknown rarity. Unknowns may still be salient.

Exact aliases collapse with original input hashes retained. Positive registered
fraud carries its broader registered-history parent. Household pet presence/type/
count and boat ownership/use/count become connected units with all factual scopes
preserved; their mixed denominators are not combined into a prevalence estimate.
Own-child and household-resident-child counts remain distinct.

Life significance comes from explicit `central`, `supporting`, `incidental`
metadata, or a documented unspecified default. No sentiment keyword score,
compulsory adversity, contrast, scene quota or per-field allocation is used.
Selected-anchor bridges are preserved whole. Other whole passages vary; a
timeline receives independent history salience. More than 30 selected candidates
raises an overload diagnostic without truncating the life.

## Verification and open gates

20 focused offline tests pass: determinism, nonmutation, RNG isolation,
reordering, seed variation, source/conditional semantics, invalid measurements,
negative and tiny-conjunction traps, age-appropriate salience, scoped grouping,
whole relational passages, dependency bridges, undeveloped anchors and archived
projection. A 1,000-seed test checks broad selection ranges for rare/common
activities and ordinary central relationships. These are algorithm checks, not
population or literary validation.

The root's separate fixed-person multi-seed audit will measure actual workload,
unknown-rate coverage and overload before inference. Selection is not faithful
realization: the subsequent all-eleven-field reading must assess omission,
flattening, unsupported claims, inventories and ordinary relationship substance.
The model's significance metadata may itself be biased and remains an evaluated
heuristic. No acceptance of the recipe follows from these unit tests alone.
