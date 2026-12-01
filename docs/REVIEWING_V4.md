# Reviewing the v3 → v4 change

The comparison starts at released v3 commit
`52f3388b0eeee1bb0c420664d9e55b48bec1b870`. A substantial rich-pipeline working
tree already existed when this campaign started. Treating every untracked file
as newly authored cleanup would obscure that history.

Read [the release notes](RELEASE_NOTES_V4.md) for the resulting behavior, then
[the pipeline report](PIPELINE_REPORT_V4.md) for methodology and
[the code map](CODE_STRUCTURE.md) for module ownership. The POR and
[acceptance register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_STATUS.md) distinguish intended outcomes from
measured completion.

## Source/evidence cleanup

The current PR omits archived original publications, experiments, historical
notes and generated reports. [Archive recovery](EVIDENCE.md) preserves the
original paths and checksums; [the property index](../evidence/README.md) connects
active measurements to their evidence. This uses ordinary cleanup commits;
published history is unchanged.

## Three comparison layers

After restoring the historical evidence tree, run
`python3 scripts/release_change_ledger.py` to refresh
`reports/release-v4/source-diff/` after the final edits. It reads Git and the
preserved inherited archive; it does not stage files or rewrite history.

| File | Question it answers |
| --- | --- |
| `01-v3-to-inherited.patch` | What rich-pipeline work was already present before this campaign? |
| `02-inherited-to-candidate.patch` | What did this campaign change or add? |
| `03-v3-to-candidate.patch` | What is the complete source-text difference from released v3? |
| `change-ledger.json` | What are each file's three hashes, change classifications and exact-content move matches? |

These are source-text comparisons. Population shards, frozen model inputs and
provider receipts have separate manifests; embedding them in a code review
would hide the actual changes. The full inherited source archive and original
tracked patch remain in `reports/release-v4/baseline/`. Text patches intentionally
show moved files as removals/additions; the
[explicit migration map](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/experiments/archive/migration.json) gives their
old/new paths and preservation hashes.

## Suggested review order

1. **Shared contracts and active boundaries.** `dataset_schema.py` and
   `work_contracts.py` replace imports from legacy generators. Public aliases
   preserve old callers. Read their focused tests before the large pipeline diff.
2. **Statistical preparation.** `rich_sampling.py` prepares reusable source models
   and samples stable global indices. `rich_pipeline.sample_rich` keeps the public
   entry point. Copy-elision options have safe copying defaults for other callers;
   the prepared sampler owns its per-person mutable values. The recorded parity
   comparison distinguishes changed code fingerprints from unchanged values,
   probabilities and draws.
3. **Deliberate behavioral changes.** Early family-birthplace identity integration,
   the explicit unsupported Gotland-context fallback, frozen identity replay,
   Kimi completion policy, and population-index selection are functional changes.
   Review their source/assumption contracts and tests separately from extraction.
4. **Population and delivery.** Read `population_build.py`, `population_store.py`,
   campaign configuration and report delivery. The statistical population exists
   independently of biographies; report counts never extrapolate from 100 texts.
5. **Automatic production and Slurm.** Read `rich_campaign.py`, `rich_batch.py`,
   `rich_quality.py` and the [Slurm operations guide](RUNNING_ON_SLURM.md).
   Review deterministic partitioning, source/sample freezes, bounded validation
   and model repair, durable restart, signal/requeue controls and isolated
   accepted/quarantined/pending collection. Machine acceptance has no per-person
   Codex dependency and differs from the frozen 100-portrait editorial audit;
   offline tests do not establish an actual cluster deployment.
6. **Experiment retirement.** Nineteen inactive implementations move from `src/`
   into the versioned development-history archive, together with dedicated
   tests, explicit historical drivers and their original dependencies. The current pipeline has no archive imports. Historical release tools
   with real callers remain supported.
7. **Documentation and interface.** The README now links current operations.
   Preserved diaries and old plans are indexed as history. `report_v4/` supplies
   the atlas and a readable illustrated pipeline report. Inspect real-data browser
   checks separately from the earlier small-fixture UI checks.

## Evidence boundaries

Changes in a source fingerprint are expected after refactoring, but cannot be
used to excuse changes in statistical values or request semantics. Historical
receipts stay bound to their original frozen source. Current runs freeze their
own code and inputs. Resuming a population uses that frozen runtime.

The statistical editor is disabled for this release. Narrative quality review
can identify source-meaning mistakes or wording defects; any resulting text
revision must retain the original output and its own exact request/response
provenance. It must not alter a population value or replace a sampled person.

The final release register records failures discovered during development and
the corresponding repairs/rechecks. A historical passing test, development
export or structurally complete biography does not establish final acceptance.
