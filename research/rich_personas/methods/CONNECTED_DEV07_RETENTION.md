# Connected dev07: export and uncommon-anchor retention

2026-11-29. Recipe `rich-swedish-development-0.10`; six fixed development cases, fresh Gemma 4 31B calls, narrative seed 0. This experiment disabled both the component editor and separate model reviews. This is Codex close reading of saved outputs, not human acceptance, a new critique-model call, or population validation. No generated artifact was rewritten.

The complete [machine-readable reading](</Users/hugi/Documents/ChatGPT/Lab Work/swedish-personas/artifacts/rich/connected_dev07/retention_reading.json>) contains exact quotations and JSON paths, source assignments, archived rarity definitions, and SHA-256 hashes for 48 input files. The export check is saved in [validation.json](</Users/hugi/Documents/ChatGPT/Lab Work/swedish-personas/artifacts/rich/connected_dev07/export_check/validation.json>).

## Result

The selected uncommon facts reach the writing request, but selection is not sufficient for faithful realization. Among **10 selected source-based uncommon candidate records**, five are faithful in final prose, three lose a distinguishing part of the measure, one disappears, and one gains an unsupported reassurance. The separately modeled parental-loss record survives.

| Scope | Candidate records | Faithful | Flattened | Missing | Unsupported conclusion |
|---|---:|---:|---:|---:|---:|
| Selected source-based records with p ≤ 0.10 | 10 | 5 | 3 | 1 | 1 |
| All assigned source-based records with p ≤ 0.10, including unselected | 13 | 7 | 3 | 2 | 1 |
| Selected model-prior record with p ≤ 0.10 | 1 | 1 | 0 | 0 | 0 |

These are overlapping candidate records among four people, not independent people, independent events, or measured national prevalence. Stig and Julia have no candidate with an available supported rarity probability at or below this threshold. That does not establish that their lives contain nothing unusual. Unknown rarity is excluded, not treated as common.

“Source-based” includes eligible-population marginals, conditional survey estimates and derived source partitions. The archived `prevalence.basis`, `event`, population and measurement period remain attached to each entry. For example, Anton’s 0.05 concerns **any** theatre/LARP activity during the year, not the probability of his exact frequency or of LARP specifically. The parental-loss probability uses historical cohort transport and a modeled joint parent-survival distribution; it is therefore kept separate from source-based records.

## Every uncommon candidate

All eleven final fields and both lists were read for each of the four bearers. “Flattened” means a related topic survives while the specific object, threshold or measurement clause is lost. “Missing” requires absence of an identifiable realization; generic financial difficulty does not establish a particular unaffordable item. “Unsupported” means that the topic survives with a stronger conclusion than its anchor supports.

| Person | Candidate and archived p | Selected? | Life material | Final prose |
|---|---|---|---|---|
| Anton | Theatre/LARP activity, source 0.05 | Yes | Faithful | Faithful: a single LARP experience |
| Anton | Ramadan-end celebration, source 0.05 | No | Faithful | Faithful: celebration with family/friends, without assigning religious belief |
| Anneli | Past-year drug use, source-derived 0.0551 | Yes | Unsupported reassurance | Unsupported reassurance: below-screen use becomes absence of problematic use |
| Anneli | Severe anxiety, source-conditional 0.064 | Yes | Faithful | Faithful: severe anxiety remains explicit |
| Anneli | Very high stress, source-conditional 0.038 | No | Faithful | Faithful: explicitly “mycket stressad” |
| Anneli | Parental loss by age 18, **model prior 0.0397** | Yes | Faithful | Faithful: father died when she was twelve; exact age is authored inside the allowed window |
| Anneli | Meal affordability, source 0.037 | Yes | Flattened | Flattened: vegetarian equivalent is omitted from the deprivation definition |
| Anneli | Replacing worn furniture, source 0.09 | Yes | Faithful | Missing |
| Jacob | Environmental-organisation membership, source 0.07 | Yes | Faithful | Faithful: explicit membership, no invented organisation or leadership role |
| Jacob | Ramadan-end celebration, source 0.05 | Yes | Faithful | Faithful: celebration retained; family meaning is authored fiction |
| Jacob | Computer affordability, source 0.025 | Yes | Faithful | Flattened into limited money for large purchases; no computer is mentioned |
| Jacob | Replacing worn furniture, source 0.09 | No | Missing | Missing |
| Caroline | Severe sleep problems, source-conditional 0.081 | Yes | Faithful | Faithful: severe sleep complaints remain explicit |
| Caroline | Monthly social-meal affordability, source 0.039 | Yes | Flattened | Flattened into rarely affording spontaneous café visits |

The three unselected source-based records are accounted for separately: Anton’s Ramadan celebration and Anneli’s high stress still appear; Jacob’s furniture constraint does not. Their appearance or absence must not be credited to successful selection of those anchors.

## Where meaning is lost

The life stage already changes some measures. Anneli’s life passage says she experimented with drugs “utan att det utvecklats till ett problematiskt bruk.” The final healthcare text repeats the same reassurance. The assigned state only says past-year use without reaching two self-reported DSM-5 criteria; it does not prove absence of problems. This is a measurement-scope failure, not an objection to depicting occasional drug use or adding ordinary fictional circumstances.

Anneli’s food constraint is narrowed in the life passage and stays narrowed in the final culinary field. The source includes a meal with meat, poultry, fish **or a vegetarian equivalent** every other day. Omitting the alternative loses part of what the deprivation item actually establishes. Caroline’s monthly affordability of meeting friends or relatives for coffee/meals becomes a broad story about spontaneous café visits; restaurant attendance elsewhere is a separate measure and cannot repair that loss.

Two losses happen between a reasonably explicit life passage and the final text. Anneli’s life d03 says she cannot replace worn furniture, but the final fields omit it. Jacob’s life d01 says he cannot afford his own computer; the portrait keeps only “hans egna marginaler för större inköp är små.” This is a partial trace, not faithful preservation of the particular uncommon constraint.

Compatible authored context remains allowed. Anton can attend a LARP, a person without religious belief can celebrate Ramadan with relatives, and a modeled loss before age 18 can be placed at age twelve. These elaborations are not presented here as additional population statistics. Neither membership nor celebration establishes leadership, religion, family religious identity, or an independently measured personality.

## Additional findings outside the uncommon denominator

- **Source year becomes a personal event year:** Anneli’s travel field says she took a week away “under 2022.” The component is a past-twelve-month survey measure from a historical 2022 source; its source year does not date this synthetic person’s trip. Her life record has no such trip. This final-writing addition needs reconciliation.
- **Selected social volunteering disappears:** Caroline’s life d04 describes voluntary work in a socially oriented organisation. No final field retains it. Its probability is above 0.10, so it is excluded from the uncommon counts and retained as an additional loss.

These are targeted findings, not a comprehensive verdict on style, identity, chronology, or every measurement. Framing the whole life around anxiety, or repeatedly explaining religion as “complex,” remains a separate editorial question.

## Export verification

Executed without inference:

```sh
.venv/bin/python src/rich_export.py export \
  --run artifacts/rich/connected_dev07 \
  --out artifacts/rich/connected_dev07/export_check/personas.parquet \
  --allow-development
```

The exporter accepted the stage receipts, Swedish-to-existing-schema normalization, saved selection plans, model/recipe contracts, unchanged life input and projected fact scope. Independent readback confirmed:

- Six output rows, none dropped; all **66 text fields** and **12 list arrays** equal the source profiles.
- Every full profile in the exported ledger equals its original, including base facts, selected components, life record and selection plans.
- All 118 files enumerated by export provenance match their hashes; all 48 audited original inputs match the archived copies.
- Export status is **`development_unaccepted`**, with **zero work profiles**. The two established occupations still lack work-profile outputs. Optional life/final model reviews were not run; no population, publication, work-profile or quality acceptance is claimed.

The artifacts remain a useful development result with visible failures. A higher selection probability alone would not address the observed losses: ten uncommon source-based anchors were already selected. The next experiment should distinguish meaning lost in life construction from meaning lost in final compression, while preserving deliberate omission of ordinary facts. This reading introduces no automatic critique-and-rewrite stage and does not retrospectively repair the six outputs.
