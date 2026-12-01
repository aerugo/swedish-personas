# Proposed JSON whitespace representation — not activated

This research-only prototype follows the frozen cohort's [blocked-retry diagnosis](../../../../../artifacts/rich/gemma_v1_broad48_checkpoint/editorial_reviews/blocked_retry_analysis.json). It changes no production import, first request, generated biography, receipt, model setting or inference policy. There were no inference calls.

`compact_retry.py` exposes `compact_assistant_text(text) -> (text, metadata)` and a request-level test adapter, `prepare_retry_request(request)`. Version: **`json-whitespace-only-retry-0.1`**. Only the last assistant response immediately preceding retry feedback is eligible. Existing StageRunner already retains only the latest draft; this proposal deletes no turns.

After validating an entire JSON document, the helper removes spaces, tabs and line breaks **outside strings**. It preserves number lexemes (including precision, exponent spelling and signed zero), key order, array order, escape spelling and every string character. Complete multiline JSON fence prefixes/suffixes stay exact. It never reserializes parsed values. Duplicate keys, nonfinite constants, truncated documents, trailing commentary or unrecognised wrappers fall back to the original text. Strict parsing is for deciding whether whitespace compaction is safe, not accepting an otherwise schema-invalid life.

The original system, original user payload and exact validation-feedback string remain unchanged. So do temperature, thinking settings and the full8192 output allowance. The normal32768 context gate with64-token reserve still applies to every prospective request; compaction does not override a rejection.

## Offline verification

Run from the repository root:

```sh
.venv/bin/python research/rich_personas/methods/proposed_patches/compact_retry_v1/test_compact_retry.py
```

**12 tests passed**, including the two actual blocked conversations, typed/array/Unicode fidelity, numeric lexemes, duplicate-key fallback, retained fences, unchanged first requests and immutable source files. [The validation receipt](offline_validation.json) binds module/test/production-source and original-stage hashes.

| Original blocked retry | Original input estimate | Compact input estimate | Remaining context after8192 output |
|---|---:|---:|---:|
| Fredrik Holstensson |24,515|23,316|1,260|
| Anneli Wennerdahl |25,490|23,978|598|

Both offline compact estimates meet the existing reserve. These are tokenizer estimates, not new provider usage. Keeping the original fences costs five tokens relative to the earlier parse/reserialize exploration. No schema error has been repaired and no retry was dispatched.

## Minimal future integration and archival requirements

1. Declare the representation in a **new recipe/request-policy contract and new run directory**. Keep an explicit original-text policy for archived runs. Do not silently resume or change the frozen0.16 run.
2. In StageRunner's retry-message construction, call `compact_assistant_text` only for the latest received assistant text. Keep the initial two messages and existing feedback construction exact. Leave the initial request shape unchanged for this retry-only proposal.
3. Before dispatch, durably record representation version, source raw receipt hash, original/transformed assistant hashes and complete new request hash with the existing budget/dispatch lineage. Add the helper's file hash to frozen source manifests. Raw receipts must remain untouched. Reconstructors/export must apply the declared policy when checking retry requests; old requests keep their old bytes.
4. Recompute the normal context budget for the exact transformed conversation and preserve rejection if it still fails. Keep unchanged schema/family validation after any received result. A valid JSON object can still have invalid family facts or unsupported source links.
5. Existing exact-request reuse may replay an unchanged first receipt into a new run. It cannot label a newly represented retry as the same historical request. Durable uncertain-dispatch protection remains in force; this proposal is no permission to repeat an unresolved dispatch.

Whitespace can affect model behaviour even when values are identical. Context fit is an operational result, not proof of equal writing quality or successful recovery.

## Separate future initial-user serialization option

Root's later [seven-case offline probe](../../../../../artifacts/rich/gemma_v1_broad48_checkpoint/initial_serialization_probe.json) applies the **same lexical helper** only to initial user JSON. This is outside the retry-only adapter above. It leaves all values, strings, system text, feedback, assistant drafts and settings intact. Root reports all seven examined blocked requests fit with the full8192 allowance, including the initial writer request25,559→22,562 estimated input tokens. It also helps when a malformed/duplicate-key assistant draft correctly remains unchanged.

Any adoption of initial-user compaction must have its own explicit serialization policy and manifests, and must update exact request reconstruction consistently. It should not be smuggled into the retry-only version or presented as an unchanged first request. That separate probe is retained as feasibility evidence; no policy is activated here.
