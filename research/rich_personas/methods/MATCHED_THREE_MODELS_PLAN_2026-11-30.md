# Ten matched statistical personas, three model pipelines

Requested: ten Gemma, ten Nemotron, ten Kimi biographies from the same ten
statistical draws, with record-level time and input/output tokens and charts.

Sample once using recipe 0.30, seed 2026113021, size ten. Retain all ten without
selection or replacement. Freeze the full source/statistical inputs. Every arm
gets byte-identical sampled.json, registry, personality scores and model-informed
joint state. Disable both plausibility classification and editing in all arms
so no model can change the shared draw. Keep the existing Swedish guide,
concrete life notes, work-before-life, history-state persistence, birth chronology
normalization and budget-canonical writer. Each model independently generates
its temperament interpretation, applicable work, life record and all eleven
fields plus two lists. This tests the end-to-end generator, not only prose from
a shared fictional life outline.

Exact live endpoint model IDs:
- Gemma 4 31B: nvidia/google/gemma-4-31b-it (the user's 30B refers to this available model).
- Nemotron 3.5 Super VL: nvidia/nvidia/nemotron-3.5-super-vl (released model, text input).
- Kimi K3: nvidia/moonshotai/kimi-k3.

Use the previously authorized NVIDIA endpoint/key. Gemma: reasoning_effort=none;
Nemotron: enable_thinking=false; Kimi: reasoning_effort=low (always-on reasoning).
These are declared operational settings, not identical reasoning modes. The
current stage temperatures and requested text lengths are unchanged. Give
Gemma 8,192 completion tokens for life/prose, others 16,384; short steps retain
their original allowances with an 8,192 floor only for Kimi's reasoning. Keep
Gemma's existing conservative context gate. Record ceilings and actual usage.

Permit up to three schema-only attempts per stage, one HTTP attempt per dispatch,
600-second timeout. Preserve all attempts. Repairs provide the original request,
previous final JSON and exact validation errors as user messages, without an
assistant reasoning-history transcript. Never repair for prose quality. Reuse
only already completed receipts within this experiment on an interrupted resume.
No unknown-outcome request is automatically repeated.

Apply the existing life normalizer to all arms. An explicitly declared common
metadata adapter may recover a source reference explicitly named in the ledger
reason only if its value exactly matches the corresponding sampled base fact,
or the exact named positive health endpoint. It never changes fact values,
fiction, narrative text or origins. Log every recovery. Mixed fictional claims
still require the model to correct the schema/origin itself. This research
wrapper does not modify production defaults or certify release export.

Run one persona/model job at a time per model, with the three models concurrent
for a matched person. Rotate submission order across people; then advance to
the next matched person. This limits local competition equally but cannot
control provider load, hardware, queues or tokenizer differences.

Before each job, persist start time. After each terminal job persist elapsed
active wall time and status. Report per-record full-pipeline active wall time,
summed HTTP latency, provider prompt/completion tokens, separately reported
reasoning tokens (when available), attempt count and validation repairs. Include
failed attempts and recoveries in costs. Do not equate missing usage to zero.
Report any manual downtime separately if recovery is needed. No cross-model
pooled run wall time may be called individual record latency.

Deliver an offline HTML comparison grouped by shared person, with three columns,
all eleven texts and lists, full common sampled properties and each model's
life/work/profile records. Include a 30-row metrics table, summary statistics,
paired per-person timing/input/output charts and downloadable machine-readable
metrics. Validate all 30 bases/assignments against the one draw, exact DOM values,
receipt lineage, arithmetic, responsive layout and chart labels. Preserve failures
and disclose recovery; ten pairs are exploratory and do not establish population
representativeness or a universal model ranking.

Model compatibility sources:
- https://docs.api.nvidia.com/nim/reference/nvidia-nemotron-3_5-super-vl-120b-a12b
- https://github.com/MoonshotAI/Kimi-K3#6-model-usage
- Live authenticated NVIDIA model catalogue, 2026-11-30.
