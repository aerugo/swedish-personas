# Evidence and historical archives

Start with the [property index](../evidence/README.md) or open the searchable
[evidence viewer](../evidence/index.html). It covers all **231 active statistical
properties and four identifiers**, including nested fields. Each entry points to
extracted values or fitted parameters, the transformation/sampling code, source
tables or pages, and preserved originals. Model entries also expose indirect
training evidence and explicit modelling assumptions.

For the searchable viewer, run `uv run python -m http.server 8000` at the
repository root and open `http://localhost:8000/evidence/`. GitHub renders the
Markdown index directly.

## What stays in Git

Maintained runtime and transformation code, relevant tests, compact extracted
statistics and fitted parameters, source catalogs, query/metadata receipts,
operational documentation and checksum manifests stay in Git. Required inputs
retain their original paths and bytes. `scripts/setup_data.py` restores the
originals and tables needed by the runtime from the compact runtime bundle.

Original publications, research tables, name-training inputs, copied Faker
lexicons, superseded implementations, experiments, working notes and detailed
generated reports are preserved in the versioned
[evidence-v1 release](https://github.com/aerugo/swedish-personas/releases/tag/evidence-v1).
The original commits remain in Git history; cleanup uses ordinary commits.

| Archive | Contents |
|---|---|
| `statistical-evidence-v1` | Statistical publications, original tables/workbooks, extractions, receipts, transformations and statistical research history |
| `name-model-evidence-v1` | Name-model inputs and fitted artifacts, encoder baseline, experiments, Faker sources, original MIT license and pinned Faker revision |
| `development-history-v1` | The complete non-research tracked baseline, including source, tests, documentation and experiments, plus original generated reports and replay snapshots |
| `runtime-inputs-v2` | Only the 38 bundled files needed by fresh runtime setup; 124 inputs are verified in total |

The three evidence archives partition the preserved baseline. Restore all three
to reconstruct that source/evidence tree. This includes copies of files that
remain maintained in Git, so historical experiments see their original code.
It does not include the separate `artifacts/` population shards and inference
runs; those were already outside the PR. Generated reports and replay snapshots
under `reports/` are included. Historical manifests referring to external run
artifacts are preserved verbatim and do not claim those artifacts were bundled.

## Download and verify

The [archive index](../evidence/archives.json) pins archive URLs, sizes and
SHA-256 hashes, plus the hashes of their manifests. Each manifest lists every
original path, byte count, file checksum, mode and available source metadata.

```sh
uv run --locked python scripts/evidence_archive.py statistical-evidence-v1
uv run --locked python scripts/evidence_archive.py name-model-evidence-v1
uv run --locked python scripts/evidence_archive.py development-history-v1
```

These commands anonymously download the selected archive and verify **every
member**, including its path, size and checksum. Downloads are cached under
`.cache/evidence`. There are no provider calls. To verify an offline copy, add
`--file /path/to/archive.tar.gz`.

To inspect or run historical code, restore all three into a separate directory:

```sh
uv run --locked python scripts/evidence_archive.py statistical-evidence-v1 --restore /path/to/history
uv run --locked python scripts/evidence_archive.py name-model-evidence-v1 --restore /path/to/history
uv run --locked python scripts/evidence_archive.py development-history-v1 --restore /path/to/history
```

Restoration verifies the complete archive before writing, rejects unsafe paths
and links, and refuses to overwrite changed files. For historical experiments,
use the archived dependency instructions and input manifests; the current uv
environment supports the maintained pipeline, not every research training tool.
To reproduce an archive byte-for-byte, restore it, then use
`scripts/evidence_archive.py ARCHIVE --root /path/to/history --build /path/to/rebuilt.tar.gz`.

## Provenance and limits

[Source metadata](../evidence/source-metadata.json) preserves metadata fields
from the original catalogs and receipts, identified by original file and JSON
pointer. The property index connects these to source IDs and exact archived
files. Query JSON, extraction scripts and page/table locators explain how source
material became parameters. Runtime provenance hashes have not been replaced by
archive hashes: the sampler still sees the same original files.

Original source retrieval dates, verification dates and archive creation dates
are different. Missing retrieval dates remain `null`; missing publisher license
information is explicitly marked as unrecorded. The project's dataset license
does not relicense third-party originals. Faker's MIT license and revision
`b0f38add8d3d6a9ab2561f08920674971f073f25` are preserved with its sources.

Some baseline sources were reviewed through a browser without saving the
publisher body. Their extracted values, URLs, scope and review records remain
available; the index explicitly records the missing original capture. Cleanup
does not replace that evidence with a newer publication or invent a hash.
Similarly, fitted name associations, household joints and cross-instrument
personality mappings remain modelling assumptions, not independent validation.

## Historical reports

Links from maintained documentation to historical reports lead here. Their link
titles preserve the exact original path; the archive manifests list every file.
Restore the development archive to open reports locally, with their original
assets and embedded data:

```sh
uv run --locked python scripts/evidence_archive.py development-history-v1 --restore /path/to/history
uv run python -m http.server 8001 --directory /path/to/history
```

Then browse the applicable original report path:

| Report | Restored path |
|---|---|
| Pipeline anatomy and exact requests | `reports/pipeline-anatomy-2026-11-30/report.html` |
| Historical review findings | `reports/review-2026-11-30/report.html` |
| Family-birthplace model | `reports/name-family-birthplaces-2026-12-01/report.html` |
| Naming validation | `reports/naming-validation-2026-11-30/report.html` |
| Name evidence hierarchy | `reports/name-evidence-2026-11-30/report.html` |
| Release checks and snapshots | `reports/release-v4/` |

Replaying source-dependent experiments also requires the other two archives and
any original run artifacts explicitly named in their manifests. Existing links
to `artifacts/` in export/grounded-pipeline documentation refer to those separate
local runs, not files claimed to exist in a fresh source checkout.

## Retired release implementations

The `current-only-baseline-v1` snapshot preserves all **514 tracked files** at
commit `bd9dff83f6c4fbcd367f3a183c3314a2781dfb04`, before removal of the parallel
release implementations. Its archive and published file manifest were downloaded
anonymously and fully verified before pruning. This snapshot includes complete
original code, tests, websites, Slurm jobs, licenses and evidence indexes.
It overlaps the earlier evidence archives and is listed separately under
`snapshots` in [archives.json](../evidence/archives.json).

```sh
uv run --locked python scripts/evidence_archive.py current-only-baseline-v1 --restore /path/to/old-repository
```

Use a separate destination. The snapshot's original setup instructions retrieve
its pinned runtime inputs; historical inference outputs remain separate run
artifacts. The maintained repository no longer runs old generators, post-life
work generation, old web applications or the old Pages deployment workflow.
See [retirement verification](../evidence/current-only-verification.json).

The retirement removes 78 files and the obsolete adapters inside shared modules.
The maintained tree has 439 files, down from 514. A clean checkout passed 315
selected tests and end-to-end name/statistical sampling. The 12 fixed-seed
family-birthplace records are identical to the pre-cleanup baseline, including
values, names, probabilities and receipts. See the verification receipt above.
