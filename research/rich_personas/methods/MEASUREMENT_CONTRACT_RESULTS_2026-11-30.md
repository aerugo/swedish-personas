# W1 typed meanings: completed comparison, not advanced

2026-11-30 · Six complete development portraits · Population and literary acceptance open.

The candidate shows **zero clear whole-portrait gains in three matched pairs**.
Keep `rich_measurement_contracts` inactive. Some local wording improves, but
explicit typed meanings at both life and writing stages do not reliably prevent
semantic drift or produce distinctive storytelling. No generation default or
sampled population distribution changes as a result.

Read the [complete comparison](../../../artifacts/rich/gemma_measurement_contract_pair3_v2/report/report.html)
or the [editorial assessment](../../../artifacts/rich/gemma_measurement_contract_pair3_v2/editorial_assessment.json).
All six portraits, 66 fields, twelve lists and 163 new life notes were read.
The judgments are unblinded editorial assessments on deliberately selected
development cases, not independent ratings or estimates of population quality.

## What was tested

The [predeclared plan](MEASUREMENT_CONTRACT_PLAN_2026-11-30.md) preserves each
person's sampled assignments, ten aspects, archived temperament sketch, established
family/timeline/major facts, work and stochastic narrative priorities. Both arms
regenerate provisional life notes and all eleven fields using the actual guarded
pipeline and the preferred Gemma Swedish writer. Only the candidate adds typed
measurement meanings for reading frequency, clothing affordability, alcohol
use/screening, church membership, grouped self-rated health and household position.
Uncovered sources remain unchanged. The helper checks source identity and scope;
its inverse restores the original projection exactly.

Model: `nvidia/google/gemma-4-31b-it` on the authorized NVIDIA endpoint; temperature
0.7, 8,192 output tokens, explicit thinking disabled. No critic or quality retry
was added. The fixed family core means this experiment cannot establish a fix
for family construction. Anna's household case remains an offline scope control.

| Person | Whole portrait | Local result and remaining defect |
| --- | --- | --- |
| Eva Toukabri | Control preferred; neither accepted | Candidate avoids a completed-book rate, but loses the unusual religion/importance/nonbelief combination during writing. Clothing affordability remains softened. Newspaper reading becomes National Day celebration again, already in life note d20. Competence, balance and identity-acceptance narration remain |
| Marie Landqvist | Control preferred; neither accepted | Candidate removes the control's alcohol-non-use-to-wellbeing benefit claim, but still supplies a maintained choice/change history. School celebrations become midsummer/Halloween celebrations in life note d11 and final prose. Repeated recovery and competence claims remain; both arms narrow grouped health to någorlunda without recording that refinement |
| Birgitta Risberg | Mixed; modest specificity gains, no clear overall gain | Candidate retains named family, chronology, faith and a small game interaction, and removes the explicit books-per-week quantity. Current nonmembership nevertheless becomes an earlier departure; divorce becomes necessary maturation, education analytical ability, and many activities sources of calm. The grouped health meaning again loses the exclusion of bra, already in life note d24 |

These are different failure types. A completed-book quantity can be compatible
fiction; the source simply does not establish it. A new motive or earlier
membership is likewise not automatically impossible, but becomes a problem when
the model routinely supplies it as the explanation of a measured state. The
holiday conflation is an internal/cultural coherence defect. Losing Eva's
distinctive circumstances is a selection defect. Do not call every embellishment
a factual contradiction or remove creative elaboration wholesale.

## Execution, verification and limitations

The first wrapper launch failed before any provider dispatch because of an
unsupported StageRunner recipe label. That failure is retained. A fresh v2 uses
the supported stage runner while preserving the source recipe and comparison.

The first live host command ended at its ten-minute timeout after Eva's pair
completed. Two Marie life requests had dispatch markers but no receipts; their
provider outcomes and billable usage are unknown. Birgitta had been marked deferred
before dispatch. A [recorded operational amendment](MEASUREMENT_CONTRACT_OPERATIONS_2026-11-30.md)
was made before reading the completed prose. The completion run retained Eva,
recovered Marie with the same inputs, and dispatched Birgitta for the first time.
All four completion jobs finished; no person or unsatisfactory prose was replaced.

Inspection exposed an existing HTTP retry loop beneath StageRunner's one-attempt
setting. The earlier twelve/fourteen figures therefore bound stage dispatches,
not provider HTTP attempts. The [transport correction](MEASUREMENT_CONTRACT_TRANSPORT_AUDIT_2026-11-30.md)
preserves this mistake and the original evidence rather than rewriting the plan.

There are twelve completed response receipts. Marie's recovered control life call
contains two preceding timeouts. Known attempts represented by completed receipts
total fourteen; the two host-interrupted dispatches contribute another two to six
unknown attempts. **Actual HTTP attempts are bounded at 16–20.** Reported usage
from completed responses is **258,045 input + 26,862 output = 284,907 tokens**.
This is not complete billable usage: missing-response attempts may also have costs.

The [verification](../../../artifacts/rich/gemma_measurement_contract_pair3_v2/report/verification.json)
passes 90 identity, source-preservation, life reconstruction, exact dispatched
request, output and excerpt checks. The frozen source snapshot was verified
before the subsequent transport fix changed working code. Forty-four focused
contract/context/life-account tests passed. Desktop and mobile browser checks
verify all six full portraits, 78 field/list sections, five excerpts, local links
and no horizontal overflow or JavaScript errors; both screenshots were inspected.
These are execution and artifact checks, not literary acceptance.

## Decision and next increment

Do not repeat this treatment with a larger instruction block or another larger
cohort. Existing correct source explanations are visibly insufficient. Preserve
the helper as an inactive, tested representation for future validation; it is
not an accepted production prompt.

W1 still needs shared family continuity and detectable semantic refinements.
W3/W4 should next trace narrative attention and fictional realization against
the positive authored-material and preferred Gemma examples: which relationships
and reactions enter, which survive, and where specific conduct turns into a
generic explanation. The new life notes already contain several failures, while
Eva's lost religion and Birgitta's added “för länge sedan” show separate writer
effects. Do not respond by banning words, removing all motives, adding compulsory
friction, assigning archetypes, or strengthening personality correlations.

Before any next comparison, declare both stage and HTTP budgets and use
`max_transport_attempts=1` (CLI `--transport-attempts 1`) alongside a one-attempt
stage limit. The implemented transport correction and tests are recorded in
[TRANSPORT_BUDGET_RESULTS_2026-11-30.md](TRANSPORT_BUDGET_RESULTS_2026-11-30.md).
The broader goal still requires all four conditions together, including rich,
consistent storytelling that is unique rather than repeated tropes.
