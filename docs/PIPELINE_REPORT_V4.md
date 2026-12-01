# Swedish Personas: the revised pipeline

**v4 local delivery · implementation and methodology · 1 December 2026**

This report explains how a synthetic person moves from population tables to a
readable biography, and where the latest name/family-birthplace revision changes
that process. It distinguishes the current pipeline, the frozen historical
walkthrough, and the completed delivery of 10 million statistical records with
100 accepted Kimi biographies. A successful statistical draw, a valid model
response, and an accepted portrait are separate results.

## Reading the evidence

| Evidence | What it establishes |
| --- | --- |
| [Published v3 card](https://github.com/aerugo/swedish-personas/blob/bd9dff83f6c4fbcd367f3a183c3314a2781dfb04/hub_v3/README.md) | The previous release: 100,000 personas with eleven text fields and linked work profiles. |
| [Frozen pipeline anatomy](EVIDENCE.md#historical-reports "Archived original: reports/pipeline-anatomy-2026-11-30/report.html") | A reconstruction of Eva Toukabri through recipe 0.30, with exact inputs, prompts, outputs, and export lineage. |
| [Historical verification](EVIDENCE.md#historical-reports "Archived original: reports/pipeline-anatomy-2026-11-30/verification.json") | 36 recorded reconstruction checks, with no inference calls. The scope is fidelity and lineage, not prose or population acceptance. |
| [All 75 historical findings](HISTORICAL_FINDINGS_V4.md) | Every original finding, its unchanged evidence, the current mechanism, and its remaining acceptance question. No historical content finding is declared fixed merely because the implementation changed. |
| [Name and family-birthplace report](EVIDENCE.md#historical-reports "Archived original: reports/name-family-birthplaces-2026-12-01/report.html") | The new statistical mechanism, its distributions, examples, source reconciliation, and verification. |
| [Prepared statistical sampler](../src/rich_sampling.py), [stage orchestration](../src/rich_pipeline.py), and [generation CLI](../src/rich_generate.py) | The executable development workflow and its explicit options. |
| [Release notes](RELEASE_NOTES_V4.md) | Changes from v3, delivery status, and acceptance boundaries. |

The anatomy is a frozen historical record: 47 steps, 161 attached documents, and
75 review findings across 12 categories. Its five executed model stages used
Gemma; it is not evidence that Kimi has generated the new cohort. Its review
findings remain visible even when later experiments address the same topic.
The numbered findings occupy eleven categories; the twelfth category is a
cross-cutting synthesis. The [machine register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/historical-findings.json)
verifies all 75 historical links and preserves each original interpretation.

## One population, two layers

The requested delivery has a **10,000,000-record statistical population** and a
**100-person biography sample** drawn from that population. Every biography must
join to its original statistical record by a stable identifier. Population
charts must aggregate the full statistical draw, rather than extrapolate from
100 biographies. Text availability must be explicit for each person.

Ten million is the requested synthetic dataset size. It is not the SCB source
population total: the new birthplace model uses a 2025 reference population of
10,605,529. Counts, source reference counts, model expectations, and realized
synthetic counts must remain separately labeled.

```mermaid
flowchart TD
  S[Cached source tables, definitions and model policies] --> D[Draw demographic context]
  D --> N[Draw names and joint family birthplaces]
  N --> B[Build base facts and background]
  B --> C[Draw eligible components and modeled dependencies]
  C --> P[Persist full statistical population]
  P --> A[Full-population aggregates and name/ID search]
  P --> Q[Choose and record 100 biography IDs]
  Q --> E[Optional plausibility gate and documented edits]
  E --> W[Establish work and life material]
  W --> T[Write eleven Swedish fields]
  T --> V[Validate, review and export]
  A --> R[Interactive HTML report]
  V --> R
```

This diagram states the revised delivery order. The early name/family-birthplace
stage is now integrated in `sample_rich` and `rich_generate` through the explicit
`family-birthplaces` mode. Export reconstructs and validates the same frozen
model and identity receipt. The population store and reader interface are
implemented. The complete base and supplementary draw contains 10,000,000
unique records. The current assigned-field projection exposes 235 catalog entries
(four identifiers and 231 statistical properties); 60 never-assigned entries
were removed without redrawing any record. See [field cleanup](FIELD_CLEANUP_V4.md).
All five [population validation gates](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/population-acceptance.json)
passed, including 100 exact frozen replays. Independent canonical API
verification also passed. All 100 Kimi portraits are now fully read, accepted
and attached without changing their statistical assignments. The
[live acceptance register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_STATUS.md) records current progress.

## Statistical construction before any model call

The base sampler uses isolated random streams keyed by seed, person index, and
module. A person ID is derived deterministically from the seed and index. Later
biography generation does not redraw the base population. A repeatable draw is
an implementation property; it does not demonstrate that every modeled joint
relationship is empirically correct.

| Stage | Implemented behavior and interpretation |
| --- | --- |
| Demographic context | Draw county, end-of-year age, registered sex, and legal marital status from the joint SCB table. `100` denotes 100 or older. |
| Municipality | Draw within county. Independence from age, sex, and marital status inside the county is an explicit approximation. |
| Names and background | The canonical candidate selects the early `family-birthplaces` mode: names and the person's/mother's/father's birth countries are drawn together before background-dependent consumers. Existing independent, dependent, and evidence modes remain versioned alternatives for historical compatibility. |
| Education and employee-register inclusion | Use source-conditioned distributions with their reference years and scope. Non-inclusion is not sufficient evidence for unemployment, retirement, or another specific activity. |
| Occupation and industry | Draw within available source conditions; retain unknown values where the source does not establish them. |
| Base health observation | Retain the observation's eligible population, wording, threshold, and time frame. A negative response is not a lifetime absence of illness. |
| Eligible components | Draw from the component registry, preserving source IDs, assignment origin, unavailable states, and assumptions. |
| Dependencies and extensions | Apply the enabled resource, health, household, assets, family/history, crime-history, housing, child, personality, and migration mechanisms described below. |

The prepared sampler in `rich_sampling.py` loads and owns reusable source models;
`rich_pipeline.py` retains a compatibility entrypoint and orchestrates model
stages. The current rich-sampling order after the base record is: eligible components;
optional religious-attendance replacement; resource coupling; health and
victimization; household and migration; household assets; family/religion
history; cumulative conviction history; housing tenure; eligible child-health
and child-family extensions; name replacement for the existing late-name modes;
personality/aspect/history conditioning; constraints; and optional persisted
joint state. This order matters because downstream receipts bind the finalized
base and earlier assignments.

Several modules are optional and recipe-dependent. Adult personality scores do
not apply to children under 16; the implemented older-age personality proxy is
labeled. Child-health observations have bounded source-age eligibility. Family,
religion, crime, and migration extensions include modeled transports or
dependencies. These distinctions belong in the property dictionary and the
report's source explanation, not only in developer comments.


## Auditable narrative correction after generation

The original generation archive remains immutable. Full editorial readings can
identify a spelling error, a lost relationship, or an unsupported expansion of
a fixed household fact even after structural validation passes. The
[review register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/biography-review.json) records the exact
person, source-profile hash, field, quotation, evidence, and proposed correction.
These are Codex editorial readings; they are not described as human review.

The separate [narrative correction layer](../src/biography_polish.py) sends only
confirmed, precisely located corrections to the same declared Kimi K3.1 model.
It uses the durable stage request guard, one HTTP attempt per invocation, a
16,384-token completion allowance and low reasoning. Validation permits only
the exact reviewed before/after replacements in named narrative fields. All
other characters, all demographic/component values, and the original life
ledger remain unchanged. The output is stored under `reviewed-biographies`,
with its original-profile, finding, request, response and revised-profile
hashes. It never replaces a sampled person or overwrites original profiles.

A successful correction response is still pending editorial acceptance. A
separate complete reading must confirm the resolved findings and fixed facts
before delivery can select the derived text. Delivery identifies original
versus revised text per person and exposes the additional public request/final
answer trace. Provider-internal reasoning remains outside that public trace.
Any defect retained in the immutable life ledger is recorded explicitly;
correcting the final portrait does not retroactively claim the original ledger
was clean.

A newly discovered issue after that reading becomes an explicit follow-up
layer. Its input is the exact prior derived profile, and its own request,
findings, result and complete acceptance reading are stored beneath that
person's `followups` directory. Earlier inputs and receipts remain immutable.
Delivery verifies every link and requires the union of resolved finding IDs
to match the review register; accepting one layer cannot hide an unresolved
later finding.

The complete 100-person showcase now has full original and delivered-text Codex
readings. Its [review register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/biography-review.json)
contains 355 resolved findings (64 major, 291 minor): 97 portraits use revised
text, three remain unchanged, and 109 correction layers have separate complete
acceptance readings. The exact join to the 10M population preserves every fixed
statistical value. The [release notes](RELEASE_NOTES_V4.md) record final hashes
and actual inference use. This editorial audit does not certify every preserved
life-ledger field or calibrate the statistical model against real people.

The [34-person](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/biography-checkpoint-34.json) and
[55-person](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/biography-checkpoint-55.json) checkpoints remain
immutable earlier evidence; their partial scopes are not rewritten as full-cohort
results. [Current acceptance](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_STATUS.md) distinguishes delivered
content from final browser, operational and production-runtime verification.

## What changed in names and family birthplaces

The [new mechanism](NAME_FAMILY_BIRTHPLACES.md) replaces a causal-looking sequence
of independently chosen names and later origin assignments with a declared joint
statistical model. It is designed to produce coherent synthetic combinations
while preserving the chosen name distribution and reconciled population
margins. It is **not an empirically calibrated predictor of a real person's
birthplace from their name**.

1. **Freeze inputs.** Load and hash SCB tables and retrieval receipts, historical
   name inputs, clustering artifacts, dictionary associations, policy, and code.
2. **Preserve the names-only distribution.** Use the established name-pair model
   without a country prior. Preserve every eligible first-name and surname
   probability. The former 80% country-family tilt is not applied here.
3. **Represent uncertainty.** Each name component can have several overlapping
   features, provisional associations, cluster projections, dictionary evidence,
   and unresolved mass. Original spellings and component roles are preserved.
4. **Build family states.** Combine background, own-birth-country, and
   parental-country margins. For different-country parental pairs, fit the
   maternal and paternal margins separately with no known-country diagonal.
   Merge states that are indistinguishable because countries are unresolved.
5. **Balance the coupling.** Apply positive compatibility weights, then iterative
   proportional fitting (IPF), which repeatedly rescales the table to retain its
   target margins. This can change raw name-based conditional probabilities
   substantially; the audit records that difference.
6. **Draw the whole state.** Sample the person's and both parents' birth-country
   state together. Save probability, demographic prior, alternatives, seed,
   uniform draw, and source/model hashes. An explicit known birthplace
   conditions the distribution.
7. **Use it once.** The opt-in `PopulationSampler.sample_one(...,
   identity_sampler=model)` adapter applies this after demographic context and
   before background-dependent consumers. `HouseholdSampler` reuses the result
   instead of drawing another birth country.

This adapter is now exposed by the rich CLI and the prepared population sampler.
The former standalone-only boundary remains visible in the historical report's
receipts; those receipts are not rewritten to claim the later integration.

For names with both components unresolved, the country distribution is exactly
the demographic prior. Shared names and conflicting associations retain
alternatives. A cross-tradition name pair does not establish marriage, adoption,
ancestry, a name change, or a mixed-parent household. A documented spelling link
can share features without adding the spelling to the generation vocabulary.

The model's source and assumption boundaries are material:

- SCB's perturbed cells do not add exactly. Reconciliation prioritizes
  county/age/sex background proportions, normalizes reporting to the published
  total, and retains within-category parental-country proportions. Every
  adjustment is recorded; unperturbed register values are not recovered.
- Parents of foreign-born people remain `unresolved_no_parent_joint`. SCB's
  recorded unknown-country code `ÖOF` is a different state. Mother/father source
  columns do not establish current caregivers or biological/adoptive precedence.
- All-age national parental-country mixtures are transported to demographic
  contexts. County affects background; own foreign country uses national
  five-year age/sex counts. Fine-grained parental cohort calibration is absent.
- One positive base demographic context has no background-table mass: Gotland,
  registered men aged 100+. It uses the national same-age/sex background as an
  explicit modeled transport. The receipt retains zero raw county mass,
  requested county, and effective national context. A sweep of all 4,242
  positive county/age/sex contexts checks this boundary; it is not evidence that
  the national proxy describes that county subgroup exactly.
- Name-strength, dictionary shares, and compatibility gains are design choices.
  Strength scenarios 0, 0.25, 0.5, and 1.0 are sensitivity comparisons, not
  independently fitted Swedish outcome models.
- The reused 24-cluster model has no independent birthplace outcome evidence
  establishing its superiority over 96 clusters. Naming dictionary labels are
  not used as birthplace ground truth.

The saved [89-test record](EVIDENCE.md#historical-reports "Archived original: reports/name-family-birthplaces-2026-12-01/tests.json")
and [100,000-draw verification](EVIDENCE.md#historical-reports "Archived original: reports/name-family-birthplaces-2026-12-01/verification.json")
cover numerical and behavioral contracts. The latter draws actual name pairs
and country states across all 202 age/registered-sex contexts, with county
marginalized. It records maximum analytical population-margin error of about
`7.8e-15` and checks Monte Carlo deviations against its declared tolerance.
Independent conditional calibration and full-rich activation are explicitly
false in that historical verification. Those receipts do not substitute for
rerunning checks after integration changes.

## From statistical record to biography

The canonical v4 generation configuration disables the plausibility classifier
and component editor so the biographies retain the exact sampled population
values. It uses the full writer brief, preserving statistical context. Other
supported development recipes retain the optional editor described below.

The rich pipeline keeps the original draw, selected post-editor components,
fictional life material, and finished prose separately. The optional editor can
change selected components; such changes are model judgments and can change
population frequencies. They must be reported as a second view, rather than
overwrite the full-population statistical baseline.

| Order | Operation | Preserved evidence |
| --- | --- | --- |
| 1 | Freeze run configuration, sources, sample, code, and work inputs. | Manifest, registry, hashes, sampled records. |
| 2 | If editing is enabled, classify plausibility once. Only score 1 permits the component editor. | Exact classifier request/response; explicit skipped-editor route for scores 2–5. |
| 3 | Apply allowed edits and optional joint-state reconditioning. A conflict with fixed base facts stops that person. | Original/selected assignments, proposal, conflict or reconditioning receipt. |
| 4 | Select narrative anchors and project source meanings. | Candidate list, selection probabilities and draws, source scope, silent constraints. |
| 5 | If enabled and eligible, interpret sampled personality aspects into prose material. | Scores-only interpretation request and response. |
| 6 | If configured before life construction, establish a work profile from the original catalogue. | Task IDs, work meaning, normalized time shares, request receipts. |
| 7 | Construct life material: household, family accounting, timeline, significant attributes, and concrete details. | Exact input, raw response, validation errors, deterministic normalizations. |
| 8 | Optionally audit life material, then select passages and an opening. | Diagnostic review plus independent narrative selection records. |
| 9 | Build and budget the writer input; write eleven fields and two lists. | Exact system/user messages, writer contract, dispatch and response receipts. |
| 10 | Validate output, map Swedish keys, assemble profile, optionally review, and export. | Complete profile, original prose, lineage checks, acceptance issues. |

Work-task descriptions and time shares are modeled material, even when the
catalogue is grounded in official occupation descriptions. The retained v3
catalogue contains 4,348 tasks in 428 occupation groups. A task ID match checks
catalogue membership; it does not prove that a particular worker performs it or
that the time allocation reflects a measured distribution.

Life validation checks structure, references, family arithmetic, chronology,
and explicit origin-label conflicts. It does not validate every causal claim,
the meaning of every event, or natural Swedish. When metadata normalization is
enabled, the original model response remains intact and the exact transformation
is replayable. Invalid or interrupted people remain failures, not silently
replaced sample members.

The active validator now rejects circular detail references before passage
selection, so a future response such as `d03 → d05 → d03` receives ordinary
life-stage validation feedback and can use the existing bounded retry loop.
Valid chains and shared supporting details remain allowed. The
[scoped verification](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/life-cycle-validation-tests.json)
covers seven new cases and 108 related existing cases, including an offline
retry that preserves the rejected response. This change is prospective: all
108 files in the release's frozen generation runtime remain unchanged.
Anton's saved response is preserved. Its cyclic result was initially excluded
from offline promotion, then one explicitly authorized edge was removed through
a separate recorded repair. Frozen export validation, canonical promotion and
full editorial acceptance followed. That historical repair does not alter the
frozen runtime or replace the historical full regression result.

## Inspecting prompts and model use

The authoritative prompt is the saved request for the particular run, including
its model identifier, endpoint, role order, generation parameters, and input
hash. The source code explains construction; it must not be used to replace a
historical request with a current prompt.

| Stage | Prompt construction | Input and output |
| --- | --- | --- |
| Plausibility | [`rich_believability.py`](../src/rich_believability.py) | Sampled base and components → one bounded rating. |
| Conditional editor | `editor_system` / `editor_payload` in [`rich_pipeline.py`](../src/rich_pipeline.py) | Allowed/fixed values → explicit component edits or retained unusual combinations. |
| Personality interpretation | [`rich_temperament.py`](../src/rich_temperament.py) or [`rich_temperament_aspects.py`](../src/rich_temperament_aspects.py) | Sampled scores → fictional interpretation, not a new measured personality. |
| Work | [`rich_work.py`](../src/rich_work.py) | Fixed context and catalogue tasks → modeled job/work details. |
| Life | `life_system` in [`rich_pipeline.py`](../src/rich_pipeline.py) | Facts, priorities, optional work/material/context → life JSON. |
| Swedish guide writer | [`rich_styleguide.py`](../src/rich_styleguide.py) | Fixed circumstances, editable details, priorities, statistical bounds → eleven texts and lists. |
| Reviews | [`rich_assessment.py`](../src/rich_assessment.py) | Located source/material/prose evidence → diagnostic judgments. |

The preferred `swedish-guide-v1` system prompt is frozen by SHA-256
`14b5407150c870be2730ecad7b686dda39e292abe7227de21263bd43d7e6e16b`.
Its nominal style contract documents temperature 0.7 and an 8,192-token output
allowance; the saved dispatch records any model-specific override. The
ordinary CLI defaults to the legacy writer; a run
must explicitly select its intended style. Keeping a preferred style prompt
does not imply that changing model providers preserves its quality.

Eva's frozen example has five executed Gemma stages: plausibility (temperature
0, 32 output tokens maximum), temperament (0.7, 420), work (0.7, 3,000), life
(0.7, 8,192), and prose (0.7, 8,192). The conditional editor and both optional
reviews were skipped. These are historical settings, not the new Kimi execution
record. Provider discovery has verified `nvidia/moonshotai/kimi-k3.1-pro` on the
NVIDIA endpoint. The explicit [Kimi policy](../src/rich_model_policy.py) uses low
reasoning effort, an 8,192-token completion floor for short stages, and a
16,384-token floor for life/prose stages. These allowances accommodate model
reasoning and do not increase the intended biography length. See the
[provider API reference](https://build.nvidia.com/moonshotai/kimi-k3_1-pro/apireference).
The attached 100-person delivery verifies the requested model. Its [usage ledger](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/inference-usage.json)
records 605 durable invocations: 457 responses, 144 explicit 429 rejections and
four HTTP500 outcomes with unknown usage. Successful responses report 10,089,590
tokens (8,669,575 prompt; 1,420,015 completion), with no missing usage on those
responses. Unknown error usage is not zero; availability alone would not have
established these execution results.

Exact historical prompts and responses can be inspected through the
[historical pipeline report](EVIDENCE.md#historical-reports "Archived original: reports/pipeline-anatomy-2026-11-30/report.html"),
including the saved [prose request](EVIDENCE.md#historical-reports "Archived original: reports/pipeline-anatomy-2026-11-30/exact-requests/prose/request.json")
and [final response](EVIDENCE.md#historical-reports "Archived original: reports/pipeline-anatomy-2026-11-30/exact-requests/prose/raw-response.txt").
New runs retain per-person stage files under `stages/<person-id>/`. Context-budget
blocks occur before dispatch. A started request without a saved response remains
an uncertain terminal dispatch; an automatic retry must not conceal that state.

## A complete Kimi example: Ella Marklund

Ella is a fictional 28-year-old in Karlskrona, fixed population index `942060`
and ID `1d2a24d492d52ebfba986dba3a8c430a`. She belongs to the accepted
55-person checkpoint. Her [complete public trace](EVIDENCE.md#historical-reports "Archived original: reports/release-v4/worked-example-ella.json")
contains the exact requests, final answers, accepted results, validation and
hashes, followed by both correction layers and the accepted eleven texts and
two lists. This is one completed witness, not full-cohort or population acceptance.

| Step | Exact request and resulting material | Recorded validation |
| --- | --- | --- |
| Temperament | Ten sampled personality-aspect scores become a short Swedish interpretation. | Attempt 1 accepted; 8,192-token allowance. |
| Work | Fixed context, occupation definition and catalogue tasks become a company-sales role at a conference hotel, with seven tasks and tools. | Attempt 1 accepted; 8,192-token allowance. The work record is modeled, not an observed job. |
| Life | Fixed assignments, narrative priorities, temperament and established work become household, timeline, attributes and 30 concrete life details. | Attempt 1 accepted; 16,384-token allowance; no validation errors or normalizations recorded. |
| Prose | The full brief separates established circumstances, editable story material, priorities and statistical bounds. Kimi returns eleven fields and two lists. | Attempt 1 accepted; 16,384-token actual allowance. The nominal writer-contract field still says 8,192; the request receipt governs this dispatch. |
| Correction 1 | The located duplicate “med med” becomes “med” in the cultural-background field. | Exact patch validated; all final fields and fixed facts separately read and accepted. |
| Correction 2 | A later reading finds “redar ut”; the explicit follow-up changes it to “reder ut” in the culinary field. | A second exact patch and complete acceptance reading; the first layer remains immutable. |

These are **six recorded model responses**: four original stages and two
editorial corrections, all from `nvidia/moonshotai/kimi-k3.1-pro`, with low
reasoning effort. Original stages use temperature 0.7; corrections use
temperature 0 and a 16,384-token allowance. Structural acceptance did not catch
the two language errors, which explains the separate editorial gate.

Local selection makes no additional model call. The saved plan selects 30 of
129 anchor candidates and 53 of 61 passage candidates; passage candidates
include derived bridge material. A seeded hash chooses detail `d14` from four
explicit opening candidates for the cultural-background field. Its fictional
gouache-painting scene appears in the accepted field's opening. That is a located
retention observation; the selection counts alone do not measure text coverage
or population prevalence. All fixed constraints remain in the full writer brief.

The trace verifies Ella's original base and assignments against the fixed sample,
binds 30 source files by hash, and verifies both accepted correction layers.
Every non-narrative field remains unchanged. Its final-profile hash begins
`d7af8673273f617a`; the full hash and final text are in the trace. The original
life ledger's fictional reconciliation of relationship responses from different
source years remains explicitly disclosed. Provider-internal reasoning and raw
response envelopes are excluded from this public view.

## Probability, attention, and actual text coverage

These quantities answer different questions and must have different labels in
the report:

| Quantity | Meaning | What it does not establish |
| --- | --- | --- |
| Source rate | A published measurement for its defined population and period. | A personal fact or a current rate outside that scope. |
| Model draw probability | Probability under the implemented conditional sampler. | Independent empirical calibration of every joint relationship. |
| Realized full-population rate | Count among the actual statistical records divided by the stated denominator. | The rate at which biographies mention the property. |
| Name-feature/influence weight | A compatibility or uncertainty setting used in coupling. | A calibrated probability of ethnicity, identity, or birthplace. |
| Narrative inclusion probability | Chance an available fact or passage becomes a writing priority. | A population prevalence or guaranteed prose retention. |
| Achieved mention or retention | What a located reading of the final biography actually finds. | A fact inferred from selection metadata alone. |

Source rates can be reconciled, transported or conditioned before becoming
sampling probabilities. The expected count therefore belongs to the declared
executable model and its context mixture, while the realized count belongs to
the saved draw. Finite-draw agreement is checked by the separate
[population acceptance gates](POPULATION_ACCEPTANCE_V4.md); it does not turn a
modeled cross-tab into an observed Swedish joint distribution.

The current salience policy uses an ordinary anchor probability of 0.40 and a
reviewed rarity increment `0.55 * exp(-(p / 0.16)^2)`, with salience floors,
bounded jitter, and a 0.96 cap. Unknown prevalence receives no rarity bonus.
Explicit absences remain silent constraints. Passage probabilities are 0.90
for central, 0.62 for supporting, and 0.20 for incidental material before
other policy rules. These are editorial policy values. Every unmentioned
property still belongs to the structured record.

For the biography sample, the report should distinguish original assignments,
editor changes, selected priorities, life material, and actual final mentions.
Observed mentions need a reproducible extraction or located review, with
uncertain cases retained. A selection receipt alone cannot establish that the
writer preserved an attribute accurately.

## Public fields and preserved meaning

The writer interface maps the following Swedish labels to existing v3-compatible
columns without rewriting the prose:

| Swedish label | Public field |
| --- | --- |
| Porträtt | `persona` |
| Bakgrund och sammanhang | `cultural_background` |
| Arbetsliv och vardag | `professional_persona` |
| Kunskaper och färdigheter | `skills_and_expertise` |
| Intressen | `hobbies_and_interests` |
| Planer och ambitioner | `career_goals_and_ambitions` |
| Rörelse och idrott | `sports_persona` |
| Konst och kultur | `arts_persona` |
| Resor och utflykter | `travel_persona` |
| Mat och måltider | `culinary_persona` |
| Hälsa och omsorg | `healthcare_persona` |

The lists map to `skills_and_expertise_list` and `hobbies_and_interests_list`.
All eleven texts must pass the interface's minimum shape requirement and both
lists must contain nonempty strings. That is a format check, not a richness or
quality score.

Registered sex, identity, pronouns, legal marital status, self-described
relationships, household composition, and lifetime parenthood have distinct
meanings. Unknown clinical conditions remain unknown. A household's resident
child count is not converted into lifetime children. Open-ended ages do not
receive invented exact birth years. These boundaries apply equally to tables,
biographies, search results, and charts.

## The interactive population report

The full-population view should expose every released structured property in a
searchable dictionary with a definition, source/model origin, eligibility,
reference year, unavailable states, and denominator. Charts should state whether
they show the full population or a filtered subset. Unknown and not-applicable
values remain visible; switching denominator must be explicit.

Readers need linked distributions and cross-tabs, filters, reset, readable
chart alternatives, responsive layouts, and drill-down into synthetic people.
Name and ID lookup must query all ten million records, return duplicate-name
matches, and preserve the original spelling. Lookup represents fictional
records; it is not a search for actual residents. The 100-person gallery must
offer all eleven biography fields, both lists, the matching structured record,
source/assumption explanations, and generation status.

A ten-million-row browser download is unnecessary. The implemented local store
uses compact Parquet shards, a DuckDB property-query view, and a SQLite identity
index. The initial prototype exposed 271 property descriptors; the final schema
comes from the canonical build's property dictionary, including added scalar
leaves. Base properties, component values, availability, and assignment origins
remain queryable. Shared frozen inputs and isolated per-index random streams
support replay of full receipts without duplicating every source-heavy receipt
in every compact row. Context-sorted execution inside a shard changes execution
order, not person indices or their random streams.

A [supplemental projection](../src/population_supplement.py) also exposes the
foundational outcomes that previously lived only inside source receipts: the
selected FHM health indicator and response, education/register codes, and
employee-register inclusion. It preserves the original shards and values and
replays only their original independent base streams. Source unknown codes
(`US`, `0002`, `00`), a false employee-register response, and an unavailable
assignment remain different states. One selected health observation does not
establish answers for every other condition. The store advertises completed
projection availability through `foundation_outcomes_complete`; this mechanism
alone is not evidence that the ten-million-row expansion has finished.

An [exact fit cache](../src/population_fit_cache.py) accelerates this frozen
recipe by computing its original family-fit arrays once for all 4,242 supported
county × age × registered-sex contexts, then mapping the same arrays read-only
in workers. This is an execution change: it does not change model/source hashes,
random streams, values or sample IDs. Cache digests and execution receipts are
preserved alongside the population. Exact full-receipt and compact-projection
parity was checked for the fixed 100 sample indices. The completed population
validation additionally rebuilt all 100 selected records with frozen code and
inputs, with no projected value, availability, origin or identifier mismatch.

The [HTML atlas](../report_v4/index.html) supplies the reader interface, including
all-property selection, filters, cross-tabs, full-store search, record inspection,
and biography/trace views. Numeric histograms aggregate all matching records;
bounded high-cardinality tables and cross-tabs declare truncation. Structured
objects expose their scalar children. The [operating and UX contract](REPORT_UX.md)
describes the API, offline behavior, and verification. All 100 accepted biographies
and their public traces are attached. The original
[28-check fixture](EVIDENCE.md#historical-reports "Archived original: reports/release-v4/ui-fixture/checks.json") and later 28-check
10M development run remain historical evidence; the latter had no exported
biographies and four labelled inline fixtures. Final delivered-source browser
and public-content verification are tracked in the [acceptance register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_STATUS.md).

The independent [canonical API run](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/population-api-acceptance.json)
passed 146 assertions across 58 HTTP requests on the complete ten-million-record
store after the reader-link update. It checks queries against an independent
database oracle; the [UX contract](REPORT_UX.md) records the measured latency
and its limits. The earlier [2,000-record fixture](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/population-api-fixture-acceptance.json)
remains historical evidence. The 100 biographies have a separate complete
editorial acceptance; API success is not a substitute for that reading.

## Verification, limitations and acceptance

The historical finding categories remain the review agenda: joint population
relationships; reassuring or idealizing interpretation; changed statistical
meaning; stock causes/life stories; attention and repetition; family continuity;
narrow realization of activities; weak personality transmission; Swedish errors;
age/health/competence overreach; work and measurement language; and insufficient
evidence of individuality.

The [per-finding register](HISTORICAL_FINDINGS_V4.md) maps all 75 historical
observations to specific current evidence and remaining questions. Its frozen
assessment records the then-current 13-person review; the later cohort review
and release acceptance have their own dated evidence. It does not treat the new
100-person cohort as a retest of the original twenty people.

The final immutable code snapshot passed **1,154 actual test cases**, including
21 historical cases exercised through four wrappers: 1,137 outer cases, with
no failures, errors or skips. The [coverage receipt](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/final-snapshot-test-suite-coverage.json)
binds that result to source manifest `ec1126f4f092560a0a9e9960f98193e345d74924bbea940cfccaa6684a616352`.
It separately binds subsequent source changes to focused tests or documented
manual and fixture checks. Overlapping runs are not added together, and later
edits require their own evidence. The snapshot result does not establish
browser behavior, content quality or final release acceptance.

Complete readings also expose limits that prose correction cannot repair.
A [bounded audit of 53 completed originals](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/own-child-flag-audit.json)
found five adult relatives incorrectly marked as the focal child's own children
in two life ledgers, while their prose correctly identifies them as parents or
an aunt. These are generated ledger flags, not ten-million population values.
The count validator skips an absent own-child component and does not check the
meaning of those relationship labels; a passing validation result is therefore
insufficient evidence of semantic correctness. The later full review also found
Robin’s partner/son own-child markers reversed and an unresolved current-work
contract. His final prose preserves the correct one-son family and registered
occupation while removing unsupported employer/duty details. These later
findings are in the full review register, outside the bounded 53-person audit.

A separate [55-original grouped-health audit](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/grouped-child-health-scope-audit.json)
found two assigned child-health endpoints whose prose chose one exact response
from a two-response group. The source establishes only the group. One issue
was discovered after an earlier accepted revision and received an explicit
follow-up layer with its own complete acceptance reading. Both grouped-health
corrections are resolved in the 55-person checkpoint. The historical
34-person checkpoint remains a record of its bounded review, not evidence
that no later finding can emerge.

A [fixed-100 activity audit](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/fixed100-activity-overlap-audit.json)
checks five declared comparisons across all 100 sampled statistical records.
Each comparison has
81 assigned adult pairs and 19 unavailable under-16 pairs; unavailable is not a
negative answer. There are 28 pair warnings across 27 distinct people:

| Comparison | Flagged people | Interpretation |
| --- | --- | --- |
| First-May demonstration yes, general demonstration no | 4 | Direct semantic subset tension in a shared persona window; source surveys differ in year. |
| Swedish-film frequency above general-film frequency | 0 | All 81 assigned pairs obey the sampler's explicit subset constraint. |
| Cinema frequency above general-film frequency | 4 | Overlapping source wording; the film item does not specify home viewing. |
| Nature-reserve visits above nature/outdoor frequency | 6 | Overlapping source wording; the broader item is not limited to hiking. |
| Reading to a child above general-book-reading frequency | 14 | The general item has no qualifier restricting it to reading for oneself; reading to a child includes any child. |

Both demonstration measures use a past-twelve-month window, but their source
years are 2024 and 2025. Source years are not assigned personal event dates:
this comparison identifies a synthetic common-window tension, not contradictory
empirical observations from the same year. The other overlaps likewise do not
establish contradictory survey microdata or justify inventing narrower scopes.

The reading items share the past-twelve-month question in SOM culture 2025,
Table 2, PDF page 7: “Läst någon bok” and “Läst bok för något barn”. The general
item does not specify self-only, silent or adult-book reading. Their separate
respondent bases (1,761 and 1,729) establish marginal distributions, not an
observed joint distribution. The 14 reading warnings add 13 distinct people
because one person already had a demonstration warning. The
[integration receipt](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/reading-overlap-integration-receipt.json)
verifies all 100 warning projections and unchanged inputs. The earlier
[four-comparison audit](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/fixed100-activity-overlap-audit-four-comparisons-historical.json)
is preserved byte-for-byte as historical evidence.

These are statistical-assignment warnings for final delivery, not new confirmed
narrative findings or estimates of prevalence across ten million people. The
full-population data preserves the frozen modeled relationships and their
limitations; narrative review does not redraw them. Historical checkpoint
hashes and original review registers remain unchanged. Accepting corrected
prose does not certify every ledger field or resolve every overlap between
separately drawn measures.

## Automatic Slurm production

The fixed 100 showcase used the frozen runtime and complete Codex editorial
readings. Future 100,000+ campaigns use the [automatic runner](RUNNING_ON_SLURM.md):
freeze source/configuration and selected indices once, partition them
deterministically, and run bounded per-person stages without a Codex session or
per-person approval. Automatic life-stage validation catches cycles before prose;
quality assessment may request one prose-only correction and a second assessment.
All fixed statistical and life inputs stay unchanged by that prose repair.

Durable requests and stage receipts make restart idempotent. Explicit rejected
requests have bounded retry; uncertain provider outcomes remain quarantined.
Signal draining stops new admission and new stage requests, and the Slurm wrapper
supports bounded requeue. Request/token/worker/array limits are explicit. The
collector retains accepted, quarantined and pending IDs separately, with hashes;
terminal completeness is distinct from everyone being machine-accepted.

Machine review can miss semantic defects and does not inherit the showcase's
editorial assurance. The [260-case offline runtime receipt](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/automatic-production-runtime-tests.json)
binds client, campaign, quality, assessment and export checks with provider doubles
and fixtures. R11 also binds partition, restart, repair, failure and scheduler-wrapper
verification. Real cluster locking, endpoint access and
throughput remain a deployment-pilot boundary; no 100k inference execution is
claimed. The supported production output is campaign collection rather than
the legacy strict exporter's separate model-review/life-audit contract.

Completion requires separate evidence for:

1. **Code and contract fidelity:** supported commands, imports, deterministic
   replay, no duplicate country draw, intact historical evidence, and exact
   export preservation.
2. **Population construction:** exactly ten million unique IDs, all released
   properties present, declared missingness, source/expected/observed comparisons,
   and audited sampled relationships. Monte Carlo agreement is not independent
   calibration.
3. **Biography execution:** exactly 100 preselected IDs joined to that population,
   the verified requested model, authentic requests/responses, complete fields
   and lists, visible failures/retries, and no replacement of inconvenient cases.
4. **Content review:** source meaning, family chronology, work continuity, age
   appropriateness, natural Swedish, richness, diversity, and unsupported claims.
   Automated screens and model scores are supporting evidence.
5. **Report behavior:** full-population filters and aggregates, name/ID search,
   duplicate names, missing values, 100 complete biographies, desktop/mobile
   layout, keyboard access, and measured query behavior on the complete dataset.
6. **Release reviewability:** a verified v3 baseline, logical change groups,
   removed/retained implementation rationale, clean current documentation, and
   a final run/acceptance manifest.
7. **Automatic production:** deterministic 100k-scale partitioning, durable
   checkpoints, bounded validation/quality repair, isolated terminal failures,
   request/token/concurrency controls and restart/requeue verification without
   per-person editorial supervision.

Population and 100-biography delivery are complete. Source-bound report,
operations and R11 acceptance are recorded in the [current register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_STATUS.md);
this document does not claim publication or a real Slurm deployment.
