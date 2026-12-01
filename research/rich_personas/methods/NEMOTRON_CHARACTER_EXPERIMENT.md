# Nemotron Super: fixed-input writer comparison

2026-11-29. Model arm requested by the user after the Gemma v2 diagnostic.
This specification is recorded while the two requests are running, before
reading either output. Results will be recorded separately.

Use `nvidia/nvidia/nemotron-3.5-super-vl`, exposed as a non-preview model by the
authorized NVIDIA endpoint on this date. NVIDIA's [3.5 Super release](https://research.nvidia.com/labs/nemotron/Nemotron-3.5-Super-and-Lightning/)
identifies the current Super generation. Catalog timestamps are generic and do
not establish release ordering. Preview model IDs and the older Super v3 are
also available; they are not used in this arm.

Baseline: `artifacts/rich/character_writer_v2`, model
`nvidia/google/gemma-4-31b-it`. New arm:
`artifacts/rich/character_writer_nemotron35`. The same two reconciled old lives,
statistical assignments, selected passages, Fredrik reference, Swedish interface
and entire request bodies are reused. Only the model ID changes. Temperature is
0.7 and the output limit is 7,000 tokens in both. Different model defaults and
tokenizers mean equal API parameters do not guarantee equal effective sampling
or answer capacity. Reasoning settings are left at the endpoint defaults; record
actual response metadata and token use.

`character_writer_model_arm.py` verifies every original request against its frozen
inputs before preparation, and compares new and baseline first-attempt request
bodies after generation. Raw requests/responses, format attempts and failures
remain archived. One writer call per person, with existing schema retries only.
No life call, classifier, component editor, style judge or best-of-N generation.

Keep the original diagnostic criteria from `NEXT_RETENTION_EXPERIMENT.md`:
at least five of six selected relationship/action units, at least two per person,
Stig's widowhood and education retained, all eleven fields, no material fact or
measurement drift, and a convincing full portrait. A semantic interpretation is
allowed, applied consistently with the Gemma review. Saga and the high-five are
available but not selected; track them separately. Read all fields for natural
Swedish, evaluative filler, repetitive structure, invented major attributes and
the Fredrik reference leaking into unrelated biographies.

The six-unit threshold is a compact diagnostic, not a universal narrative quota.
Regardless of outcome, this is two chosen development cases, one draw per model.
It cannot establish population distributions, statistically significant model
superiority, fresh-life generation quality or production acceptance. If Nemotron
uses the material better, test fresh life construction separately rather than
treating manually reconciled old material as a finished production recipe.
