# Focused material: partial gains, no advancement

Status: completed development comparison. No condition meets the declared
three-of-four criterion for a full eleven-field writer trial. The
[report](../../../artifacts/rich/gemma_focused_material4_v1/report.html) preserves
all twelve passages, exact inputs, original full records and scope receipts.
The [pre-run plan](FOCUSED_MATERIAL_PLAN_2026-11-30.md) remains frozen.

## Comparison and reading

Four familiar adult lives receive three fresh requests: A, material about the
whole person; B, material focused on one existing activity with the full input;
C, the same focus with unrelated optional activity rows omitted. Håkan's focus
is board games, Saga's archive visits, Sara's crafts and Birgitta's digital
games. These diagnostic topics are not a production rule or population sample.

All three conditions retain the same base, fixed life frame and work. B adds
only the focus instruction to A. C removes only enumerated activity, leisure
membership, holiday and volunteering rows from B; all other sampled facts,
source rules and all ten aspects remain identical. No old detail notes,
personality sketch or finished prose enters any condition. Complete source
profiles remain authoritative and are available in the report.

| Person | Focus/full versus whole-person | Reduced input versus focus/full |
| --- | --- | --- |
| Håkan | Modest gain: a named board game and a social occasion. His wife's participation remains undecided; concentration and stimulation dominate. | Less specific game material; no further gain. |
| Saga | Useful topic development: research into Vellinge's buildings. Methodical quiet and escape remain the organizing interpretation. | Connects archive material to crafts and photographs; no clear further individualization. |
| Sara | **Clearest meaningful gain:** a particular crocheted plaid, with Leo trying to learn the stitches. | Loses the active exchange; Leo watches. Wool and texture add detail, but the recovery framing persists. |
| Birgitta | A compatible shared routine: she and Lennart play separately beside each other. No clear character gain. | Lennart becomes an admiring observer. Mental sharpness and relief remain the explanation. |

Focusing can supply useful material. This is not a verdict that every local
addition failed, that warmth is always inappropriate, or that a quiet life is
unbelievable. The missing result is consistent improvement in individual conduct
and relationships across the four cases. Neither B nor C meets that threshold.
One draw per condition and non-blind Codex reading cannot establish a general
treatment effect. No independent human panel assessed these passages.

Seven findings use twenty verified excerpts, including two source statements.
Håkan's B contains the grammatical error “ett glimt”. Its shift from monthly
games to an important point in the week is ambiguous, not conclusive evidence
of a frequency contradiction. A's weekly new historical biography is a fictional
refinement, not what the reading-frequency measure reports.

Sara's A describes mending clothes as a choice, flattening the sampled inability
to replace worn clothes. It does not explicitly deny financial difficulty as
the preceding compact-material trial did. B and C leave the constraint unspoken
without contradicting it; a craft paragraph need not recite every constraint.
Maintaining that distinction prevents the review from turning into a checklist.

The same soothing explanations arise before the eleven-field writer, despite
withholding old prose. All ten aspects are present, but no aspect score was
changed experimentally: this does not establish that personality has no effect.
Nor is this a comparison of the full Swedish style guide.

## Execution and integrity

Gemma `nvidia/google/gemma-4-31b-it`; temperature 0.7; thinking false; maximum
600 completion tokens; one stage attempt and one HTTP attempt per cell; at most
two concurrent. Request-order seed 2026113008. All twelve calls complete with
`stop`, zero reported reasoning tokens, no retries and no unknown usage.

| Condition | Responses | Input tokens | Output tokens | Total |
| --- | ---: | ---: | ---: | ---: |
| A: whole person | 4 | 66,277 | 734 | 67,011 |
| B: focus/full | 4 | 66,941 | 756 | 67,697 |
| C: focus/reduced | 4 | 49,950 | 754 | 50,704 |
| Total | 12 | 183,168 | 2,244 | 185,412 |

C uses **25.4% fewer input tokens than B**. Retained statistical rows are
61/119 for Håkan, 74/127 for Saga, 64/122 for Sara and 60/116 for Birgitta.
The smaller input provides no consistent additional quality gain. Cost reduction
does not establish richness or Swedish population validity.

Two meaningful scope tests and twelve offline actual StageRunner exercises
passed before live calls. Frozen verification binds code, source snapshots,
inputs, scope receipts and response parsing. The report checks all twelve exact
inputs, four original records and twenty quoted excerpts. Chrome passes **66
checks** at widths 1,440 and 390, including passages, disclosures, records,
scope lists, links and overflow. Desktop overview and mobile Sara screenshots
were visually inspected. These are artifact checks, not literary acceptance.

The production defaults and original twenty biographies remain unchanged. No
full portrait was generated by this experiment. No candidate is promoted by
choosing a favorite response after reading.

## Next direction

Retain Sara's active interaction and Saga's concrete research as partial positive
evidence. Do not spend another full-writer batch on this configuration. The next
distinct mechanism is empirical variation beneath the ten aspects, followed by
a test of its transmission into particular behavior. An
[item-level source audit](../personality/ITEM_LEVEL_EVIDENCE_2026-11-30.md) now
reconstructs the public Swiss BFAS baseline and dictionary. It does not implement
a sampler, supply Swedish item norms or establish a writing remedy.

Any such model must retain uncertainty and unusual credible combinations. Its
outputs would be self-report tendencies, not compulsory events, moral labels or
new occupational, religious or criminal facts. A varied subset may inform
fictional conduct; the model still needs freedom to produce rich, coherent
people. The ultimate test remains complete portraits against the preferred
Gemma examples and meaningful same-source perspectives. W1/W4/W5, population
acceptance and R25 remain open.
