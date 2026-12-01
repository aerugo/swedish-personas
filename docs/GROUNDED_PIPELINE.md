# Source-grounded Swedish prose pipeline

Grounded mode connects the repository's population generation, prose-seed,
inference and merge commands. It samples new people from documented statistical
inputs, assigns narratable facts to fields, and asks a model to phrase those
facts in contemporary Swedish. Population generation does not reuse the 36
manually authored people from the earlier language pilot.

This document describes implemented behavior, observed development-run outcomes
and remaining limits. A twelve-person sample cannot establish that the generated
population represents Sweden. The texts have not received Swedish human-reader
approval. The outcome summary below links to the actual JSON receipts and HTML
report.

## Architecture

| Stage | Implementation | Responsibility |
| --- | --- | --- |
| Population and statistical facts | `src/grounded_population.py` | Sample traceable source cells and retain definitions, probabilities, draws, dependencies and unknowns. |
| Limited everyday observations | `src/grounded_ulf.py` | Add source-supported leisure, financial or wellbeing observations under an explicit selection policy. |
| Existing structured-data entry point | `src/generate.py --mode grounded`, `src/grounded_io.py` | Write the legacy Parquet structure plus the complete factual ledger. |
| Existing prose-seed entry point | `src/prose_seeds.py --mode grounded` | Extract existing factual seeds without adding personality, leisure suggestions, healthcare contacts or random opening templates. |
| Eleven-field writer and review | `src/grounded_prose.py`, invoked through `src/prose_generate.py --recipe grounded` | Render only assigned facts, check every fact/field pair, and make bounded repairs to the same person. |
| Inference transport | `src/inference_client.py` | Call an explicitly selected model through the authorized NVIDIA endpoint or a local compatible endpoint. |
| Target comparison | `src/review_grounded_targets.py`, `src/evaluate_grounded.py` | Compare the resulting prose with frozen authored writing examples and produce an inspectable report. |
| Existing merge entry point | `src/prose_merge.py` | Merge a complete, reviewed cohort while retaining factual and inference sidecars. |

Legacy mode remains the default in the existing CLIs. Use the explicit grounded
flags below. Grounded factual seeds cannot silently enter the legacy prose path.
The grounded prose command rejects legacy catalogue and taxonomy options.

## Population definition and evidence

The core population is Sweden's registered population in 2025. Statistical
sources are aggregate counts or survey estimates. Synthetic people are sampled
from these aggregates; they are not reconstructed individual respondents.

The checked source registers are
[`data/grounded_sources/manifest.json`](../data/grounded_sources/manifest.json)
and [`data/grounded_ulf/manifest.json`](../data/grounded_ulf/manifest.json).
They identify publisher URLs, table definitions, reference years, coverage,
queries and cache hashes. The sampler verifies the pinned files before use.
The [core source notes](../data/grounded_sources/README.md) describe the source
population and conditioning in more detail.

| Attribute | Implemented statistical assignment | Important boundary |
| --- | --- | --- |
| County, age, registered sex, civil status | Joint SCB population cell, 2025 | Registered sex does not establish pronouns or gender identity. Legal marriage does not establish partner gender or household composition. |
| Municipality | Municipality population share within the selected county | Independent of age, sex and civil status within county; municipality-specific demographic joints are not reconstructed. |
| Birth background | County × age × registered-sex cell, 2025 | No inferred language, ethnicity, religion, parental nationality or country of birth beyond the supplied category. |
| Highest completed education | County × age × registered-sex cell, 2025 | Preserve completion, highest level, duration intervals and unknown categories. Education and background are independently sampled within the demographic stratum. |
| Employee-register inclusion | National 2024 employee numerator divided by matching 2024 population denominator, conditional on age band, education and registered sex | These are employee-register counts, not all employment. The complement does not identify retirement, unemployment, self-employment or study. The rate is transported to the 2025 population. |
| Occupational group | National 2024 employee distribution conditional on age band, education and registered sex | A group containing several titles does not support selecting a definite title, workplace or weekly task allocation. |
| Industry | Conditional on occupational group, age band and registered sex | No inferred municipality-specific employer or individual workplace size. |
| Health observation | One available FHM 2024 indicator selected independently of its outcome, then sampled from the applicable age/sex rate | Preserve self-report and the exact question's scope. Do not infer disability, comorbidity, treatment, daily impact or general health. |
| Leisure observation | One of three ULF 2025 indicators: weekly outdoor activity, sport/exercise, or book reading during the preceding year | Selection is editorial coverage policy. A negative threshold does not mean the activity never happens. |
| Financial or wellbeing observation | One ULF 2025 topic, with a categorical draw between its measured positive, difficult and residual categories | Residual categories remain uninterpreted. The wellbeing question concerns the previous four weeks, not enduring personality or a whole life. |
| Fictional name | Historical, truncated SCB name distributions | A naming aid, not a calibrated joint distribution with ancestry, municipality or identity. |

Survey confidence intervals or published error margins remain in the evidence.
Point estimates drive the current draws; those intervals do not remove
nonresponse, dependence or year-transport uncertainty. Missing or suppressed
survey values are not interpreted as zero.

Age 100+ remains an open interval. The legacy integer `age=100` is its lower
bound; `identity.age_label="100 år eller äldre"` and
`identity.age_is_lower_bound=true` preserve that meaning for writing and review.
It must not become an exact age or an exact birth year.

Pronouns, gender identity, sexual orientation, partner gender, unsupported
household details, disability, religion, politics and criminal history remain
unknown. This applies equally to unsupported majority and minority assumptions.
No crime, trauma, happiness or aspiration quota exists. The sampler does not
target a preferred mixture of admirable or difficult people.

## Observation policy is separate from prevalence

The health module selects an available indicator before drawing its outcome.
The ULF module selects one leisure question and one of economy/wellbeing before
drawing outcomes. All selected outcomes, including negatives and residuals, stay
in the assignment ledger. Only supported positive thresholds or explicitly
described categories become narratable facts.

These selection rules are design choices, not measured disclosure probabilities.
For example, the proportion of biographies mentioning weekly reading is not
the population prevalence of weekly reading: only some people were assigned
that observation. An unmentioned condition or activity remains unknown. The
current modules do not establish the joint distribution of health, finances,
leisure, education and occupation.

This limited observation policy prevents a prompt from asking every person for
something to say about every life domain. Expanding it requires new source
definitions and an explicit dependence/observation policy, not an instruction
to make the biographies more interesting.

## All eleven fields and unknown semantics

The writer and merged schema support exactly these eleven narrative fields:

| Field | Admissible material |
| --- | --- |
| `persona` | Only facts explicitly selected for the main portrait. |
| `cultural_background` | Supplied background facts; no inferred customs, beliefs or language. |
| `professional_persona` | Supplied education, employment or occupational information with category boundaries preserved. |
| `skills_and_expertise` | Explicitly sourced abilities at their stated level; education alone is not expertise. |
| `hobbies_and_interests` | Supplied activities and frequency; no inferred passion or coping function. |
| `career_goals_and_ambitions` | Explicit wishes, considerations, decisions or plans, preserving those distinctions. |
| `sports_persona` | Supplied sport or movement; no inferred motivation, health or membership. |
| `arts_persona` | Supplied cultural activity; no inferred sophistication, creativity or lifelong interest. |
| `travel_persona` | Supplied travel facts with past activity, commuting and future plans distinguished. |
| `culinary_persona` | Supplied food practices; no inferred heritage, morality or cooking ability. |
| `healthcare_persona` | Supplied health or care facts; no invented contacts, diagnosis or treatment. |

Every fact has an ID, text, assigned `fields`, registered `source_ids`, and
`provenance`. Every field has one explicit state:

- `known`: it has assigned narratable facts, all of which must appear in that field.
- `undisclosed`: no narratable fact was assigned; output is the empty string. This does not assert that a fictional respondent refused disclosure.
- `not_applicable`: the upstream contract deliberately excludes the domain; output is the empty string.

Only `known` fields and their own facts enter the writer prompt. Code adds empty
legacy keys after generation. A true fact assigned to a different field cannot
silently fill an empty field or enrich the main biography. Facts deliberately
assigned to two fields must appear in both.

The revised allocation puts highest completed education in the professional
field and structured record, without requiring it in the main biography.
This is a uniform information-placement rule, independent of a person's
demographics, emotional tone or review score. It changes mention frequency,
not education prevalence. The full profile consists of the structured record
and its relevant narrative fields; the main biography is an introduction.

The schema's capacity to write all eleven fields is not a claim that current
statistics populate them all. Skills, ambitions, travel and food information
can remain empty. No prose is generated merely to satisfy a minimum length,
number of topics or mandatory list size.

`skills_and_expertise_list` and `hobbies_and_interests_list` are auxiliary arrays.
They are extracted deterministically from optional sourced `fact.list_values`,
never inferred from generated prose. A label must occur in its source fact's
text, and the fact must be allocated to the corresponding narrative field.
Unsupported lists remain empty.

## Swedish writing recipe

Recipe `grounded-swedish-1.2.1` asks for contemporary, idiomatic third-person
Swedish. It permits short texts when the input is sparse. It preserves supplied
happiness, difficulty, enthusiasm and uncertainty without manufacturing an
emotional arc, character judgment, motive, cause or uplifting ending.

The current development changes address repeated full names, rigid register
phrasing and grammatical municipality names. After the first mention, a first
name or a clear name-free clause often works. Unknown pronouns remain unknown;
the model must not infer `han`, `hon` or `hen` from a name or registered sex.
Repeated full names receive a contextual diagnostic, not an automatic rejection.

The writer can change grammatical form without changing factual scope:
`Stockholm kommun` can become `Stockholms kommun`. A deterministic helper now
supplies the grammatical municipality phrase and checks the output before
model review. It follows [Lantmäteriet's place-name guidance](https://www.lantmateriet.se/contentassets/dfa8f9e09e494c75b2a1ffcf0c3bf0c3/praktiska_skrivrad.pdf),
including the exceptions Falu and Kalmar. Vowel endings stay unchanged in these
fixed names: Eskilstuna kommun, Norrtälje kommun, Värnamo kommun and Landskrona
kommun. The fallback is `kommunen X`. Incorrect forms and doubled punctuation
after `m.fl.` trigger the same bounded repair mechanism, without rewriting the
stored source facts. The model cannot turn a municipality
into a specific town, neighbourhood or address. Likewise, it may phrase an
education category naturally while preserving **highest completed education**
and its duration range. It cannot select a single job title from an aggregate
occupational group.

Short newly authored examples illustrate sentence flow. The prompt does not
send museum biographies or the 36 pilot people as factual material for new
people. Qualitative Swedish reference writing informs language; its topics and
demographics are not population weights. Sparse statistics can support clear
prose without supporting the rich individual histories of the earlier authored
examples.

## Inference, review and provenance

The recorded twelve-person run uses:

| Role | Model ID | Settings |
| --- | --- | --- |
| Writer and targeted repair | `nvidia/google/gemma-4-31b-it` | Temperature 0.7; maximum 5,000 output tokens per call. |
| Fact and writing reviewer | `azure/anthropic/claude-sonnet-4-6` | Temperature 0; maximum 8,000 output tokens per call. |
| Separate target-style comparison | Explicitly selected model; commands below use `azure/anthropic/claude-sonnet-4-6` | Separate request, rubric and receipt; this is not an independent human evaluation. |

The authorized remote endpoint is `https://inference-api.nvidia.com/v1`.
Credentials come from `--key-file` or `PERSONAS_KEY_FILE`; the file is read as
data, not executed. Remote redirects are refused. Credential values and HTTP
authorization headers are excluded from generation receipts. Local compatible
endpoints can be used for testing.

The writer's factual checks are separate from statistical validation. The
reviewer receives identity, the facts allocated to each field and the candidate
texts. It must cover every `(fact_id, field)` pair, all four identity attributes,
unsupported claims, unresolved factual questions and every active field's style.
Code verifies checklist coverage and exact output quotations. Code computes
acceptance from those entries rather than trusting a model's overall pass flag.

Provisional style thresholds are natural Swedish ≥4, register fit ≥4 and
sentimental embellishment ≤2 on their respective five-point scales. They are
engineering thresholds, not calibrated human-reader scores. The reviewer can
still miss omissions or misjudge language. A well-formed receipt proves that
the review contract was followed, not that every conclusion is correct.

Each logical writer, repair and judge call stores its messages, generation
settings, raw response text, selected response metadata and hashes. A single
outer JSON code fence can be removed deterministically; that normalization is
recorded and the original response is retained. Duplicate keys, arbitrary
surrounding prose and extra/missing output fields fail validation.

The run manifest binds the cohort, model IDs, endpoint, repair limit, Python
version and relevant source-code hashes. Each result retains the full factual
dossier, input/output hashes, reviewer result and attempt history. A changed
candidate cannot inherit the preceding candidate's assessment.

The transport may retry transient HTTP failures up to three attempts for the
same request, including `socket.timeout` on Python 3.9. Successful-call receipts
retain sanitized retry diagnostics, elapsed time, timestamp and request hash.
The writer stores only approved metadata fields; it excludes headers and
arbitrary debug state. An exhausted writer call stores the error class without
the raw exception body. The target-comparison runner retains the sanitized
transport response returned by the client. These are distinct audit levels.

## Repairs, failures and complete-cohort merge

Writing permits at most two repair calls by default. Only failing fields are
rewritten; the same facts, person and source draws remain fixed. The complete
candidate is reviewed again. An invalid judge response receives one format
retry, then fails closed. Unresolved review issues cannot silently count as a
pass.

The output records every attempted person, including failures. Resuming an
identical run skips both completed successes and completed failures. It does
not silently give difficult people new biographies until they pass. A changed
recipe, configuration or input requires a fresh output path, preserving the
earlier run. A new run should use the same factual cohort when evaluating a
writing change.

The grounded merge requires exactly the complete source cohort: no missing,
duplicate, foreign, failed or unreviewed records. It verifies dossier binding,
text hashes, field states, auxiliary labels, companion tables and passing
semantic receipts. Prose cannot overwrite structured attributes. If any person
fails, the complete-cohort merge stops rather than dropping that person and
changing population composition.

Successful merge writes the legacy Parquet plus `_seeds.parquet`,
`_conditions.parquet`, `_grounded_seeds.jsonl`, `_grounded_prose.jsonl` and
`_provenance.json`. Health observations remain in the factual ledger; the
conditions companion is intentionally empty because the pipeline does not
invent an exhaustive diagnostic record. Downstream consumers need the evidence
sidecars to understand unknowns and measurement scope.

The existing `metrics.py` and `validate.py` commands now detect grounded
sidecars. Metrics use explicit known/unknown denominators. Validation replays
the recorded statistical draws and checks delivered texts, lists and current
language rules against their receipts. It does not apply legacy assumptions
that every person has an occupation, household description or professional text.

## Reproduce the twelve-person run

Run from the repository root with dependencies from `requirements.txt`
installed. The paths below are the recorded `artifacts/grounded/final12_revised` delivery
and use seed `2026112802`. Existing deliveries are protected from overwrite;
use a fresh directory for a separate reproduction. Sampling is deterministic
for pinned code and inputs. Remote text generation is not promised to be
bit-for-bit deterministic.

Set the credential-file location without placing the credential itself in a
command or document:

```sh
export PERSONAS_KEY_FILE="/path/to/inference-key.txt"
```

Generate the source cohort, including the ULF observation extension, and extract
the same seeds through the real repository entry points:

```sh
python3 src/generate.py --mode grounded --size 12 --seed 2026112802 \
  --output artifacts/grounded/final12_revised/structured.parquet

python3 src/prose_seeds.py --mode grounded \
  --data artifacts/grounded/final12_revised/structured.parquet \
  --out artifacts/grounded/final12_revised/seeds.jsonl
```

Generate and review all twelve people:

```sh
python3 src/prose_generate.py \
  artifacts/grounded/final12_revised/seeds.jsonl \
  artifacts/grounded/final12_revised/prose.jsonl \
  --recipe grounded \
  --url https://inference-api.nvidia.com/v1 \
  --model nvidia/google/gemma-4-31b-it \
  --judge-model azure/anthropic/claude-sonnet-4-6 \
  --workers 2 --max-repairs 2
```

The grounded writer uses its recorded recipe temperatures above; the legacy
`--temperature` option does not override them. Omitting `--judge-model` produces
explicitly unreviewed text, which the grounded merge refuses.

Run the larger sampler implementation check, then attach a descriptive audit
of the exact twelve sampled people. The report keeps these denominators separate:

```sh
python3 src/audit_grounded.py --size 10000 --seed 2026112899 \
  --out artifacts/grounded/population_audit_allocation_v2_10000.json

python3 - <<'PY'
import json
from pathlib import Path
import sys
sys.path.insert(0, "src")
from grounded_population import audit_population
from grounded_ulf import audit_ulf

run = Path("artifacts/grounded/final12_revised")
rows = [json.loads(line) for line in (run / "seeds.jsonl").read_text().splitlines() if line.strip()]
audit = json.loads(Path("artifacts/grounded/population_audit_allocation_v2_10000.json").read_text())
audit["prose_sample"] = {"population": audit_population(rows), "ulf": audit_ulf(rows),
                         "note": "Twelve people; descriptive only, not representative or a rare-category coverage test."}
(run / "population_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n")
PY
```

Compare with the frozen authored targets in a separate model call, then render
the report with all eleven fields, evidence and target examples:

```sh
python3 src/review_grounded_targets.py \
  --input artifacts/grounded/final12_revised/prose.jsonl \
  --out artifacts/grounded/final12_revised/target_reviews.jsonl \
  --model azure/anthropic/claude-sonnet-4-6 --workers 2

python3 src/evaluate_grounded.py \
  --input artifacts/grounded/final12_revised/prose.jsonl \
  --judgments artifacts/grounded/final12_revised/target_reviews.jsonl \
  --population-audit artifacts/grounded/final12_revised/population_audit.json \
  --output-dir artifacts/grounded/final12_revised/report
```

The report is `artifacts/grounded/final12_revised/report/samples.html`; machine-readable
findings are in `evaluation.json`. Without `--judgments`, the evaluator can
render a report but labels target comparison as not run.

If every record has a valid passing writing receipt, perform the full merge:

```sh
python3 src/prose_merge.py \
  artifacts/grounded/final12_revised/prose.jsonl \
  artifacts/grounded/final12_revised/personas.parquet \
  --data artifacts/grounded/final12_revised/structured.parquet

python3 src/validate.py artifacts/grounded/final12_revised/personas.parquet
python3 src/metrics.py artifacts/grounded/final12_revised/personas.parquet \
  --json artifacts/grounded/final12_revised/metrics.json
```

Repository regression checks:

```sh
python3 -m unittest discover -s tests -v
```

For any new run, consult its actual
`prose.jsonl.summary.json`, review receipts, evaluation and merge provenance.

## Target comparison and rollout limits

The frozen examples in
[`tests/fixtures/grounded_style_targets.json`](../tests/fixtures/grounded_style_targets.json)
are authored fictional style references. Their same-sex relationships, health,
activities or emotional circumstances are not demographic targets. Some have
informed prompt development. The twelve people were initially a fresh draw but
became an iterated development cohort after inspection and recipe changes.
They are not an untouched holdout. A future untouched cohort and a frozen recipe
are needed for holdout evidence.

The comparison separates sentence-level style from richness. A sparse biography
can be idiomatic and faithful while lacking the concrete life history of an
authored example. Phrase counts, name repetition and sentence lengths are
diagnostics, not proof of realism. A rubric change must be recorded; percentages
under different rubric versions are not a controlled before/after comparison.

The implementation still has these release limits:

- The supported conditional marginals do not establish a full Swedish joint population model. Larger implementation audits must preserve source strata, uncertainty and negative/residual assignments.
- Twelve people are suitable for inspecting the pipeline, not estimating prevalence, checking rare-category coverage or choosing demographic quotas.
- Source coverage does not currently support rich biographies in every field. Expanding coverage requires sourced variables and an explicit model of dependencies and observation, rather than more inventive prose.
- Grounded mode returns `work_profile=null`. Catalogue task selection, individual workplace detail, task percentages and RL environments require a separately designed and validated task-assignment module. Legacy work-profile generation is not presented as statistically calibrated.
- Human Swedish evaluation remains required. Use blinded readers, identical facts across recipe comparisons, explicit assessments of fidelity, idiom, narrator register, unnecessary sentiment and flow; preserve disagreements rather than treating a model judge as the reader.
- Check whether review and repair burden differs across demographic groups and source categories. Keep failed people visible and repair the same cohort; never achieve attractive scores by filtering difficult biographies.
- Validate downstream handling of empty strings, null attributes and provenance sidecars before a release. A passing writing review or merge does not grant population release approval.

## Observed run outcomes

The recorded development run is
[`artifacts/grounded/final12_revised/report/samples.html`](../artifacts/grounded/final12_revised/report/samples.html).
It uses the repository's real generate, seed, write, merge, validate and metrics
commands. All twelve people from seed `2026112802` were retained.

| Check | Observed result | Meaning |
| --- | --- | --- |
| Repository regression tests | 97 passed | Tests cover source sampling, observation policy, inference transport, writer/reviewer contracts, target evaluation, merge and legacy CLI integration. |
| Writer and factual review | 12 of 12 accepted; one writing repair and three judge-format retries | All attempts remain in the receipts. Acceptance is a model-reviewed engineering gate. |
| Merged artifact | 12 rows; zero dropped | Source draws replayed exactly; artifact integrity passed. |
| Narrative coverage | 37 populated fields, 95 empty fields, 75 assigned fact/field pairs | All eleven keys exist per person. Empty fields denote absent evidence, not absence of the activity or trait. |
| Separate target-style model review | 11 `meets_target`, 1 `revise`; 36 of 37 populated fields `meets_target` | The raw judgments are retained. They are not human-reader scores. |
| Separate target factual review | `no_issue_found` for all 12 | No issue found by this reviewer, not proof of factual completeness beyond the supplied dossier. |
| Target richness comparison | `less_detail_in_source` for all 12 | These sourced sketches do not match the individual life detail in the authored reference biographies. |
| Larger sampler regression audit | 10,000 people; 544 demographic/employment checks and 9 ULF checks passed | Implementation checks against the specified conditional probabilities; not full joint-population certification. |

The one target-style `revise` verdict concerns Eva's exercise fact appearing in
both the main biography and the sports field. The reviewer found the sentences
idiomatic and faithful, but objected to repetition. That fact was deliberately
assigned to both fields. The independent agent review therefore disputes this
as a blocking defect; the original model verdict remains unchanged. Do not
turn this disagreement into a claimed 12/12 model pass.

The independent agent read of all 37 populated fields found no clear added,
omitted or materially altered fact. It still identifies category-heavy adult
professional prose, very sparse child portraits, and one optional sentence split
for clarity in Daniel's biography. This is also not a native human evaluation.
The fixed sample contains five children. Neither its age composition nor its
absence of a sampled financial-hardship observation was adjusted after inspection.
In particular, Cramér's V in its descriptive metrics uses only four complete
occupation/education pairs and cannot demonstrate improved occupational fit.

Iteration evidence is preserved in `artifacts/grounded/dev01/` and
`artifacts/grounded/final12/`. Actual defects fixed during development included
optional identity-key handling, municipal-name inflection, doubled punctuation,
Python 3.9 socket-timeout retries, and inconsistent judge status/explanation
pairs. The final allocation also moved education out of the compulsory main
biography into the professional field. The
[`allocation proof`](../artifacts/grounded/final12_revised/allocation_revision_proof.json)
confirms identical structured records and statistical assignments for the twelve
people; the larger audit confirms unchanged assignments across 10,000 people.
Earlier failures were preserved, not discarded or resampled. Because these
people informed revisions, this is development evidence, not a holdout score.

Machine-readable evidence:

- [Validation](../artifacts/grounded/final12_revised/validation.json) and [descriptive metrics](../artifacts/grounded/final12_revised/metrics.json).
- [Target comparison](../artifacts/grounded/final12_revised/report/evaluation.json), [independent agent read](../artifacts/grounded/final12_revised/independent_style_review_final.json), and [review disagreements](../artifacts/grounded/final12_revised/independent_target_review_disagreements_final.json).
- [10,000-person audit](../artifacts/grounded/population_audit_allocation_v2_10000.json).

Population-release approval and native Swedish reader approval remain false.
Grounded work profiles remain null. The implemented pipeline is a working,
inspectable development path; rich biographies across every field still require
broader sourced inputs and validation.

## Separate rich-input capability check

The [paired rich-fixture report](../artifacts/grounded/rich_fixture_check/samples.html)
tests the same frozen writer on four fixed fictional fact sets from the earlier
authored examples. It shows the new output beside the original target in every
field. The writer received facts only, without the target prose. These inputs
are explicitly marked `statistical_evidence=false`, are stored separately, and
never enter the twelve-person cohort, merge or population counts.

This check covers 113 authored facts, 114 fact/field assignments and 40 populated
fields. All four passed the internal model review; Henrik needed one bounded
repair after the reviewer caught an invented causal link between salary and
housing affordability. The separate paired comparison returned two
`meets_target` and two `revise` verdicts. All four were judged to have comparable
supported detail. The same writer can express the richer inputs with much more
individuality, but those details come from authored fixtures, not newly sourced
population variables.

One real language defect remains: Henrik's culinary field copies the awkward
source phrase “laga en långsam gryta”. The original target's “laga en gryta som
får koka länge” is more idiomatic. The internal reviewer missed this. The paired
review caught the language issue but also confused the target's wording with
the actual source fact when assessing fidelity. Agnes's revision verdict concerns
phrasing preferences such as repeated “kan”, which the independent agent read
does not regard as a material defect. Raw judgments, the real language miss and
these disagreements are all preserved; none was silently converted into a pass.
No production recipe, rubric or target was changed to improve these four scores.

This remains development evidence. It establishes neither universal language
consistency nor human approval, and it does not close the production sampler's
source-coverage gap.
