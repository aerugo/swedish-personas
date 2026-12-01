# Preserve the content of a chosen detail: writer screen

2026-11-29. Declared before new inference. This is an experimental writer-only screen, not recipe 0.22 production integration or release acceptance.

## Question and bounded change

Can one narrow permission change inside the preferred Gemma v1 guide improve the realization of personal actions and defining circumstances while preserving rich, natural prose? The previous goal turn is progress: recipe 0.21 completed three whole portraits and made a remaining relationship-interpretation problem inspectable; it also confirmed further losses of selected material during writing.

The [request-level diagnosis](RETENTION20_WRITER_DIAGNOSIS_2026-11-29.md) establishes that material was supplied, not clipped from the response or dropped on export. Earlier character-v2 prompts already asked for actions and participants, with mixed results. This is not a new discovery that such instructions exist. The untested change is replacing v1's explicit permission to substitute the topic for the old action while keeping the entire preferred guide and actual source messages otherwise intact.

Use [writer_meaning22_sv.txt](writer_meaning22_sv.txt), with the exact old/new span and hashes in its [provenance](writer_meaning22_sv.provenance.json). The replacement permits omission, free wording and replacement of weak fictional action with another compatible action. If the writer uses an action or experience, its substantive participants and content should survive; an interest label or virtue alone does not carry that content. Fixed facts and established history take precedence over an incorrect draft. Everything else in v1 is unchanged.

There is no requirement to include every priority, mention each statistical axis, create a scene for every field, keep an exact invented gesture, or add adversity. No new personal fact or population probability is introduced. This policy may still fail to recover a completely omitted activity or a distinguishing circumstance absent from the editable note. It may also preserve weak drafts too literally or encourage more omission; the complete reading must detect those costs.

## Fixed cases and inputs

Take **all three** completed cases from `artifacts/rich/gemma_relationship21_check`, in its sampled order:

| Person | ID | Why useful for this screen |
|---|---|---|
| Max Sävström, 26 | `26632110bb019f1f78cb8f63cbd218f3` | Useful work detail; prioritized youth volunteering disappeared; family interaction remains thin. |
| Elias Karlsson, 11 | `6def08c10a9353711fd04ba74a761e5e` | Existing family actions and small friction; selected protection ground disappeared; ornamental narration and local language errors. |
| Olof Johansson, 23 | `9155bca38a801fbe2650717a65b0be49` | Existing board-game relationship and voluntary activity survive; ensure a retention instruction does not flatten or falsely resolve the relationship context. |

The actual accepted v1 writer requests and complete saved profiles are the historical baselines. Validate the complete source run through the production loader and reconstruct each current user-message byte string exactly. Freeze the source profiles, life records, work, sampled and selected components, narrative anchors/passages, editorial entrypoint and relationship context before dispatch. **Only the system message changes.** Do not silently correct source-life defects or supply per-person additions.

Use `nvidia/google/gemma-4-31b-it` at the existing NVIDIA endpoint, temperature 0.7 and **8192 output tokens**. Keep the current request representation and context/dispatch guards. Run two workers. Preparation must check every new request against the existing pinned context gate; do not reduce inputs or output allowance to fit.

## Execution and failure policy

Use `research/rich_personas/methods/meaning22_writer_run.py` to prepare `artifacts/rich/gemma_meaning22_screen`, then infer only after plan, prompt, runner, production sources and source-input hashes are frozen and offline checks pass. The runner must require the explicit prompt and plan and reject changes on resume.

Expected new inference is **three writer calls**, one per person. Use the existing `StageRunner` with `max_attempts=1`. No new life, work, classifier, editor, judge, comparison-response or format-repair calls. Historical responses are comparison material, not new inference usage. Preserve failures, truncation, malformed output and uncertain dispatch; do not replace people or reroll an undesirable answer. An uncertain dispatch is not permission to repeat a request.

Save raw receipts, all source/input bindings, normalized eleven-field results and both lists, and full unchanged upstream records. Label the output experimental writer-only. Do not claim a full new production export; if the candidate earns continued testing, integrate and exercise it through the real pipeline separately.

## Reading and decision

For each case read the complete new eleven fields and both lists first, its complete recipe 0.21 baseline second, then trace input/source details. Use the preferred v1 Stig/Julia and the user's Fredrik example as richness and voice references, not topic or prevalence templates. No extra model evaluator is introduced; readings are identified as Codex editorial judgments.

Assess natural Swedish and a believable whole person alongside source fidelity. Credit concrete interaction, preferences, skills, history and small reactions. Allow warmth and well-founded personal interpretation. Distinguish clear language/source errors from editorial preferences, retained weaknesses from new regressions, and legitimate variable omission from a selected defining circumstance lost during writing. Examine the listed known losses but do not score the run by a mandatory fact checklist or exact action copying.

Continue testing this candidate only if at least two of the three complete portraits show a useful gain in meaningful personal detail or faithful realization, with no material loss of the preferred richness in any of the three. Existing baseline errors may remain without proving regression, but they still block release acceptance. Schema completeness and greater word/mention counts alone do not satisfy this criterion. Otherwise record the result and do not promote the prompt.

This is a targeted, repeatedly inspected development cohort with a historical control and fresh stochastic responses. Identical request inputs apart from the prompt improve interpretability, but one response per case and unobserved service variability do not establish a causal or population-level effect. A positive screen requires a wider fresh check and real-pipeline integration; it does not finish the broader goal.
