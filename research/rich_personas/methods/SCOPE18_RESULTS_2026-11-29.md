# Recipe 0.18: completed development check

The five declared people completed with all eleven fields. The complete-cohort
development export succeeds. This is an execution improvement in this particular
draw, **not evidence of a better writer or a consistently successful recipe**.
The exact preferred Gemma style-guide v1 writer is preserved.

## What ran

- [Frozen protocol](../../../artifacts/rich/gemma_scope18_check/protocol.json):
  indices 11, 25, 29, 32 and 41 from the existing 48-person development pool.
- Model `nvidia/google/gemma-4-31b-it`, temperature 0.7, life/writer allowance
  8,192 tokens. No added thinking parameter, biography editor, candidate
  comparison, judge, hand-edited text or replacement person.
- Recipe 0.18 adds an initial example of sibling `event` and `family_event`
  fields, and source-definition guidance in work/life/writer context 0.4.
  Sampled values, statistical probabilities, life-material instructions,
  narrative selection and the v1 writer remain unchanged.
- The source-definition guidance covers general versus mental health,
  historical survey year versus personal travel window, and register household
  inference versus self-described relationship status. It does not prescribe
  topics to include in a biography.
- All 573 rich tests pass. The execution audit verifies all 72 frozen source
  files and protocol inputs. Historical reconstruction remains supported.

## Execution and export

The [execution audit](../../../artifacts/rich/gemma_scope18_check/execution_audit.json)
accounts for 22 received responses: five classifiers, four work profiles,
eight life attempts and five writers. All stop normally. There are no missing
receipts, context blocks, transport errors or component-editor invocations.
Three life corrections address birth-age arithmetic and, for Camilla, an
unknown anchor. The initial schema example does not eliminate chronology errors.

Provider receipts report 425,532 input tokens and 32,448 output tokens, 457,980
in total. The complete portraits have a median of 685 words. The
[actual CLI export check](../../../artifacts/rich/gemma_scope18_check/export_validation.json)
produces five rows and four work profiles, with all 55 fields and ten lists
unchanged, under `development_unaccepted`. Exportability is not acceptance.

The classifier continues to receive compact component notes, not context 0.4.
Olof scored 4 and received no edits. Its existing notes distinguish relationship
from co-residence but omit the full register inference criteria. See the
[recorded boundary](../../../artifacts/rich/gemma_scope18_check/classifier_scope_boundary.json).
No classifier-caused change was observed in this run.

## Whole-portrait reading

Codex read all eleven fields and both lists for all five people, before examining
their life records and source assignments. These are qualitative model readings,
not independent human assessments. The [reading verification](../../../artifacts/rich/gemma_scope18_check/editorial_review_audit.json)
checks the 43 findings against 185 exact references (92 quotes and 93 values).
It verifies evidence bindings and declared coverage, not literary truth.

| Person | What works | What still needs work |
|---|---|---|
| Christer | The earlier false positive general-health statement is avoided; political affiliation survives | Physical-health wording remains imprecise; old relational material is replaced by less particular material; a Swedish verb error remains |
| Ali | The holiday is no longer turned into a 2022 event; carving and work actions are concrete | Broad negative drug wording, repeated praise and closed-chapter framing; food remains generic |
| Olof | Work operations, drawing in bed and Eurovision comments add specificity | Life/final text still converts the household inference into a romantic partner while dropping self-described single status; furniture affordability is weakened; “en god öga” persists |
| Camilla | Both daughters and their different residence arrangements survive; political discussion and kitchen tasks are concrete | Quiet-strength/sacrifice framing, vague food detail, an unexplained migration chronology and weak health wording; weekly instrument playing disappears |
| Johanna | Care equipment and actions, the meal with Erik, and distinct general/mental health measures survive | Lagföring becomes a moral development story; recovery and balance dominate; an unspecified instrument and unnecessary negatives reduce individuality |

These are fresh fictional life records. A changed scene is not automatically a
lost sampled fact, and comparisons with previous portraits do not establish a
causal effect of context 0.4. Compatible fiction, editorial preference, unresolved
meaning and clear errors are kept separate in the individual reviews.

The [HTML report](../../../artifacts/rich/gemma_scope18_check/report.html) includes
the untouched biographies, pipeline explanation, statistical provenance,
work profiles, automated diagnostics and this bounded assessment.

## Next experiment: improve the material without making a template

The writer has useful concrete work tasks to draw on. Non-work notes still often
translate activity labels into generic recovery, stability or competence. The
existing material prompt already asks for connected actions; repeating that
instruction is not a demonstrated new mechanism.

An [eight-card everyday-practice research pilot](../everyday/PRACTICE_LIBRARY_PILOT_2026-11-29.md)
is now available. Swedish primary sources support how an activity can be done,
not its prevalence or assignment to a person. **It was not used in this run.**
The next bounded experiment can provide a small, randomly selected amount of
such procedural material for already assigned interests or activities, while
leaving the writer free to omit it or develop other compatible details.

Before activation, require a traceable matching rule, explicit fictional status
for narrower practices, age/relationship/frequency compatibility, an empty
selection outcome, and no mandatory scene or success/adversity arc. Do not infer
an interest from name, origin or health, or turn an activity description into a
new population rate. Evaluate whole portraits and life material, including
repetition across people, not just the presence of supplied nouns and verbs.

The observed relationship-status loss also needs a bounded representation or
consistency fix. More explanatory prompt text alone did not solve it. Preserve
the cheap classifier policy and do not add a routine second writer.

R01/R03/R07/R08/R10/R11/R12/R15/R16/R17/R20 remain open in their full scope.
Fresh confirmation, population behavior, consistent vividness and release
acceptance are still outstanding. No goal completion is claimed.
