# Swedish Personas v4 release notes

**Local delivery · 1 December 2026 · evidence-bound release acceptance · not published**

v4 turns the development work since v3 into a maintainable pipeline and an
interactive population explorer. The local delivery contains **10,000,000
statistical persona records and 100 accepted Kimi K3.1 biographies**, joined by
fixed population IDs. Readers can explore the full statistical draw, search
names and IDs, inspect every returned person, and browse the biography sample
with its exact public generation and correction traces.

The campaign also adds an automatic runner for future 100,000+ biography runs
on Slurm. Its machine acceptance is distinct from the complete Codex editorial
audit of the 100-person showcase. The [acceptance register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_STATUS.md)
links source, browser, operations and production-runtime evidence;
local delivery does not imply publication or a completed Slurm inference run.

## Baseline and scope

The previous released code baseline is:

```text
52f3388b0eeee1bb0c420664d9e55b48bec1b870
v3: rewritten healthcare texts (vårdcentral 51% to 17%), site data rebuilt
```

The full hash and commit subject were verified locally. The [v3 dataset
card](https://github.com/aerugo/swedish-personas/blob/bd9dff83f6c4fbcd367f3a183c3314a2781dfb04/hub_v3/README.md) describes 100,000 people with eleven model-written
Swedish text fields, linked work profiles, and a 4,348-task catalogue covering
428 occupation groups. The baseline remains the comparison point for the major
diff; it is not replaced by an intermediate development experiment.

At campaign entry, many development modules, tests, research inputs, and reports
were untracked while some v3 files had local modifications. A plain
`git diff 52f3388` therefore omitted substantial development work. Release
inventory must include both tracked modifications and intended new files,
without accidentally adding generated environments or every experimental output.

## What changes from v3

| Area | Released v3 | v4 behavior and local delivery |
| --- | --- | --- |
| Population and prose | Text for 100,000 people. | Separate ten-million statistical population and 100-person text sample; keep denominators and text availability explicit. |
| Statistical evidence | Combined conditional tables, modeled health/personality, and documented approximations. | Per-assignment source scope, origin, receipt, unavailable state, and explicit modeled dependencies. |
| Names | Local and heritage-conditioned name distribution; many names swapped after text generation. | Establish identity before text. Existing dependent/evidence modes preserve name margins; the chosen experimental adapter now jointly samples names and family birthplaces early. |
| Family birthplace | Existing birthplace/background assignments and approximations. | Coherent joint person/mother/father country state, preserved demographic margins, explicit unresolved parents, and inspectable name uncertainty. |
| Biography construction | Direct model-written text with opening/leisure/healthcare prompts. | Separate component selection, optional plausibility editing, work, life material, narrative selection, and eleven-field writing. |
| Work | Original task catalogue and model-assigned work profile. | Reuse that catalogue; optionally establish work before life to improve continuity; preserve modeled status of tasks and time shares. |
| Provenance | Dataset/source documentation. | Frozen run inputs and code, exact requests and raw responses, dispatch records, validation, replay, and export lineage. |
| Quality control | Script checks and documented release metrics. | Explicit structure/meaning/quality/population gates; visible incomplete cohorts and review findings; no silent sample substitution. |
| Repository | Released scripts plus accumulated development experiments. | A clear supported workflow, structured modules, removal of verified-unused alternatives, and indexed historical evidence. |
| Reader experience | Existing public v3 site. | New local interactive report with full-population distributions, property explanations, cross-tabs, filters, indexed name/ID lookup, and 100 complete biographies. |

The [revised pipeline report](PIPELINE_REPORT_V4.md) explains the complete order,
source boundaries, prompt mapping, public fields, and acceptance criteria.

## Statistical and generation methodology

### Statistical records and source meaning

`grounded_population` and the rich component modules retain sampled facts,
source identifiers, measurement definitions, reference periods, assumptions,
and unknown states. Resource, household, health, family, history, housing,
personality, migration, and religious-practice mechanisms are separately
versioned or explicitly enabled. Published observations, transported estimates,
model priors, plausibility edits, and fiction must remain distinguishable.

Registered sex is not inferred gender. Employee-register non-inclusion is not a
specific activity status. Self-reported health and screening categories are not
clinical diagnoses. Resident children are not lifetime children. Those
distinctions are part of the output contract, including charts and search views.

### Name evidence and the new family-birthplace model

Name work now preserves original spelling, component roles, overlapping
associations, uncertainty, source coverage, and baseline fallback. Candidate
encoder predictions are inspectable but are not promoted to calibrated cultural
classifications. Coupling retains the declared name marginals and positive
support for eligible names.

The newest [family-birthplace model](NAME_FAMILY_BIRTHPLACES.md) draws names and
a joint family-country state before background-dependent consumers. It uses
SCB margins, positive compatibility scores, and iterative proportional fitting.
Fully unresolved names receive the demographic prior exactly. Foreign-born
people's parental countries remain unresolved where joint evidence is absent.
Reconciliation and sensitivity settings are recorded. The model is experimental
and lacks independent conditional calibration.

The campaign now integrates this early adapter into `sample_rich` and the rich
CLI's explicit `--name-model family-birthplaces` mode. Strict export reconstructs
the same frozen identity model and validates the recorded draw. The historical
standalone verification remains unchanged. One empty background-table context
(Gotland, registered men aged 100+) now receives an explicitly recorded national
same-age/sex transport, rather than a fabricated county distribution.

### Rich prose and narrative selection

The pipeline constructs structured life material before final writing. It
preserves fixed facts, editable everyday fiction, significant new model
attributes, and silent constraints separately. Work can be established before
life construction. The preferred Swedish guide v1 is frozen, while alternative
guides and brief experiments retain their development status.

Narrative-selection probabilities control attention, not prevalence or achieved
mentions. A rare property may receive more emphasis without being assigned to
more people. A selected priority may still be omitted or misrepresented in text;
that requires a located content review. Full-population charts use structured
draws, never biography mention frequency.

### Execution reliability and compatible export

Stage records bind requests, responses, models, parameters, inputs, and policy
versions. Context budgets can reject a request before dispatch. A started call
without a saved response remains visible as an uncertain outcome. Replay uses
an authentic identical request, not a merely similar biography.

The rich exporter preserves all eleven texts and both lists while mapping to
v3-compatible fields. It rejects missing, duplicate, foreign, or altered sample
IDs and requires the complete declared biography cohort even in development
mode. Export success establishes fidelity; it does not approve literary quality
or certify population relationships.

### Canonical execution and population storage

The statistical sampler is now prepared separately in `rich_sampling.py`, with
reusable source models and a compatibility entrypoint in `rich_pipeline.py`.
Bounded population shards use a compact value projection while retaining every
base property, component value, availability reason, and assignment origin.
The current property dictionary contains 235 entries, including scalar leaves
and four identifiers; 231 statistical properties have full-population summaries.
The assigned-field cleanup removes 60 never-assigned entries without changing
any retained value or biography. See [cleanup methodology](FIELD_CLEANUP_V4.md).
Frozen shared inputs and unchanged per-index random streams support receipt
replay. Parquet holds the population, DuckDB handles property queries, and a
SQLite identity index supports name/ID lookup.

The population schema additionally exposes original base-draw outcomes that
were formerly hidden in source receipts: selected health indicator/response,
unknown education/occupation/industry codes and employee-register inclusion.
The [supplemental projection](../src/population_supplement.py) preserves original
shards and draws. Unknown source codes, negative answers and unavailable
observations remain distinct; no unmeasured health or employment status is
inferred. Completion is advertised only when the expanded projection passes
its own checks.

The immutable replay tree remains authoritative while an exact fit cache maps
the original family model's arrays read-only across workers. All 4,242 supported
county × age × registered-sex contexts are computed once. Cache/source digests
and execution receipts make this acceleration auditable; it changes execution
cost without changing the model, random streams, sampled values or IDs. Full
receipts and compact projections match exactly at the 100 fixed cohort indices.

The canonical release disables the plausibility classifier/component editor
and uses the full writer brief, preserving the exact sampled values for the
100 biographies. NVIDIA service discovery confirmed
`nvidia/moonshotai/kimi-k3.1-pro`. Its versioned request policy specifies low
reasoning effort, an 8,192-token completion floor for short stages, and 16,384
for life/prose. These budgets accommodate reasoning without changing the
desired prose length. The [provider API reference](https://build.nvidia.com/moonshotai/kimi-k3_1-pro/apireference)
and per-run receipts distinguish provider behavior from writing requirements.

The completed statistical draw at `artifacts/releases/v4/population` has
10,000,000 unique records in 1,000 shards. The supplemental projection finished
at 04:56 UTC on 1 December 2026, bringing the then-current catalog to 295 entries and the
saved non-identifier distributions to 291. Every distribution totals 10M and
conserves assigned plus missing records. All five [population validation gates](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/population-acceptance.json)
passed, including 100 exact frozen replays with no mismatches. The independent
canonical API check also passed after the reader-link update. The complete 100
biographies are now attached with exact fixed-record joins; final report
verification is tracked in the [acceptance register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_STATUS.md).

The following realized counts come from the completed `population/summary.json`
(SHA256 `ebaf8791663590894235795084876e0d6e434c82aec1ac53dca5816905993fad`).
All percentages use the entire 10M draw, with no missing values in these fields.
They describe synthetic records rather than Swedish population estimates.

| Field / grouping | Count | Share of 10M |
| --- | --- | --- |
| Registered sex: Man | 5,027,578 | 50.27578% |
| Registered sex: Kvinna | 4,972,422 | 49.72422% |
| Age 0–15 | 1,768,978 | 17.68978% |
| Age 16–64 | 6,123,817 | 61.23817% |
| Age 65+ | 2,107,205 | 21.07205% |
| County: Stockholm | 2,343,472 | 23.43472% |
| County: Västra Götaland | 1,677,195 | 16.77195% |
| County: Skåne | 1,349,714 | 13.49714% |

Age bands are summed from `base.age`; stored age 100 is a lower bound for
100+, comprising 2,894 records. It cannot support an exact mean-age claim.
`base.sex` records registered sex, and `base.lan` supplies the three largest
county counts; neither field implies identity, ethnicity or individual history.

Context denominators differ. `base.education_level` supplies labels for
8,018,591 records; `component.grounded_education_code` additionally preserves
212,431 assigned `US` unknown codes. The employee-register field is assigned
to 6,642,874 records, and the selected FHM indicator to 8,231,022. Register
`false` does not mean unemployed; one selected health indicator does not measure
every condition. These summary calculations are not independent population
acceptance or completion of the hundred-person Kimi delivery. The 21 declared
source/model controls passed under a combined false-alarm bound of 0.021;
this checks implementation against the fixed probabilities and does not
certify unmeasured relationships or individual predictive accuracy.

## Refactor and documentation methodology

The major diff should be reviewed in logical groups:

1. **Baseline and inventory.** Pin the v3 commit; inventory all new and changed
   source, test, source-data, documentation, and generated-output paths.
2. **Structure without behavior changes.** Move/extract responsibilities with
   narrow import/entrypoint compatibility where needed. Verify supported
   commands and historical reconstruction before changing statistical behavior.
3. **Removal with evidence.** Identify unused modules and abandoned alternatives
   through callers, tests, CLI exposure, report builders, and frozen-run
   dependencies. Remove only material that is actually obsolete. A file used by
   a preserved experiment is not unused merely because production does not
   import it.
4. **Explicit statistical integration.** Activate the chosen early name/family
   path once, preserve unrelated demographic draws, and test dependencies,
   repeatability, missing states, and export reconstruction.
5. **Scale and reporting.** Persist the full draw in a compact indexed store;
   compute real full-population aggregates; select and freeze 100 biography IDs;
   add bounded query endpoints and the HTML reader interface.
6. **Model execution and quality.** Verify the requested Kimi model identifier,
   run complete biographies with receipts, inspect failures and content, and
   document actual parameters and resource usage.
7. **Release evidence.** Finalize change summary, command examples, data
   dictionary, limitations, acceptance manifest, and polished pipeline report.

Mechanical moves, behavior changes, and generated artifacts should be separately
identifiable in the diff and inventory. Frozen reports and evidence stay
reconstructible. Current documentation should lead with the supported workflow;
chronological experiment notes belong in an archive/index rather than a growing
front-page history. Source receipts and findings must not be deleted merely to
make the repository look smaller.

## Population and sampling methodology

The release manifest must record the statistical seed, size, sampler/recipe,
source/model hashes, schema, property dictionary, and all enabled mechanisms.
The full population must contain exactly 10,000,000 unique stable IDs.

The [canonical configuration](../config/release-v4.json) fixes population seed
`2026120101` and biography-sample seed `2026120102`. The population contract
selects one hundred global indices by simple random sampling without
replacement, independently of their values and before writing quality is
known. The saved sample and population-record hashes bind later generation to
those same people. No failed or inconvenient biography is replaced by another
person; any deliberate challenge cohort remains separate.

Aggregate the full persisted draw, then label each denominator: all matching
records, assigned records, or a declared eligible subset. These counts are not
extrapolated from the biography sample. Distinguish realized synthetic counts,
model expectations, published source counts, unknowns and not-applicable
states. Cross-tabs are synthetic model outputs unless separately supported by
joint empirical evidence. Any optional statistical editor in another recipe
must preserve its changes separately; the canonical candidate disables it.

Search must cover all persisted names/IDs and return all bounded matching
results, including duplicate names. A no-biography match should still expose
its structured record. Search/filter result counts and chart totals must agree
with independent queries over the complete store.

## Editorial correction provenance

All 100 original portraits and their delivered versions received complete Codex
readings of eleven text fields, both lists, life material, work and fixed facts.
The [review register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/biography-review.json) records 355
confirmed findings: 64 major and 291 minor. All are resolved. Ninety-seven
portraits use revised text, three were accepted unchanged, and 109 revision
layers passed separate complete acceptance readings. These are editorial
judgments by Codex, not human-review claims or a guarantee of flawless prose.

A separate Kimi narrative correction stage is implemented for exact reviewed
replacements. It preserves original biographies and life records, forbids
statistical edits and broader rewriting, and requires a distinct editorial
acceptance before the report can use a derived portrait. The public trace
identifies this additional stage and the exact delivered-text provenance.
This implements the requested polish without silently replacing people,
rerolling assignments, or presenting schema validation as content approval.
Issues discovered in a later complete reading use explicit follow-up layers,
each rooted in the previous verified profile with its own immutable request
and acceptance. Delivery verifies the complete chain and matches all resolved
finding IDs to the review register, including findings discovered after the
first correction batch was frozen.

The attached delivery binds the original profile aggregate
`bb5f8f8c42c8dd7d3e683aa460c74aa91cf84c61d68655ec92f74492d1b78fab`
and final aggregate
`eab9c0beb25b71327a616f78c5ddc399f82f1050a5cbffad3bb3fdf6669a23d5`.
The exact 100-person join is recorded in
`artifacts/releases/v4/biography-join-acceptance.json`; all statistical values
remain unchanged. Original life-ledger limitations are separately disclosed.
The earlier [34-person](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/biography-checkpoint-34.json) and
[55-person](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/biography-checkpoint-55.json) checkpoints retain
their original scope, hashes and review snapshots as historical evidence.

### Actual inference use

The [usage ledger](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/inference-usage.json) records 605 durable
invocations across original generation, recovery, one life-reference repair and
narrative correction: 457 responses, 144 explicit HTTP429 rejections and four
HTTP500 outcomes with unknown generation/usage. Recovered copies are not counted
again. Successful responses reported 8,669,575 prompt tokens and 1,420,015
completion tokens, totaling 10,089,590; none is missing usage. These are reported
successful-response totals, not a fabricated complete bill: the four unknown
error outcomes are not zero, and no monetary price is inferred.

Ninety-nine portraits completed the ordinary frozen path. Anton's cyclic detail
reference required one explicitly authorized edge removal, recorded separately
and verified through the frozen export path before full portrait acceptance.
The original response and 108-file runtime remain unchanged. Current active
production detects cycles within ordinary bounded validation instead.

## Compatibility and migration

- The eleven public text field names and two list field names remain compatible
  with v3 where rich export is used. New provenance and statistical fields need
  a published schema and explicit origin/unknown semantics.
- Existing v3 datasets and frozen experiments remain historical artifacts.
  Reusing their schema does not convert them to the new statistical method.
- A new recipe/model or changed sampling distribution needs a new manifest;
  historical receipts must not be silently reinterpreted under current rules.
- A compact full-population record and a rich biography record have different
  storage needs. The release must state which properties are persisted for all
  ten million people and which exist only after biography generation.
- No public website, dataset hub, or repository release is published merely by
  building the local candidate.

## Evidence available before this campaign

| Artifact | Recorded result | Limit |
| --- | --- | --- |
| [Pipeline anatomy summary](EVIDENCE.md#historical-reports "Archived original: reports/pipeline-anatomy-2026-11-30/build-summary.json") | 47 steps, 161 documents, 75 findings, 12 categories. | Frozen Eva/Gemma and 20-person development review. |
| [Anatomy verification](EVIDENCE.md#historical-reports "Archived original: reports/pipeline-anatomy-2026-11-30/verification.json") | 36 reconstruction checks passed, 202 frozen code/source hashes verified, no inference calls. | Lineage, prompt reconstruction, and export fidelity only. |
| [Name/family tests](EVIDENCE.md#historical-reports "Archived original: reports/name-family-birthplaces-2026-12-01/tests.json") | Saved run: 89 tests, no failures or errors. | Historical test receipt; rerun after changes. |
| [Name/family simulation](EVIDENCE.md#historical-reports "Archived original: reports/name-family-birthplaces-2026-12-01/verification.json") | 100,000 actual name-pair/state draws across 202 age/sex contexts; numerical/behavioral scope passed. | Independent calibration false; full-rich activation false in that receipt. |

These are inspected saved results. They are not new test executions by this
documentation pass and do not establish completion of the new delivery.

The [historical finding register](HISTORICAL_FINDINGS_V4.md) now carries all
75 original findings forward, with verified links, exact evidence, current
mechanisms and remaining acceptance questions. None is automatically marked
fixed. Its frozen assessment used the first 13 new portraits; later original
and derived-text reviews are separate cohort evidence.

## Code and working-note cleanup completed in this campaign

The [structure guide](CODE_STRUCTURE.md) and
[archive migration ledger](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/experiments/archive/migration.json) describe
19 inactive implementations moved out of `src`, 18 tests grouped with their
historical experiments, and 28 research drivers updated to explicit archive
imports. No active `src` module imports the archive. One exact manifest-hashed
version-0.3 selector remains solely for old continuous-life cases; repairing
that research driver's selector/request-representation drift does not change
the production path.

Historical plan/POR/goal documents, execution notes and their original indexes
are preserved unchanged in the versioned [evidence archives](EVIDENCE.md).
The maintained property index replaces the scattered working-note tree; the
original [cleanup audit](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/cleanup-audit.json) verifies 65 original-file
hashes against the campaign snapshot and audits 495 Python files for
syntax/import structure.

Release packaging now has separate public-delivery and acceptance commands:
`scripts/audit_public_delivery.py` inspects allowed static assets and the final
100-person delivery through the local server; `scripts/finalize_release.py`
binds completed R01–R11 evidence into an exact manifest and acceptance register,
refusing partial or stale inputs. The [finalization instructions](RELEASE_FINALIZATION.md)
cover the private credential comparison, control-receipt checks and preserved
historical audit. These commands do not themselves establish release completion.

The final immutable campaign snapshot passed **1,154 actual test cases**,
including 21 nested historical cases, with no failures, errors or skips.
The [coverage receipt](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/final-snapshot-test-suite-coverage.json)
records 1,137 outer cases (four are historical wrappers) and source manifest
`ec1126f4f092560a0a9e9960f98193e345d74924bbea940cfccaa6684a616352`.
The receipt also binds later Python changes to focused tests or bounded
fixture and manual checks. This covers recovery, delivery, cycle validation,
the explicit repair boundary, finalization and public-content inspection.
Overlapping runs are not summed. These results bind the recorded sources,
not arbitrary later edits. Passing implementation tests does not replace
biography reading or full-population acceptance.

Future runs now reject circular life-detail support inside `validate_life`,
before passage selection, allowing the ordinary bounded stage retry to handle
the error. A [separate scoped receipt](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/life-cycle-validation-tests.json)
records 115 passing checks: seven new cycle/valid-graph/retry cases and 108
related existing cases. These are not added to the 1,154-case historical suite
or overlapping campaign runs. The frozen 108-file release runtime and Anton's
saved cyclic response remain unchanged; his isolated repair and full editorial
acceptance have their own receipts. The [repair boundary](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/life-reference-repair-tests.json),
[finalizer](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/finalizer-focused-tests.json) and
[public scanner](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/public-trace-compatibility-71.json)
have their own source-bound verification. Those focused fixtures alone do not
establish final release acceptance.

The independent [canonical API verification](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/population-api-acceptance.json)
passed 146 assertions across 58 HTTP requests on all ten million records after the
reader-link update. The [UX contract](REPORT_UX.md) records measured request
latency and its sequential, local scope. The earlier [2,000-record API fixture](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/population-api-fixture-acceptance.json)
remains preserved. Final biography content is accepted separately; delivered
browser, public-content and operational checks bind the report itself.

## Automatic production beyond the showcase

The [Slurm runner](RUNNING_ON_SLURM.md) supports campaigns of 100,000 or more
selected indices without a Codex session, per-person approval or editorial queue.
Preparation freezes source/configuration and a sample without replacement;
sharding changes execution partitions, not identities. Per-person stages retain
requests, responses, validation feedback and durable checkpoints. Restart reuses
saved evidence rather than resetting budgets or resampling failures.

Current active life validation catches circular detail references before prose.
The automatic quality reviewer receives fixed facts, life material, work, eleven
texts and both lists; at most one prose-only correction is followed by a second
review. Unresolved validation/quality failures and uncertain transport outcomes
are quarantined while other IDs continue. Explicit 429 retries are bounded;
ambiguous timeouts or server outcomes are not automatically resent. Worker and
array caps, request/token limits, signal draining and requeue controls bound
resource use. This differs from the showcase's explicitly invoked recovery and
Codex-approved exact narrative patches.

The supported delivery is the streamed campaign collection:
`accepted.jsonl`, `quarantined.jsonl`, `pending.jsonl` and a hashed summary.
Machine acceptance is fallible; removing failed people changes the accepted
subset and can introduce selection bias. The legacy strict rich exporter has a
different assessment/life-audit contract and is not this collector's acceptance
path. The [260-case runtime verification](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/automatic-production-runtime-tests.json)
uses provider doubles and fixtures; separate finalizer/delivery checks are bound
in the coverage register. R11 verifies offline partition/restart/quality and
scheduler-wrapper behavior. No completed 100k inference run, real Slurm
submission or cluster-throughput measurement is claimed; site locking, endpoint
access and scheduler policy need a deployment pilot.

## Known limitations and bounded content audits

A [53-original audit](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/own-child-flag-audit.json) confirms five
adult relatives incorrectly flagged as the focal child's own children in Indra's
and Selina's life ledgers. Their readable portraits describe the relationships
correctly. The count check skips the absent own-child statistical component and
does not validate the relationship labels semantically, so the existing
validator did not reject these flags. They are generated life-ledger fields,
not assignments in the ten-million statistical population.

The later complete review also found Robin’s life ledger marking his adult
partner as his own child while excluding his son; the final portrait correctly
describes one son. His work stage returned `catalogue_role_mismatch` for the
fixed occupation/industry combination. Unsupported current preschool duties
and employer details were removed from delivered prose; the original life
record and unresolved work result remain visible. These later findings do not
change the scope or bytes of the earlier 53-person audit.

The [55-original grouped-health audit](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/grouped-child-health-scope-audit.json)
found two child-health descriptions that selected an exact response within an
assigned two-response group. Corrections preserve only the direction of the
self-assessment. Both are resolved in the 55-person checkpoint. One was found
after a previously accepted revision and passed through a new immutable
correction layer and separate complete reading; its earlier receipt and the
historical 34-person checkpoint remain unchanged. This demonstrates why a
review checkpoint is bounded evidence, not proof that no later issue exists.

A [bounded activity audit](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/fixed100-activity-overlap-audit.json)
checks five declared comparisons across the fixed 100 statistical records,
with 81 assigned adult pairs and 19 unavailable under-16 pairs per comparison.
There are 28 pair warnings across 27 distinct people: four
First-May/general-demonstration combinations, four cinema/general-film
combinations, six nature-reserve/outdoors combinations and 14
reading-to-child/general-book-reading combinations.
No Swedish-film/general-film pair violates its explicit subset constraint.
Both demonstration measures say past twelve months, but their source surveys
are from 2024 and 2025: this is a synthetic common-window tension, not a
contradiction established in same-year empirical observations. The film and
outdoors questions do not justify home-only or hiking-only interpretations.

The reading items share the past-twelve-month question in SOM culture 2025,
Table 2, PDF page 7. The broad “Läst någon bok” item has no self-only qualifier;
reading to a child can concern any child, not necessarily an own or resident
child. The two published rows have different respondent bases (1,761 and
1,729) and provide separate marginals, not joint microdata. The
[integration receipt](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/reading-overlap-integration-receipt.json)
verifies projection onto all 100 fixed IDs and unchanged inputs. The
[earlier four-comparison audit](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/fixed100-activity-overlap-audit-four-comparisons-historical.json)
remains byte-identical historical evidence.

These separately labelled statistical-assignment warnings add no confirmed
narrative findings and estimate no ten-million-population prevalence. The full
population preserves the frozen modeled relationships and their limitations;
no values are redrawn. Historical checkpoints and their hashes remain
unchanged. Narrative correction cannot certify erroneous ledger flags or
resolve every source overlap. Future schema/constraint work requires a separate
version rather than a silent change to this draw.

## Measured delivery and final verification

| Area | Recorded result and boundary |
| --- | --- |
| Code and reviewability | Reconstructable v3 comparison, archive/migration map and 1,154-case immutable snapshot; later changes have separate scoped evidence. Final inventory binds delivered sources. |
| Statistical population | 10M unique records, 235 current catalog entries, 231 distributions; all five population gates, 21 declared source/model controls and 100 exact frozen replays passed. |
| Population API | 146 assertions across 58 requests passed against the full store; sequential local latency and limits are in the [UX contract](REPORT_UX.md). |
| Kimi showcase | 100 fixed IDs generated, accepted and attached; 97 revised, three unchanged, 109 accepted layers and 355 resolved findings. Model and fixed-record equality verified. |
| Interactive report | Full population and 100 biographies/traces are attached. Final delivered-source browser, public-content and restart verification is tracked in the [acceptance register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_STATUS.md). |
| Automatic production | Deterministic campaign shards, bounded validation/model repair, durable restart and accepted/quarantined/pending collection; local offline acceptance is separate from a real cluster pilot. |
| Release packaging | R01–R11 acceptance uses exact source/evidence binding. A seal is written only after every gate passes. Final outputs are `reports/release-v4/release-manifest.json` and `reports/release-v4/acceptance-register.json`; publication is outside this campaign. |


### Assigned-field cleanup, 1 December 2026

Retired 60 globally empty properties: nine unused base aliases and 51 disabled, superseded or diagnostic component entries. Removed their producing definitions, default nulls, registry stubs and per-person diagnostic emissions. Source cells used by active combined measures remain evidence inputs. Invalid maintained definitions now fail registry construction instead of becoming empty output fields.

The current report uses a physically pruned Parquet projection with 235 catalog entries and 231 statistical distributions. All retained Arrow columns across 1,000 shards were read back and compared exactly against the original 10 million rows. Identities, conditional values, assignment origins, source-scope reasons and all 100 biography texts remain unchanged. The static report bundle and launcher use the same schema. The original population, frozen runtimes, source snapshots, requests and earlier release seal remain historical evidence; that seal is not a seal of this later source revision.

[Field cleanup and verification](FIELD_CLEANUP_V4.md) records the current methodology and acceptance separately from the prior sealed release.

## Evidence packaging and PR cleanup

Original publications, training inputs, experiments and generated research reports
now live in checksum-pinned release archives. See the [cleanup results](PR_CLEANUP.md)
for directory reductions, preservation guarantees and fresh-install verification.

## Current-only maintained tree

Earlier product generators, exporters, legacy websites/applications, release
jobs and their dedicated tests now reside in the verified `current-only-baseline-v1`
archive. The old post-life work adapter and legacy CLI hooks are removed.
Current work generation, export storage schemas and source evidence remain.
The current report server exposes current artifacts and documentation; archived
report-serving adapters are retired. See [current structure](CODE_STRUCTURE.md)
and [archive restoration](EVIDENCE.md#retired-release-implementations).
