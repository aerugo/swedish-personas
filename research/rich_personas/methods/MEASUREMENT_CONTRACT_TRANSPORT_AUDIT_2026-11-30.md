# Transport-cap correction discovered during execution

The experiment's one-attempt setting limits StageRunner generations, but the
existing `GroundedClient.chat` loops over as many as three HTTP attempts for
transient server/transport failures. Inspection during the completion run found
that the claimed fourteen-call cap therefore does **not** bound actual HTTP
attempts. This is an operational defect, not permission to retry prose judged
unsatisfactory. Do not describe the original twelve/fourteen figures as verified
provider-request limits.

Preserve completed receipts and count `1 + len(transport_errors)` for each.
For the two host-interrupted calls without receipts, attempt count and billable
usage are unknown; the implementation bounds each at three HTTP attempts.
For terminal transport failures, retain the error list and include its requests
when available. The worst-case ceiling of the fourteen planned stage dispatches
is forty-two HTTP attempts, not fourteen; actual completed and unknown usage
must be reported separately. No further quality retries are authorized by this
audit and no new cases are added.

The live code snapshot is left intact so saved responses remain verifiable.
Before another experiment, add an explicit transport-attempt parameter, include
it in durable run configuration, and use one transport attempt for bounded
comparisons unless an operational recovery is separately documented. Test
timeout and retryable HTTP failure paths as well as successful responses.
Do not call the generator production-ready while request budgeting remains
misstated. This correction supplements, rather than overwrites, the frozen
preflight and earlier host-timeout amendment.
