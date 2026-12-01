# Build the work profile before the life record

Design recorded 2026-11-29 during the source freeze; implementation and fixed-cohort
result added below. Relevant POR requirements: R01/R07/R14/R18. Population work
realism and complete portrait acceptance remain open.

The recommended order is **sample → existing classifier/editor → work → life →
writer → export**. Work construction uses the same one ordinary generation call
per established worker; there is no additional planning or judging call. Existing
format retries remain bounded and visible.

Call accounting is against the **complete** current workflow, including its
separate `rich_export.py work` command. For W eligible workers, both designs make
W initial work requests, plus only bounded format retries. The current adapter
allows four attempts; pass that ceiling explicitly to `StageRunner` rather than
adding a second work stage. The eight-person/four-worker comparison therefore
uses four work requests per new run if the first responses validate, not eight.
Life/writer retries and export must reuse the saved work record. A new development
experiment still costs four fresh work requests; this proposal does not claim
that another experiment is free. It adds no per-person judge or compatibility call.
This is call parity for a completed cohort, not a guarantee of equal billable
tokens: prompts and retry rates may differ. Work is now paid for before a later
life/writer failure, whereas the current separate work command requires a complete
cohort. Preserve/resume that work rather than paying to generate it again.

The original v3 pipeline already does this: `prose_generate.write_one` constructs
`work_profile`, then `facts(seed, work)` supplies the title, workplace and task
details to both prose blocks. The rich pipeline currently constructs life and
all eleven fields first; `rich_export.generate_work` is a separate later stage.
That gives the model two opportunities to invent a specialization.

The latest [four-worker diagnostic](../../../artifacts/rich/gemma_styleguide_v3_fresh8_work_tether_v1/work_comparison.html)
shows why an order change is preferable to another stronger prompt. The tether
restored Christoffer's IT workplace, but he still received marketing-service
sales as his fourth task. Correct SSYK membership and 100% shares did not establish
semantic compatibility. Moving work earlier removes this particular competition
between two independently invented roles; it does not prove the first role is good.

## Minimal integration

1. **Separate reusable work logic from export.** Introduce `rich_work.py` for
   catalogue loading, current-occupation eligibility, the work prompt/schema,
   raw-result validation and deterministic share normalization. Reuse the
   original catalogue and output shape: title, workplace, seniority, tools,
   and 4–7 unique task IDs with weekly shares. Keep archived post-life export
   adapters working. Do not import the full exporter into `rich_pipeline`.

2. **Add a receipted `work` stage after the existing component decisions.**
   `rich_generate` loads/freezes the catalogue, taxonomy and work contract once.
   `run_person` uses `StageRunner` for each eligible person's work call before
   life generation. Inputs bind the unchanged base and the selected components,
   with their measurement scope; only directly relevant constraints should affect
   work, and unknown health restrictions must not be invented. The sampled SSYK,
   industry, employee status, education and location constrain the role. The
   catalogue is available while choosing the role and setting, so four compatible
   tasks can be chosen together. Preserve task meanings. Catalogue tool examples
   can help with concrete vocabulary; their presence does not certify their
   accuracy or currency.

3. **Keep one canonical fictional work context.** Store raw work receipts and a
   code-normalized work record with `origin: model_prior_assignment`, catalogue
   hash, contract version and input hash. The precise title, employer setting,
   weekly schedule and tools are model choices, not SCB observations or measured
   task frequencies. “Fixed” means a committed fact of this fictional person.
   It does not upgrade the evidence. Store this separately from the life model's
   response; do not ask the model to copy hashes or reproduce the whole record.

4. **Give that same context to life and writer.** Add an explicit work input to
   the life request and to the writer's fixed-material section, alongside the
   complete original catalogue meanings for selected tasks. The life model can
   develop colleagues, customers, hand movements, ordinary choices and incidents
   around the established work. It cannot choose another current role, employer
   type or specialization. Keep the preferred Swedish prose guide intact; version
   the changed payload and generation contract explicitly. Do not make every task
   a biography topic or copy the schedule into eleven fields. The professional
   field can explain the role through a few useful details; other life material
   still determines the portrait. Existing base occupational anchors suffice
   initially; task IDs must not become statistical rarity signals.

5. **Make export read the upstream work stage, without inference.** The present
   work manifest binds the completed profile, which cannot exist before life.
   New lineage must instead bind base + selected components + work inputs first,
   and then prove that life and writer received that exact canonical context.
   The final delivery can additionally bind the finished profile. Recompute the
   canonical work from the raw stage to verify normalization; retain all receipts.
   Produce the existing hub fields and complete per-person work-status ledger.
   The old post-life command remains an explicitly legacy/development path and
   must not silently regenerate a pre-life work record.

## Failure handling and boundaries

Keep the current eligibility rule: an established occupation requires its sampled
code/label and `employment_status == "anställd"`. No current occupation is inferred
from age, education, a previous job or a missing register value. Such people receive
`occupation_not_established`, not a claim of unemployment, and use no work call.

Preflight missing catalogue groups and malformed inputs before inference. Preserve
model-declared catalogue/industry incompatibility as a terminal unresolved state
with referenced input constraints and compatible task IDs. Never change the
sampled SSYK/industry or invent a fourth task to complete a schedule. In development,
keep the person and their sourced broad occupational context, with null detailed
work and an explicit unresolved issue. Accepted delivery requires resolution;
there must be no selective resampling of difficult workers. Transport, truncation,
malformed output and semantic incompatibility need separate diagnostics.

## Verification before adoption

Concrete implementation tasks, in dependency order:

| Task | Files / boundary | Completion evidence |
| --- | --- | --- |
| W1 Extract pure work helpers and define the pre-life request/record contract | New `rich_work.py`; compatibility wrappers in `rich_export.py` | Existing export/work tests still pass; raw and normalized results remain distinguishable. |
| W2 Add work configuration, frozen inputs and ordered execution | `rich_generate.py`, `rich_pipeline.py` | A recording fake client sees work before life; eligible/unknown occupations use one/zero initial work calls; resuming after a life failure reuses work. |
| W3 Pass one immutable work context through both writing stages | Life input; `rich_styleguide.build_payload`; explicit generation/payload versions | Identical canonical work appears in life and writer requests; altered context is rejected; existing Swedish style instructions stay intact. |
| W4 Extend export for upstream work, preserving the archived path | `rich_export.py` and work ledger finalization | Real new-mode stage receipts round-trip into the existing hub schema; export invokes no client; a later work command cannot create a second record. |
| W5 Test unresolved work and run the fixed comparison | Focused tests and a new development directory | Difficult workers stay in the denominator; all eight portraits and four work outputs are read; mechanical validity and semantic quality receive separate conclusions. |

W1–W4 need no inference. W5's live experiment uses the same single work stage
that production would use. Do not run the legacy post-life work generator after
that stage, including as an attempted compatibility check.

Offline tests should prove call order, unchanged demographic inputs, no work call
for unknown occupations, exact work context in both downstream requests, valid
original task IDs/shares, resume without another work call, rejection of altered
work after life exists, and compatibility of archived post-life runs. A deliberately
incompatible catalogue fixture must remain an unresolved person, not a changed job.

After the present freeze ends, use a new development directory with the same
eight sampled people and components. Generate fresh work before fresh life and
writing. Read all eleven fields and both lists, plus all four work profiles,
against the previous outputs. Christoffer is the specific regression; the other
three workers are controls, and nonworkers check that work has not spread into
their portraits. Assess role/task meaning, Swedish terminology, concrete detail,
cross-field continuity and overall richness separately from schema/receipt checks.
Report all cases and failures. This is not the later fresh population evaluation.

Remaining risks: a coherent-looking but implausible role could become fixed early;
a broad SSYK catalogue can mix unrelated specialisms; choosing titles by model
judgment does not recover their population frequencies; 4–7 tasks can bias choices
toward catalogue coverage; workplace/industry compatibility still needs reading;
and tasks can dominate the portrait or encourage repetitive job descriptions.
Preserving one canonical work record removes duplicated invention, but neither
prompt compliance nor downstream consistency closes those quality questions.

## Executed checkpoint

W1–W5 are implemented and exercised in recipe 0.13. The initial 0.12 inference
run generated four work responses before life; unrelated life-validation defects
left two biographies incomplete. The recovery cohort reuses all four work records
and original responses unchanged, with no additional work calls. All eight people
are present in the [complete report](../../../artifacts/rich/gemma_notes_work_v1_replay8/report.html).

The [work/export audit](../../../artifacts/rich/gemma_notes_work_v1_replay8/work_export_audit.json)
verifies 19 task assignments using 14 distinct original catalogue task IDs, exact shared work in both requests,
all 88 texts/16 lists in both export views, all 187 delivery hashes and zero dropped
people. Reading finds consistent roles for all four workers, including the
Christoffer regression. Coherence is a cohort result, not proof of plausible
population job-title frequencies or varied work schedules. An unnatural work verb,
an overly broad sedentary-work description and identical schedules for the two
care workers remain visible. The upstream-work implementation is retained for
development; prose richness and release acceptance are still open.
