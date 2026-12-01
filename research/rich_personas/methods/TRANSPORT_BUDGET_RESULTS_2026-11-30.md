# Explicit HTTP attempt budgets

2026-11-30 · Implemented after the frozen measurement-contract comparison completed.

`GroundedClient` now accepts `max_transport_attempts=1|2|3`. The default remains
three for existing callers. A limit of one stops after the first timeout or
retryable HTTP error; it does not sleep or issue an automatic second request.
This option is local transport policy and is never sent as a model parameter.

Completed receipts record the policy, timeout and actual HTTP attempt count.
`StageRunner` binds the policy into the stage signature, durable budget and
dispatch records, and failure evidence. Resume and prior-run reuse reject changed
policies. Export reconstructs the signature, checks the run's declared policy,
checks every attempt, and rejects a received count beyond the configured limit.
Historical receipts without the added policy retain their old export format;
they cannot silently satisfy a newly explicit client policy for fresh work.

The real rich generator exposes `--transport-attempts`, records it in the run
manifest, and applies it to both generation and optional review clients. Future
bounded experiments must explicitly use one HTTP attempt **and** one stage
attempt. A stage may otherwise make a new request after a schema failure; these
are separate limits. An interrupted HTTP attempt can still have unknown billable
usage, so this correction does not turn missing responses into zero-cost calls.

No fresh provider request was made to test the correction. Tests use fake keys,
mocked HTTP and temporary local runs:

- 75 transport, stage, pipeline and request-budget tests pass. They cover single
  timeout/503/429 refusal, bounded retry success, invalid caps, credential
  redaction, durable failure, no redispatch, resume/replay policy changes, and
  export refusal of an over-budget receipt even with a recomputed receipt hash.
- 140 export, generator, input-policy and measurement-contract tests pass.
  Non-fatal Arrow hardware-query warnings occur under the sandbox; no test fails.

The [comparison's original execution evidence](../../../artifacts/rich/gemma_measurement_contract_pair3_v2/report/verification.json)
was verified against its preserved code snapshot before this change. Its
16–20 HTTP attempts and incomplete usage accounting remain recorded as executed;
the new cap is not retroactively applied to those calls. This is a reliability
fix, not a claim that persona prose or population sampling has improved.
