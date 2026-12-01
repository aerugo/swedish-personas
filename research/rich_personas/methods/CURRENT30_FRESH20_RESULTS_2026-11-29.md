# Current-generator delivery: twenty fresh personas

2026-11-29 · [Complete HTML report](../../../artifacts/rich/gemma_current30_fresh20_verified/report.html) ·
[Full records](../../../artifacts/rich/gemma_current30_fresh20_verified/profiles.jsonl) ·
[Execution evidence](../../../artifacts/rich/gemma_current30_fresh20_verified/execution_evidence.json).

The requested delivery is complete: **20 people, 220 narrative fields, 40 lists,
10 work profiles, and an actual development export with zero dropped records.**
Biographies contain 505–815 words, median 663.5. All twenty original sampled
identities and their order are retained. All 220 fields and 40 lists were read;
no biography was hand-edited or chosen for its writing quality.

## Generator and scope

The cohort uses integrated development recipe 0.30, seed 202611291178,
`nvidia/google/gemma-4-31b-it` through NVIDIA inference, the existing
`swedish-guide-v1` writer at temperature 0.7 and an 8,192-token output allowance,
concrete life notes, work before life, stochastic narrative selection, religious
attendance semantics, joint-state persistence and conditional-history handling.
Seventeen adults retain five broad domains and all ten aspects. Three children
under 16 receive no adult scores. No coefficient, source input, sampled component
or writer/life prompt changed. Nineteen writers use full inputs; one uses the
existing logged canonical budget fallback. The seed controls structured sampling;
stochastic model text is reproduced through the archived receipts, not promised
from a seed alone.

The classifier distribution is twelve 5s, seven 4s and one 2. None meets the
score-1 editing threshold: no component editor and no separate quality reviewer
ran. These early judgments concern the structured records, not finished prose.

## Recovery, preserved failures and narrow code changes

The first run produced sixteen complete people and four life-stage context-budget
refusals during schema repair. A first exact-response recovery completed Erik
and Anna; Agnes and Agneta failed again. A further bounded attempt still failed
on their reference and chronology errors. All earlier attempts remain intact.

Two additive, separately named normalization rules then resolve those captured
mechanical errors:

- `exact-positive-health-reference-0.1` restores an empty reference only when the
  complete reason explicitly cites `base:health_observations` (one of two exact
  literal forms) and the ledger value exactly matches one unique positive
  observation. Negative, missing, duplicated or paraphrased observations are
  not inferred. No health value, narrative text or origin is changed.
- `ordinal-bare-birth-age-derivation-0.1` extends existing optional age arithmetic
  to a bare ordinal birth statement whose explicit person link agrees with a
  complete own-child register and distinct known ages. Richer text, incomplete
  registers, ambiguous/tied ages and mismatched links remain untouched. For
  Agneta, 62 minus the children's ages 22 and 19 yields 40 and 43. The household
  ages and event texts remain unchanged.

Fifteen focused tests pass, including captured failures, conservative exclusions,
raw-response reconstruction, tamper detection and existing writer-budget checks.
All eighteen previously completed life records and normalization logs remain
exact. The saved life responses for the last two now validate, requiring only
two final writer calls. An actual export attempt caught a difference between
full-base and projected-base health reconstruction; a regression-tested follow-up
makes the logs identical. The final verified run replays all 88 valid receipts
with **zero new inference** and exports all twenty people successfully.

Across the original and recovery phases there are **94 actual provider calls**,
1,478,726 input + 120,133 output = **1,598,859 tokens**. This includes failed life
responses and excludes duplicate replay usage. One ordinary schema retry was
actually dispatched; additional life-stage restarts are separately reported.
All source snapshots are retained: final verification checks 107 code files,
95 source inputs and 562 export file hashes. The two source files changed are
`src/rich_origin_repair.py` and `src/rich_birth_chronology.py`; every statistical
input and all generation prompts/output limits remain unchanged.

## Reading and decision

The report contains the complete biographies, statistical records and sources,
active pipeline explanation, individual reading notes and 21 checked quotations.
Useful details include Ella's sibling irritation and toothpaste contest, Sara's
split-household family, Anna's own children and stepdaughter, and Håkan's archive
project displacing housework. Warmth, ordinary happiness and unusual combinations
are not treated as defects.

Recurring abstract framing remains. In this sample, balance stems occur in
16/20 portraits, calm stems in 12/20 and `besitter` in 10/20. These are descriptive
lexical counts, not trait prevalence or automatic quality scores. Language errors,
unsupported healthy-child assurances, category labels and explanations that turn
activities into recovery or moral development remain visible. Compatible fictional
specificity is distinguished from what a source actually measures.

The report passes **314 browser checks**, including exact display of every text
field/list, search, mobile/desktop overflow and no external subresource requests.
The development export remains `development_unaccepted`: this small sample and
Codex reading do not establish independent human or population acceptance.

**Close this experimental workstream and deliver the sample.** Keep the failed
optional-fiction library inactive. Do not begin another style experiment to
postpone this delivery. The wider PoR still records open writing, reliability
and statistical acceptance requirements; this checkpoint does not close them.
