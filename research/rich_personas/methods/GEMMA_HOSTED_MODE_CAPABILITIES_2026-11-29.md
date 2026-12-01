# Hosted Gemma thinking controls: bounded capability check

Historical read-only check, 2026-11-29. **At this checkpoint, thinking support on
our exact hosted route was not established.** No inference requests, model changes
or production edits were made during that check.

**Subsequent execution on the same date:** the
[two-request capability probe](../../../artifacts/rich/gemma_explicit_mode_probe_v1/RESULTS.md)
now supplies positive route-specific evidence. Explicit false reported zero
reasoning tokens; true reported 400 and a separate reasoning field. Both finished
normally. This supersedes the unresolved capability conclusion below, while
leaving its historical GET results intact. It does not establish better Swedish
biographies. The narrow transport option has since been implemented with unchanged
default request bytes and 24 passing transport tests; it is not a global pipeline
or classifier setting.

## What is documented, and where

- [NVIDIA Build's Gemma 4 31B example](https://build.nvidia.com/google/gemma-4-31b-it/deploy) sends `chat_template_kwargs: {"enable_thinking": true}` to **`https://integrate.api.nvidia.com/v1/chat/completions`**, using model `google/gemma-4-31b-it`. It also illustrates temperature 1 and top-p 0.95. This is useful evidence for a candidate parameter, but is a different hostname and model namespace from our service.
- [NVIDIA NIM VLM 1.7 Gemma API documentation](https://docs.nvidia.com/nim/vision-language-models/1.7.0/examples/gemma-4-31b-it/api.html) documents the same switch, default off, with a local NIM endpoint. It separately documents `include_reasoning` as an output-visibility control. Local NIM support is not proof that our hosted gateway accepts or forwards these fields.
- [Dynamo's deprecation notes](https://docs.nvidia.com/dynamo/reference/releases/deprecations) describe explicit Gemma thinking controls and parsing. They concern a serving stack, not a capability statement for `inference-api.nvidia.com`. Do not infer our route's implementation, parser, defaults or accepted fields from them.

The local `GroundedClient` accepts `reasoning_effort` values `none`, `low` and `high` and forwards the selected string. This is a client-side interface, not evidence that every model on the hosted service implements it. The pinned local chat template's default `enable_thinking=False` likewise does not establish the gateway's active template or parameter forwarding.

## Read-only evidence from the actual authorized service

Two authenticated **GET** requests were made, with redirects disabled and credentials sent only to `https://inference-api.nvidia.com/v1`. The key, Authorization header and other authentication data were not printed or saved. Initial sandbox DNS resolution failed; the approved network-enabled read succeeded.

| Request | Result |
|---|---|
| `/v1/models` | HTTP 200. The exact requested ID `nvidia/google/gemma-4-31b-it` is listed with `mode: chat`, `max_input_tokens: 32768` and `max_output_tokens: 32768`. No supported-parameter or thinking-capability fields are supplied in its entry. |
| `/v1/openapi.json` | HTTP 404, `Not Found`. |

The model limits above are catalog fields; they do not establish an additive input-plus-output budget. Existing observed request limits remain the operational evidence. A separate evaluation model ID also appears in the catalog, but it is not the model used in this project and was not invoked.

These results neither confirm nor disprove a thinking switch. No additional endpoints, POST requests or parameter probes were attempted.

## What the saved experiment history shows

A local scan of request receipts under `artifacts/` found **373 deduplicated Gemma receipts** at the time of inspection. The scan read attempt files and named receipt/probe files, excluded source/code snapshots and display fixtures, and deduplicated copied receipts by recorded request hash, start time and response ID. This is a statement about inspected, saved requests, not all activity on the service.

| Requested temperature | Receipts |
|---|---:|
| 0.7 | 297 |
| 0 | 58 |
| 0.3 | 8 |
| 0.5 | 4 |
| 0.4 | 6 |

All 373 omit both `reasoning_effort` and `chat_template_kwargs`. The lower-temperature examples are classifier, editor and repair stages: `believability.attempt1.json`, `dev02_smoke/.../editor.attempt1.json`, and `dev04_smoke/.../{prose_repair,life_repair}.attempt1.json`. **No request above temperature 0.7 was found in this scan.** The method records reviewed also keep the ordinary life/writer temperature at 0.7. Thus a simple higher-temperature writer comparison has not been demonstrated by this history.

The [earlier two-person thinking diagnostic](GEMMA_THINKING_DIAGNOSTIC_2026-11-29.md) changed only a system-text prefix. It did not send the documented NIM/Build switch. Its lack of reported reasoning activity must not become a claim that verified thinking mode was evaluated. A null or zero reasoning count alone is also insufficient to identify an undocumented hosted implementation.

## Smallest next capability probe, not executed

Use one short, checkable multistep task and two bounded requests to the **existing authorized hostname and exact model ID**. Keep the prompt, temperature and output allowance identical; vary only `chat_template_kwargs.enable_thinking` between false and true. Do not combine this with a temperature experiment or a biography cohort. Record exact request fields, HTTP acceptance/error, finish reason, usage, and whether structured reasoning metadata/content is present; do not display internal reasoning as an answer.

A successful HTTP response alone does not prove the flag was honored: a gateway might ignore it. Positive reasoning-token accounting or explicit provider mode metadata would supply stronger evidence. If both responses give no such evidence, retain the capability as unresolved and seek a service-specific contract rather than treating different wording as proof. Test `reasoning_effort` only after route-specific evidence identifies it as supported. A higher-temperature prose comparison is a separate experiment and can be planned independently once the current run is assessed.
