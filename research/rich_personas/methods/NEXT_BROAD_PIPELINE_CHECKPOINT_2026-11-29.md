# Next checkpoint: a frozen v1 pipeline on 48 fresh people

Proposal, 29 November 2026. No inference was run for this note. This is a broader
evaluation of the best-supported candidate, not acceptance of the candidate or a
claim that another prompt must first beat the user's preferred examples.

## Decision and bounded preparation

Keep the exact `swedish-guide-v1` system, full writer input, Gemma temperature
0.7 and 8192 output tokens. The new decoding comparison did not clear its
predeclared improvement screen. Stop local prompt, ordering, demonstration and
decoding variants for this checkpoint. Preserve the original Stig/Julia v1
portraits as the positive style reference, including their warmth and connected
detail; their known errors are not reference facts.

Use the existing operational route: component sampling → score-only plausibility
gate → editor only at score 1 → canonical work → concrete life notes → v1 writer.
The concrete-notes choice keeps the latest complete work/life/export integration,
and the continuous-account experiment did not justify replacing it. It does not
claim that notes are a proven optimum. Keep `--writer-brief full`; canonical,
adjacent, material-last, overview-last and thinking variants remain experiments.

Before drawing the cohort, make only necessary source/operation corrections:

1. Retain the already implemented PGSI scope correction: a screening class does
   not assign diagnosis status or absence of consequences. Keep source periods,
   frequency bins, food-equivalent wording, general-health answer boundaries and
   own/resident-child meanings intact. Do not replace these with a larger list of
   prose prohibitions. Any further correction must cite a specific source defect,
   have a regression check and preserve historical inputs.
2. Use current family 1.1 and work-before-life validation. Reconcile contradictions
   in newly generated fictional relatives/history against sampled facts, with a
   recorded outcome; do not erase sampled marriage, parenthood or education to
   make an awkward draft easier. Unknowns and unresolved cases stay visible.
3. Add a narrow context check before **every** actual stage request, including
   schema retries. Add a durable dispatch marker so an interrupted request without
   a receipt cannot silently be submitted again on resume. These are operational
   changes, not new judges or prose revision stages. Freeze them before sampling.

Do not wait for all remaining component research to finish. Freeze the current
usable catalogue and publish its gaps alongside this checkpoint. Conversely,
do not silently activate a new rate halfway through it. Scouting ages 8–25 is
already active in `rich-components-0.3.0`; its approximate Swedish basis and
unassigned other ages belong in the frozen inventory.

## What fresh48 currently means

The POR defines **48 fresh profiles**, roughly 20 separate challenge cases and at
least 10,000 structured draws as provisional working sizes. Its baseline contract
freezes six writing dimensions and 32 selected v3 reference records, but specifies
only development seed `2026112803`. I found no reserved fresh48 seed, ID list,
sampling-stratum definition or completed validation run in the inspected assets.

At this inspection, 38 top-level rich-run manifests and 26 top-level `sampled.json`
files contain no 48-person or `cohort_role=validation` run. Their sampled files
contain 24 distinct IDs; recursively inspected profile filenames outside source/
code snapshots also identify 24 people. These counts describe the inspected rich
workspace, not every earlier fixture or project. The old 16 and subsequent eight,
including the recent diagnostic cases, are development material.

Propose seed **2026112931**, narrative seed **0**, size **48**, declared here before
examining the draw. Do not search seeds for attractive coverage. At preparation,
compare IDs against all earlier samples, results, authored fixtures and failed
attempts; inspect request lineage for accidental replay. Freeze a small exclusion/
overlap report and the prior development ID inventory. New seed-derived IDs alone
do not prove independence of a copied life record. This run must build new life
and work material, with no `--reuse-run` and no old fictional cores.

No new external holdout dataset is needed to test fresh generated portraits.
Statistical calibration still uses the same Swedish evidence and is not an
independent validation of unmeasured joints. Baseline prose is a textual reference,
not a matched counterfactual or a demographic control population.

## Concrete route and assets

Current source identifies recipe `rich-swedish-development-0.15`. The intended
existing mode declares:

| Contract | Value |
| --- | --- |
| Life / validator | `connected-life-1.1` / `context-references-0.1` |
| Statistical context / salience | `rich-generation-context-0.3` / `rich-narrative-salience-0.3` |
| Life material / opening plan | `rich-life-material-notes-0.1` / `rich-background-entrypoint-0.1` |
| Work | `prelife-work-1.0` |
| Writer / projection | `swedish-styleguide-writer-1.0` / `role-separated-writer-1.1` |
| System SHA-256 | `14b5407150c870be2730ecad7b686dda39e292abe7227de21263bd43d7e6e16b` |

If operation changes alter the recipe contract, version them explicitly and retain
archive/export compatibility; do not stamp new behavior as an old run.

The following existing CLI is the preparation/run route, **after** the bounded
operation work and final freeze. Run from the repository root. First execute it
with `--sample-only`; the later invocation removes only that flag and uses the
same frozen source and options.

```sh
.venv/bin/python src/rich_generate.py \
  --output artifacts/rich/gemma_v1_broad48_checkpoint \
  --size 48 --seed 2026112931 --narrative-seed 0 --workers 2 \
  --cohort-role validation --editor on --resource-strength 1.0 \
  --model nvidia/google/gemma-4-31b-it \
  --writer-style swedish-guide-v1 --writer-brief full \
  --life-material concrete-notes --work-before-life \
  --key-file /Users/hugi/Desktop/inference-key.txt --sample-only
```

The key is loaded by the existing client; it is not a frozen input or report
attachment. No thinking switch is exposed by this production CLI. Preserve its
historical omitted option and record actual request settings and reported reasoning
usage; do not silently adopt the experimental thinking arm or call an omitted
provider default an explicit setting.

Freeze/copy the assets already used by the route:

- `manifest.json`, `sampled.json`, `registry.json`, code snapshot, exact contracts,
  all registry `input_hashes` and the base-source manifest
  `data/grounded_sources/manifest.json`. `load_registry()` alone is insufficient:
  `sample_rich()` adds household, resource, health, history and other source assets.
- Work inputs `data/taxonomy/task_catalogue_v3.parquet`, its `.source.json`, and
  `data/taxonomy/ssyk4.json`, copied into `prelife_work_inputs/`. The existing
  catalogue has 4,348 tasks in 428 groups; its SHA is
  `0e5b405cb134e42a24f0f37e0e3b6c617a5652f29ec2af777a7cb2cc04a63c47`.
- `artifacts/rich/baseline_v1/{contract.json,style_targets.json,v3_reference_subset.json}`,
  the original `gemma_styleguide_v1_8k` two-person outputs and the user’s
  `user_style_target_fredrik.json`. Keep the baseline's site-selection caveat.
- The frozen reading protocol, current coverage/gap register and pinned tokenizer
  assets under `research/rich_personas/methods/tokenizer/gemma4/`.

## Context and execution feasibility

Recent successful full-input writers demonstrate feasibility for some adults, not
the whole next cohort: Caroline used 22,231 prompt tokens, leaving 2,345 with an
8192 allowance under the observed 32,768 context budget. Some previous larger
inputs had only about 1,000 tokens spare. A retry can add thousands of tokens.

`gemma_token_budget.estimate_budget()` is available, with a 64-token reserve and
an observed plus-one provider offset. It currently accepts only system/user text
messages. Production `StageRunner` has no context gate and schema retries append
assistant output plus correction instructions. Therefore merely checking the
first writer request is insufficient. Extend and test actual-message counting for
retry roles, or prevent an over-budget retry with an explicit retained failure.
Check classifier, editor, work, life and writer requests as each becomes known.
Do not drop facts, silently lower output allowance or replace a large person.

Use two workers and stage receipts. The current stage policy allows three schema
attempts for life/prose, four for work and one for the classifier; transport retries
are separate. No quality-triggered rewrite loop is proposed. Before those retries,
the main route requires 144 calls for 48 classifiers, lives and writers, plus one
per eligible worker and editor calls only for score-1 cases. Optional reviews
would add 96 calls and are not included in this checkpoint command. Record actual
usage, failures and uncertain dispatches, not only successful profiles.

## Evaluate the full cohort; keep challenge and population evidence separate

Read all 48 complete portraits, all **528 text fields and 96 lists**, against their
own sampled facts, final life and frozen style references. Start with the person
as a whole: specific relationships/actions, connected history, age-appropriate
detail and idiomatic Swedish. Warmth and comfortable lives are valid. Neither
word count nor a fact checklist passes a portrait. Record strengths, material
defects, modest editorial reservations and disagreements separately.

Trace selected uncommon characteristics through assignment → editing → life →
selection → prose, distinguishing omission, flattened realization and changed
meaning. Common facts can be absent. Report the eligible/assigned/selected
denominators for each audit; prose mention rates are not prevalence. Include
introduced major traits, family arithmetic, health/education periods and work
coherence. Existing `audit_rich_narratives.py` provides counts, phrase diagnostics
and receipt usage; it does **not** supply semantic retention or quality judgments.

Keep a separate targeted panel for gaps that the random 48 naturally miss:
infancy, older age, complex family arrangements, migration, unusual credible
combinations, uncommon identity/health/history, and ordinary comfortable lives.
Use existing known cases first; add only uncovered cases with declared selection.
The earlier 20-case challenge tested classifier routing, not 20 complete
eleven-field portraits. Do not pool its rates or any oversampled adversity with
the random cohort. Do not redraw the 48 to force demographic or emotional quotas.

Rerun the cheap structured audit under the same frozen registry, for example:

```sh
.venv/bin/python src/audit_rich_population.py \
  --output artifacts/rich/broad48_population_audit \
  --size 10000 --seed 2026112932 --strengths 0 0.5 1 1.5
```

This checks the implemented sampler and declared dependency sensitivity, without
inference. Its output is not a post-editor/writer audit or proof of Sweden's joint
distribution. Measure those transitions separately in the 48, and keep uncertainty
for rare groups explicit. Family, labour-market complements, naming parity and
other open evidence gaps remain open after a successful prose checkpoint.

## Delivery and decision

Generate `narrative_diagnostics.json` with `src/audit_rich_narratives.py --run RUN`
and HTML with `src/rich_report.py --run RUN --output RUN/report.html`. Include
every person and failure, all fields/lists, production changes and the actual
reading results. Check desktop/mobile rendering and exact displayed-text fidelity.

For every employed person, read the catalogue task meanings against role,
workplace and biographies; verify original group/IDs, 4–7 tasks and normalized
shares. Do not invoke the old downstream `rich_export.py work` path: pre-life work
is already fixed. A mismatch remains explicit and cannot be solved by forcing an
unrelated fourth task.

If all sampled profiles complete, exercise the real export:

```sh
.venv/bin/python src/rich_export.py export \
  --run artifacts/rich/gemma_v1_broad48_checkpoint \
  --out artifacts/rich/gemma_v1_broad48_delivery/personas.parquet \
  --allow-development
```

Verify all IDs, eleven exact strings, two lists, canonical work and delivered
lineage. Incomplete cohorts cannot be exported by this command. Development
export does not require inventing passing reviewer results: absent optional life/
portrait reviews remain explicit acceptance issues. Accepted export has additional
requirements in `docs/RICH_EXPORT.md`; this proposal does not satisfy them.

Finish this checkpoint with an honest cohort-level decision: which portraits meet
the intended richness, which fail materially, what fails systematically, and the
smallest source/production fixes justified by those findings. If the 48 are used
to tune the recipe, relabel them development and reserve a new confirmation draw.
Do not resume local style searching simply because some sentences need editing,
and do not declare G4/G5, Swedish language validation or population acceptance
closed from schema success. Native-reader/user feedback, if available, is recorded
separately from Codex reading and model assessments.

Inspected references: `docs/RICH_PERSONAS_POR.md` v1.20,
`docs/RICH_PERSONAS_PLAN.md`, `docs/RICH_EXPORT.md`,
`RICHNESS_AND_ACCEPTANCE.md`, `DECODING_EXPERIMENT_2026-11-29.md`,
`PGSI_SCOPE_CORRECTION_2026-11-29.md`, the baseline contract, current generation/
export/audit code and scoped rich-run metadata. No POR or production source was
changed for this proposal.
