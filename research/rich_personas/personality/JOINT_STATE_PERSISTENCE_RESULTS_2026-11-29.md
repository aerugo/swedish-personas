# Joint state now survives generation and export

2026-11-29. The [declared persistence step](JOINT_STATE_PERSISTENCE_PLAN_2026-11-29.md)
is implemented in the real generator and exporter. This completes fixed-history
state persistence for opt-in recipes 0.29 and 0.30. It adds no fitted relationship,
changes no personality score and makes no claim of better writing.

## Delivered behaviour

`rich_generate.py --persist-joint-state` requires `--personality-history` or
`--religious-practice`. The manifest and registry declare
`joint-state-persistence-0.1`. Each sampled row and completed profile contains
the existing exact research state, or an explicit fallback receipt without an
imputed state. Export replays the draw against external base, seed and fixed
history, requiring matching code, policy and runtime. Missing, altered or
undeclared state fails validation even when an altered state is rehashed.

The existing rich provenance ledger and delivered run archive preserve this
metadata. The original public schemas, eleven text fields, two lists, model
prompts, coefficients and ten-aspect bridge stay unchanged. State is not added
to inference context. The three linked specimens add approximately 21.7 kB each
per serialized state copy; the fallback record adds 310 bytes. This is a small
sample's storage observation, not a 100,000-person storage benchmark.

Implementation: [state integration](../../../src/rich_personality_state_integration.py),
[generator entry](../../../src/rich_generate.py),
[pipeline](../../../src/rich_pipeline.py), [exporter](../../../src/rich_export.py).

## Verification

The focused command completed **79 tests in 57.718 seconds**, CPython 3.9.6:

```sh
PYTHONPYCACHEPREFIX=/private/tmp/swedish-personas-pycache PYTHONPATH=src:tests \
  .venv/bin/python -m unittest test_rich_personality_state_integration \
  test_rich_personality_joint_state test_rich_personality_history_integration \
  test_rich_export
```

The five new integration tests compare 64 actual generated people with and
without persistence. Existing records and editor payloads agree exactly except
for new state metadata and the registry digest. Linked positive/negative histories,
fallbacks, five exact domains, all ten aspects, JSON replay, tampering, missing
declarations, runtime/code mismatch, both recipes and streaming are covered.
The remaining tests exercise existing state/history/export behaviour. This is
not a full repository-suite claim. An initial test command had an erroneous
one-second process deadline and terminated with exit 124 before producing test
results; the completed run above used an adequate deadline. Arrow emitted
sandbox CPU-cache inspection warnings; the tests passed.

The [replay audit](audit_joint_state_persistence.py) then runs the real generation
CLI with a client that can only return a recorded response for an identical
request. It has no network fallback. The real exporter validates and writes the
result; the delivered archive is loaded and validated again.

| Replay | Completed portraits | Exact requests | Linked states / fallbacks | Unchanged fields / lists |
| --- | ---: | ---: | ---: | ---: |
| [Recipe 0.29](../../../artifacts/rich/joint_state_persistence_history3_replay2/persistence_audit.json) | 3 | 15 | 2 / 1 | 33 / 6 |
| [Recipe 0.30](../../../artifacts/rich/joint_state_persistence_current1/persistence_audit.json) | 1 | 5 | 1 / 0 | 11 / 2 |

All 20 requests match their originals exactly. Both source runs remain unchanged.
All four completed profiles retain their original facts, selected components,
44 text fields and eight lists. Both delivered provenance ledgers retain the
same state in sampled and finished records; both delivered archives revalidate.
All manifests explicitly identify replay and `fresh_inference: false`. There
were zero new inference calls. This is integration evidence, not fresh model
output or literary acceptance.

The [first three-person replay attempt](../../../artifacts/rich/joint_state_persistence_history3/persistence_audit.json)
failed the durable dispatch endpoint check: the offline client initially omitted
the original endpoint attribute. The harness was corrected to carry the recorded
endpoint, without changing requests or receipts. The failed directory is retained;
the successful attempts use new directories. No production validation was relaxed.

## Remaining work

This closes automatic **opt-in fixed-history** persistence. Production activation,
forward outcome routing, linked-anchor editing/reconditioning, additional
outcome dependencies, instrument-bridge sensitivity and empirical transport
acceptance remain open. Original recipes remain supported without this option.
Cross-runtime bitwise restoration is not claimed; mismatch fails explicitly and
needs a deliberate migration rather than silent resampling.

Return the writing work to a readable dossier with verified source-meaning
coverage, preserving all ten aspects and rich fictional material. The previous
permission-only writing experiment remains rejected. This persistence delivery
does not change that result or satisfy the fresh, rich-portrait acceptance gate.
