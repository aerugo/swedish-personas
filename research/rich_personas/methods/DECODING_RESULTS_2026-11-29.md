# Gemma settings: useful local differences, no new default

The [complete report](../../../artifacts/rich/gemma_decoding_v1_four/report.html)
preserves sixteen new biographies: four people, four configurations, all eleven
fields and both lists. **Retain the appreciated v1 style guide and existing
writer settings.** Explicit thinking at temperature 0.7 has modest preferences
for Stig and Caroline, with ties for Asha and Matilda. None of the changes meets
the predeclared three-of-four clear whole-portrait improvement screen. Do not
extend these failed arms or choose a different setting for each person.

This is a development comparison, not independent human validation. All four
people were used before. There is one response per cell. Codex and three agents
read all 176 fields and 32 lists with independently shuffled configuration
labels hidden; their initial judgments were saved before reveal. The report
retains those initial readings, the key, 41 findings and 149 exact output
quotations verified against the generated fields. Masking reduces one potential
influence; it does not establish unbiased or statistically reliable judgments.

## What changed and what stayed fixed

| Label | Temperature | Explicit thinking |
| --- | ---: | --- |
| A | 0.7 | false |
| B | 1.0 | false |
| C | 0.7 | true |
| D | 1.0 | true |

Each person's system and user messages, their byte ordering, facts, life material,
narrative selection, work and output schema stay fixed. All configurations use
`nvidia/google/gemma-4-31b-it` on the authorized NVIDIA endpoint and 8,192 total
completion tokens, including reasoning. No extra life, classifier, editor,
reviewer or work generation was performed. Historical requests omitted the mode
flag; the fresh A control explicitly disables it, so it is not a whole-request
byte-identical replay of the historical run.

The [separate two-call capability probe](../../../artifacts/rich/gemma_explicit_mode_probe_v1/RESULTS.md)
verified that `chat_template_kwargs.enable_thinking` is honored on this route.
The actual biography receipts confirm zero reported reasoning tokens in A/B and
nonzero counts in all C/D responses. The transport client now accepts an optional
strict boolean for this flag; omission preserves legacy request shape. No CLI
or production default was changed. Any future activation must be writer-only:
the same production client also serves the 32-token believability classifier.

## What the readings establish

| Contrast | Prefer left | Prefer right | Tie |
| --- | ---: | ---: | ---: |
| A vs B: temperature without thinking | 1 | 0 | 3 |
| C vs D: temperature with thinking | 1 | 0 | 3 |
| A vs C: thinking at 0.7 | 0 | 2 | 2 |
| B vs D: thinking at 1.0 | 1 | 1 | 2 |
| A vs D: both settings changed | 1 | 1 | 2 |

These counts include modest preferences; they are not counts of decisive wins.
The screen required clear gains, and even the preference count is below three
for every candidate against A. The four-person table cannot support a general
statistical main effect or interaction claim.

- **Stig:** C/D develop more of his existing activities into connected actions.
  C preserves the camera-to-computer-to-family-email sequence and his daughter's
  ticket purchase. D develops the walk into a pause and continuation. Neither
  clearly surpasses the appreciated original portrait. C changes his widowhood
  interval; D retains some elevated narration and a local language error.
- **Asha:** all six pairwise readings tie. Leo, play, the plate and garbage truck
  survive across the variants. D has a more connected opening; A has some direct
  everyday prose. None clearly improves the complete child portrait. B's explicit
  claim that she is healthy is unassigned; ordinary care in C/D is compatible.
- **Caroline:** C has a modest advantage through an opening with reading and
  active cats. All four preserve useful work actions but often describe them as
  competence or reassurance. D changes her move from nine to thirteen years ago.
  Her own-child count and resident-child count remain distinct measures; their
  difference is not itself a contradiction.
- **Matilda:** all literary comparisons tie. The underlying politics, library,
  siblings, SUP and anxiety remain recognizable, but narrative interpretation
  often idealizes her. B reintroduces the uncertain school stage from an editable
  note despite a fixed gymnasium timeline. More words in D do not bring an
  equivalent increase in particular everyday detail.

Warmth, comfortable lives and positive descriptions are allowed. An isolated
awkward phrase does not automatically disqualify a biography. The relevant
limitation is recurring replacement of actions by narrator judgments across a
whole portrait. These findings do not justify mandatory adversity, scenes,
selected-fact checklists or a routine extra editing call.

## Actual execution and cost

All sixteen responses finish with `stop`; there are no failed cells, retries,
unknown dispatches or recorded transport errors. New usage is **273,028 input
+ 32,443 output = 305,471 tokens**, including **8,681 reported reasoning tokens**.
The capability probe is separate: 300 input + 466 output = 766 tokens.

| Configuration | Input | Output, including reasoning | Reasoning | Summed response seconds | Median words, eleven fields |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 68,261 | 5,575 | 0 | 112.591 | 679 |
| B | 68,261 | 5,761 | 0 | 117.648 | 720.5 |
| C | 68,253 | 10,405 | 4,465 | 202.185 | 741 |
| D | 68,253 | 10,702 | 4,216 | 208.543 | 850.5 |

C uses about 1.87 times A's output tokens and 1.80 times its summed response
time. These are observed costs for four paired requests, not a performance
benchmark or monetary price estimate. The whole inference command took about
347 seconds with two concurrent calls. Higher word count is not a quality score.

The [independent receipt audit](../../../artifacts/rich/gemma_decoding_v1_four/input_receipt_usage_audit.json)
verifies 44 frozen files, exact request/dispatch/message hashes, all final fields
and lists, unchanged source records and profile JSONL equality. All local prompt
estimates match provider counts; minimum spare context is 2,345 tokens with the
full completion allowance. An audit-parser defect was corrected for a Markdown
closing fence on the same line as the JSON object; no raw response or generated
biography was edited. Six frozen-runner tests, 24 transport tests and 12 parser
cases passed. These checks establish execution integrity, not literary acceptance.

## Next decision

The user already identified the v1 prose and detail as a substantial improvement.
Retain that direction and stop making a fresh broad check depend on finding a
superior local prompt or setting. Assemble the best-supported pipeline with
targeted corrections to source meanings and conflicting fixed/draft information,
freeze it, and evaluate new people. Describe that run as candidate assessment,
not acceptance in advance.

The [rare-trait audit](RARE_TRAIT_SELECTION_REVIEW_2026-11-29.md) also separates
random nonselection, selected-but-unrealized detail and partial expression of a
compound trait. Do not raise all inclusion probabilities to fix downstream loss.
The [SCB housing source work](HOUSING_SOURCE_INTEGRATION_2026-11-29.md) supplies a
bounded person-level source for a genuine coverage gap; it is separate from this
writer experiment. Its standalone adapter now passes 12 focused tests and an
independent full-slice audit; production integration is still pending. The
[next checkpoint proposal](NEXT_BROAD_PIPELINE_CHECKPOINT_2026-11-29.md) specifies
the fresh draw and operational preparation. Broad population calibration, source realization, work/family
coherence, final export and fresh-sample portrait quality remain open.
