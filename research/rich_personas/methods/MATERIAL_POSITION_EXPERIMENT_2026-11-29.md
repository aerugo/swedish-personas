# Does the position of life material affect the finished portrait?

Predeclared development diagnostic, 2026-11-29. No production promotion follows
from preparation or successful JSON generation. The preferred original Gemma v1
Stig/Julia prose and detail remain the quality reference.

## Evidence and hypothesis

The recent notes requests put `berattelsematerial` first, before priorities,
family/history/work and 43–48 thousand characters of adult statistical context.
Martin/Fredrik/Yvonne use 23,554/23,604/20,908 prompt tokens; Asha uses 6,571.
Specific interactions in their life material often become generic appreciative
character descriptions in the final prose. A plausible mechanism is competition
between narrative material and the large block of measure language near the end.
Moving the material next to generation may help the writer use its particularity.

This is an unproven hypothesis. The preferred Stig request also starts with life
material and uses 19,435 tokens (Julia 7,172); input position cannot alone explain
the difference. [Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/) shows
position sensitivity on retrieval and question-answering tasks, not a result
about Gemma 4, Swedish prose or this proposed intervention. Its primacy finding
also means first-position material may already be advantaged. This experiment
tests first versus last; it is not a direct replication of that study.

Prior tests changed guide wording, examples, statistical representation, output
order, composition permission and life-material format. This test changes only
the position of one existing top-level user-message member.

## Fixed cohort and comparison

Both arms receive fresh writer answers for these six preselected lives:

| Person | Source run | ID |
|---|---|---|
| Martin | gemma_continuous_life_v1_four/arms/notes | 6ae817a8c3c32d8710723db306e19254 |
| Yvonne | same | b5aff478f73fa113f523f4fd1abc0d88 |
| Asha | same | efb5ebbcacb7983850909e61fd81a7e4 |
| Fredrik | same | 19a83db5769a9e637dd6ada04fcb4f97 |
| Caroline Gravström, 41 | gemma_styleguide_broad13 | 87c54dce08bbb73fb8947b898931eeca |
| Matilda Nord, 16 | same | ab6f0a5a34f59e1e407f6557309d0e2b |

Caroline and Matilda extend the recent panel to a working-age woman and teenager.
They are existing development people, not untouched evaluation cases. Source
recipes differ between cohorts; compare each person's two new arms. No selection
or exclusion based on this experiment's writing quality is permitted. Known
upstream conflicts are recorded separately from new writer changes.

Control preserves the exact archived request. Candidate moves only
`berattelsematerial` from first to last, keeping the other top-level members in
their original relative order. Every nested value and order, all selected and
unselected drafts, fixed facts, silent constraints, priorities and work stay
intact. The exact v1 system, output contract and field order stay intact.
Use `nvidia/google/gemma-4-31b-it`, temperature 0.7, 8,192 output tokens on the
already authorized NVIDIA endpoint. No new life, classifier, editor or judge
call; no selective rewrite, response selection or dropped constraint.

Freeze exact requests and source receipts before dispatch. Verify local context
estimates including the full output allowance and 64-token reserve. Maximum
twelve completed response attempts, one per arm/person, at most two concurrent
chains. Existing client transport retries remain explicitly logged; these are
not quality retries. A started request without a receipt has an unknown outcome
and must not be repeated automatically. Archive malformed/truncated responses.

## Reading and decision

Read all eleven fields and both lists in all twelve biographies against their
actual inputs. Give each whole portrait a paired preference or tie, with exact
passages supporting judgments. Distinguish detail presence from development:
do relationships, actions and reactions retain a particular person? Check
natural Swedish, recurring appraisal, meaningful variation, source scope,
family/work coherence and selected rare traits. Ordinary warmth and comfortable
lives are welcome. Fewer positive words, length and checklist coverage cannot
establish success. Readers are Codex/agents, not independent human reviewers or
a production model judge.

Extend this candidate only if at least four of six complete portraits improve,
including at least one of Caroline/Matilda, with no material regression in Asha's
richness and no systematic worsening of source fidelity. This is a development
screen, not a statistical significance threshold or release acceptance. A mixed
or negative result ends this particular candidate; do not cherry-pick its best
biographies. Even a positive result still requires broader fresh validation,
retention/dependency audits and production/export compatibility.
