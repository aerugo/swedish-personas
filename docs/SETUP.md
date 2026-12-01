# Setup from a fresh clone

The supported runtime uses Python 3.11.16 and the versions in `uv.lock`. Names,
family birthplaces and statistical sampling run on CPU. The normal runtime uses
frozen, fitted name parameters; it does not need the large research encoder,
GPU libraries, provider credentials or the original 10M generated records.

## Install and verify

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then:

```sh
git clone https://github.com/aerugo/swedish-personas.git
cd swedish-personas
uv sync --locked
uv run --locked python scripts/setup_data.py
uv run --locked python scripts/check_fresh_setup.py
```

The first command creates `.venv` and installs the pinned Python automatically
if needed. The checked-in lockfile records package versions and hashes. The
requirements files remain compatibility exports; `pyproject.toml` and `uv.lock`
are the maintained dependency definitions. To refresh the pip export after an
intentional lock update:

```sh
uv export --locked --no-dev --no-hashes --no-emit-project --output-file requirements.txt
```

`setup_data.py` downloads a **26,620,899-byte archive** from the fork's versioned
[evidence-v1 runtime asset](https://github.com/aerugo/swedish-personas/releases/tag/evidence-v1).
Its checksum, member paths, sizes and checksums are pinned in
`config/runtime-inputs.json`. The archive provides 38 ignored files:

- fitted name-cluster arrays and vocabulary IDs;
- compiled crime-history statistics and supporting source evidence;
- boating, child-health and family-source evidence used by provenance checks;
- the education crosswalk workbooks;
- the regional migration source crosswalk;
- the work-task catalogue and writer-budget tokenizer;
- frozen editorial reference examples used by automatic quality review;
- original publications and full response tables formerly tracked in Git.

The installer checks these and the version-controlled inputs: **124 files** in
total. It does not retrain the name model, change source statistics, replace
modified tracked inputs, obtain an inference key or generate biographies.
All archive members are verified before installation. It rejects unexpected
paths, duplicates, links, checksum errors and partial downloads. Setup writes
only missing bundled inputs unless explicit repair is requested.

## Generate names and statistical personas

The verification command uses the actual family-birthplace sampler, checks a
repeatable prefix, runs the normal biography CLI in statistical-only mode, then
freezes and materializes a 32-person Parquet population with an identity index.
It checks name/ID lookup and records results in `artifacts/setup-acceptance`.
No inference provider is contacted.

For your own statistical sample:

```sh
uv run --locked python src/rich_generate.py \
  --output artifacts/dev/sample --size 12 --seed 20261201 \
  --religious-practice --name-model family-birthplaces --sample-only
```

Names and statistical values are in `sampled.json`, with their source/model
receipts. Use a new directory when changing the configuration. The fitted name
associations and unmeasured statistical relationships remain modeling
assumptions; setup verification is not empirical population calibration.

To build a queryable statistical population:

```sh
uv run --locked python src/population_build.py \
  --output artifacts/dev/population --size 1000 --sample-count 10 \
  --workers 2 --shard-size 250 --recipe rich-swedish-development-0.30 \
  --name-model family-birthplaces

uv run --locked python src/population_store.py \
  --data artifacts/dev/population --frontend report_v4 --port 0
```

The printed local URL serves the new statistical population. It has no generated
biographies. Biography inference is a separate, explicitly configured operation;
see the README and Slurm guide. Reopening the historical 10M/100-person atlas
requires that historical run's separate files. The runtime archive deliberately
does not contain those people or their original requests.

## Offline and shared-cluster setup

Install dependencies and obtain the runtime asset on a machine with network
access. Copy the source checkout and archive to shared storage, then:

```sh
uv sync --locked
uv run --locked python scripts/setup_data.py --archive /shared/runtime-inputs-v2.tar.gz
uv run --locked python scripts/setup_data.py --check
export PERSONAS_PYTHON="$PWD/.venv/bin/python"
```

Dependency installation still needs either an already populated uv cache or
network access; `uv sync --locked --offline` makes the offline requirement
explicit. The data install with `--archive` needs no network. Install once on
shared storage before dispatching compute jobs, and use the same environment
on every node. The campaign freeze copies the required data into its runtime.
Do not depend on compute nodes downloading inputs or obtaining credentials
interactively. See [automatic Slurm operation](RUNNING_ON_SLURM.md).

## Check or repair inputs

```sh
uv run --locked python scripts/setup_data.py --check
uv run --locked python scripts/setup_data.py --repair
```

`--check` is read-only and returns a nonzero exit status for missing or changed
inputs. Normal setup refuses changed bundled files. Inspect the changes before
using `--repair`, which restores only the known bundled assets. A modified
version-controlled source file must be restored from the matching Git revision;
the installer never overwrites it.

The downloaded archive is cached under `.cache/runtime-inputs` by checksum.
Repeating a successful setup verifies existing files and makes no network
request. Asset updates require a new version, URL and manifest checksums;
the setup never follows a mutable “latest” asset or silently substitutes data.

## Tests and scope

The `Fresh setup` workflow starts with a Git checkout on Ubuntu and macOS,
installs the locked environment and public runtime asset, runs the bootstrap and
core statistical/name tests, and performs the real sampling/materialization
check. It requires no secrets, external persona data directory or inference
service. Local negative tests cover corruption, unsafe paths and explicit repair.

Older experiments and editorial/export regression fixtures can depend on the
large historical runs excluded from Git. The default runtime asset covers the
current recipe and normal generation CLI, not every research experiment or the
historical 10M showcase. Restore their separately documented inputs before
running the full historical regression suite. Do not interpret that additional
fixture boundary as a need to train or download an encoder for ordinary name
generation.

The runtime asset can be reproduced byte-for-byte, once its exact member files
are installed:

```sh
uv run --locked python scripts/build_runtime_inputs.py \
  --output artifacts/runtime-inputs/runtime-inputs-v2.tar.gz
```

Original source material, model training evidence and historical experiments are
available through the [evidence index and verified archives](EVIDENCE.md).
