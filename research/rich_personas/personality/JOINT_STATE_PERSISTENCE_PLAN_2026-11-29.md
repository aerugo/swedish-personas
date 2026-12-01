# Persist the joint state through generation and export

2026-11-29. Implementation plan following PoR v1.65, before testing.

Add an explicit `--persist-joint-state` option to existing opt-in history recipes
0.29 and 0.30. Do not change sampled people, model coefficients, history windows,
the ten-aspect bridge, default recipes or writer requests. The option records
the existing fixed-history state; it does not activate forward history sampling.

The manifest and registry identify the persistence contract. Every sampled row
and completed profile carries either the exact research joint state or an
explicit out-of-scope record containing the existing fallback receipt. Export
must reconstruct the state using the frozen sources, original base and seed,
and history anchors; compare all five latent values, public scores and ten
aspects; require runtime/model compatibility. A recomputed checksum alone is
insufficient. Missing, changed or undeclared state fails export. Preserve full
state in the existing provenance ledger, without adding it to model prompts or
changing the original eleven public text fields.

Check both existing recipes and explicit rejection for unsupported recipes.
Compare the same 64 generated rows with and without persistence; all existing
values must agree except the new metadata and registry digest. Include linked
positive/negative histories and existing fallbacks. Check JSON replay and
tampering of values, route, runtime, linked anchors and persistence declarations.
Run relevant existing integration/export tests for backwards compatibility.

Use the completed three-person history pilot as a frozen-response replay if
every outgoing request exactly matches a recorded request. Complete the real
generation/export path in a new directory, compare all eleven fields and both
lists exactly, and verify the exported provenance state. Abort replay on a
request mismatch; do not silently make an inference call or modify the old run.
Label replay as integration evidence, never fresh model inference or literary
acceptance. Save executed results, failures, hashes and runtime. Rich prose,
source transport, general multi-outcome support and fresh acceptance stay open.
