# Preserve the joint draw before adding linked outcomes

2026-11-29. J4 implementation contract, declared before the verification audit.
Implement an explicit research state API in the repository. Do not change
existing recipes, model coefficients, histories, writer inputs or public scores.

The state must retain exact unrounded five-domain draws; the named scale/order;
public scores; all ten aspect scores and the current instrument bridge; fixed
versus newly drawn parent/subset outcomes; source definitions, windows and
transport labels; model/parameter/calibration hashes; code/runtime versions;
seed and independent RNG scopes. The existing aspect adapter uses rounded
domains: preserve and disclose this rather than silently changing the model.

Both routes must consume the same existing joint. The forward interface accepts
only an unassigned marginal specification; restoration requires external fixed
anchors or the original unassigned specification, not just a self-consistent
checksum. Changed values, source windows, base, seed, models, route and aspect
scores must fail reconstruction even if their checksum has been recomputed.
Out-of-scope records remain outside this interface, not imputed typical people.
An occupation-zero fallback needs a separate contract; history-zero strength
under the supported occupation model must reproduce the existing zero-link draw.

Verification: focused tests for serialization, replay/tampering, independent RNG,
scope, source-frame preservation, source-only extraction, structural targets and
unchanged generation rows. Then compare both routes on the first 512 eligible
people in the archived 19,345-person two-order audit, across all four scenarios.
Require exact agreement with saved domains, public scores, outcomes and
likelihoods, and exact JSON round trips. Save all failures and compact checks
for each state, full state specimens and source/code hashes. This is a state
compatibility audit, not another prevalence-fit or empirical-validity claim.

No inference is needed. No forward outcome or new state is automatically sent
to production export or to the writer. A successful contract enables the next
explicit integration decision; source transport, multiple-outcome dependencies,
linked-anchor editing, rich prose and fresh acceptance remain open.

Runtime checkpoint before cohort comparison: the first attempt in the project's
Python 3.9 stops at the model identity check. The earlier numerical audit used
Python 3.13; its recalculated calibration hash differs under 3.9 despite matching
inputs and other receipt fields. Preserve that failed attempt in `joint_state_v1`.
Run the exact archived-draw comparison under its original Python 3.13 runtime
in a separate directory. The contract records runtime identity and does not
promise bitwise portability across Python versions. The 29 focused tests have
passed under the project's Python 3.9.
