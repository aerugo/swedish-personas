# Actual saved edit-policy coverage

2026-11-29. Read-only audit of top-level stored recipe 0.29/0.30 runs. No new
inference, personas, probabilities or classifier thresholds.

The [receipt audit](../../../artifacts/rich/saved_edit_policy_v1/audit.json)
finds **19 distinct provider calls for 19 people across 58 stored receipt copies**.
The score distribution is ten 5s, eight 4s and one 3. There are no editor
receipts in these runs. Exported copies and recovery/replay copies do not count
as independent observations.

The [script](audit_saved_edit_policy.py) binds each input manifest and receipt
to a hash, checks raw/parsed response agreement and request identity, and
deduplicates using endpoint, provider response ID and request hash. Where a
parsed stage cache exists, it must agree with the receipt. Some partial replay
folders retain an attempt without a parsed cache; this absence is recorded
rather than filled in or counted as a new model call.

This establishes actual keep-path coverage under the threshold of 1. It does
not evaluate a model-triggered edit, prove that the classifier is calibrated,
or establish a Swedish population edit rate: the collection mixes development
and targeted cases. The nineteen people are not nineteen trials of a changed
history. The earlier 103 constructed transactions and integration test fixtures
remain separate mechanical evidence.

The classifier sees base facts and sampled components **before** the life draft
and final writing. Therefore Mikael's later redemption narrative, Fredrik's lost
child-contact detail and final health reinterpretations are outside its scope.
Changing this early classifier cannot by itself repair those writing failures.

Keep the existing threshold. Any future actual-policy screen should be a
predeclared record-level sample with explicit coverage and drift measures;
zero score-1 decisions is a valid result with limited evidence. Do not generate
complete portraits or force implausible cases merely to make the editor fire.
J4's real edit-policy and population-drift acceptance remain open.
