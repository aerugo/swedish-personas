# Gemma thinking-mode writer diagnostic

Declared before these two calls, 2026-11-29. The complete-demonstration
comparison has finished generation; its full readings show local gains without
a general improvement. No source, prompt or output in that experiment changes.

Google's [Gemma best-practices documentation](https://github.com/google-gemma/docs/blob/main/docs/get-started/best-practices.md)
describes an optional thinking mode enabled by a `<|think|>` prefix in the system
message. NVIDIA's [31B model page](https://catalog.ngc.nvidia.com/orgs/nim/google/models/gemma-4-31b-it/-)
also documents it. These sources were checked on 2026-11-29. They recommend
temperature 1.0, top-p 0.95 and top-k 64, but that configuration is **not** applied
here: change only the thinking prefix to avoid mixing explanations. Current
local requests explicitly use temperature 0.7, omit top-p/top-k and have no
thinking prefix; the inspected receipts report zero reasoning tokens. Omitted
sampling parameters are unknown server defaults, not confirmed recommended
values. Published model context capacity does not override the locally observed
32,768-token serving limit.

Use Martin De Geer and Asha Persson, chosen before either thinking response to
cover a long adult input and a short child input. Copy their full archived v1
writer requests from `gemma_notes_work_v1_replay8`. Keep the exact people, input
bytes, v1 wording, model, temperature and original 8192 output allowance. Prepend
only `<|think|>` plus a newline to the system text. Do not add the authored
demonstrations. One response per person; no correction, judging or retry call.
Archive failures and usage, including a response that runs out of output space.

The comparison is against the historical 8192-budget outputs, not the new
4096-budget control. It is a small capability diagnostic on reused development
people, not a causal effect estimate or population validation. No production
default changes.

Read all eleven final fields and both lists. Check source scope and meaningful
details as well as direct, vivid Swedish; keep warmth and creative elaboration.
Watch Martin's education, social/registered parenthood, substance absence,
gambling and working details, and Asha's age, sibling relationship, everyday
actions and unsupported general-health assertions. Do not reward better spelling
alone or accept new unsupported major facts because they make a better story.

Check whether the endpoint actually reports nonzero reasoning tokens or a
separate reasoning field. A prefix without evidence of activation is not proof
that thinking was exercised. Review and render only final output, not internal
reasoning. Record token/latency costs before considering a larger test. A promising
pair still requires a varied cohort and production integration.
