# Empty final responses: diagnosis and bounded repair

2026-11-29. Implemented and source-frozen before the separate 32768-token Nemotron arm. This note records transport behavior, not a model-quality verdict. No inference was made by this repair task.

## Observed evidence

The two original `character_writer_nemotron35` cases stopped with `ValueError("Inference response contains no text")`. Their raw responses were not archived. A separate instrumented request was saved as `artifacts/rich/character_writer_nemotron35/transport_probe.json`; it is new evidence, not a recovered receipt for either original failure.

The probe reports `finish_reason="length"`, null final content, 7000 completion tokens, and 7000 reasoning tokens. It also reports 21489 prompt tokens and 28489 total tokens. Reasoning is present separately. This supports a completion-budget exhaustion diagnosis for the probe. It does not establish the missing originals' usage or exact termination reasons, and the separate reasoning must not be treated as the finished biography.

Probe SHA-256: `4732ad2c7df96e300fdd8c59a2af06221bd1aee7b3366efbc7ea92501fbeb3e1`.

Previously, `GroundedClient.chat` extracted and validated content before constructing its receipt. Null content therefore raised before usage, response and request evidence could reach `StageRunner`. Empty strings and partial length-limited text followed a different path: they could reach the stage's JSON-format repair loop, even though increasing the generation budget is a different experiment from correcting JSON.

## Implemented behavior

`GroundedClient` now constructs a redacted receipt for every completed, decodable HTTP response before interpreting final text. It preserves the redacted raw body, parsed response where possible, usage when supplied, exact request body and hash, and existing timing/transport diagnostics. A malformed JSON body is retained with a short parse-error label. Missing usage stays unknown (`{}` or the provider's explicit value); no zero-cost claim is made.

The `text` field preserves actual final content, including null or a non-string provider value. Reasoning is never substituted for it. `completion_failure(receipt)` identifies a length-limited completion, absent/non-string final text, or blank final text. The receipt carries a concise failure label; diagnostics do not quote reasoning.

`StageRunner` writes the attempt receipt first, then stops on those terminal outcomes without a JSON-format retry. A `length` response is terminal even when its partial text happens to parse as valid JSON. Replaying that failed attempt reproduces the failure without another inference call. Successful responses retain the existing parsing, validation and bounded format-repair behavior. No success-stage file is committed for a terminal failure.

The optional constructor argument is `reasoning_effort=None | "none" | "low" | "high"`. The field is sent only when explicit. The default request body is unchanged. Explicit configuration extends the stage signature and is checked when matching previous receipts and when consuming an attempt. Omitted/default configuration retains the old signature structure; as before, a changed source-code hash still prevents resuming a changed implementation in the same run directory.

The allowed values are documented in NVIDIA's [Nemotron 3.5 Super API reference](https://docs.api.nvidia.com/nim/reference/nvidia-nemotron-3_5-super-vl-120b-a12b-infer), which distinguishes reasoning from final content and documents the completion limit. The user's next experiment increases `max_tokens` to 32768 while leaving reasoning at the model default. Adding optional support does not change that experiment or assert that any reasoning setting will improve biography quality.

## Offline verification

155 tests passed with no live inference: 18 transport, 18 pipeline, 37 export, 4 believability, 67 grounded-family, 10 classifier-routing and 1 rich-generation tests. PyArrow emitted the existing restricted `sysctlbyname` environment warnings; the export and grounded tests completed successfully.

New or updated cases cover:

- Null final content with all 7000 completion tokens reported as reasoning: raw response and usage survive; credential echoes are redacted in every copy.
- Malformed JSON, missing choices, non-string content and whitespace-only final text: one completed-response receipt, no transport retry.
- Length-limited responses with null content and with superficially valid JSON: one archived attempt, no format retry, no successful stage, and no new call on resume.
- Default request-body and signature-shape compatibility; explicit reasoning configuration affects requests, cache identity and both directions of prior-receipt matching.
- Existing escaped credential redaction, bounded HTTP/timeout retries, no redirects, format-repair behavior and receipt-bound cache validation.

Frozen implementation hashes:

| File | SHA-256 |
| --- | --- |
| `src/inference_client.py` | `658a1020d61bf6b6366f9bf481c0c4c156bbf2adb7f999e1c0d527a9dc5c095e` |
| `src/rich_pipeline.py` | `10413e020028d5d51c85be7ab58d18ffcc9659be456ad37e9f4b998d896a9ead` |
| `tests/test_inference_client.py` | `320f309ce194ea2e77ac42057393ba5915d88e10768e6e31fe9b0038b53d789f` |
| `tests/test_rich_pipeline.py` | `58e4f7803c90ee319734a7bd53026b54cd956c7a58be8a66f41f2b54534594d0` |

## Deliberate scope and follow-up

This repair changes `GroundedClient` and `StageRunner`, which the current character-writer arm uses. It leaves old runner code and archived experiments untouched. The 32768-token arm has its own frozen inputs and receipts; the old failures must remain visible.

The legacy `grounded_prose._call` consumer still validates text before recording its narrower diagnostic whitelist, so it would discard a newly returned null-content receipt unless separately adapted. The legacy target-review loop and work-profile adapter implement their own retries and do not yet use `completion_failure`. A full application-wide completion-status contract would need focused tests and small changes to those consumers. The passing existing suites establish compatibility for their covered paths, not that this new failure behavior has been propagated everywhere.

The production export verifier currently reconstructs signatures without the new optional `request_config` entry. An explicitly configured reasoning-effort run would therefore fail that export check until it is deliberately extended. The default-reasoning run is unaffected; the 37 passing export tests cover the existing default contracts, not an exported new reasoning-mode experiment.

HTTP errors still use the existing bounded redacted diagnostic/retry path; this patch is not a durable receipt system for socket failures, interrupted reads, invalid UTF-8 or process termination before the completed response is saved. It also does not reconstruct lost historical usage, accept provider reasoning as prose, or claim that a larger cap guarantees completion.
