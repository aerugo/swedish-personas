# Naming integration: live development check

Use seed 20261130181 and the first 12 draws. Select index 0 (first Sweden-born
person with two foreign-born parents), index 3 (first foreign-born person), and
index 9 (first Sweden-born person with one foreign-born parent). Selection is
by source background category, not name quality or prose. All outcomes remain
in the denominator. This is a targeted integration test, not a population test.

Use real recipe 0.30, dependent names, Gemma 4 31B, the existing Swedish guide,
concrete notes, work before life, budget-canonical writer input and birth
chronology. Keep existing classifier/editor behavior. No quality judge, manual
name repair, output editing or replacement people. Archive all calls and failures.

Check that the assigned identifier survives classifier, work, life, writer,
profile and development-export validation, and that complete naming provenance
is present and can be replayed. A prose failure unrelated to names remains a
failure of the overall pipeline; it is not evidence that the name adapter failed
or permission to claim general biography acceptance.

## Operational follow-up, declared before dispatch

The Gemma run is retained as `dependent_names_live3_v2`: two calls were
interrupted by the invoking shell's 200-second limit and are terminal uncertain;
the third life request was blocked at 25,758 estimated input + 8,192 output
tokens. No receipts, guards, payloads, or participants are removed.

Test the exact same three statistical records on the project's existing
`nvidia/nvidia/nemotron-3.5-super-vl` route with thinking explicitly disabled.
Use the unchanged production StageRunner, prompts, validation policies, output
limits and three schema attempts; one transport attempt and a 600-second socket
timeout. This is a separate model integration experiment, not recovery of the
uncertain Gemma dispatches or evidence of a Gemma end-to-end pass. The local
Gemma tokenizer gate is not configured for this route; provider acceptance is
recorded, not inferred as a validated context-limit model. No new people or
manual corrections. Preserve all outcomes.
