# Swedish Personas

**Generate fictional people grounded in Swedish population statistics, then give them biographies in Swedish.**

Swedish Personas combines a reproducible statistical sampler with a language-model
pipeline. The sampler creates people with names, demographic attributes, family
backgrounds, work, health and everyday interests. The language model develops
selected people into detailed biographies while keeping their sampled facts fixed.
The resulting records can provide starting points for synthetic conversations,
AI evaluation and user simulations in a Swedish context.

The reference run contains **10 million statistical records**, **231 statistical
properties** and **100 biographies generated with Kimi K3.1**. Population size and
biography count are configured independently: you can explore a large statistical
population and generate text only for the people you need.

## What the pipeline produces

| Output | Contents |
| --- | --- |
| Statistical population | One record per synthetic person: a stable ID, name, demographic and geographic attributes, eligible statistical properties, and source/model information. Stored in Parquet shards with a name and ID search index. |
| Biographies | Eleven Swedish text fields covering personality, cultural background, professional life, skills, interests, ambitions, sports, arts, travel, food and healthcare, plus two lists of skills and interests. Each biography links to its original statistical record. |
| Generation records | Structured work and life records, prompts, model responses, validation results and review outcomes, so a biography can be traced back to its inputs. |
| Population explorer | A local web application for browsing distributions, filtering the population, looking up people by name or ID, and reading attached biographies alongside their statistical records. |

The repository contains the pipeline, explorer, source catalogs and small reference
inputs. Setup downloads the fitted models and remaining runtime inputs. Generated
populations and biographies are separate, Git-ignored outputs; cloning the
repository does not download the reference run's 10 million people.

## How it works

```mermaid
flowchart TD
    S[Published statistics and fitted models] --> P[Sample people, names and attributes]
    P --> D[Statistical population]
    D --> X[Population explorer and search]
    D --> B[Select people for biographies]
    B --> W[Build structured work records]
    W --> L[Build structured life records]
    L --> T[Write Swedish biographies]
    T --> Q[Validate, review and repair]
    Q --> O[Collect biographies and generation records]
    O --> A[Attach biographies to the explorer]
    X --> A
```

1. **Draw a statistical person.** The sampler draws county, age, registered sex
   and marital status from joint Statistics Sweden (SCB) tables, then draws
   municipality, education, employment-related attributes and other properties
   using the available conditional distributions. Source definitions and age
   limits determine which properties apply to each person.
2. **Generate names and family background.** A fitted name model jointly draws
   names and the person's and parents' countries of birth. Additional modules
   model household circumstances, resources, health, leisure and personality.
   Source-derived values and modelling assumptions are recorded separately.
   This entire statistical stage runs on CPUs without language-model calls.
3. **Choose who receives a biography.** A fixed-seed selection records population
   indices before text generation starts. The seed, index, recipe and frozen
   inputs reproduce each selected statistical record. Generating a biography
   does not change that person's statistical assignments.
4. **Establish work and life details.** For people with an applicable occupation,
   the model builds a structured work record using an occupation-linked task
   catalogue. It then builds a structured life record with relationships,
   chronology and concrete everyday details, constrained by the statistical
   inputs and work record.
5. **Write and check the biography.** The model turns the life record into eleven
   Swedish text fields. Structural checks validate the records; model review
   checks consistency and prose quality. The automatic campaign runner allows
   bounded repairs, saves completed stages for restart, and collects accepted,
   quarantined and pending records separately.
6. **Explore the results.** The population explorer calculates distributions from
   the full statistical dataset. Attached biographies add individual portraits;
   the number of biographies does not determine the population charts.

See the [pipeline documentation](docs/PIPELINE_REPORT_V4.md) for the sampling
mechanisms, stage contracts and modelling details.

## Quick start

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run
these commands from a terminal:

```sh
git clone https://github.com/aerugo/swedish-personas.git
cd swedish-personas
uv sync --locked
uv run --locked python scripts/setup_data.py
uv run --locked python scripts/check_fresh_setup.py
```

uv installs the pinned Python version and dependencies. The data installer
retrieves a checksum-verified runtime bundle of approximately 27 MB, including
**already fitted name models**, statistical inputs and the work catalogue.
Setup does not train a model or require an API key or GPU. The final command
checks name generation, repeatable statistical sampling and population lookup.
See [setup](docs/SETUP.md) for offline installation and shared-cluster setup.

### Build and explore a population

Create a 1,000-person population and reserve a reproducible selection of ten
people for possible biography generation:

```sh
uv run --locked python src/population_build.py \
  --output artifacts/dev/population --size 1000 --sample-count 10 \
  --seed 2026120101 --sample-seed 2026120102 \
  --workers 2 --shard-size 250 --recipe rich-swedish-development-0.30 \
  --name-model family-birthplaces

uv run --locked python src/population_store.py \
  --data artifacts/dev/population --frontend report_v4 --port 0
```

Open the local URL printed by the server. You can browse property distributions,
compare counts and percentages, combine filters, download distributions as CSV,
and search the entire population by name or ID. This example creates statistical
records only; selecting ten people does not generate their biographies.

The output directory contains:

```text
artifacts/dev/population/
  shards/                 Statistical records in Parquet files
  identity.sqlite         Name and ID search index
  properties.json         Property definitions used by the explorer
  summary.json            Full-population distributions
  biography-sample.json   Selected population indices and identities
  manifest.json           Seeds, configuration and input hashes
  replay/                 Frozen code and inputs for reproducing the draw
```

Increase `--size` to build a larger population and adjust `--workers` and
`--shard-size` for your machine. Use a new output directory when changing the
configuration. The explorer needs its local server and companion data files;
opening the HTML file alone does not load the population. See the
[explorer guide](docs/REPORT_UX.md) for its controls and data requirements.

### Generate biographies

Biography generation requires access to a model endpoint. The automatic campaign
runner defaults to Kimi K3.1 (`nvidia/moonshotai/kimi-k3.1-pro`) through NVIDIA
inference. It also supports a configured local OpenAI-compatible model server.

Prepare a ten-person campaign using the same seeds and population size as the
example above:

```sh
uv run --locked python src/rich_campaign.py prepare \
  --campaign artifacts/dev/biographies --count 10 --population-size 1000 \
  --seed 2026120101 --sample-seed 2026120102 --shard-size 10 --workers 1
```

Preparation selects the people and freezes the code, configuration and inputs.
It makes no inference requests. Workers reproduce the selected statistical
records from those inputs, so they do not need to load the full population.

Store your provider key in a file outside the repository and set its path.
**The worker command below sends model requests and incurs inference usage.**

```sh
export PERSONAS_KEY_FILE=/absolute/path/to/provider-key.txt

uv run --locked python artifacts/dev/biographies/runtime/src/rich_campaign.py worker \
  --campaign artifacts/dev/biographies --task 0

uv run --locked python artifacts/dev/biographies/runtime/src/rich_campaign.py collect \
  --campaign artifacts/dev/biographies
```

Results are written under `artifacts/dev/biographies/collection/`:
`accepted.jsonl`, `quarantined.jsonl`, `pending.jsonl` and `summary.json`.
The run directories retain each person's statistical inputs, work and life
records, prose and generation trace. Rerunning the worker resumes from durable
checkpoints. Failed records retain their IDs and diagnostics rather than being
replaced with different people.

For **100,000 or more biographies**, the same runner partitions the selected IDs
into Slurm array tasks and collects their outcomes automatically. See
[Slurm operations](docs/RUNNING_ON_SLURM.md) for endpoint configuration, submission,
concurrency, recovery and collection. Cluster throughput depends on the model,
endpoint and allocation; the repository does not include a model-serving deployment.

## Data and methodology

The statistical layer covers children and adults. Its properties include
geography and demographics, education and work, household and family
circumstances, migration background, health, resources, leisure and personality.
Coverage varies by property: a survey of a particular age group does not assign
values to everyone, and an unavailable observation is not a negative answer.

Published statistics constrain the draws, but do not establish every relationship
between attributes. Municipality within county, fitted name associations and
several household, history and personality dependencies involve explicit
modelling assumptions. A reproducible draw is not evidence that every synthetic
joint distribution matches Sweden. The chosen population size is configurable
and is not the source population count.

Biographies add fictional detail. These are synthetic people, not recovered
personal microdata, and their stories are not observations about real people.
Population analysis should use the statistical records and their source scopes.

The [property evidence index](evidence/README.md) connects properties to extracted
values, transformation code, source tables and archived originals. It includes
source references and modelling assumptions so users can inspect how a value
was produced.

## Documentation

| Topic | Guide |
| --- | --- |
| Installation, runtime assets and offline setup | [Setup](docs/SETUP.md) |
| Statistical sampling and biography stages | [Pipeline](docs/PIPELINE_REPORT_V4.md) |
| Names and family-country modelling | [Name model](docs/NAME_FAMILY_BIRTHPLACES.md) |
| Population charts, filters and person lookup | [Explorer](docs/REPORT_UX.md) |
| Automatic generation on a cluster | [Slurm](docs/RUNNING_ON_SLURM.md) |
| Parquet export and field contracts | [Export](docs/RICH_EXPORT.md) |
| Modules and development entry points | [Code structure](docs/CODE_STRUCTURE.md) |
| Statistical sources and model evidence | [Evidence](evidence/README.md) |

## License

Code is available under the [MIT License](LICENSE-CODE). Synthetic data is
available under [CC BY 4.0](LICENSE-DATA), with attribution to the project and
applicable statistical sources. Original source materials retain their own
licenses, recorded with the source evidence.
