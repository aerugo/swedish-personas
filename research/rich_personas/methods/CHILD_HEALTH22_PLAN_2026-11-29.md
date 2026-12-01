# Child health grounding and new portraits: development check

Declared 2026-11-29 before selecting cases or starting inference. This is production recipe 0.22, distinct from the rejected writer-only `meaning22` experiment. The preferred Gemma Swedish v1 system prompt is unchanged.

## Purpose

Add one bounded, evidence-backed component while preserving rich portraits. Swedish HBSC 2021/22 reports six grouped self-rated-health rates for boys and girls at exact ages 11, 13 and 15. The adapter explicitly records the assumptions involved in transporting historical school rates to the 2025 register-sampled population. It assigns neither diagnoses nor absence of illness; unavailable ages/categories remain unavailable. Both substantive health groups are optional narrative material. The uncommon group can receive higher narrative priority without a mandatory health section or invented cause.

This does not close the larger child-coverage gap or demonstrate the joint distribution of childhood characteristics. Source review, calibration and software tests have different purposes from reading biographies. The wider fresh acceptance run identified in ACCEPTANCE_GAPS_2026-11-29.md remains outstanding.

## Cohort selected independently of health and prose

Use a newly sampled pool of 300 people with seed **2026112932**. Take the **first six people in pool order aged 11, 13 or 15**, regardless of health assignment, sex, household, other traits or resulting output. If fewer than six qualify, keep all qualifying cases without changing the seed. Preserve each selected case including failures. Do not seek a poor-health case by rerolling or replacing anyone. This is an age-targeted development sample, not a representative population sample.

Freeze the pool digest, indices, IDs, source code, source inputs, registry and manifest using the real `src/rich_generate.py` CLI. Record novelty against existing completed profile IDs. No hand edits to sampled traits or fictional material. The module has separate offline six-cell calibration; a live sample containing only good/very-good ratings leaves lower-health prose realization untested.

## Execution

Use the existing NVIDIA Gemma endpoint/model, `nvidia/google/gemma-4-31b-it`, with the authorized local key file. Run two workers, Swedish guide v1, concrete life notes, full writer brief, integrated work before life, narrative seed 0, and the existing cheap plausibility classifier/editor policy. Do not activate experimental practice cards, interaction suggestions or relationship-context mode. Keep the existing output budgets, including 8192 writer tokens, and existing context gate. No model judge or new prose-revision loop.

Use the production stage/schema retry policy unchanged. Log requests, responses, failures and token usage. Resume only known saved stages; uncertain dispatch remains a failure requiring resolution rather than an automatic repeated request. No failed case replacement or post-hoc sample expansion. A sample-only preparation precedes inference; source code is frozen during generation.

## Reading and reporting

Read all eleven fields and both lists of every complete portrait, then compare with its own structured/life records and the preferred Stig/Julia v1 and user Fredrik examples. Explicitly distinguish Codex editorial judgments from automated structural checks and the pipeline's plausibility classifier. Assess Swedish, substantial personal detail, believable relationships and reactions, variety of openings, continuity, preservation of meaningful history, and fidelity to health measurement. Count or length alone cannot pass a portrait.

Do not reject ordinary warmth or every imperfect metaphor. Do not insist on all traits appearing. Inspect whether health becomes a diagnosis or blanket assurance, and whether family/history/actions are flattened into praise or possessions. Keep source-vs-fiction distinctions visible. Generate the normal HTML report and, if the production loader accepts the completed run, a development export. Preserve failures and report any partial completion honestly.

The adapter may be retained as a bounded data improvement even if prose remains uneven, but neither the sample nor successful software checks alone promote the whole recipe to release acceptance. Record remaining issues in the plan of record without weakening richness requirements.
