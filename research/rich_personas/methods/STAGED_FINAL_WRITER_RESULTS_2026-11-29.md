# Two final-writing stages: completed comparison, not advanced

2026-11-29. Decision against the [predeclared plan](STAGED_FINAL_WRITER_PLAN_2026-11-29.md):
**zero of three clear whole-portrait improvements**. Keep this research variant
out of production. All six portraits are complete, but the candidate uses almost
twice the tokens and does not justify its extra writing call.

The [HTML comparison](../../../artifacts/rich/gemma_staged_final_pair3/report.html)
contains every field and list, original responses, source-bound reading and
pipeline implications. These are familiar development cases, read nonblind by
Codex; this is neither independent human review nor fresh acceptance.

## What was tested

Fresh Gemma controls use the preferred Swedish-guide-v1 writer in one call.
Candidates write four fields and two lists, then seven fields using the same
source material plus the exact first output. The prose principles are unchanged;
only delivery instructions and output grouping differ. Both arms keep all 69
life-note texts, 64 selected anchors, facts, family/history, work and ten aspects.
Assembly copies text without rewriting. No critic, quality retry, replacement
person, manual biography correction or extra life-generation call occurs.

Model: `nvidia/google/gemma-4-31b-it`, temperature 0.7. Output allowances are 8192
for the control and 4096 per candidate stage. The actual second requests pass
the context guard with minimum headroom 4240 tokens; no source truncation or
lowered allowance occurs. All nine requests complete without a schema failure.

| Measure | One final call | Four fields, then seven |
| --- | ---: | ---: |
| Complete portraits | 3 | 3 |
| Responses | 3 | 6 |
| Input tokens | 67,878 | 138,106 |
| Output tokens | 4,247 | 4,866 |
| Total tokens | 72,125 | 142,972 |
| Words across the portraits | 2,115 | 2,534 |

The candidate uses 1.982 times the tokens and 1.198 times the words. Combined
usage is 215,097 tokens. Token use is reported, not an inferred monetary bill.
All 66 text fields and twelve lists were read against the fixed inputs and the
preferred Stig/Julia and Fredrik references. Twenty-one excerpts and five source
checks are saved in [the reading](../../../artifacts/rich/gemma_staged_final_pair3/editorial_reading.json).

## Whole-portrait findings

- **Claes:** selected board games with Karin/friends disappear, work details
  repeat, and uncertain orientation becomes a psychological explanation. A
  below-threshold alcohol screen becomes a stronger claim of no health or
  functional harm. An upstream note already overstates the screening result;
  the candidate extends that error rather than originating all of it.
- **Johan:** the candidate adds no convincing everyday richness, drops education
  and misdates the marriage. The fresh control also contradicts the fixed
  chronology; neither is a factual gold standard.
- **Martin:** political discussion, volunteering and the stepfamily arrangement
  become clearer, but postsecondary education disappears and activities acquire
  more recovery explanations. Broad negative health assurances remain. A weekly
  political-discussion implication is already present in the life material,
  while the statistical assignment is monthly but less than weekly.

Education was not a selected anchor for Johan or Martin. Those omissions count
as comparative losses of substance, not a new rule that all common facts must
be mentioned. The six food fields remain generic, unlike the particular actions
in the preferred examples; no compulsory meal or dish is proposed. Warmth,
metaphor and compatible fictional elaboration remain legitimate. The decision
concerns complete portraits, not a ban on individual words or stylistic devices.

## Offline input diagnosis

The [reproducible input inventory](../../../artifacts/rich/gemma_staged_final_pair3/input_audit.json)
records exact paths, the pinned tokenizer and its limitations. User-payload
sizes are 22,289, 21,512 and 19,961 tokens. Independently serialized statistical
subtrees are 16,356, 16,395 and 14,329 tokens. These subtree counts are not exact
additive shares and exclude chat-template overhead.

The declared calm/order/recovery lexical screen finds only one narrative note
per case. Other matches include legal *ordningsbot* and the measurement term
*emotionell stabilitet*. Do not infer that numerous inherited calm sentences
explain these outputs. Paraphrases are outside the screen, and causation is not
established. Full personality assignments include extensive provenance and sit
in silent constraints by design; neither their location nor their size is an
established cause of weak characterization.

The earlier canonical-brief trial reduced input characters by about 8%, retained
whole statistical rows, and did not solve prose quality. Another metadata sweep
is not justified by these counts. Before any semantic writer projection, map
each value, time window, measurement boundary and source rule to what the writer
must preserve. Keep provenance in the record, preserve all ten aspects and
negative constraints silently, and reject omissions that change meaning. Such
a coverage audit would establish representational fidelity, not literary gain.

## Verification and consequence

The 38 focused writer-stage/interface/style/request-budget tests passed. Receipt
verification checks source/code snapshots, exact requests, actual response
usage, fixed inputs and verbatim assembly. Browser checks match all 78 displayed
field/list values, open both disclosures, resolve evidence/raw-response links
and check navigation and document overflow at 1440 and 390 pixels. Desktop and
mobile screenshots were visually inspected. No fresh full-suite pass is claimed.

Keep the one-call preferred writer and existing selection. Do not add staged
writing, a critic or repair calls to rescue this experiment. J4's numerical
relationship work proceeds independently: next preserve or exactly reconstruct
the unrounded joint state before exposing forward linked outcomes. For J5,
record source-to-life-to-prose meaning changes and audit a readable semantic
contract before declaring another inference experiment. Do not strengthen a
personality association to force visible differences in biographies.

Rich prose, source fidelity, broader relationship evidence and a later fresh
evaluation remain open. This checkpoint does not close the overall goal.
