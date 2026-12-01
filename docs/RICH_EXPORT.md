# Rich persona compatibility and local export

`src/rich_export.py` connects the rich generation run to the existing structured,
seed, condition and v3 hub schemas. It preserves all eleven biographies, both
lists, every original sampled ID, the selected component origins, model edits,
life records, reviews, request receipts and frozen code. Export makes no inference
calls and does not publish anything.

Generate the biographies with `rich_generate.py`. For an inspectable development
delivery, run:

```sh
.venv/bin/python src/rich_export.py export \
  --run artifacts/rich/RUN \
  --out artifacts/rich/DELIVERY/personas.parquet --allow-development
```

The existing merge command supports the same operation:

```sh
.venv/bin/python src/prose_merge.py artifacts/rich/RUN/profiles.jsonl \
  artifacts/rich/DELIVERY/personas.parquet \
  --rich-run artifacts/rich/RUN --allow-development
```

Both commands refuse missing, duplicate or foreign IDs, incomplete text/list
fields, changed sampled facts, altered successful-stage receipts and existing
output files. Even a development export requires the **complete** sampled cohort
and valid life/prose stages. Failed or absent review/work stages are retained as
explicit acceptance issues. Development status is recorded in every person’s
ledger, Parquet metadata and the delivery manifest; it is not an accepted release.
The incomplete three-of-four `dev02_smoke` cohort therefore cannot be exported.

Recipe 0.5–0.9 exports also verify the pre-editor believability gate. Scores 2–5 must
retain the original components and have no editor calls; score 1 requires the
editor receipt, even when the editor ultimately proposes no changes. Editor-off
runs must have neither a classifier nor an editor call. The classifier receipt
must evaluate the exact sampled base and initial components, and its score,
threshold, invocation flag and candidate-selection record must agree. Its
single-attempt, 32-output-token budget is checked in the receipt signature.
Export only reads these records; it does not classify again. Earlier receipts,
including recipe 0.3 and its prose refinement stages, retain their original
signature checks. Recipe 0.7 adds an explicit infant-age interpretation; legacy
0.5/0.6 infant receipts retain their original input shape. Altered or unexpected
context still fails exact comparison. A future projection/recipe change requires
an explicit adapter. Recipe 0.8 keeps the same classifier request shape and
removes only intermediate life-tag coverage rejection; all eleven final fields
are still mandatory. Recipe 0.9 preserves these interfaces while changing the
life/writer prompts. Its fixed-six generation experiment is not an accepted
release and disabled the classifier to preserve identical statistical inputs;
do not represent it as a production-gated exported cohort. No separate inference
or exported cohort is claimed for 0.8.

Passing this routing check establishes correct execution of the chosen gate,
not believability, statistical accuracy or cohort acceptance. Optional diagnostic
reviews retain their existing acceptance status; this compatibility change does
not override a failed review or introduce reviewer-disagreement adjudication.

Recipe 0.24 adds explicit `life_references` and `editor_policy` contracts and
`context-references-timeline-origin-0.3` life validation. Life and editor stage
signatures bind their validation policies. The exporter reconstructs the full
new editor request, including the system prompt and allowed/fixed component
values; matching only base and components is insufficient. Explicit fixed-base
conflicts and attempted edits to fixed base keys stop the person before any
work, life or writer stage. The raw editor response and `editor_conflict.json`
retain that model judgment. No further editor call is made on resume, and neither
a terminal sidecar nor a conflict hidden in an earlier attempt can be exported
as a completed person. This does not prove the questioned combination impossible.

The new life policy rejects an empirical ledger claim that explicitly cites
modeled, model-edited or derived components as empirical support. It does not
alter source values, prohibit ordinary fictional detail, or establish semantic
truth from an otherwise valid source reference. Older contracts retain their
original acceptance rules and exact prompt reconstruction; an archived provenance
error is not silently repaired or retrospectively approved by this compatibility.
The v1 writer, output allowance and complete-cohort export requirement are unchanged.

Recipe 0.25 is opt-in with `rich_generate.py --origin-repair`. It keeps the 0.24
prompt and sampling, but when an empirical life-ledger label explicitly cites a
component recorded as modeled or derived, it conservatively relabels that ledger
entry and records the exact before/after metadata. The raw model response is never
rewritten. Export replays the correction from that response, checks every attempt's
normalization record, and rejects a changed final life or fabricated repair. The
new `origin_repair` and `life_validation` contracts distinguish 0.25 from 0.24;
older runs are not reinterpreted. This does not validate prose or infer that an
unusual biography is impossible.

## Swedish writer contracts

Recipes 0.10 and 0.11 map the eleven Swedish output labels to the original field names
only after checking the raw response against its request receipt. The original
four-key generation contract remains supported for the legacy writer.

The opt-in `swedish-guide-v1` and `swedish-guide-v3` writers use the explicit
`role-separated-writer-1.0` projection. Export verifies the known writer contract
across the run manifest, person record, nested generation contract and saved
`writer_contract.json`. The actual request must use that version's prompt hash,
temperature and output-token budget. Unknown writer styles, projections or
contract changes need an explicit supported implementation; a matching hash on
an otherwise different request is insufficient.

The exporter uses the archived anchor and passage selections, never draws new
ones, and checks their person, seed, candidates and parent-plan hash. It rebuilds
the writer projection without inference or randomness and compares it exactly
with the saved request. This preserves all fixed demographic and life fields,
editable detail drafts with their origins and priority flags, the selected
anchor priorities, every statistical assignment and the separate silent
constraints. The full life-stage component projection must agree with the
writer's partitioned projection, including measurement rules and time periods.
These checks establish which material the writer received; they do not establish
that the finished Swedish correctly expressed every measurement or priority.
Recorded selector versions `rich-narrative-salience-0.2` and `0.3` are explicitly
supported. Both saved plans must match the generation contract's version. The
exporter does not reinterpret a 0.2 exclusion under the 0.3 policy or reroll its
choices; unsupported future versions still fail. Prompt, context, life-schema and
writer-interface contracts retain their exact checks. The declared life schemas
`connected-life-1.0` and `connected-life-1.1` are explicitly supported. Schema 1.1
must pass the family-accounting validator; archived 1.0 receipts are read without
retroactively requiring the new extension. Every profile and life request must
still match its manifest's declared schema.

Guide runs still need the entire sampled cohort and authentic classifier/editor
route, life and prose stages. The writer-only `gemma_styleguide_broad13` comparison
is therefore **not export eligible**, including in development mode. Replayed
requests remain development evidence. Export support neither promotes either
guide to the default writer nor accepts a live cohort. For runs without pre-life
work, the existing work command
can process a complete guide run using its established occupations and original
task catalogue; unknown occupation stays unknown. Offline tests exercise both
guide contracts, exact field/list and receipt preservation, scope/partition and
fixed-material tampering, original work generation, missing-stage rejection and
the absence of resampling. Live prose quality, work coherence and fresh-cohort
acceptance require their own recorded evaluations.

| Output | Compatibility and meaning |
| --- | --- |
| `personas.parquet` | Existing `generate.SCHEMA`; the two lists use Python-literal strings as before. |
| `personas_seeds.parquet` | Existing seed schema; names preserved, unsupported personality/name-heritage/parent-country values remain null. Birth year is derived only from exact SCB end-of-year age and reference year. |
| `personas_conditions.parquet` | Existing long condition schema, currently empty. This is not a declaration of good health. Self-reports, impairment and model-written treatment are retained in the rich ledger rather than relabeled as clinical diagnoses. |
| `personas_hub.parquet` | Existing v3 hub fields, including native lists and nested `work_tasks`; unknown conditions are null. |
| `personas_task_catalogue.parquet` | The original task catalogue, not newly invented tasks. |
| `personas_rich_profiles.jsonl` | Complete profiles, original sampled records, structured-field origins and work status. |
| `personas_rich_registry.json` | Frozen statistical sources, components, exclusions, assumptions and input hashes. |
| `personas_work.jsonl` | One explicit work-status record per sampled person. |
| `personas_rich_run/` | Manifests, stages, attempt receipts, original/final candidates and code/input snapshots. |
| `personas_provenance.json` | Complete-export marker, cohort IDs, acceptance issues and hashes of all other delivered files. Written last. |

`sex` remains registered sex. Identity and pronouns remain distinct in the rich
ledger. A selected sourced birthplace fills `country_of_birth` using the source
label; `ÖOF` remains null. Household labels come from the selected household
component with its origin, including an explicit model-edit origin where relevant.
Unknown occupation, industry or employee status stays unknown even if the life
record contains a fictional past job. The household’s resident child-count group
is never converted into the person’s lifetime number of children. Open-ended ages
do not acquire a fictitious exact birth year.

Original rich sampled records can be recovered with
`prose_seeds.py --mode rich --data .../personas.parquet --out seeds.jsonl`.
`--n` explicitly extracts the first N existing IDs; export itself never truncates.
The default legacy enrichment rejects rich exports, and the legacy prose writer
rejects rich sampled records. Use the rich run machinery to generate or resume
rich biographies; the extracted records are not a license to add legacy random
personality traits, health contacts or opening templates.

## Original catalogue and work-profile capability

The authentic [published v3 task catalogue](https://huggingface.co/datasets/RenaissanceLabsEU/swedish-personas-v3/blob/0e3a2d624e357dedf68325434c9938dd6183fe02/data/task_catalogue.parquet)
is cached in `data/taxonomy/task_catalogue_v3.parquet`: **4,348 tasks, 428 SSYK
groups**, 424,993 bytes. SHA-256:
`0e5b405cb134e42a24f0f37e0e3b6c617a5652f29ec2af777a7cb2cc04a63c47`.
Its adjacent source receipt records the pinned revision, retrieval date, CC BY 4.0
and attribution to Swedish Personas v3 / Renaissance Labs EU / Birger Moell.
These task descriptions were model-written from JobTech Taxonomy; they are not
survey observations of task frequency.

Work generation is a separate, explicitly invoked inference command:

```sh
.venv/bin/python src/rich_export.py work --run artifacts/rich/RUN \
  --model nvidia/google/gemma-4-31b-it --key-file /path/to/key
```

It reuses `prose_generate.work_profile`, `profile_schema` and JobTech group lookup,
with a dedicated `life-tethered-work-1.0` prompt. The writer receives the completed
life record and professional/skills texts as the established role and workplace.
It receives the exact group catalogue without the legacy alternative-title menu;
a broad SSYK group is a boundary, not an instruction to choose a new occupation.
It only runs for a sourced current
occupation with established employee status. No occupation is inferred from a
name, school text, past job or missing register value. The explicit
`occupation_not_established` state does not mean the person is unemployed.

The output uses 4–7 unique tasks from the exact SSYK group, the original task IDs,
and the original share-normalization procedure, totaling 100%. It validates
title, workplace, seniority and tools. Weekly allocation, workplace and title are
**model fiction**, not statistical assignments. It retains request receipts,
input/catalogue/taxonomy hashes and frozen writer code. Resume reuses matching
completed work; altered inputs or receipts fail. Export verifies task references
and response-to-record normalization again. Semantic work/biography coherence
still requires the acceptance audit below; a JSON schema cannot establish it.

If the writer judges fewer than four catalogue tasks compatible with the
established role, it can return `catalogue_role_mismatch`: a reason, an exact quote
from the role description, and zero to three compatible original task IDs. This
terminal result is preserved with its raw receipt and failure record; it does not
trigger repeated attempts to force a fourth task, change the person's role, or
rewrite a catalogue task's meaning. This is a **model assessment**, not proof of a
catalogue gap. A development export preserves the person with null work fields
and an explicit acceptance issue. An accepted export rejects unresolved cases.
New work receipts bind the exact role input, prompt and inference budget; archived
work receipts retain their existing validation without retroactive new inputs.

## Construct work before writing life (opt-in recipes 0.12–0.13)

`rich_generate.py --work-before-life` constructs the work profile before the life
record and eleven finished fields. It uses the existing original catalogue and
sampled SSYK group. `--life-material concrete-notes` independently enables the
concrete-note method and a seeded background opening. Both flags preserve the
sampled population and leave the Swedish guide v1 prose prompt unchanged.

`rich_work.py` makes one work-stage call for an established employee occupation
with at least four available catalogue tasks. Up to four schema attempts are
allowed, matching the existing work generator; there is no work judge. The
original four-to-seven task rule and share normalization remain. A valid
`catalogue_role_mismatch` is a terminal recorded assessment, not an invitation to
retry until a different job fits. Unknown occupations and missing/short catalogue
groups produce explicit records without a call. Transport or malformed-response
failures remain failures; they do not become synthetic successful work.

The canonical `stages/ID/work_record.json` binds the sampled base, selected
components, precise model input, frozen assets, request and raw response.
`model_prior_assignment` identifies the ordinary fictional role, workplace and
work details; SCB supplies the broad employment/occupation constraints, not those
specific details. Life and writer requests receive the same fixed work context,
including original task meanings. The role is a commitment for this synthetic
person, not a measured observation. It need not become a list of tasks in prose.

Export reads this record directly, without an inference call. It verifies the
frozen catalogue/taxonomy and source snapshots, every work attempt and retry,
original task IDs, deterministic normalization, exact record, shared life/writer
context, precise measurement projection and any recorded background opening.
The delivery includes `prelife_work_inputs/` and all work-stage receipts inside
its archived run. Work details cannot be regenerated downstream or replaced with
`--work`/a post-life ledger. The final work ledger additionally binds each finished
profile hash. Original records remain unchanged.

Development export retains a person whose catalogue is unavailable or whose
model reports a mismatch, with null work fields and an explicit acceptance issue.
Accepted export rejects these unresolved employee cases. Mechanical validation
does not prove that a title, task elaboration or prose passage is occupationally
correct; reading work versus life and prose is still part of work-coherence
assessment. This method adds no normal work calls relative to a complete
post-life workflow, but can spend a work call before a later life-stage failure;
token counts and retry rates are not guaranteed equal.

Archived recipes 0.10/0.11 retain their original context, writer payload, life
schema and post-life work path. New family or work requirements are not applied
retroactively. Explicit recipe 0.12/0.13 integrated contracts use payload
`role-separated-writer-1.1`; the default nonintegrated guide contract remains
`role-separated-writer-1.0`.

Recipe 0.13 declares `life_validation: context-references-0.1`. It permits
references to actual validated household members and the caller's validated
canonical work in life notes; unknown or colliding reference IDs are rejected.
These references do not promote fictional material to
empirical evidence or receive a population-rarity bonus. Export revalidates the
finished life record under this declared contract with the same verified work
context. An optional `family_event: null` is equivalent to no typed family link;
present link objects still require valid people, event types and chronology.
Archived 0.12 retains its original contract and validation path. Raw responses,
failed attempts and original six-of-eight run are preserved; a corrected run
uses a separate directory and can reuse exact requests without concealing their
original receipts.

Recipe 0.14 additionally supports the opt-in `--writer-brief canonical` with a
Swedish style-guide writer. Both manifest and profile must declare the mode;
the writer contract binds `canonical-writer-brief-1.0` and the exact projection
version. Export rebuilds the full writer input from frozen facts, life, selection,
work and entrypoint records, applies the projection and compares the result to
the actual request. Every statistical item, shared rule and silent constraint
must still equal the life-stage input. Unchanged work and family/history checks
apply. A wrong brief marker, modified meaning, lost draft or different request
is rejected even if the output still contains eleven valid text fields.

The default full payload and archived 0.10–0.13 behavior are preserved. The
writer-only canonical-brief comparison has its own experiment recipe and
historical `source_snapshot/`; it is not a newly executed full pipeline or an
accepted export. Projection fidelity does not establish better prose or factual
correctness in the generated text.

The completed recipe 0.13 [replay-eight development delivery](../artifacts/rich/gemma_notes_work_v1_replay8_delivery/personas.parquet)
retains all eight sampled people, all 88 text strings and 16 lists in both
Parquet schemas, and four work profiles containing 19 task assignments using
14 distinct original catalogue task IDs. The [mechanical audit](../artifacts/rich/gemma_notes_work_v1_replay8/work_export_mechanical.json)
checks exact field fidelity, unchanged work records and all 187 delivery file
hashes. All four work responses were reused; export made no work inference calls.
The separate [work and prose reading](../artifacts/rich/gemma_notes_work_v1_replay8/work_export_audit.json)
records occupational coherence and remaining semantic/style problems. This is a
`development_unaccepted` delivery, not a passing cohort or population audit.

## Development recipe 0.29: conditional history and personality

`rich_generate.py --personality-history` opts into the research history link,
including the occupation link and ten BFAS aspects. Production defaults remain
unchanged. The [declared pilot](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/research/rich_personas/personality/HISTORY_INTEGRATION_PLAN_2026-11-29.md)
records scope, source-reference strength, selection and acceptance conditions.
The Danish effect and German measurement mapping are transported assumptions;
calibrating Swedish history totals does not make the association Swedish evidence.

The run freezes both model files, their source hashes, the policy and each draw.
Export reconstructs occupation weights and history-conditioned personality from
the frozen inputs, rejecting altered scores, receipts or conditioning histories.
Where conditioning is applied, the parent history and fraud subset stay fixed
in the editor. Their existing origin, period and source labels are preserved.
Unlinked cases retain recipe 0.28 behavior. Broad-score column provenance carries
both occupation and history receipts; ten aspects remain in the rich sidecar.
Use `--allow-development` for these research exports; a successful export does
not certify the statistical transport or the portrait quality.

### Exact joint-state persistence

Add `--persist-joint-state` to either `--personality-history` (0.29) or
`--religious-practice` (0.30) to retain the unrounded five-domain draw, ten aspects,
fixed history, source windows, model/runtime identity and independent RNG scopes.
People outside the link's scope receive an explicit fallback receipt. This
option records the existing draw and adds no inference call or new outcome.

The manifest declares the option. Sampled rows, completed profiles and the
existing rich export ledger retain `personality_joint_state`; the public Parquet
and eleven-field schemas stay unchanged. Export reconstructs the state from
the original anchors and frozen model, rejecting missing/altered state,
undeclared metadata, code drift or a different Python runtime. Existing runs
without this option remain supported. Restoration across runtimes needs an
explicit migration; it must not silently resample the person.

The [persistence verification](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/research/rich_personas/personality/JOINT_STATE_PERSISTENCE_RESULTS_2026-11-29.md)
includes 79 focused tests and four exact-response generation/export replays.
The replays preserve all 44 fields and eight lists and are not fresh inference
or accepted writing samples. Forward history sampling remains a research API.

## Development recipe 0.30: religious attendance frequency

`rich_generate.py --religious-practice` opts into the three-state Swedish
attendance measure, including the existing occupation/history links and ten
aspects. It draws attendance once and derives the monthly threshold; no new
religion/personality coefficient is added. The source's 9/30/61 partition replaces
the earlier 8% monthly estimate explicitly, with the previous assignment retained
in `religious_practice_receipt`. The discrepancy is unresolved.

Frozen inputs include the evidence file and primary PDF. Export reconstructs
the new draw from its seed, validates the dependent threshold and carries the
full receipt in the rich profile. Under-16s receive no adult assignment. Existing
recipes/defaults remain unchanged. The [completed development pilot](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/research/rich_personas/identity/RELIGIOUS_PRACTICE_RESULTS_2026-11-29.md)
verifies two full portraits/export but does not establish prose acceptance or
representative joint religious distributions. Use `--allow-development`.

## Narrative selection policy 0.4

New rich runs record `rich-narrative-salience-0.4` in `generation_contract`.
For the reviewed SRHR self-description measures, uncertainty and declining
categorisation are valid response states, eligible for the existing probabilistic
emphasis policy. They are no longer silently treated as missing values. Sampling
weights, personality associations and random streams are unchanged. The writer's
content/constraint partition follows that same versioned distinction.

Saved 0.2/0.3 plans retain their original decisions and writer partition when
read/exported; they are not recomputed under 0.4. New passage selection requires
the current version. The source-scoped exception does not convert arbitrary
unknown or missing values into narrative facts. See the [declared development
check](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/research/rich_personas/identity/IDENTITY_SELECTION04_PLAN_2026-11-29.md).

## Accepted local exports

Recipe0.28 is available as an opt-in development run with `--personality-joint`.
Its exporter recalculates the implied personality calibration target from frozen
population inputs, then reconstructs both broad-domain and ten-aspect assignments.
It rejects changed scores, selected assignments or link/fallback receipts. The
five legacy trait columns retain their original meanings; all ten aspect scores
and their derivation remain in the rich profile/component sidecars. The numeric
link does not establish literary acceptance or population validity. See the
[integration evidence](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/research/rich_personas/personality/GENERATOR_JOINT_RESULTS_2026-11-29.md).

Omit `--allow-development` and provide `--acceptance PATH` only after the complete
cohort has passing life and portrait reviews, all required work profiles and
cohort audit evidence. No human sign-off is mandated. An automated audit may
produce the acceptance record; the exporter does not manufacture passing audits.
The record must contain:

```json
{
  "status": "accepted",
  "manifest_sha256": "canonical JSON hash of the run manifest",
  "profiles_sha256": "canonical JSON hash of complete profiles in sampled order",
  "ids": ["every sampled person ID exactly once"],
  "checks": {
    "richness_and_style": {"status": "passed", "evidence_path": "writing.json", "evidence_sha256": "file hash"},
    "population_and_dependencies": {"status": "passed", "evidence_path": "population.json", "evidence_sha256": "file hash"},
    "work_coherence": {"status": "passed", "evidence_path": "work.json", "evidence_sha256": "file hash"}
  }
}
```

Each evidence JSON must itself contain `status: passed`, the matching `scope`
(check name), the same manifest/profile hashes, a nonempty `method` and nonempty
`results` object. Work coherence is required when occupations are established.
Evidence files are copied into the delivery. Checks must reflect actual executed
assessments against the Plan of Record; file/hash validation alone cannot prove
that an audit’s substantive interpretation is correct. Acceptance means a local
cohort met its recorded checks. It does not certify Sweden’s full joint
distribution, grant publication authorization or substitute for a fresh evaluation.

The implementation tests use explicitly artificial acceptance fixtures. They do
not accept any live development cohort. Run:

```sh
PYTHONPYCACHEPREFIX=/private/tmp/personas-pycache \
  .venv/bin/python -m unittest discover -s tests -p test_rich_export.py -v

PYTHONPYCACHEPREFIX=/private/tmp/personas-pycache \
  .venv/bin/python -m unittest discover -s tests -p 'test_rich_export_integrated.py' -v

PYTHONPYCACHEPREFIX=/private/tmp/personas-pycache \
  .venv/bin/python -m unittest discover -s tests -p test_rich_work.py -v
```

The export writes a staged bundle, round-trips both Parquet schemas and lists,
then installs files with the provenance marker last. A process interrupted during
installation may leave an incomplete destination; it is not accepted without the
marker and matching hashes and is never silently overwritten. Full receipts can
be large at production scale; archival retention is deliberate and should be
planned separately from the compact hub dataset.

## Development history edits with joint reconditioning

`--recondition-history` is an explicit development option for recipes 0.29/0.30.
It requires `--persist-joint-state`; use the ordinary editor gate and
`--allow-development` for export. There is no separate crime-review prompt or
additional model stage. Only score 1 permits component editing, and a linked
history change requires an explicit model-judgment reason. Other permitted
component edits continue through the existing route.

The original `initial_components`, `personality_joint_state` and top-level
personality/history receipts still describe the original sampled person.
`selected_components` describes the person after the editor. A separate
`history_reconditioning` receipt binds the actual decision/proposal, records
post-editor personality draws and preserves model-edit provenance. Its nested
source-model calculation is not a new empirical observation of that history.

An effective linked-history change prevents adoption of old downstream files
without a matching transaction checkpoint and disables cross-run reuse of
temperament, work, life material, selection, prose and assessments. Identical
transaction resumes are allowed. No-action cases retain their existing messages
and scores. Unsupported source scopes keep the established nonlinked path.

Export verifies the original sampled state, authenticates classifier/editor
receipts, reconstructs the transaction and selected components, and checks the
downstream inputs. Altered or undeclared transactions, stale post-edit scores
and forbidden cross-run replays fail. Generation/export mechanics do not certify
an edit policy's distributional effects or the resulting prose. The
[integration protocol](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/research/rich_personas/personality/RECONDITION_INTEGRATION_PLAN_2026-11-29.md)
separates offline fixture evidence from live model outcomes.

## Opt-in birth chronology derivation

Recipe0.30 additionally accepts `--birth-chronology`. This versioned policy
derives a redundant age only for bare, uniquely linked birth events with known
current ages. It preserves household ages, sampled facts and all narrative text.
Ambiguous events and other chronology errors remain subject to validation.
The generation contract records `bare-birth-age-derivation-0.1` and validation
policy `context-references-timeline-origin-birth-0.5`. The raw response and every
numeric before/after change remain in the stage receipts. Export independently
reconstructs the derivation and rejects altered results or change logs.

The option is absent from older contracts; historical exports retain their
original normalization policy. See the [declared recovery experiment](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/research/rich_personas/identity/IDENTITY_SELECTION04_RECOVERY_PLAN_2026-11-29.md).
This is arithmetic within provisional fiction, not an added fertility source or
a claim that arbitrary chronological contradictions have been resolved.

## Optional regional migration model

Recipe0.30 accepts `--migration-scenario reference` (or `suppressed_low`,
`suppressed_high`, `weaker`, `independent`). The CLI also requires
`--religious-practice` to select recipe0.30; it adds no migration/religion link.
Without the new flag, the original country/history join remains unchanged.

The generation contract declares `regional-migration-integration-0.1`.
`registry.json.regional_migration_module` stores all 42 fitted strata and their
source/model assumptions; `regional_migration` in each sampled row and profile
links its exact fit/draw or explicitly records an out-of-scope domestic-born
person. Export reconstructs the fits and draws from frozen inputs and rejects
changed or missing provenance. The rich sidecar's `profile` and `sample` objects
and the registry retain the full evidence; the public Parquet schema is unchanged.

The optional country/history pair remains fixed in the component editor pending
its own dependency-reconditioning implementation. Other permitted lowest-score
edits are unchanged. The adapter does not establish production population or
literary acceptance. See [results and source limitations](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/research/rich_personas/identity/MIGRATION_GENERATOR_INTEGRATION_2026-11-30.md).


## Fresh twenty-person recovery, 2026-11-29

Two narrow normalization subpolicies now accompany the existing opt-in rich
route. An exact, unique positive health observation can recover its explicitly
cited but empty base-reference list. A bare ordinal birth label can use existing
age arithmetic only with an unambiguous explicit person link and a complete,
distinct-age own-child register. Both retain raw responses and exact changes.
The health rule reconstructs identically from the full base and frozen request
projection. Negative, missing, paraphrased or ambiguous cases remain unchanged.
See [the complete result and limits](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/research/rich_personas/methods/CURRENT30_FRESH20_RESULTS_2026-11-29.md).
