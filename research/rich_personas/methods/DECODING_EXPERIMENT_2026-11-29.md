# Temperature and verified thinking: four-person factorial comparison

Research-only, declared before biography inference on 29 November 2026. Sixteen
new writer responses: four fixed people, each at temperature 0.7 and 1.0 with
thinking explicitly off and on. No extra life,
work, judge, editor, selection or revision calls. Production defaults stay unchanged.

## Mechanism and prior evidence

The hosted-mode audit inspected 373 deduplicated saved Gemma receipts across
generation, classifier, editor and repair stages: 297 at 0.7 and the rest below
0.7. No higher-temperature request appeared in that scoped inventory. These are
not 373 independent prose experiments. Earlier trials changed prompts, examples,
material or its arrangement while retaining the ordinary writer temperature.
This trial changes decoding instead of rewriting the input. More varied token
choices or a deliberation phase might help the writer develop particular actions,
or instead produce weaker Swedish, more generic explanation and factual drift.
Improvement is a hypothesis, not a claimed property of either mechanism.

A separate two-request capability probe on the actual authorized route verified
the thinking switch before this design was frozen: false returned zero reported
reasoning tokens and true returned 400 with a separate reasoning field. Provider
prompt counts were 151 and 149. This establishes a usable mechanism on the route,
not better portrait writing. The earlier system-prefix trial did not establish
activation. Probe costs remain separate from these sixteen biography responses.

Use the exact authorized `nvidia/google/gemma-4-31b-it` model, unchanged Swedish
v1 system message, full original user-message bytes and ordering, 8192 total
completion tokens, and nonstreaming responses. The four arms are:

| Arm | Temperature | `chat_template_kwargs.enable_thinking` |
|---|---:|---|
| `control` | 0.7 | false |
| `temperature_1` | 1.0 | false |
| `thinking` | 0.7 | true |
| `thinking_temperature_1` | 1.0 | true |

Top-p, top-k, seed and reasoning-effort remain omitted. Source receipts omitted
the thinking flag; every fresh arm sets it explicitly. Control is therefore an
explicit direct-mode control, not a byte-identical replay of the whole historical
request. Message bytes, content and ordering are identical in all four arms.
Thinking and final output share the same 8192-token completion allowance. A mode
that exhausts it before finishing the eleven fields is a retained failure, not
an invitation to raise one arm's budget or generate a replacement.

## Cohort frozen before new output

| Person | ID | Source run | Historical input tokens | Headroom with 8192 output |
|---|---|---|---:|---:|
| Stig Nilsson, 84 | `095f7fa94d2cfc625caef9e793c87902` | `gemma_styleguide_v1_8k` | 19435 | 5141 |
| Asha Persson, 3 | `efb5ebbcacb7983850909e61fd81a7e4` | `gemma_material_position_v1_six/arms/control` | 6571 | 18005 |
| Caroline Gravström, 41 | `87c54dce08bbb73fb8947b898931eeca` | `gemma_material_position_v1_six/arms/control` | 22231 | 2345 |
| Matilda Nord, 16 | `ab6f0a5a34f59e1e407f6557309d0e2b` | `gemma_material_position_v1_six/arms/control` | 20024 | 4552 |

All runs are beneath `artifacts/rich/`. For each source, retain the exact
`profiles/{id}.json`, `stages/{id}/prose.attempt1.json`, and accepted `prose.json`.
Stig anchors the originally appreciated prose; Asha tests a young child's lived
detail; Caroline adds an employed woman; Matilda adds adolescence and migration.
These are deliberately selected development cases, not untouched holdouts or a
population sample. The source cohorts have different fixed-material versions;
the comparison is paired within each person, not a comparison between versions.

Known source weaknesses remain unchanged. Matilda has tension between an
editable school-year alternative and the fixed gymnasium timeline. Caroline's
registered-own and resident-child counts have different meanings and must be
read with her family context; their difference alone is not a contradiction.
Stig's appreciated historical text contains language/scope weaknesses and is a
style reference, not a factual gold standard. Historical measurement labels are
retained, including any subsequently corrected scope wording. Do not repair
these inputs in one arm or excuse a new contradiction as ordinary creativity.

## Execution and review

Freeze the source artifacts, exact sixteen planned requests, relevant code and
this plan before dispatch. The calibrated local tokenizer must allow at least
64 tokens of spare context within the observed 32768-token operational budget.
Its estimate is not a server guarantee. Render the pinned template with the
actual explicit mode for each request. The existing plus-one provider offset is
calibrated on historical direct-mode receipts. It also matches the two short
capability receipts (local counts150/148, provider151/149), which is not broad
thinking-mode calibration. Retain their receipts separately as provenance. Prior
direct-mode counts imply about 273044 input tokens before the small mode-template
difference across sixteen calls; output and reasoning usage are unknown. Record
actual prompt, completion, total and reported reasoning counts separately.

Use at most two concurrent calls. Rotate the four-arm submission order by one
place for each successive person; preserve planned order and actual dispatch times.
One completed response per cell, no quality or format retry. The existing
GroundedClient transport can retry eligible network/HTTP failures up to three
attempts; record that distinction. A received orphan response or an interrupted
dispatch without a receipt is terminal and must never be requeried. Retain all
failures and unknown usage. Resume only cells never dispatched. Historical
receipts are lineage, not new usage.

Read every final field and both lists as a whole portrait, against the common
input and the original preferred Stig/Julia style. If practical, mask the fresh
configuration labels during the initial reading. Root will prepare independently
shuffled, condition-masked reading bundles and retain their mappings until the
initial judgments are recorded. Do not read generated prose while orchestrating
the run. Never render or quote internal reasoning in the report; its existence
and token counts are operational evidence only. Assess specific relational
actions, connected ordinary detail, natural Swedish, coherent character and
compatible creative elaboration. Warmth and comfortable lives are welcome.
Longer text, more adjectives, more hardship, every-fact coverage or isolated
better sentences do not by themselves establish a win. Common facts may remain
optional; note important or less-common assigned information lost by both arms
separately from changes caused in the pair.

Assess thinking at each fixed temperature and temperature at each fixed thinking
setting. Record differences as conditional if they depend on the other factor;
do not infer a general main effect or statistical interaction from four people.
For a contrast to count as a consistent development gain, the changed setting
must clearly improve the whole portrait for at least three of four people, with
no substantial regression in Stig or age-appropriate child portrayal and no new
consequential factual contradictions. A fixed configuration can advance only if
it also meets those conditions against control. Never select different preferred
arms for different people to manufacture an improved cohort.

An isolated awkward phrase does not automatically disqualify an otherwise better
portrait. Ties, mixed local gains or fewer than three clear preferences leave the
candidate unsupported; do not reroll, tune this cohort or extend a failed arm.
Invalid or truncated responses remain technical failures rather than hidden replacements.
Even a successful development screen is not production acceptance or evidence
of population-wide effectiveness. Distribution, rare-trait realization and
fresh-sample production/work/export checks remain open in the plan of record.
