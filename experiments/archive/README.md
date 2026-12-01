# Archived research implementations

These nineteen relocated modules supported explicit experiments and are outside the
current generation path. Moving them does not promote or erase their results.
The [migration map](migration.json) records old/new paths and before/after hashes;
the inherited source snapshot preserves their original files.

| Mechanism | Archived modules | Existing explicit driver |
| --- | --- | --- |
| Alternative life material | `rich_life_account`, `rich_action_material` | `research/rich_personas/methods/continuous_life_run.py`, `action_material_run.py` |
| Focused or sampled material | `rich_focused_material`, `rich_material_sampling`, `rich_material_questions` | `focused_material_run.py`, `compact_material_run.py`, `material_questions_run.py` in the same methods directory |
| Authored examples and realizations | `rich_material_examples`, `rich_material_realizations` | `material_examples_run.py`, `everyday_realizations_run.py` |
| Presentation, priority and timing | `rich_material_position`, `rich_priority_view`, `rich_timeline_view`, `rich_writer_dossier` | `material_position_run.py`, `priority_refs_run.py`, `timeline_view_run.py`, `readable_dossier_run.py` |
| Alternative final writing | `rich_writer_fiction_scope`, `rich_writer_focus`, `rich_writer_stages`, `rich_prose_assembly` | `fiction_scope_run.py`, `inclusion_framing_run.py`, `staged_final_writer_run.py`, `prose_assembly_run.py` |
| Semantic/personality research | `rich_measurement_contracts`, `rich_personality_context`, `rich_personality_items` | `measurement_contract_run.py`; `research/rich_personas/personality/defined_context_run.py`, `item_persona_run.py` |
| Cohort candidate selection | `rich_selection` | Offline tests; no current production caller |

Research drivers stay at their established paths beside their protocols and
readings. They import these modules explicitly as `experiments.archive.*`.
Current source modules do not import the archive. Package initialization performs
no filesystem work, changes no import paths and starts no experiment.

From the repository root, run all archive regression checks:

```sh
PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 \
  .venv-names/bin/python -m unittest discover -s tests/experimental -t tests -v
```

Inspect an explicit driver without dispatching model requests:

```sh
.venv-names/bin/python research/rich_personas/methods/material_position_run.py --help
.venv-names/bin/python research/rich_personas/methods/continuous_life_run.py --help
```

Follow that experiment's protocol and CLI for a new run. These are research
tools with different inputs, budgets and artifact requirements, not alternative
release commands. Tests exercise preparation, fake transport, receipt validation
and zero-call resume; no live inference was used to verify this relocation.

New experiments explicitly include archive implementations in their source
snapshots. Existing manifests retain their original code hashes and are never
rewritten to accept the relocated code. An exact historical replay must use its
frozen code/input snapshot. A current driver correctly refuses a stale frozen
configuration; copying an old receipt into a new run is not reproduction.

The [history index](../../docs/history/README.md) links the experimental readings,
including negative results. Runtime statistical models, source evidence and the
accepted rich-pipeline mechanisms remain in their current locations.

## Compatibility repairs found during relocation

The continuous-life driver already had two incompatibilities with the inherited
current runtime. Its source cases bind narrative-selection policy 0.3 while the
current selector requires 0.4. `rich_salience_v03.py` therefore preserves the exact
selector from the source run's manifest-verified code snapshot, selected only for
0.3 anchors. The driver also now constructs messages and verifies request
signatures with the current shared JSON representation, while binding production
source hashes separately from the fuller experiment archive.

These repairs let new explicitly invoked tests/runs use their declared inputs.
They do not rewrite old receipts, change the production selector, or claim a new
scientific result. Regression coverage includes interrupted-stage recovery,
uncertain dispatch refusal, exact request receipts and zero-call resume.

## Historical runtime regression checks

Four older protocols intentionally require exact historical code, recipe and
request bytes. Their unittest modules use `frozen_runtime.py` to copy every
manifest-hashed Python source into an isolated temporary runtime and then run
all original assertions with fake transport. This keeps the original adjacent
source-QA approval, recipe0.16 auditor, portrait request bytes and recipe0.21
meaning experiment intact. No historical driver or receipt was rewritten to
pretend it used current code.

| Test module | Verified source runtime in `artifacts/rich/` |
| --- | --- |
| `test_adjacent_statistics_run` | `gemma_adjacent_statistics_v1_same8` |
| `test_audit_broad48_execution` | `gemma_v1_broad48_checkpoint` |
| `test_portrait_composition_run` | `gemma_portrait_composition_v1_probe3` |
| `test_meaning22_writer_run` | `gemma_relationship21_check` |

The full release test capture reports the nested case counts separately. Missing
historical snapshots are an explicit skip; a present snapshot with a wrong hash
fails. The ordinary current-generation integration tests still run against the
current code. The original inherited failures are preserved in
`reports/release-v4/inherited-regression.log`.

Frozen statistical fixture comparisons use `tests/provenance_parity.py` only to
refresh specifically named implementation hashes and their derived checksums.
They retain exact equality for every data value, model parameter, source cell,
probability, random draw and latent coordinate. Reconditioning generates a fresh
fixture under the declared seed, recipe and independent-name mode, verifies all
twelve rows against the old fixture with those explicit provenance updates,
and then tests new operational receipts.
