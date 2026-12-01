# Predeclared experiment: continuous life material

**Protocol under implementation, 2026-11-29.** Root has reviewed the four cases, sixteen-response ceiling and extension screen. Reconcile and freeze shared inputs, exact prompts, adapters and call limits before execution. Results belong in a separate file. Preparation and inference use the user's standing authorization to iterate autonomously.

## Question and what has already been tried

Can Gemma supply richer material by developing a continuous third-person account, rather than emitting annotated notes? Success means a recognizable person across all eleven final fields: connected relationships, actions, history and preferences, with natural Swedish and room for warmth, comfortable lives and compatible fiction. Length, scenes and adversity are not quality quotas.

This is **not a new idea**. [NEXT_RICHNESS_EXPERIMENT.md](NEXT_RICHNESS_EXPERIMENT.md), “Two bounded arms,” already proposed `life_account_sv` in the existing life call. The inspected executed contracts differ:

| Run | Accepted lives inspected | Returned material |
|---|---:|---|
| `connected_dev07` | 6 | `details[]`, 4–6 passages per person |
| `gemma_life_material_v1_fresh8` | 8 | `details[]`, 4–9 passages |
| `gemma_notes_work_v1_replay8` | 8 | `details[]`, 10–30 notes |

None of those 22 `stages/*/life.json` results contains `life_account_sv`. This is a bounded inspection, not a claim about every historical run. [CONNECTED_SELECTION_EXPERIMENT.md](CONNECTED_SELECTION_EXPERIMENT.md) records rejection of connected passages; [NOTES_WORK_EXPERIMENT_2026-11-29.md](NOTES_WORK_EXPERIMENT_2026-11-29.md) records mixed concrete-note results. Current `LIFE_SYSTEM` already asks for connected action and provides examples. Rephrasing that request would repeat prior work; this proposal changes the actual output contract.

The composition probe found a qualified reuse-permission gain for Martin but no variant improving two of three people. It does not establish that continuous upstream prose will work. The preferred original Stig/Julia remain stylistic references, including their warmth and imperfect but memorable detail.

## Cohort and limits

Use these existing people from `artifacts/rich/gemma_notes_work_v1_replay8`, with no replacements after seeing output:

| Person | ID | Contrast |
|---|---|---|
| Martin De Geer, 40 | `6ae817a8c3c32d8710723db306e19254` | Comfortable working adult; care, volunteering and social fatherhood |
| Yvonne Grufman, 75 | `b5aff478f73fa113f523f4fd1abc0d88` | Older woman; married but living apart, adult children and important faith |
| Asha Persson, 3 | `efb5ebbcacb7983850909e61fd81a7e4` | Young girl; preschool and family interaction |
| Fredrik Pettersson, 40 | `19a83db5769a9e637dd6ada04fcb4f97` | Nonresident young son, faith, cooperative involvement and financial constraints |

Both working adults are men in the same occupation. There is no working-age woman, teenager or migration case. This small reused panel cannot establish general or population quality.

**Ceiling: 16 received generation responses**, four people × two arms × life and writer. Both arms have fresh controls, not historical outputs as controls. No new classifier, editor, work, planning, provenance-extraction or judge call. One response attempt per stage; no format or quality retries. Failed life skips its writer but remains in the denominator. Retain transport errors; never silently requery a received orphan or uncertain dispatch.

## Shared facts and reconciliation before freezing

Keep identity, sampled component values and meanings, original anchor-selection decisions and established work unchanged. Do not reroll traits or erase unusual combinations. Original profiles and receipts remain immutable.

Current [rich_pipeline.py](../../../src/rich_pipeline.py) sends base, components, priorities, work and schema/material contracts to life generation, **not** the archived household/timeline as fixed input. Both arms therefore need common preparation: supply a reconciled **fixed life core** containing established family members/ages/residence, chronology and major attributes. Attach that core to new records in code instead of regenerating it. This is a shared experimental change, not a result.

Save exact before/after JSON paths, source evidence, provenance and reasons in `reconciliation.json`. Apply identical changes to both arms. Known checks:

- **Martin:** highest completed education remains shorter than nine years. Reconcile old “early years”/ninth-grade wording without inventing a new qualification or age; ninth-grade attendance need not mean completion. Leo remains a resident social child, with zero registered own children. Membership, belief, unaffiliated self-description and low religious importance are distinct measures.
- **Yvonne:** reconcile `Ensamstående` with married/living alone; retain Lars and separate residences. Preserve the three children's consistent ages and birth events. Holiday affordability is E223, actual past-year travel F556, and home warmth E213; these are not interchangeable or lifetime histories.
- **Fredrik:** preserve eight-year-old nonresident Leo and the compatible birth/move chronology; no adult child or grandchildren invented to explain it. Base fact f008 assigns self-reported BMI 30 or higher; the previous unassigned-weight criticism is [withdrawn](REVIEW_CORRECTION_FREDRIK_BMI_2026-11-29.md). Personal struggle is optional compatible fiction, not a consequence established by BMI; neither a dietary cause nor treatment status follows from that measurement. E216 includes the vegetarian alternative, not just fresh meat/fish. Particular constraints can coexist with reported economic ease.
- **Asha:** preserve the family ages and preschool context. Ordinary play does not establish clinical growth, ideal health or assessed developmental advantage.

Fredrik's archived core incorrectly makes his wife co-resident while his sampled personal household position is `Bbild` (other nonalone person). Adding another adult alone would not resolve the personal-position mismatch: [SCB's definition](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__BE__BE0101__BE0101S/HushallT06CKM/) excludes a person classified as a married partner in that household. Common fictional reconciliation makes Maria nonresident and establishes another unspecified adult in the shared rental home. It preserves marriage, the sampled household position, Leo and all ages/events. This particular living arrangement is a recorded fictional choice, not a statistical finding or evidence of separation; no reason or relationship quality is invented. Both arms receive the identical change, which limits direct comparisons with the archived portrait.

Old `details[]` and final biographies are reading references, not new life-generator input. Thus Martin's old claim that alcohol nonuse increased his energy is not silently frozen as fact. Preserve established relationships/events while allowing ordinary actions, conversation, dishes, settings, reactions and motives to change. Warm interpretation or metaphor is not automatically an error.

Consequential additions—diagnoses, identity, children, crime, major finances or life events—must be logged as model priors, never inferred to be empirical. For this fixed-core comparison, unsupported additions cannot silently alter the core: preserve and report them as boundary failures, without repair calls. Provenance labels alone do not validate inventions.

## Two life-stage contracts, no extra model stage

Both arms receive the same factual input and fixed core. Use Gemma 4 31B, temperature 0.7 and an 8192-token allowance for both life and writer. No thinking-mode or decoding change.

**A — fresh note control:** retain the concrete-note method with variable-length `details[]`, note IDs, origins, anchors and significance. No eleven-field coverage guard. Household/history/work comes from the shared core; only material and any major-attribute additions are generated. This is a fresh note control under common preparation, not byte-identical execution of the old pipeline.

**B — continuous account:** return `life_account_sv` as one third-person string with natural paragraphs, followed by `major_attribute_additions` (which may be empty). No parallel notes array, field routing, scene list, per-sentence anchors or significance decisions. The account is primary material, not a summary of a separately generated inventory.

Continuous material instruction, implemented and frozen in `src/rich_life_account.py`:

> Skriv ett sammanhängande livsunderlag i tredje person om hur den här personens liv fungerar. Ge människor, handlingar och erfarenheter plats att utvecklas när de hör ihop; annat får stå för sig. Du får hitta på förenliga vardagsdetaljer. De fasta förhållandena gäller även när du inte berättar ut dem. Skriv med naturliga stycken, utan ämnesrubriker eller en genomgång av alla komponenter. Underlaget ska ge en senare skribent användbart stoff, men är inte elva färdiga fält. Redovisa betydande nya modelluppgifter separat efter texten.

Keep the same broad 600–1000-word direction as A, allowing departure for the actual life and no length-based acceptance. Neither arm requires scenes, adversity, objects, virtues or all topics. Shared family/source instructions stay identical. Code may index existing paragraphs with offsets/hashes afterward; those are quotation references, not statistical support claims. No extraction call is added.

## Unchanged v1 writer; explicit adapter difference

Use the exact preferred v1 system SHA256 `14b5407150c870be2730ecad7b686dda39e292abe7227de21263bd43d7e6e16b`, model, temperature, 8192 allowance and eleven-field/two-list validator. No reuse-permission change, reordered output, demonstrations or adjacent statistics.

Existing `rich_styleguide.build_payload` requires `details[]` and a passage plan; it cannot accept `life_account_sv` unchanged. Freeze a research adapter before inference:

- Preserve shared base, all statistical observations/rules, anchor priorities, fixed core and work exactly.
- A supplies fresh notes and recorded passage flags; all eligible notes remain available.
- B supplies the complete account as editable narrative material in original order, not a fixed fact ledger or independently ranked sentences. An account-wide anchor list must not pretend to prove every priority was expressed.
- Keep the original sampled background-entrypoint content common to both as a separately identified frozen editorial input. Bind its original plan/source hash; do not pretend the old detail ID refers to a new note.

This tests a **generation-and-material-interface alternative**, not pure formatting of identical content. Test typed-value/core preservation, account text equality, receipt identity and final normalization offline. Do not claim ordinary production export compatibility before implementing its contract.

## Actual context feasibility and preflight

Historical accepted receipts under `gemma_notes_work_v1_replay8/stages/<id>/` report:

| Person | Life prompt / output | Writer prompt / output | Headroom with 8192 allowance: life / writer |
|---|---:|---:|---:|
| Martin | 21,775 / 3,774 | 23,569 / 1,591 | 2,801 / 1,007 |
| Yvonne | 18,974 / 4,106 | 20,991 / 1,371 | 5,602 / 3,585 |
| Asha | 5,520 / 1,635 | 5,256 / 974 | 19,056 / 19,320 |
| Fredrik | 21,619 / 3,557 | 23,165 / 1,443 | 2,957 / 1,411 |

The life receipts were replayed unchanged from `gemma_notes_work_v1_fresh8`. These are historical counts, not forecasts. Twice these shapes totals about 318,640 tokens; new material and fixed-core overhead may change that substantially.

The observed context limit is 32,768. A continuous account may exceed the old roughly 500-word adult notes. Inspect all exact life requests offline and use a matching tokenizer if available; otherwise label estimates, not exact counts. Do not send a known/strongly expected overflow.

Offline budget checking uses the official Google Gemma 4 tokenizer and chat template at revision `842da3794eaa0b77d5f08bae87a17459d91ff475`. The local template count plus one equals provider prompt usage on all 28 calibration receipts (sixteen archived life/writer requests and twelve composition requests). This remains an estimate for future calls. `gemma_token_budget.py` reserves a further 64 tokens before dispatch; assets, calibration receipts' hashes and helper are frozen. A failed budget gate ends this protocol without a completion request. Provider usage is reported separately and remains authoritative.

The implemented life requests measured before freezing estimate 4,009–21,448 prompt tokens across the eight cells, all within the gate. Writer requests remain dependent on each received life and are measured separately before dispatch.

Preflight Martin's A life/writer, then B life/writer sequentially, within the sixteen. Inspect every constructed writer request: Fredrik may become longer. Actual provider prompt count +8192 must fit, and completion must end with `stop`. If not, stop/redeclare this protocol: no silent truncation, lost statistical meanings, reduced allowance or extra token-count completion. A common lossless brief projection could be declared in a revised protocol; the existing canonical brief is a budget option, not proven better prose, and changes the baseline.

After preflight, at most two concurrent requests. Archive dispatches, prompts/user bytes, reconciliation/input/code/adapter hashes, raw responses, errors and actual usage. Accepted lives may feed pending writers without regeneration. Received failures and uncertain dispatches remain terminal. Historical receipts stay in `source_snapshot`, outside new usage totals.

## Reading, decision and open prerequisites

Read each complete life output, then every final eleven-field portrait and both lists against its fixed core and own material. Does the account actually supply a more particular life, or just longer praise? Track source→material→final gains/losses with exact quotes. Mask conditions initially where feasible and retain separate unmasked interpretation; this is Codex development reading, not a production judge.

Credit recognizable relationships, small reactions, useful history, distinct preferences, natural Swedish and compatible fiction. Check formulaic structure, inventory-like coverage, repetition and generic appraisal without phrase blacklists. Rare/defining circumstances should generally survive; common facts and incidental details may vary. No every-fact or scene checklist.

Separate consequential source changes from editorial preferences: education, family/residence arithmetic, work, faith distinctions, health, financial thresholds and reference windows. Distinguish inherited flaws from new ones. More words or a short field alone cannot decide quality.

Provisional extension screen: B improves both life material and the whole final portrait for at least three of four cases, including Asha, without consequential new distortion or material loss of defining substance in the remaining case. This is a small-panel operational screen, not a population success rate. Do not assemble a recipe by picking individual A/B winners. A pass only supports broader development testing; Swedish statistical coverage, dependencies, retention, fresh evaluation and production consistency remain open.

**Required before execution:** reviewed reconciled cores, exact prompts/contracts and adapter, measured life requests, offline core/adapter/runner checks, and a frozen snapshot. Passing these checks starts the four-response Martin preflight under this protocol; historical fit alone does not. No automatic promotion into the production default follows from this small experiment.
