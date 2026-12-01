# Git and local data

The `aerugo/swedish-personas` fork contains the revised v4 implementation, tests,
Slurm entry points, report interface, release notes, pipeline guide, small source
tables and compact acceptance records. The fork retains the upstream v3 history.

Large data stays outside Git. `.gitignore` excludes generated populations,
biographies, inference requests, checkpoints and frozen runs under `artifacts/`;
the generated `report_v4/report-data.json`; nested report/replay outputs; Parquet,
SQLite, Arrow and NumPy data; downloaded model weights and caches; and named large
source PDFs, prediction tables and tokenizer JSON. Newly introduced data blobs
over 1 MiB are listed explicitly in the ignore rules; this also keeps large
release inventories and worked-example data local. Existing upstream tracked
reference data remains versioned. Adding an ignore rule does not remove a file
already present in Git history.

The files remain on the original workstation. This source push does not upload
the 10M population, the 100 biographies, model weights, private credentials or
the local evidence archive. A GitHub source push also does not publish the v4
atlas as a hosted dataset service. The upstream `docs/` site is the earlier v3
site; `report_v4/` is the new interface and requires its companion data.

## Restore a development environment

1. Install Python 3.11 and dependencies using the README instructions.
2. Restore the required source/model assets to their original repository-relative
   paths. `config/local-data-files.json` records the size and SHA-256 of ignored
   input/data assets present when this source snapshot was prepared. Use the
   source catalogs and their license terms when obtaining publisher downloads.
   This inventory is not itself a download service or a promise that every old
   experimental asset is needed by the selected recipe.
3. For the delivered report, restore `artifacts/releases/v4/population/`, including
   its manifests, shards, identity index and accepted biography data. Retain the
   `current/` projection for the cleaned 231-property schema. Restore the optional
   static bundle or refresh it using `release_campaign.py attach-report` once the
   population is present.
4. Start the report using `Open Population Report.command`, or the documented
   `release_campaign.py serve` command. Launching the report does not regenerate
   the missing population or call an inference provider.

The local full regression run passed 1,307 tests, followed by 57 focused tests
after the field-projection guard. Those results used local source/model assets
and historical fixture runs. Tests that require ignored assets cannot be treated
as runnable in a source-only clone until those inputs are restored. Recorded
release receipts describe the original local execution; Git packaging does not
reseal that historical run or claim a fresh full acceptance of a clone without
its data.

## Keep future pushes small

Keep generated runs under `artifacts/` and use the ignored formats/directories
for population storage and model downloads. Git has no size-based ignore rule:
a newly introduced large JSON, PDF or other asset needs its own ignore pattern.
Before committing, inspect `git diff --cached --stat` and the staged file sizes.
Do not force-add ignored datasets or credentials. Store future dataset releases
in a dataset/object store with their own manifests and hashes.
