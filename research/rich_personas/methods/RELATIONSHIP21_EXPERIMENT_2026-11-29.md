# Separate relationship meanings: three-person development check

2026-11-29. Predeclared before inference. Recipe `rich-swedish-development-0.21`, opt-in `rich-relationship-context-0.1`. This tests source-meaning separation and complete portrait quality together. It is neither a causal comparison nor release/population acceptance. Inference starts only after the full tests pass and the implementation, assets, manifest and this protocol are frozen.

## Intervention and fixed cases

Preserve legal marital status, self-described relationship status and registered household position as separate source axes. A register-classified couple does not establish the person's self-description or, by itself, a particular romantic story. An active life record links the register counterpart by household member ID and chooses a typed fictional interpretation: `unresolved`, `nonromantic` or `romantic`. Unresolved is valid; no breakup or explanatory history is compulsory. Romantic interpretation alongside `single`/`other` requires explicit compatible fictional context, not a changed self-description. A valid schema does not certify that prose respects these distinctions.

The linked member stays fixed as a co-resident with neutral relation `medboende`. The writer receives the unchanged source axes beside the typed fictional interpretation; the original household description remains available as editable material. All other family/history, details and selection remain available. The exact preferred `swedish-guide-v1` system is unchanged (SHA256 `14b5407150c870be2730ecad7b686dda39e292abe7227de21263bd43d7e6e16b`). The inactive case uses the original payload projection, with no invented relationship field. This does not implement the separate retention hypothesis in [the .20 diagnosis](RETENTION20_WRITER_DIAGNOSIS_2026-11-29.md).

Use the same **48-person pool, population seed 2026112931**, development indices **16,17,29**, and narrative seed **0**, without rerolls or replacement:

| Index | Person and ID | Sampled axes | Route and baseline |
|---|---|---|---|
| 16 | Max Sävström, 26; `26632110bb019f1f78cb8f63cbd218f3` | `ogift`; `one_relationship`; `OVRIUB/Bsamm` | Active overlap. Employed, SSYK 2149 “Övriga civilingenjörsyrken”. Baseline: completed broad48 recipe .16 profile. |
| 17 | Elias Karlsson, 11; `6def08c10a9353711fd04ba74a761e5e` | `ogift`; self-description unassigned; `SBMB25/BBarn` | Inactive child reference; no established occupation/work inference. Baseline: completed .20 profile. |
| 29 | Olof Johansson, 23; `9155bca38a801fbe2650717a65b0be49` | `ogift`; `single`; `SMUB/Bsamm` | Active overlap, without declaring the combination impossible. Employed, SSYK 8181 “Maskinoperatörer, påfyllning, packning och märkning”. Baseline: completed .20 profile. |

The self-description comes from an empirical survey assignment (`current self-report`, source reference year 2023); household position is register-based (`31 December 2025`). Preserve their exact source periods and provenance; do not claim this is a measured joint relationship distribution. The three cases were declared before their new prose. Max is a source-compatible overlap reference, Elias exercises the inactive route, and Olof exercises the differing meanings. Do not require a particular fictional interpretation to call the case successful.

Before dispatch compare each new row's base and initial component assignments with its original broad48 row. Recipe metadata may change; assignments may not be silently replaced. Elias and Olof's archived .20 rows have already been checked equal to broad48 on those inputs. Existing classifier-gated edits, if triggered, remain visible and are reported as a change in comparison inputs.

## Execution, replay and cost

Run the real pipeline with full v1 writer input, concrete life notes, work before life, relationship context enabled, editor enabled, and **everyday practices/interactions disabled**. Keep Gemma 4 31B, writer/life temperature 0.7, 8192-token life and writer allowances, omitted thinking configuration, and two workers. Keep the production request representation and context/dispatch guards. No information or output allowance is dropped to fit a request.

From the repository root, first prepare with the following command plus `--sample-only`; after freeze, dispatch this command without that flag:

```sh
.venv/bin/python src/rich_generate.py \
  --output artifacts/rich/gemma_relationship21_check \
  --size 48 --seed 2026112931 --narrative-seed 0 \
  --development-indices 16,17,29 --workers 2 \
  --model nvidia/google/gemma-4-31b-it \
  --writer-style swedish-guide-v1 --writer-brief full \
  --life-material concrete-notes --work-before-life \
  --relationship-context --editor on --cohort-role development \
  --reuse-run artifacts/rich/gemma_interaction20_check \
  --key-file /Users/hugi/Desktop/inference-key.txt
```

Do not add `--review`, a separate judge, prose revision or manual biography correction. The existing classifier permits component editing only at score 1. Existing format/error handling is retained; preserve every failed, truncated, blocked or uncertain attempt. Do not replace a failed person or requery an uncertain dispatch. Any later resumption follows the same frozen request/receipt policy.

Expected first-attempt accounting:

| Person | Classifier | Work | Life | Writer |
|---|---|---|---|---|
| Max | New | New | New | New |
| Elias | Replay .20 | No work call | New | New |
| Olof | Replay .20 | Replay .20 | New | New |

Thus the planned successful path is **8 new calls and 3 historical receipt replays**, not 11 new calls. Max is absent from the chosen .20 reuse run; his broad48 score 4/no-editor outcome and work are comparison evidence, not permitted replay sources. Elias and Olof's .20 classifier scores are 5 and 4 respectively, with no component editor invocation. All three life/prose pairs are new: Max has no prior .20 receipt; Elias and Olof lose the old practice payload, while Olof also gains active relationship context. Disabling an empty practice payload still changes the exact request.

An offline reconstruction with current code verified exact request-object equality for the two reusable classifier requests and Olof's work request, including messages, model, temperature, allowance and stream setting. Current work assets match .20's frozen work contract. The runtime must still verify exact replay and retain lineage; any mismatch or extra attempt is reported rather than hidden. Separate new provider usage from historical usage in copied receipts. Editor/validation outcomes can change actual counts.

## Reading and bounded decision

Read **all 33 new fields and 6 lists**, and the same complete baseline fields/lists. Read each whole new portrait first, then trace source assignments, typed life interpretation, editable description, actual writer payload and final prose. Failed cases remain in the denominator, with available material read and missing coverage stated. No replacement or favourable rerun is selected.

Assess jointly:

1. **Meaning:** both active cases preserve all three sampled axes and a valid person link, with no automatic conversion of the register label into romance or erasure of self-description. Read the prose as well as the typed record: generic “sambo” or an invented separation can still bypass a structurally valid choice. Unresolved must not be narrated as proven absence or presence of romance. Nonromantic must not erase legal marriage. Elias must gain no adult relationship interpretation.
2. **Whole portraits:** individual actions, relationships, history, preferences and work should remain rich and believable in natural Swedish. Credit warmth and compatible fictional elaboration; do not require perfectly plain prose, a compulsory scene or every assigned fact. Compare against the preferred v1 Stig/Julia strengths and each declared historical baseline. A technically correct but sparse register explanation is a regression.
3. **Other fidelity and continuity:** read family/child accounting, work/task coherence and selected distinguishing circumstances. Keep clear contradictions separate from compatible fictional history, genuine ambiguity and editorial preference. Record the known .20 losses (Elias's protection ground; Olof's volunteering and game-playing relationship) if they recur, without making their restoration an undeclared objective or a mandatory-topic checklist.

For each person save one concise whole-portrait comparison and a few exact, hash-bound observations. These are Codex editorial judgments, not independent human ratings. Retain raw output and all lists; do not improve the displayed biographies by hand.

Preserving an axis means keeping its meaning and not contradicting or silently replacing it; every axis need not be mentioned in the biography. The reader should understand any relationship the text actually asserts without being shown survey or register terminology.

Continue this narrow implementation only if the intended separation is actually respected in both active cases, the inactive route remains coherent, and the complete portraits preserve the preferred richness without a material new regression. If the typed schema passes but prose still overwrites an axis, or the new framing dominates a thin portrait, report that limitation rather than claiming success. This is a development continuation decision only; no broader acceptance threshold is changed.

No fresh matched control is generated. Life and writer fiction change, Max receives new work, and his baseline uses an older recipe with other intervening fixes. The historical comparisons therefore cannot isolate a causal effect of relationship context. The sampled cohort is targeted and previously inspected, not representative or untouched held-out data.

## Frozen baseline and replay bindings

All paths are repository-relative. Profile hashes bind the complete original records, not just selected excerpts.

| Artifact | SHA256 |
|---|---|
| `artifacts/rich/gemma_v1_broad48_checkpoint/profiles/26632110bb019f1f78cb8f63cbd218f3.json` | `979929de5dce70f59bd58393e5a198e78ef6d23a2adb68cac376efefb3d404ad` |
| `artifacts/rich/gemma_interaction20_check/profiles/6def08c10a9353711fd04ba74a761e5e.json` | `6de5f5244420bfc8d0b878783452aeb4c7ead4708749ad1fa230eb359a3a1b79` |
| `artifacts/rich/gemma_interaction20_check/profiles/9155bca38a801fbe2650717a65b0be49.json` | `d058a71d37a0d8245cd4444ceade2982b8078af388ece786ecc1f3e28f5ec528` |
| `artifacts/rich/gemma_v1_broad48_checkpoint/sampled.json` | `22cd533f018864b24d8c8a424ad2fc17ac217a2f7332e3d29e9cdff74d00b6d7` |
| `artifacts/rich/gemma_interaction20_check/sampled.json` | `5b49ba3fb3ec437bdd2c6e4dd93ab05b0e347cbdbe65bfd73c3e275fefd3e440` |
| `artifacts/rich/gemma_interaction20_check/stages/6def08c10a9353711fd04ba74a761e5e/believability.attempt1.json` | `713076f9b31df160183da91902a5c5f0564b6b53efd437f0db8c19c6e8117fa2` |
| `artifacts/rich/gemma_interaction20_check/stages/9155bca38a801fbe2650717a65b0be49/believability.attempt1.json` | `16e0767cee8249fd60fe944e4d20ada65a9310de328993cb0be0b44ef600d529` |
| `artifacts/rich/gemma_interaction20_check/stages/9155bca38a801fbe2650717a65b0be49/work.attempt1.json` | `e554f667d20c06211c303710cb5e71fe0791053681f86b1c969a21abb126fb0a` |
