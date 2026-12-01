# Nemotron Super: increased generation budget

2026-11-29. User-directed follow-up, before output generation.

The first two calls in `character_writer_nemotron35` returned null final content;
the old client discarded their response envelopes. Their usage is unknown. One
instrumented retry of Stig's exact request saved `transport_probe.json`: the
response stopped at the 7,000-token limit, all 7,000 recorded as reasoning, with
no final answer. That explains this probe's failure; the two lost envelopes cannot
be reconstructed from it.

The user explicitly requested an increased token limit. Use **32,768** output
tokens for both people, retaining default reasoning, temperature 0.7, the same
`nvidia/nvidia/nemotron-3.5-super-vl` model and the exact frozen messages. Do not
disable reasoning in this run. The earlier considered reasoning-off retry is not
run. API documentation permits up to 131,072 tokens for this model, but this
bounded retry does not automatically escalate to that maximum.

Save the new run as `artifacts/rich/character_writer_nemotron35_32k`. Compare with
the unchanged `character_writer_v2` Gemma baseline. Request differences must be
exactly `max_tokens` and `model`. This is now a comparison of two model
configurations, not a pure model swap. Record input tokens, reasoning tokens,
final answer length, elapsed time and any schema retry, separately from the
failed earlier arm and its instrumented probe.

The same six-unit and full-portrait reading criteria in
`NEXT_RETENTION_EXPERIMENT.md` and `NEMOTRON_CHARACTER_EXPERIMENT.md` still apply.
No altered facts, reselected passages, different prompt or content-driven retry.
The transport repair will preserve null/empty-response receipts and terminate
incomplete generations instead of treating them as JSON needing a repair call.
It does not improve or rewrite generated prose.

Sources checked: [model API and reasoning controls](https://docs.api.nvidia.com/nim/reference/nvidia-nemotron-3_5-super-vl-120b-a12b-infer).
