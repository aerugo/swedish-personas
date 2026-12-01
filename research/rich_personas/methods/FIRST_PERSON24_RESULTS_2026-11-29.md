# First-person life notes: completed paired diagnostic

**Decision: do not promote the first-person variant. Preserve the appreciated
Gemma v1 prose and detail as the benchmark. Production remains recipe 0.23.**

The [declared plan](FIRST_PERSON24_PLAN_2026-11-29.md) tested whether changing the
voice of fictional life notes would produce more particular memories and actions,
without adding a generation stage or changing the final writer. All three pairs
complete, but the treatment does not meet the advance rule: at least two clear
whole-portrait improvements and no clear loss of richness or factual continuity.

## What was compared

Robert, Jenny and Erik are already observed development people from family23.
Both arms receive the same base, sampled components, established work, household,
chronology and attribute ledger. Code attaches that fixed core to newly generated
notes. Previous detail drafts and finished biographies are excluded from requests.
Both arms receive the same clarification of valid base-anchor syntax. The only
experimental addition asks for `details[].text` in first person, explicitly as
fiction rather than real interview evidence. Both use the unchanged production
v1 writer, selection policy and opening seed; their new material and selected
passages can differ.

The model is `nvidia/google/gemma-4-31b-it` at the authorized NVIDIA endpoint,
temperature 0.7, allowance 8,192 tokens per call, one attempt per stage and two
workers. Twelve new responses use 228,595 prompt and 25,897 completion tokens,
254,492 total. There are no failed cases or unreceipted dispatches. No new
classifier, editor, work generation, model judge or revision loop runs. The two
preflight directories contain preparation only and are not inference outcomes.

## Complete-portrait reading

All six portraits were read across all eleven fields and both lists, together
with their life notes. These are Codex editorial judgments, not independent human
acceptance. Jenny's initial comparison was recorded with arm labels masked before
unmasking and tracing sources; Robert and Erik were read non-blind.

| Person | Result | Useful evidence and remaining defects |
| --- | --- | --- |
| Robert | Control preferred | Shoe polishing with audiobooks, sorted architectural photos and helping colleagues with budgets make the control more particular. First-person notes often supply unnamed activities and their benefits. Neither meal passage is strong. Control copies the malformed word `arvsyndomnar` and contains sentimental interpretation; relative preference is not acceptance. |
| Jenny | Control preferred | Control preserves more activity and relationships. First person repeatedly explains writing, reading, religion and leisure through hardship, identity and coping; the selected contact with Lina disappears. The separation opening is a local strength. Control inflates some activity frequencies; treatment changes the subject of a paid-leisure anchor and loses the holiday measure's time window. |
| Erik | Mixed, with local treatment gains | First person provides food preferences, ordinary sibling friction and conversation after training. The unusual crafts association is compatible fiction and is not rejected for being unusual. Both final narrators inflate competence, meaning and generational identity. Health wording exceeds the general self-rating. |

Changing voice did not consistently change what the model chose to describe.
First-person material can already contain the abstract explanations that later
appear in the biography. This is evidence against advancing this particular
variant, not proof that first-person prompting never helps. One realization per
arm and three known development people cannot establish a general causal effect.

Compatible new inventions may differ between arms. Warmth and ordinary feelings
remain legitimate. Source errors concern specific subjects, periods or measured
meanings; they do not imply that every fictional action needs a prevalence.
Do not convert the useful Erik passages into compulsory food disputes, flaws or
intergenerational relationships for everyone.

## Inspect and reproduce

- [Complete paired HTML report](../../../artifacts/rich/gemma_first_person24_check/report.html): all 66 untouched fields and 12 lists, full life notes, shared core, exact method, usage and reading.
- [Execution verification](../../../artifacts/rich/gemma_first_person24_check/execution_verification.json): frozen inputs, code, request guards, settings and original output checks.
- [Editorial summary](../../../artifacts/rich/gemma_first_person24_check/editorial_reading.json), with individual source-bound reading records under `editorial_reviews/`.
- [Reference verification](../../../artifacts/rich/gemma_first_person24_check/editorial_reference_verification.json): 77 references in the three readings and six repeated in the summary, all checked at their exact JSON paths and against source hashes.
- [Frozen manifest](../../../artifacts/rich/gemma_first_person24_check/manifest.json), [actual summary](../../../artifacts/rich/gemma_first_person24_check/summary.json), and [runner](first_person24_run.py).

The report reconstructs exact writer requests as well as displaying received
text. [Browser verification](../../../artifacts/rich/gemma_first_person24_check/visual_qa/qa.json)
passes 268 checks, including all 152 life notes, 37 local links, filters and
desktop/mobile layout; all four screenshots were inspected. This is a paired
diagnostic, not a canonical production export. Production
sources and the original preferred report remain unchanged; the prior 676-test
result belongs to recipe 0.23, not a newly run suite for this diagnostic.

## Parallel foundation and reliability work

The [BAS/YREG reconciliation](../activity_status/BAS_YREG_RECONCILIATION_2026-11-29.md)
now supplies numerical evidence for a versioned demographic foundation change.
Annual 2024 BAS employees plus own-AB entrepreneurs match YREG within −4 to +1
people in four shared cells. But applying the current broad-age employment
probabilities to the exact-age education population implies more covered workers
aged 16–19 than BAS counts in *all* employment: excesses of about 14,484 men and
5,325 women. These are deterministic model implications on 2024 data, not observed
synthetic counts or a 2025 prediction. Fixing the allocation requires changing
the foundation; adding status labels to unchanged draws would retain the defect.

The inspected SSYK4 tables still do not supply a finer youth occupation margin.
Ellen's individual job is therefore not proven impossible. A new foundation must
separate status, worker type, register coverage and occupation; preserve unknowns;
and declare the modeled relationships and year transport. No source or sampler
change is activated by this research.

An [unapplied reliability proposal](proposed_patches/family23_reliability/README.md)
has eight offline checks for actual anchor/provenance/editor defects. It preserves
historical contracts, prevents modeled support being relabeled empirical, and
stops fixed-base editor conflicts without repeatedly requesting invalid edits.
It is not production integration and does not make the classifier's judgment
proof of impossibility.

Next work remains substantive: integrate and test the bounded reliability fixes,
implement the reconciled foundation for new cohorts, and continue improving
concrete life material and its faithful, varied realization. The rejected voice
variant supplies no new accepted prose recipe. Broad grounding, rich idiomatic
Swedish, population behavior and a later fresh confirmation remain open. The
overall goal is active.
