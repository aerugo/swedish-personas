# Child family roles: bounded evidence and implementation recommendation

Date: 2026-11-29. Research extraction and source review; no inference, acceptance verdict or new population claim. Production implementation is owned separately by the parent task.

The useful next component is **the child's registered family type**, sampled before life creation. It gives the writer better people and relationships to develop without prescribing a family scene or a hardship story. A couple-with-children household currently leaves open whether the focal child lives with original parents, one original parent and a stepparent, or other adults in a parental role. The household count validator alone cannot settle this.

## Evidence available now

[SCB LE0102T17](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__LE__LE0102__LE0102B/LE0102T17/) publishes child-level counts jointly by **exact age, registered sex, Swedish/foreign background, family type and original parents' education**. We downloaded year 2025, using education total `30`. The measure is a stock at 31 December 2025, not an annual transition. There are 72 complete age0–17 × two-sex × two-background cells, each with six states. No interpolation is needed.

The source has 242 null cells across its full downloaded multidimensional table; none is in those 72 proposed cells. Among age18–21 slices, 13 of16 have a missing `Annan` count. Nulls are not zero. National totals for sex × age0–17/0–21 × six states agree in all36 comparisons with [LE0102T18N23](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__LE__LE0102__LE0102B/LE0102T18N23/). That regional table has broad age groups, so it does not supply a municipality × exact-age conditional.

Example: age15, boys, Swedish background, all parent education. Full source denominator **48,541 home-living children**:

| Source state | Count | Proposed couple-pool weight | Proposed single-parent-pool weight |
|---|---:|---:|---:|
| `Sambo4`, original parents together | 30,922 | 84.2011% | — |
| `Sambo5`, mother and stepparent | 3,599 | 9.8001% | — |
| `Sambo6`, father and stepparent | 1,714 | 4.6672% | — |
| `EnsamMor`, lone mother | 7,880 | — | 64.0338% |
| `EnsamFar`, lone father | 3,937 | — | 31.9925% |
| `Annan`, another person than parents | 489 | 1.3316% | 3.9737% |
| Compatible count sum | | 36,724 | 12,306 |

The last two columns are **our proposed modeled restriction**, not published household-conditioned rates. The six original probabilities remain count/48,541. For example, source `Annan` probability is 489/48,541 ≈1.0074%; neither modeled pool weight replaces it as empirical evidence.

## Definitions that constrain the join

**Household child position is broader than biological parenthood.** The [current household definition](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__BE__BE0101__BE0101S/HushallT06CKM/) includes biological/adoptive parents, guardians, foster parents and other adult relatives. Consequently, `BBarn` plus `SBMB25` does not establish two original parents. Keep `Annan` in both compatible pools. The same page describes register rules that may miss unmarried same-sex couples without shared children; those inference rules are not restrictions on believable fictional relationships.

**Family and household are different units.** SCB's [method report](https://www.scb.se/contentassets/ddfcaaff5e2f4f7ba4fb7c09a4655808/le0102_2015i16_br_be96br1701.pdf) defines original parents as biological or adoptive parents (printedp7), explains registration versus actual residence (p8), and shows how a household can contain multiple register families (pp9–11). Its examples and older counts are not contemporary prevalence inputs. These definitions justify deferring other/multifamily household classes rather than treating them as parentless. They also preclude reading registered family type as a custody or overnight schedule.

**Background is a birthplace classification.** The [SCB child-family definition](https://www.scb.se/hitta-statistik/statistik-efter-amne/befolkning-och-levnadsforhallanden/levnadsforhallanden/barn-och-familjestatistik/pong/statistiknyhet/barnfamiljers-ekonomi-20142023/) maps foreign-born children and Sweden-born children with two foreign-born parents to foreign background; Sweden-born children with at least one Sweden-born parent to Swedish background. Use the existing four-way base classification, never names, religion or ethnicity. Unknown categories remain unavailable.

The [2025 quality declaration](https://www.scb.se/contentassets/7ba82395dcad4a00801226fa9dfb03e5/le0102_kd_2025_v3_260625.pdf) describes family construction from registration, civil status and parenthood, and parental death from historical death records (p4). It does **not** resolve whether the death-history parent identity matches the biological/adoptive identity used in every family-type case. Its cover identifies the2025 reference period; section1.2.5 still contains older-year text. Use the actual2025 table query and flag that documentation inconsistency.

## Narrow adapter recommendation

1. Preserve every existing draw. After household and parental-loss enrichment, consider only age0–17, registered sex1/2, a supported four-way background, and a sourced `household_person_position` of `BBarn` with `SBMB25` or `ESMB25`.
2. Require sourced `parental_loss_by_current_age=none`. Positive, missing or ambiguous loss stays unavailable for this new component. Do not delete mother/father states, force `Annan`, or invent adoption to reconcile an unresolved parent-identity crosswalk. Absence of this component does not remove the existing bereavement story.
3. Read the exact age/sex/background source slice at education total30. Retain `Sambo4/Sambo5/Sambo6/Annan` for `SBMB25`, and `EnsamMor/EnsamFar/Annan` for `ESMB25`; normalize within that support. Label the assignment `model_prior_assignment`.
4. Keep **both probability systems**: complete source counts, source denominator and six empirical probabilities; separately compatible support, restricted denominator and sampling probabilities. Applying all-child weights to the no-loss subgroup is another unmeasured transport, not an empirical loss conditional. Rarity uses a clearly labelled source event and source denominator, not the modeled household probability or a multiplied joint.
5. Freeze a typed family-role anchor for life generation. Original-parent roles may be biological or adoptive; stepparent does not itself specify gender. Names, ages, ordinary interactions and wording can be fictional and compatible. Do not infer separation cause, neglect, conflict, death, adoption history, legal custody, contact frequency or alternating residence from the category. Do not require every family fact in every field; preserve existing stochastic salience.
6. Keep the preferred v1 prose system and existing eleven-field path. No extra classifier/judge/rewrite call is needed. Check the life household members agree with the sampled role at the registered home while allowing other people and nonresident relationships. Do not turn a single-register-home constraint into exclusive actual residence.

This is an intentionally bounded join, not a claim that the population's family arrangements are solved. Generalizing to multifamily households, ages18–21, parental loss, parent education or geography requires another measured conditional or a separately declared model. Shared residence should follow only after its survey population can be identified; a lone-parent register category alone is insufficient.

## Existing work and immediate checks

Inspected `src/rich_households.py`, `src/rich_family.py`, `src/rich_life_history.py`, `src/rich_context.py`, and the identity research `RESEARCH_NOTES.md`, `ACTIVATION_REVIEW.md`, `findings.json`, `activation_evidence.json`. Existing `child_residence_after_parent_separation` already records age-linked survey evidence but is inactive. It is not a new discovery, and it should not be applied to all children outside original-parent households: parental death/unknown identity/parents abroad can fall outside the survey universe.

Source-focused review of the new `src/rich_child_family.py` found the six-state labels, birthplace mapping, retained `Annan`, and narrow loss/household gate consistent with this recommendation. Requested two small provenance clarifications: bind cached definition documents as well as numeric table receipts, and state the unmeasured no-loss transport explicitly. This is not a whole-pipeline semantic certification; future portraits must still be read for whether the roles survive and produce believable, varied relationships.

Required cheap checks: all72 source distributions; exact preservation of older draws; no RNG draw for unavailable cases; both compatible supports retain `Annan`; positive-loss cases remain unchanged; null/unknown categories fail unavailable; empirical versus model probability metadata stay distinct. A fresh cohort should include ordinary original-parent families, stepfamilies, lone-parent families and explicit unsupported cases without forcing rare outcomes into representative sampling. Challenge cases can exercise rare branches separately.

## Reproducible artifacts

- `raw/LE0102T17_{query,metadata,data,receipt}.json`: exact API query/response/hash evidence.
- `raw/LE0102T18N23_{query,metadata,data,receipt}.json`: independent national total cross-check.
- `raw/documents_receipt.json`: URLs, retrieval timestamps and SHA256 of cached source definitions.
- `definitions_evidence.json`: source document locators and bounded interpretations.
- `family_role_candidate.json`: inactive research specification and all72 source/model cells.
- `source_audit.json`: deterministic extraction checks and source bindings.
- `build_family_candidate.py`: offline rebuild; run `.venv/bin/python research/rich_personas/family_followup/build_family_candidate.py` from repo root.

The candidate is research evidence for implementation, not an accepted release or observed joint distribution. No inference was performed for this research task.
