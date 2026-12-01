# Recover the integrated cohort without rewriting valid material

Declared before new inference, 2026-11-29. The first twelve-person run remains
unchanged and retains its one failure. This follow-up is a **recovery/replay
experiment**, not another fresh cohort or an independent writing comparison.

The failure contains two exact fixed values and their explicit `base:` IDs in
the reason fields. Origin-repair version 0.2 may copy such an ID to an empty
component reference list only when the entire reason is that ID and the value
matches a supported fixed string value, ignoring case and outer whitespace.
It changes no value, source classification, reason, relationship or life text.
Unknown, ambiguous, extended and inconsistent claims remain for validation.
This is serialization recovery, not general semantic certification.

1. Test the captured failure, negative controls, unchanged detail/timeline/
   household content, idempotence and exact export replay with tamper detection.
2. Audit every saved life attempt from the preceding cohort against the narrow
   rule. Freeze a new run with the same twelve people, seed and configuration,
   using `--reuse-run` to reuse only requests that match exactly. Preserve the
   original manifest and failed response. Record replayed and new calls separately.
3. Run the actual generator. Expect to reuse all completed responses and to
   generate only Maria Wallin's missing final biography. Verify this expectation;
   do not relabel replayed work as fresh inference. Do not replace anyone, change
   scores, reduce the prose output allowance or manually complete any field.
4. Read Maria's eleven fields against her unchanged material and the style
   references. Verify the other eleven biographies and lists remain exact.
   Attempt whole-cohort development export with its existing requirements.
   Export success establishes reconstructable data, not literary acceptance.

Keep the preferred writer and all ten aspects. The follow-up does not address
the already observed chronology, family-role, explanatory prose and language
errors in the other portraits. Preserve those findings and source-to-prose
traces; do not use successful recovery to close the full objective.

## Amendment before any new inference: writer context capacity

The first recovery run, `gemma_integrated30_fresh12_recovered`, recovered the
two metadata references and replayed the eleven completed portraits, but then
refused Maria's first writer request before dispatch. Its estimated input was
24,708 tokens; preserving 8,192 output tokens exceeds the configured combined
32,768 context by 132 tokens, before the 64-token reserve. That run remains
unchanged. Live endpoint metadata confirms 32,768 input and output maxima but
does not establish a larger combined context window; we keep the observed
combined limit and the existing guard.

A separate run, `gemma_integrated30_fresh12_budget_recovered`, will explicitly
opt in to `--writer-brief budget-canonical`. The original full writer input is
used whenever it fits. Only a configured full-request budget refusal selects
the existing canonical projection, which retains every statistical row and its
scope, all life-note text, fixed family/history/work material and priority
decisions. Proven duplicate priority text and selector diagnostics are removed;
the existing canonical role guidance is added. This is a changed presentation,
not a claim of byte-identical prompts or improved prose. Ordinary budget refusal
still applies if the canonical request is too large. No output allowance is
reduced. Each choice is saved and reconstructed during export.

Preflight on the captured request estimates 22,984 input tokens with the
canonical projection: 1,592 tokens of headroom including the unchanged 8,192
completion allowance. The eleven earlier fitting writer requests remain full.
Tests must cover exact preservation, unknown budgets, continued refusal when
still oversized, and replay/tamper checks. Freeze this amended protocol and the
new code before dispatch. Expect 55 reused receipts and one new writer call;
report the actual counts, complete reading and export outcome. The experiment
remains recovery of the same twelve people, not a new independent cohort.
