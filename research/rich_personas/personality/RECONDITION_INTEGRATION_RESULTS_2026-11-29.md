# Linked-history reconditioning through real generation and export

2026-11-29 · PoR v1.76 · Development integration complete; policy, population
and literary acceptance open.

The [declared protocol](RECONDITION_INTEGRATION_PLAN_2026-11-29.md) is implemented
as an explicit `--recondition-history` option. It requires persisted joint state,
recipe 0.29/0.30 and a development cohort. It does not change association
coefficients, prevalence targets, the preferred writer or production defaults.

## What the pipeline now does

The original sampled joint state remains the pre-editor record. The ordinary
score-1-only editor may revise an eligible linked history, using its existing
component prompt. A separate receipt binds the actual classifier/editor inputs,
model-edit provenance, revised conditional draw and selected components. The
existing transaction recomputes five domains and all ten aspects conditional
on the edited anchor, with the same model and deterministic random streams.
Same-value and no-action decisions preserve the original draw.

An effective history change invalidates dependent temperament, work, life,
selection, prose and assessment material. Existing downstream files without a
matching transaction checkpoint fail; cross-run response reuse is disabled for
the affected stages. An identical saved transaction can resume. Export verifies
both original and post-editor states and the later stage inputs; stale or
rehashed altered receipts fail. Other permitted unlinked edits retain the ordinary
route. This adds no dedicated crime section, new classifier or routine critic call.

Implementation: [integration module](../../../src/rich_recondition_integration.py),
[generator](../../../src/rich_generate.py), [pipeline](../../../src/rich_pipeline.py),
[exporter](../../../src/rich_export.py), [export contract](../../../docs/RICH_EXPORT.md).

## Mechanical and live evidence

**52 focused tests pass**, including actual generation/export with explicit
offline responses for score-1 edit, score-1 keep, higher-score keep and editor-off
paths. The edit case also changes a permitted unlinked component and verifies
that new aspects reach temperament. Other tests cover stale downstream material,
tampering and prior state/history/export behavior. These fixtures are not actual
model judgments or literary samples. The initial 30-second test observation
expired; the completed three-test integration run took 52.719 seconds and the
52-test regression run took 118.652 seconds.

The real pilot freezes 106 source-code files and 95 source-input files before
inference. It uses the first eligible negative and positive parent-history
records from a 64-person pool, seed `202611291176`, indices 2 and 10. Selection
was declared before the model responses and is not representative sampling.

| Person | Original parent history | Actual classifier | Editor | Completed words |
| --- | --- | --- | --- | ---: |
| Fredrik Björn, 29, insurance sales/advice | No recorded decision within the assigned 15–25 window | 5 | Not invoked | 646 |
| Mikael Sjöstedt, 51, accounting | At least one recorded decision within the assigned 15–45 window | 5 | Not invoked | 751 |

Both histories are source-informed model-prior assignments with their original
cohort/residence/window assumptions. A negative window is not lifetime innocence.
The history/personality relationship remains a transported research assumption,
not an established Swedish conditional effect.

Ten fresh requests to `nvidia/google/gemma-4-31b-it` complete on their first
attempt: two each for classification, temperament, work, life and final prose.
All finish with `stop`. There are **172,187 input + 10,762 output = 182,949 total
tokens**, no retries, pending dispatches, transport failures, editor or quality
review calls. All recorded provider input counts equal the configured estimates.
Both full writer payloads fit with the unchanged 8,192-token output allowance;
the canonical budget fallback is not used.

Both live receipts say `unchanged_link`. Original/selected components, five
domains, ten aspects and original persisted joint state remain exact. The live
model-triggered edit path is **not exercised**. Do not force an edit or substitute
offline scores to make that claim.

The actual development export contains both people, **22 fields, four lists and
two work profiles**, with zero dropped records. All 282 delivered files verify
against export provenance. It is explicitly `development_unaccepted`: targeted
selection, missing independent reviews and missing life audits remain recorded.
The previous twelve-person profiles and HTML hashes are unchanged.

## Complete portrait reading

All 22 fields and four lists were read against the sampled and selected records,
life material, narrative selections and preferred Stig/Julia and Fredrik Sunell
examples. This is a nonblind Codex reading, not independent human evaluation.

- Useful particulars survive: Fredrik becomes short with colleagues at quarter
  end; Mikael lets the children choose the Saturday film and helps Saga with
  homework. These are compatible ordinary inventions, not measured behaviors.
- Fredrik's selected d11 describes two nonresident young children and weekend
  contact. The writer replaces that family arrangement with repeated abstract
  concern about parenting. The detail was available and selected; omission is
  a loss of portrait richness, not a new negative assignment.
- Mikael's source-informed lagföring history becomes a redemption narrative.
  The life note already adds silence and improved responsibility; the final
  writer amplifies it. A statistical personality association does not establish
  this fictional causal story.
- Mikael's health text weakens “neither good nor very good” into “not very good”
  and adds an unsupported assurance of no major medical problems. General health
  and mental wellbeing can differ; the sampled combination need not be corrected.
- Both portraits use “är en man som” and “besitter en djup kunskap.” Order,
  structure, calm, recovery and woodworking recur. Some originate in life notes.
  Two selected men do not establish a population frequency, but the observed
  writing remains below the requested target.
- Negative inventories persist. Mikael's faith becomes an “inner compass” despite
  religion being sampled as personally unimportant. Belief with low importance
  is possible; the issue is the added interpretation, not the underlying person.

Neither more correlation nor forced retention of every detail is the remedy.
No causal writing improvement is claimed without a fresh matched control. The
pilot is retained exactly, including weaker passages.

## Decision and next work

Retain the explicit development integration. It closes the missing mechanical
generation/export transaction, not actual-policy calibration, empirical transport,
the general forward route, multiple linked outcomes or literary acceptance.

For actual-policy work, inspect available classifier/editor receipts first.
If the relevant coverage is insufficient, declare a bounded record-level screen
with sampling and drift measures before further inference. Do not generate whole
biographies merely to hunt for a score-1 edit. Measure edit rates, changed
marginals/associations and unusual-combination survival separately. Zero observed
edits in a declared screen is a valid result with limited coverage.

For writing, retain all ten applicable aspects and the preferred guide. The
specific remaining questions are loss of selected relationships, upstream causal
embellishment and health/source meaning. Preserve stochastic narrative inclusion;
neither all-note checklists nor larger effects are justified by these results.
R08/R12/R21/R24 gain integration evidence; rich complete portraits and broader
acceptance remain open.

[Complete HTML report](../../../artifacts/rich/gemma_reconditioning_live2/report.html)
· [reading with 18 verified references](../../../artifacts/rich/gemma_reconditioning_live2/editorial_reading.json)
· [execution evidence](../../../artifacts/rich/gemma_reconditioning_live2/integration_evidence.json)
· [export provenance](../../../artifacts/rich/gemma_reconditioning_live2/development_export/personas_provenance.json)
· [reproducible audit/report renderer](recondition_live_reading.py)
