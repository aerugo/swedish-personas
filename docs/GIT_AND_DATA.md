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

Versioned [evidence archives](EVIDENCE.md) preserve original publications, name
training inputs and model weights, historical experiments, working notes and
generated reports. Their manifests retain original paths and individual checksums.
The 10M population and 100 biographies remain separate run artifacts. This cleanup
does not publish the v4 atlas as a hosted dataset service. The upstream `docs/`
site remains an external historical release. Its implementation is archived;
`report_v4/` is the only maintained frontend and requires its companion data.
The inherited Pages workflow deploys automatically only in the upstream
repository. A fork can run it explicitly after configuring its own Pages site.

## Restore a development environment

The [uv setup guide](SETUP.md) is the maintained fresh-checkout procedure:

```sh
uv sync --locked
uv run --locked python scripts/setup_data.py
uv run --locked python scripts/check_fresh_setup.py
```

The 26.6 MB versioned runtime archive restores the 38 ignored assets needed
by the current name generator, statistical sampler and generation CLI. Its exact
checksums and the complete 124-file input set are in `config/runtime-inputs.json`.
These downloads remain ignored; fitted name parameters do not require the large
research encoder weights. The broader `config/local-data-files.json` inventories
older optional local assets and is not the fresh-install dependency list.

The original 10M population, biographies, requests and historical regression
fixtures remain separate run artifacts. Restore those files to reopen the exact
showcase or run tests of those historical runs. The new fresh-install checks
exercise real name generation, statistical sampling, CLI freezing and population
querying without those artifacts or inference credentials.

## Keep future pushes small

Keep generated runs under `artifacts/` and use the ignored formats/directories
for population storage and model downloads. Git has no size-based ignore rule:
a newly introduced large JSON, PDF or other asset needs its own ignore pattern.
Before committing, inspect `git diff --cached --stat` and the staged file sizes.
Do not force-add ignored datasets or credentials. Store future dataset releases
in a dataset/object store with their own manifests and hashes.
