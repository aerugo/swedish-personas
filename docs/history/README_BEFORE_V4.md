# Historical README before the v4 cleanup

Archived on 1 December 2026. This is the accumulated v1–v3 description and rich-development diary, not current release instructions. Local links have been rebased; claims, experiment results and failures are preserved. Original file SHA-256: `2f4f192d8179323ab3de0c8894dc98e2089c3591fb99497b79a7f38371425937`. The byte-exact original is in `reports/release-v4/baseline/inherited-source.tar.gz` at the repository root.

Use the [current README](../../README.md), [current plan](../RELEASE_V4_POR.md), and [history index](README.md) for navigation.

---

<p align="center">
  <a href="https://birgermoell.github.io/swedish-personas/"><img src="../../docs/og.png" alt="Swedish Personas: a dot map of Sweden where every coloured dot is one synthetic persona" width="100%"></a>
</p>

<h1 align="center">Swedish Personas</h1>

<p align="center"><b>Sverige, en person i taget.</b><br>100,000 fictional Swedish personas in the Nemotron-Personas format, grounded in open statistics.</p>

<p align="center">
<a href="https://creativecommons.org/licenses/by/4.0/"><img src="https://img.shields.io/badge/data-CC%20BY%204.0-8a6bff?style=flat-square" alt="License: CC BY 4.0"></a>
<a href="https://huggingface.co/datasets/birgermoell/swedish-personas"><img src="https://img.shields.io/badge/personas-100%2C000-3df5d0?style=flat-square" alt="Personas"></a>
<a href="https://docs.nvidia.com/nemo/datadesigner/dev-notes/designing-nemotron-personas"><img src="https://img.shields.io/badge/format-Nemotron--Personas-ff5fb0?style=flat-square" alt="Format"></a>
<a href="https://huggingface.co/datasets/birgermoell/swedish-personas"><img src="https://img.shields.io/badge/language-Svenska-4aa8ff?style=flat-square" alt="Language"></a>
<a href="https://birgermoell.github.io/swedish-personas/"><img src="https://img.shields.io/badge/website-live-ffb36c?style=flat-square" alt="Website"></a>
</p>

<p align="center">
  <a href="https://birgermoell.github.io/swedish-personas/">Website</a> ·
  <a href="https://huggingface.co/datasets/birgermoell/swedish-personas">Hugging Face</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#fields">Fields</a> ·
  <a href="#method-and-limitations">Method</a>
</p>

---


## v3 released

**v3 is out:** 100,000 personas with model-written text, work profiles and local names, at [RenaissanceLabsEU/swedish-personas-v3](https://huggingface.co/datasets/RenaissanceLabsEU/swedish-personas-v3). Its card (`hub_v3/README.md`) has the numbers, the method and the known limits. Build with `src/prose_generate.py` (text), `src/name_swap.py` (names) and `src/export_hub_v3.py` (files).

## Grounded prose development branch

The next iteration follows the [rich biography plan of record](../../docs/RICH_PERSONAS_POR.md)
and [evolving strategy](../../docs/RICH_PERSONAS_PLAN.md). Rich, believable portraits across
all eleven fields are required alongside statistical grounding. The sparse
`grounded` prototype below remains an experiment and does not satisfy that goal.

The rich pipeline now offers the opt-in `swedish-guide-v1` writer, using the
researched Swedish guide and separating fixed facts, editable everyday fiction
and silent constraints. For a fresh development run:

```bash
python src/rich_generate.py --output artifacts/rich/my_styleguide_run \
  --size 6 --seed 2026112901 --writer-style swedish-guide-v1 \
  --key-file /path/to/inference-key.txt
```

The [13-person writing comparison](../../artifacts/rich/gemma_styleguide_broad13/report.html)
shows all eleven fields before and after. It reuses existing life records and
finds useful retained history alongside recurring prose and inherited input
problems. A [focused v3 comparison](../../artifacts/rich/gemma_styleguide_v3_broad13/report.html)
did not consistently improve the prose; it remains an experimental option.
The [fresh eight-person run](../../artifacts/rich/gemma_styleguide_v3_fresh8/report.html)
exercises the full generation chain, original work tasks and local development
export. Technical integration works for that cohort, while prose, source meaning,
family chronology and one work-role mismatch remain unresolved. The legacy
writer stays the default; production and population acceptance remain open. The
[experiment contract](../../research/rich_personas/methods/BROAD_STYLEGUIDE_EXPERIMENT.md)
records the cohort and review scope.

The user's preferred [Gemma v1 sample](../../artifacts/rich/gemma_styleguide_v1_8k/report.html)
remains the reference for prose and detail. The new
[48-person checkpoint report](../../artifacts/rich/gemma_v1_broad48_checkpoint/report.html)
preserves that exact writer and contains 37 completed portraits, all eleven fields
and both lists. Eleven failures remain visible: nine context blocks and two
interrupted requests without saved responses. The [execution audit](../../artifacts/rich/gemma_v1_broad48_checkpoint/execution_audit.json)
verifies saved responses and frozen inputs; it does not certify prose or population
quality. The complete-cohort export correctly refuses this incomplete run.
Concrete work and relationships survive, but richness is uneven and source-meaning
errors remain. Keep the appreciated writing direction; this is development
evidence, not an accepted production recipe.

A subsequent [recipe0.17 development report](../../artifacts/rich/gemma_v1_targeted17_check/report.html)
keeps the same writer and tests JSON whitespace reduction plus timeline shape
validation on eight declared cases from that observed cohort. Six finish with all
eleven fields and both lists; two failures remain visible. No request is blocked
by context size. Five accepted life corrections preserve every detail object,
household and major-attribute ledger. One other correction repeats malformed JSON;
another generation collapses into repeated characters and reaches its output limit.
The complete-cohort export still refuses the run. This is an operational development
check, not a representative quality comparison or an accepted release.

The [recipe0.18 five-person report](../../artifacts/rich/gemma_scope18_check/report.html)
adds initial family-schema examples and clearer source definitions while retaining
the preferred Gemma writer. All five finish and the development export preserves
all eleven fields and both lists. All573 rich tests pass. Full readings still find
uneven prose, unnecessary negatives and relationship-status loss, so the recipe
is not accepted. An eight-card Swedish everyday-practice library is researched
but was not used in this run; it offers a next experiment for richer non-work
material without imposing a scene or topic on every person.

The [recipe0.19 six-person report](../../artifacts/rich/gemma_practice19_check/report.html)
tests that library as optional life-stage input, with the preferred Gemma writer
unchanged. All six complete and export with every text and list preserved;
597 rich tests pass. The [full paired comparison](../../artifacts/rich/gemma_practice19_check/comparison.html)
shows local gains, but no consistent improvement of complete portraits. Four
people receive a reference and two receive none; those are editorial exposures,
not sampled activity rates. Book procedures go unused and bird references produce
limited detail. The option stays off by default. See the
[results and limitations](../../research/rich_personas/methods/PRACTICE19_RESULTS_2026-11-29.md).

The [recipe 0.20 complete portraits](../../artifacts/rich/gemma_interaction20_check/report.html)
and [paired comparison](../../artifacts/rich/gemma_interaction20_check/comparison.html)
test optional fictional interaction suggestions in the same six people. All six
finish and export exactly; all 609 rich tests pass. Fourteen new responses use
305,034 tokens, with nine prior classifier/work responses reused. Johanna gains
some useful personal actions, but the mechanism does not meet its predeclared
standard for continued development. Both optional features remain off by default.
The appreciated Gemma v1 prose and detail remain the reference. See the
[results and next action](../../research/rich_personas/methods/INTERACTION20_RESULTS_2026-11-29.md).

The [recipe 0.21 three-person report](../../artifacts/rich/gemma_relationship21_check/report.html)
tests separate legal, self-described and registered relationship meanings while
keeping the preferred writer unchanged. All three complete and export exactly;
644 rich tests pass. Elias and Olof gain useful personal actions, while Max shows
no clear whole-portrait improvement. Olof's internal relationship interpretation
still mainly repeats the differing source meanings, and prose/source errors
remain. The optional feature stays off by default. The user's emphasis on rich
prose and detail remains an acceptance requirement, not a secondary refinement.
See the [results and limits](../../research/rich_personas/methods/RELATIONSHIP21_RESULTS_2026-11-29.md).

A [three-person writer-only comparison](../../artifacts/rich/gemma_meaning22_screen/report.html)
then replaces one passage in the preferred guide while preserving every source
and life input. All three complete, but full readings find no clear whole-portrait
gain: some meaning is restored while other connected detail recedes. The prompt
variant is not promoted; the preferred v1 guide stays unchanged. Three new writer
calls use 56,990 tokens, with no extra judge or rewriting stage. See the
[decision and evidence](../../research/rich_personas/methods/MEANING22_RESULTS_2026-11-29.md).

The [recipe 0.22 six-person report](../../artifacts/rich/gemma_child_health22_check/report.html)
uses six new children and the unchanged preferred Gemma v1 guide. A bounded
Swedish HBSC self-rated-health component now covers exact ages 11, 13 and 15,
with explicit historical school/register transport assumptions. All six people
complete and export, and 660 rich tests pass. Whole-portrait reading still finds
generic life material, repeated praise and formulaic fields; this is a grounding
and diagnostic checkpoint, not release acceptance. See the
[results and remaining work](../../research/rich_personas/methods/CHILD_HEALTH22_RESULTS_2026-11-29.md).

The [recipe 0.23 report](../../artifacts/rich/gemma_family23_check/report.html)
adds bounded SCB child-family grounding with the preferred Gemma v1 guide unchanged.
Eight of nine new development cases complete; the ninth fails when the component
editor tries to change a fixed occupation field. All 88 finished fields and 16
lists are preserved, and the complete-cohort exporter refuses the incomplete run.
All 676 rich tests pass. Whole-portrait reading still finds uneven prose and detail;
this is not release acceptance. See the [results and next work](../../research/rich_personas/methods/CHILD_FAMILY23_RESULTS_2026-11-29.md).

A [three-person paired note-voice diagnostic](../../artifacts/rich/gemma_first_person24_check/report.html)
keeps the preferred writer and fixed circumstances unchanged while generating new
ordinary and first-person life notes. All six portraits complete, but whole-portrait
reading prefers the control for Robert and Jenny and finds a mixed result for Erik.
The variant is not promoted; it did not change production recipe 0.23. The report preserves
all 66 texts and 12 lists, source traces and all 254,492 tokens of new usage. See
the [decision and parallel foundation findings](../../research/rich_personas/methods/FIRST_PERSON24_RESULTS_2026-11-29.md).

Recipe 0.24 now records model objections to fixed facts as unresolved cases and
checks that modeled components are not labeled empirical in the life ledger. The
preferred Gemma v1 writer remains unchanged; all 700 rich tests pass. A
[fresh three-person report](../../artifacts/rich/gemma_reliability24_fresh3/report.html)
contains two full eleven-field portraits and one saved life-stage failure. The
[reading and results](../../research/rich_personas/methods/RELIABILITY24_RESULTS_2026-11-29.md)
find useful work and family detail, but also generic explanatory prose, a
transported source year turned into a personal event and too many selected
writing priorities. The [targeted Robin/Ellen report](../../artifacts/rich/gemma_reliability24_check/report.html)
preserves an explicit fixed-fact model disagreement and an unreceipted prose
dispatch. Both incomplete runs correctly refuse complete-cohort export. A
separately checked [2024 BAS/YREG joint prototype](../../research/rich_personas/activity_status/BAS_YREG_JOINT_FIT_SPEC_2026-11-29.md)
remains inactive until 2025 transport and source-status meaning are resolved.

A [fixed-life comparison](../../artifacts/rich/gemma_low_pressure25_fixed2/comparison.html)
then tested fewer narrative priorities for Jenny and Emma while keeping facts,
life records and the v1 writer fixed. Both original portraits were preferred:
the thinner version lost Jenny's named children and became more formulaic.
[Results](../../research/rich_personas/methods/LOW_PRESSURE_SELECTION25_RESULTS_2026-11-29.md)
record the decision to reject that simple selection change. Work continues on
connected life material, source-year fidelity and metadata repair before any
fresh release evaluation.

An [opt-in recipe 0.25](../../research/rich_personas/methods/ORIGIN_REPAIR25_RESULTS_2026-11-29.md)
now repairs only a life ledger's explicitly wrong empirical-origin label, with
the raw response and exact correction retained for export replay. Christina's
archived first life response passes after one such metadata correction, without
changing its story details. A complete offline fixture exports all eleven fields
and its work profile; no new Gemma portrait has yet tested this version. The
default remains 0.24, and the preferred v1 prose and detail remain the writing
benchmark.

An [eight-person paired experiment](../../artifacts/rich/gemma_life_material_v1_fresh8/comparison.html)
keeps that writer prompt unchanged and tests revised life material against older
life records. The [new full portraits](../../artifacts/rich/gemma_life_material_v1_fresh8/report.html)
contain useful new actions and clearer family chronology, but do not consistently
improve individuality or prose. All eight backgrounds still open with birth,
upbringing or migration. Explicit family links now support arithmetic/count
checks; they do not validate the meaning of every event or the final prose.
The [four-worker diagnostic](../../artifacts/rich/gemma_styleguide_v3_fresh8_work_tether_v1/work_comparison.html)
improves title/workplace continuity but leaves one task mismatch unresolved.
These are development results, not a new accepted recipe. The work-order change
in the [work-before-life plan](../../research/rich_personas/methods/WORK_BEFORE_LIFE_PLAN.md)
is now implemented and tested in the following development experiment.

The earlier [complete eight-person report](../../artifacts/rich/gemma_notes_work_v1_replay8/report.html)
and [paired comparison](../../artifacts/rich/gemma_notes_work_v1_replay8/comparison.html)
keep the exact v1 writer while testing `--life-material concrete-notes
--work-before-life`. All 88 texts and 16 lists are preserved in the local export;
four workers have 19 task assignments using 14 distinct catalogue task IDs, shared with both life construction and
writing. Background openings vary more and work roles remain consistent, but
prose richness is not consistently better. Praise, thin passages and source-scope
errors remain, so this upstream material recipe is not promoted.

The [initial run](../../artifacts/rich/gemma_notes_work_v1_fresh8/report.html) retains
six completed people and two context-limit failures. Recipe 0.13 fixes narrow
reference/null validation defects and completes all eight by replaying unchanged
responses where possible. It does not rewrite the saved life material or claim
a fresh evaluation. The [coverage checkpoint](../../research/rich_personas/methods/COMPONENT_COVERAGE_CHECK_2026-11-29.md)
also records the statistical work still needed alongside prose development.

A subsequent [same-eight writer comparison](../../artifacts/rich/gemma_canonical_brief_v1_same8/report.html)
tests the optional `--writer-brief canonical` in recipe 0.14. It preserves every
source constraint and draft detail while removing redundant selection metadata.
All eight writer calls completed, but the shorter input did not improve portraits
consistently and introduced some regressions. The full writer input remains the
default; the preferred original v1 portraits remain the prose reference. See the
[experiment record](../../research/rich_personas/methods/CANONICAL_BRIEF_EXPERIMENT_2026-11-29.md)
for the fixed comparison and evaluation criteria.

A [paired test of complete prose examples](../../artifacts/rich/gemma_full_examples_v1_same8/report.html)
then keeps all eight full inputs unchanged and generates a fresh control and
example-assisted version. All sixteen finish; readings find some relationship
and history gains, but no consistent improvement in prose. The extra examples
remain research-only. Both arms use 4096 output tokens to fit the endpoint;
the production allowance remains 8192. A separate
[two-person thinking-prefix diagnostic](../../artifacts/rich/gemma_thinking_v1_probe2/report.html)
also completes, but zero reported reasoning tokens means activation was not
established. Neither experiment replaces the preferred v1 prose and detail.

The [adjacent-rules comparison](../../artifacts/rich/gemma_adjacent_statistics_v1_same8/report.html)
tests recipe 0.15's opt-in `--writer-brief adjacent`: existing statistical rules
move beside the observations they govern, while all life material and the v1
guide remain unchanged. All eight writers finish with the original 8192 allowance.
The inputs reconstruct exactly, but complete readings still find lost relationships,
generic praise and source-meaning errors. This option is not promoted as a writing
improvement. The [results](../../research/rich_personas/methods/ADJACENT_STATISTICS_RESULTS_2026-11-29.md)
separate implementation evidence from prose and population acceptance.

The [composition comparison](../../artifacts/rich/gemma_portrait_composition_v1_probe3/report.html)
tests permission to reuse concrete material, writing the overview last, and both
changes, against fresh v1 controls for three unchanged lives. All twelve responses
complete with the full 8192 allowance. Different variants help different people;
none meets the predeclared cross-person improvement screen, so no variant is
promoted. The report preserves all eleven fields, both lists, masked readings and
an explicit correction to a previous BMI-related review claim.

The [continuous-life comparison](../../artifacts/rich/gemma_continuous_life_v1_four/report.html)
contains eight complete new biographies for four people, using either fresh notes
or a continuous life account with the same fixed facts and v1 writer. All sixteen
responses complete, but the account candidate loses useful specificity and fails
the predeclared improvement screen. Concrete notes remain the development direction;
neither arm is certified for production. [Results and implications](../../research/rich_personas/methods/CONTINUOUS_LIFE_RESULTS_2026-11-29.md).

The [material-position comparison](../../artifacts/rich/gemma_material_position_v1_six/report.html)
contains twelve complete biographies for six people. Moving the same story details
to the end of the input improves only one whole portrait in the development
reading, so that option is not promoted. The preferred v1 prose and detail remain
the reference. A separate [PGSI label correction](../../research/rich_personas/methods/PGSI_SCOPE_CORRECTION_2026-11-29.md)
applies to new records: a screening class no longer implies absence of a clinical
diagnosis. It preserves sampling and archived inputs; its writing effect remains
untested.

The [four-setting Gemma comparison](../../artifacts/rich/gemma_decoding_v1_four/report.html)
contains sixteen complete biographies with identical inputs within each person.
Explicit thinking at temperature 0.7 has two modest whole-portrait preferences
and two ties; temperature 1.0 does not improve writing consistently. No setting
meets the predeclared improvement screen, so no production default changes.
All eleven fields and both lists, masked readings, exact receipts and measured
token costs are inspectable. The [results](../../research/rich_personas/methods/DECODING_RESULTS_2026-11-29.md)
retain the appreciated v1 direction and move the next checkpoint toward a broader
assessment of a frozen pipeline rather than further local prompt/settings tuning.

Component library 0.3.0 adds a [bounded scouting prior](../../research/rich_personas/everyday/SCOUTING_EVIDENCE_2026-11-29.md)
for ages 8–25. Its approximate source and unknown observation year remain visible;
the national membership count stays separate. The [updated coverage inventory](../../research/rich_personas/COVERAGE_STATUS.md)
records 156 registry rows / 116 enabled, without claiming complete population coverage.

Selector 0.3 fixes a loss of mixed fictional passages attached only to negative
statistical anchors. In the [Asha regression](../../artifacts/rich/gemma_styleguide_v3_asha_selection03/report.html),
the shoe incident returns without forcing it into the priorities or changing
sampled facts. Archived selector 0.2 runs remain readable and exportable.

The existing generation, seed, prose and merge commands now offer a source-traced
`grounded` mode for the next release. It samples SCB/FHM observations before calling
the writer, preserves unknown fields, and reviews Swedish prose against frozen
style examples. All eleven prose fields remain in the schema; fields without
evidence are empty. Statistical sampling, model review and population release
approval are separate checks.

See [the implementation and reproduction guide](../../docs/GROUNDED_PIPELINE.md),
[the generated sample report](../../artifacts/grounded/final12_revised/report/samples.html), and
[the sampler audit](../../artifacts/grounded/population_audit_allocation_v2_10000.json).
This is an explicit development mode; the existing default remains `legacy`.
It does not yet generate work-task profiles or claim that the synthetic joint
distribution is validated for a population release.

## v2 (preview)

`main` now holds v2, which rebuilds the dataset after an external quality review of v1. The last v1 commit is `1534856`. A preview is on Hugging Face at [RenaissanceLabsEU/swedish-personas-v2](https://huggingface.co/datasets/RenaissanceLabsEU/swedish-personas-v2); its card (`hub_v2/README.md`) has the numbers and the known limits.

| Step | Script |
|---|---|
| Review metrics (variety, conditioning, comorbidity) | `src/metrics.py` |
| SCB tables for names, background, education, occupation | `src/fetch_scb_v2.py` |
| Structured sampler | `src/structure.py`, used by `src/generate.py` |
| Occupation descriptions and job titles (JobTech Taxonomy) | `src/fetch_jobtech.py` |
| Seed records for the language model | `src/prose_seeds.py` |
| Task catalogue, work profiles and persona text | `src/prose_generate.py`, `slurm/prose_pilot.sbatch` |
| Merge, score and export | `src/prose_merge.py`, `src/export_hub.py` |

The rest of this README describes v1.

## At a glance

| | |
|---|---|
| **Personas** | 100,000, fictional, in Swedish |
| **Format** | 23 columns, following [Nemotron-Personas](https://docs.nvidia.com/nemo/datadesigner/dev-notes/designing-nemotron-personas) |
| **Geography** | all 21 counties (`lan`) and 290 municipalities (`kommun`) |
| **Demographics** | sampled from SCB's 2025 joint distribution of county, age, sex and marital status |
| **Health** | `healthcare_persona` from Socialstyrelsen and Folkhälsomyndigheten age and sex rates |
| **Generation** | fixed-seed, rule-based, no LLM, fully reproducible |
| **License** | data CC BY 4.0, code MIT |

## A persona

```json
{
  "uuid": "140ed6c27dd90d271bf3ea34828073ff",
  "professional_persona": "Arvid Ekström arbetar som systemutvecklare inom it och telekom i Luleå med fokus på programmering och systemdesign.",
  "healthcare_persona": "Arvid Ekström lever med högt blodtryck och ringer 1177 för råd innan han kontaktar vården.",
  "persona": "Arvid Ekström är nyfiken och provar gärna nya saker och föredrar små sällskap framför stora fester, med fikakulturen och att ta paus tillsammans som en självklar del av vardagen och släktforskning som en fast punkt i veckan i Luleå.",
  "cultural_background": "Arvid växte upp i Norrbotten. I vardagen märks fikakulturen och att ta paus tillsammans, och det lokala livet i Norrbotten präglas av Jukkasjärvi och Kiruna.",
  "skills_and_expertise_list": "['programmering', 'systemdesign', 'versionshantering', 'kodgranskning']",
  "hobbies_and_interests_list": "['släktforskning', 'svampplockning', 'löpning', 'simning']",
  "career_goals_and_ambitions": "Arvid överväger att byta bransch inom några år.",
  "sex": "Man",
  "age": 38,
  "marital_status": "ogift",
  "household_type": "sambo med hemmavarande barn",
  "education_level": "gymnasieexamen",
  "occupation": "systemutvecklare",
  "kommun": "Luleå",
  "lan": "Norrbotten",
  "country": "Sverige"
}
```

## Quick start

```python
from datasets import load_dataset

ds = load_dataset("birgermoell/swedish-personas", split="train")
print(ds[0]["healthcare_persona"])
```

A companion table, `data/swedish_personas_100k_conditions.parquet`, lists each sampled condition keyed by `uuid`.

This repository does not contain real person records. The prose is template generated, not LLM generated. A synthetic record can coincidentally resemble a real person; do not use it to identify or make decisions about anyone.

## Reproduce

```bash
python3 -m pip install -r requirements.txt
python3 src/fetch_scb.py
python3 src/fetch_health.py
python3 src/generate.py --size 100000 --seed 20251005
python3 src/validate.py
python3 src/make_site_data.py
python3 src/make_map_data.py   # dot map for the website (downloads municipality outlines)
python3 src/make_og_image.py   # social preview image
```

The SCB download step requires internet access. It writes the exact source cells to `data/` with the table URL and retrieval date in `data/source.json`. The generation step writes `data/swedish_personas_100k.parquet` and `data/generation_report.json`. The same source files, Python version and seed produce the same sample. Parquet output may differ byte for byte across Arrow versions.

## Fields

`uuid`, `professional_persona`, `healthcare_persona`, `sports_persona`, `arts_persona`, `travel_persona`, `culinary_persona`, `persona`, `cultural_background`, `skills_and_expertise`, `skills_and_expertise_list`, `hobbies_and_interests`, `hobbies_and_interests_list`, `career_goals_and_ambitions`, `sex`, `age`, `marital_status`, `household_type`, `education_level`, `occupation`, `kommun`, `lan`, `country`.

The columns follow [Nemotron-Personas](https://docs.nvidia.com/nemo/datadesigner/dev-notes/designing-nemotron-personas) (as in Nemotron-Personas-France), with `kommun` (municipality) and `lan` (county) as the Swedish locale fields. As in Nemotron, names and personality scores are not columns, but each persona text names the person. The `*_list` columns are stringified lists. `sex` is SCB's registered binary sex, not gender identity; texts use han/hon accordingly. Ages of 100 and above are `age=100`. `occupation` is `not_in_workforce` for children, students, pensioners and others without an assigned job. `household_type`, `education_level`, `occupation` and all prose are rule-based and **not** calibrated to SCB.

## Health information

`healthcare_persona` (a column in Nemotron's Data Designer persona set, omitted from the public France release) describes health conditions and patient behaviour in one sentence. Conditions are drawn from two open Swedish sources, fetched by `python3 src/fetch_health.py` (see `data/health_source.json`):

- **Socialstyrelsen**, [statistics database, diagnoses in inpatient and/or specialised outpatient care](https://sdb.socialstyrelsen.se/if_dia_sluten_oppen/), 2024: patients per 100,000 by 5-year age band and sex for 44 ICD-10 codes (heart disease, stroke, COPD, cancers, osteoarthritis, dementia, ADHD, autism, Crohn's, psoriasis and others). This measures people seen in specialist care in a year, **not** total prevalence; conditions managed in primary care are under-counted.
- **Folkhälsomyndigheten**, [National Public Health Survey](https://fohm-app.folkhalsomyndigheten.se/Folkhalsodata/pxweb/sv/A_Folkhalsodata/A_Folkhalsodata__B_HLV/), 2024: self-reported shares by age band (16-29, 30-44, 45-64, 65-84, 85+) and sex for people aged 16+ (allergy, asthma, diabetes, high blood pressure, eczema, headache, incontinence, back and musculoskeletal pain, obesity, severe anxiety, doctor-diagnosed depression, severe sleep problems). Under-16s use the Socialstyrelsen rates only.

Each persona's conditions are independent draws from the rate for its age and sex, so there is no comorbidity structure (for example, diabetes does not raise the chance of high blood pressure), and 16-17-year-olds use the 16-29 survey band. The companion file `data/swedish_personas_100k_conditions.parquet` lists the sampled conditions (`uuid`, `source`, `code`, `condition`) and is not part of the Nemotron schema. `validate.py` checks that observed condition counts match the source rates for every condition expected at least 200 times. This is synthetic data for prototyping and language work, not for clinical or epidemiological inference.

## Method and limitations

1. Query [SCB table 000007ME, 2025](https://www.statistikdatabasen.scb.se/pxweb/en/ssd/START__BE__BE0101__BE0101A/BefolkningCKM/) for all counties, non-overlapping ages 0–99 and 100+, registered sex and marital status.
2. Sample 100,000 combinations with probabilities proportional to the returned joint counts. Sample a municipality within its county from municipality total counts.
3. Generate remaining fields with rules in [`src/generate.py`](../../src/generate.py) using a fixed random seed. No source record or personal data is used.

SCB applies statistical disclosure control to the 2025 table, so source cells may not add exactly to published totals. A random sample has ordinary sampling variation. Municipality is conditionally sampled by county **without** preserving age or marital distributions by municipality. Birthplace, education, employment and occupation are illustrative; do not treat their frequencies or correlations as measured Swedish population facts. The prose is varied but formulaic. These records are suitable for interface prototypes, test data and language experiments, not for population inference, fairness certification or decisions about people.

## Licenses and attribution

The dataset is released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with attribution to **Statistics Sweden (SCB)** for source statistics and to this project for the synthetic transformations. Health rates: Socialstyrelsen (diagnoses in inpatient and specialised outpatient care, 2024) and Folkhälsomyndigheten (National Public Health Survey, 2024), cited as sources. Population source: Statistics Sweden, *Population by region, marital status, age and sex*, 2025, table 000007ME. The generator and website code are MIT licensed. See [LICENSE-DATA](../../LICENSE-DATA) and [LICENSE-CODE](../../LICENSE-CODE).

## Publishing

The site in `docs/` is deployable via the included GitHub Pages workflow. Once GitHub CLI authentication is available, create a public repository and push this directory. Enable GitHub Pages with **GitHub Actions** as the build source. To upload the dataset to the personal Hugging Face account currently authenticated in the environment, run:

```bash
python3 src/publish_hf.py
```

The publishing script refuses to upload until the Parquet release contains exactly 100,000 rows. It never stores a token in the repository.

## Dependent names in the rich pipeline

New recipe 0.30 runs use a versioned conditional name-family model. Names and
surnames share an inspectable dependency, with rare combinations retained and
all source/model assumptions recorded. See [implementation and limitations](../../docs/NAMING_DEPENDENCIES.md)
and the [validation report](../../reports/naming-validation-2026-11-30/report.html).
Historical runs can be reproduced with `--name-model independent`.


## Complete-vocabulary name evidence

The new opt-in `--name-model evidence` path processes all 122,876 source
name-and-role entries and arbitrary unseen spellings. It preserves original
names, records evidence and uncertainty, and preserves intended name marginals.
A trained byte encoder and pretrained multilingual baseline are inspectable;
uncalibrated predictions remain excluded from pairing. See the
[interactive evidence report and graph](../../reports/name-evidence-2026-11-30/report.html)
and [implementation, validation and remaining evidence gaps](../../docs/NAME_EVIDENCE_HIERARCHY.md).
