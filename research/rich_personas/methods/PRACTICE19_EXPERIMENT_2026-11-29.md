# Optional everyday practices before life generation: six-case development check

2026-11-29. **Predeclared development experiment, not a release acceptance test.** Cases and seed were agreed before selector outcomes or new prose. No inference was performed to write this plan. Exact selector outcomes are recorded below and were revalidated against the frozen selector before inference; all six full plans remained unchanged.

The new mechanism supplies a few optional, sourced descriptions of how an already compatible activity can be done. It adds procedural knowledge to the person's life input; it does not add another general vividness instruction, a complete portrait example, a new statistical trait, or an editor/judge call. The preferred `swedish-guide-v1` writer stays unchanged. The eight-card [library](../everyday/practice_library_pilot.json) and [source note](../everyday/PRACTICE_LIBRARY_PILOT_2026-11-29.md) remain explicitly separate from prevalence evidence.

## Fixed people and reference biographies

Use the original 48-person pool in `artifacts/rich/gemma_v1_broad48_checkpoint/sampled.json`, seed **2026112931**, and development indices **4,11,13,17,29,41** in that order. Keep **narrative_seed=0**, including practice selection. No seed search, card reroll or replacement of a case after seeing exposure or output. Reconstruct/freeze the same full 48-person sample and verify its base records and component assignments against the archive before selecting these six; only the declared recipe version should differ. A changed statistical assignment is a protocol discrepancy, not a literary improvement.

| Index | ID | Person | Activity evidence in the frozen pool | Existing complete v1 reference |
|---|---|---|---|---|
| 4 | `22ea8e6c0d8d26da463890d9e0ec4744` | Carina Hillgren, 57; social worker | `som_crafts=at_least_weekly`; books/outdoors weekly; nature reserves monthly; volunteering subtypes no. | `gemma_v1_broad48_checkpoint` |
| 11 | `004897374f1d38220ddd4a544481e499` | Christer Harambasic, 72; not currently employed | `som_outdoors=monthly_less_than_weekly`; reserve visits yearly; crafts/books/study circles absent. | `gemma_scope18_check` |
| 13 | `f2078875580a3f6ff3e7e4f254ed6272` | Ella Berg, 17 | Books monthly, crafts yearly, outdoors/reserve visits weekly; `scouts_membership_youth_prior=no`. SOM-based ordinary activity anchors cover age 16+. | `gemma_v1_broad48_checkpoint` |
| 17 | `6def08c10a9353711fd04ba74a761e5e` | Elias Karlsson, 11 | No adult SOM anchors; `scouts_membership_youth_prior=no`. **Declared no-eligible-card reference.** | `gemma_v1_targeted17_check` |
| 29 | `9155bca38a801fbe2650717a65b0be49` | Olof Johansson, 23; packaging machine operator | Crafts/outdoors weekly; `volunteering_social=yes`, `volunteering_leisure=yes`; books absent; scouts no. | `gemma_scope18_check` |
| 41 | `1d285fdc7515ff17fe7192f99fd55633` | Johanna Åhlberg, 32; care assistant | Books monthly and outdoors weekly; crafts/study circles/volunteering subtypes absent. | `gemma_scope18_check` |

Reference paths are `artifacts/rich/<run>/profiles/<id>.json`. Record their hashes in the experiment manifest/preparation artifact. Original Stig/Julia in `gemma_styleguide_v1_8k` remain qualitative references for warmth, detail and relationships; they are not two additional experimental cases or untouched controls. In particular, Stig's old material contains documented prior corrections.

These six were selected by ages, existing activities and current work/life roles, not by identity guessed from a name or by later prose performance. They are reused development cases. The selection is neither a representative population sample nor coverage of every card or demographic group.

## Selector and source boundary

Use the deterministic production selector with the frozen eight-card library and seed 0. Its editorial exposure policy is a 25% no-card gate, at most two cards per person and at most one from a shared broad anchor. This percentage controls an experiment's input exposure; it is **not** a population probability. Keep both gate exclusions and no-eligible outcomes. Empty exposure must not create a new biography statistic or require the model to mention an absence.

Ordinary SOM activities use their age-16+ scope; no/none/unknown values do not make a card eligible. The scout card requires positive active scout assignment and source ages 8–12. The picture-book card is deferred where the pre-life record does not establish a compatible child age 0–3 and reading relationship. Environmental membership alone does not establish a collective volunteering activity. Exact eligibility and exclusion reasons will come from the selector, not this table's informal descriptions.

Broad activity → specific procedure remains a **fictional refinement**: crafts do not establish woodwork, outdoors does not establish birdwatching, and social volunteering does not establish a second-hand shop. The source supports the operation, not the individual's participation, frequency, competence, equipment, organisation, motivation or family relation. Existing statistical scope, finances, time, age and relationships continue to constrain the fiction. Naming a source organisation or copying its recruitment language is not required.

The offline selector preflight is saved in [practice19_selection_preflight.json](practice19_selection_preflight.json), including every full plan, matched observation/value/period, exclusion reason, plan digest, exact reference-profile hash and the sampled-pool/library hashes. The calls replayed deterministically and did not mutate their input rows. Final selector SHA256 `999c59f8a23e1ec874474c5f73cfb0a7d5a2e22865f14e3b116f3be00b1e30a2` reproduces every full plan from the earlier capture; its 14 focused tests passed. All bound source hashes were checked again before this protocol was frozen. They used frozen sampled assignments, before any new classifier/editor; actual generation must disclose a difference if a gated editor changes an assignment.

| Index | Eligible cards before exposure gate | Exact seed-0 outcome |
|---|---|---|
| 4 Carina | Book discussion; bird observation; textile patch; wood spoon | `selected`: `practice_book_discussion` |
| 11 Christer | Bird observation | `selected`: `practice_observe_bird` |
| 13 Ella | Book discussion; bird observation; textile patch; wood spoon | `selected`: `practice_observe_bird` |
| 17 Elias | None | `no_eligible_card`: no cards |
| 29 Olof | Collective litter picking; bird observation; second-hand goods; textile patch; wood spoon | `seeded_no_card`: no cards; exposure draw `0.024221090969528847` is below `0.25` |
| 41 Johanna | Book discussion; bird observation | `selected`: `practice_book_discussion` |

The outcome is **four exposed people and two zero-exposure people**, using only **two of eight card types**, twice each. All exposed people happened to receive one card. These outcomes are retained: no adding a craft or volunteer example, changing the seed, or replacing Olof to improve coverage. The repeated book/bird cards allow a limited check for stock patterns but do not test the other six procedures. The library SHA256 is `5e9e34740bd2c90bb65f500b2aad321c199603bea177ff596a8de252ed38a1f1`.

## Generation and cost boundary

Use the real production route with `--everyday-practices`, `--work-before-life`, `--life-material concrete-notes`, `--writer-style swedish-guide-v1`, the six declared development indices, seed 2026112931 and narrative seed 0. Keep the existing model `nvidia/google/gemma-4-31b-it`, writer temperature 0.7 and 8192-token writer allowance; thinking configuration remains omitted. Use two workers. Root records the exact CLI, source hashes, assets and final generation contract before dispatch.

No `--reuse-run`: classifier, work, life and writer may generate new outputs under their existing production policies. At an initial successful attempt in every required stage this is six classifier calls, three working-person work calls, six life calls and six writer calls; existing schema/error handling may change actual attempts and must remain visible. There is no new inference stage for practice selection, literary judging, rewriting, candidate ranking or choosing a better version. Preserve failures and uncertain dispatches; do not replace a failed person or regenerate for quality. The new exact requests must fit the unchanged context/output limits before dispatch.

The low-cost comparison is one new complete production portrait per declared person against an already saved v1 biography. It **does not isolate a causal effect**: life/work fiction is new, the older baselines span recipes 0.16–0.18, and source-context/operational corrections may differ. Elias and any seeded no-card cases provide observations of the zero-exposure path, not matched causal controls. Do not describe card-versus-no-card score differences as treatment effects.

## Reading and decision

Read all **66 new final text fields and 12 lists**, then their life material, selected card plan and relevant source constraints; compare with all six reference portraits. If a person fails, preserve the missing coverage and read every completed portrait instead of filling the gap with another person. Reviews are Codex editorial judgments, not independent human ratings. No extra LLM judge is used.

Assess whole believable portraits: natural Swedish, useful actions/relationships/history, variation, warmth, ordinary compatible invention, and preservation of consequential source meanings. Trace whether supplied procedure becomes an individual action or merely another competence label, reassuring explanation or stock scene. Credit an unused card when the portrait works without it. Do not reward card mentions, word counts, compulsory scenes, pessimism or all-facts coverage.

Separately record source/relationship/financial contradictions, inherited baseline issues, source-organisational copying, and new procedural claims beyond the card. Watch whether two people acquire essentially the same routine. The library must not make all craft participants skilled, all volunteers virtuous, or all outdoor activities therapeutic. Olof's registry-versus-self-described relationship issue remains a known source-fidelity check, not an excuse to resample his relationships or a measure of card effectiveness.

This screen can justify another development step only if more than one exposed portrait shows a useful, traceable gain in individual actions or relationships within the whole portrait, without a recurring new factual or formulaic failure. It cannot establish population calibration, production readiness or superiority from six different fresh lives. A mixed result remains mixed; no person-specific card/prompt recipe is selected after reading.

## Known library limits

The practical sources are skewed toward constructive, organised activities, associations and reading. They omit much ordinary unorganised life, solitary entertainment, messy domestic practice, nonparticipation and many interests. Two of eight cards concern crafts, and several invite cooperation. No distribution should be inferred from this editorial inventory. Neither the scout nor picture-book card need be exercised by this six-person cohort; that is a declared coverage gap, not a reason to add traits or children. More sourced procedures may be useful later, but this run must not expand the library in response to its own outputs.
