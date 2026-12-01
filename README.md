# Swedish Personas

**Sverige, en person i taget.** Fictional Swedish people, with statistical
assignments and generated biographies kept distinct.

The published **v3** contains 100,000 personas with Swedish text and work
profiles. The **v4 local delivery** contains a reproducible population of
10,000,000 statistical records, 100 accepted Kimi K3.1 biographies drawn from it,
and an interactive population explorer with 231 populated statistical properties.
The [field cleanup](docs/FIELD_CLEANUP_V4.md) removes unused output fields while
preserving original generation evidence. The [acceptance register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_STATUS.md)
separates data/content checks from the exact formal release evidence. v4 has
not been published to a hosted site or dataset service.

This fork tracks the implementation, small reference inputs and release
documentation. Large local datasets, generated runs, model assets and the atlas
data bundle are Git-ignored. The fresh-install commands below automatically
restore the exact runtime inputs for name generation and statistical sampling.
The original 10M population and biographies remain separate run artifacts. See
[Git and local data](docs/GIT_AND_DATA.md), the [property evidence index](evidence/README.md),
and [verified source/model archives](docs/EVIDENCE.md).

[Published v3 dataset](https://huggingface.co/datasets/RenaissanceLabsEU/swedish-personas-v3)
· [v3 dataset card](hub_v3/README.md)
· [Existing public site](https://birgermoell.github.io/swedish-personas/)

## Start here

| Need | Document |
| --- | --- |
| Frozen population, biography and model settings | [Release configuration](config/release-v4.json) |
| Scope, execution and definition of done | [v4 Plan of Record](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_POR.md) |
| How the revised pipeline works | [Pipeline report](docs/PIPELINE_REPORT_V4.md) |
| Changes from released v3 and methodology | [Release notes](docs/RELEASE_NOTES_V4.md) |
| Review the inherited work and campaign changes separately | [v3-to-v4 review guide](docs/REVIEWING_V4.md) |
| Entry points, shared contracts and retired experiments | [Code structure](docs/CODE_STRUCTURE.md) |
| Public-content checks and final acceptance binding | [Release finalization](docs/RELEASE_FINALIZATION.md) |
| Automatic 100,000+ biography campaigns without per-person review | [Slurm operations](docs/RUNNING_ON_SLURM.md) |
| Latest name/family-country model and evidence limits | [Family birthplaces](docs/NAME_FAMILY_BIRTHPLACES.md) |
| Disposition of all 75 earlier review findings | [Historical findings register](docs/HISTORICAL_FINDINGS_V4.md) |
| Failed experiments, earlier decisions and working notes | [Historical evidence index](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/history/README.md) |

## Open the report

On macOS, double-click **Open Population Report.command**. It starts the local
server on an available local port and prints its URL; Ctrl-C stops it. Starting the report
does not regenerate records or call a model. Keep the companion population
files available: opening HTML alone cannot query all 10M records. See the
[report environment and controls](docs/REPORT_UX.md).

## Local development

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run:

```sh
git clone https://github.com/aerugo/swedish-personas.git
cd swedish-personas
uv sync --locked
uv run --locked python scripts/setup_data.py
uv run --locked python scripts/check_fresh_setup.py
```

uv installs the pinned Python 3.11.16 and locked dependencies into `.venv`.
The data installer downloads a versioned **26.6 MB runtime archive**, checks its
SHA-256 and every member, and verifies all 124 required input files. This includes
the fitted name-cluster model, statistical evidence, education crosswalks, work
catalogue and writer-budget tokenizer. No API key, encoder-model download,
name-model training or biography inference is required. Repeating setup verifies
the installed files without downloading again. See [setup details](docs/SETUP.md)
for offline installation, repair and the boundary around historical fixtures.

Generate a small **statistical-only development sample**, without model calls:

```sh
OPENBLAS_NUM_THREADS=1 uv run --locked python src/rich_generate.py \
  --output artifacts/rich/v4_smoke --size 12 --seed 20261201 \
  --religious-practice --name-model family-birthplaces --sample-only
```

Use a new output directory when changing configuration. Sampling preserves
source scope, assumptions and unresolved states. The family-country mechanism
is experimental; passing numerical checks does not calibrate its conditional
probabilities against real people.

The biography CLI is `src/rich_generate.py`; run `--help` for explicit stage,
model and budget options. The campaign uses the discovered service identifier
`nvidia/moonshotai/kimi-k3.1-pro`, with model receipts required for acceptance.
Follow the [Plan of Record](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_POR.md) for the frozen 100-person
selection and [canonical run configuration](config/release-v4.json). The campaign
sets `editor=off` to retain every sampled statistical assignment; biographies add
fiction without changing the statistical draw. Development defaults are not
release approval.

The campaign entry point uses that configuration for the full population and
fixed biography subset. `population` builds 10M records; `bios` dispatches model
requests using the configured service credentials. These are release operations,
not smoke tests:

```sh
uv run --locked python src/release_campaign.py population
uv run --locked python src/release_campaign.py supplement
uv run --locked python src/release_campaign.py validate-population
uv run --locked python src/release_campaign.py prepare-bios
uv run --locked python src/release_campaign.py bios
uv run --locked python src/release_campaign.py export-bios
uv run --locked python src/release_campaign.py attach-report
uv run --locked python src/release_campaign.py serve --port 0
```

Open the loopback URL printed by the server; population lookup needs
its companion database and local server. Opening the HTML file alone does not
load the full population. Use `--help` for output directory, concurrency and
credential options. The POR acceptance register binds the completed delivery.

`supplement` preserves every original shard and exposes the exact original
foundational outcomes that previously lived only in receipts: unknown source
codes, employee-register membership and the selected health observation. It
does not generate new people or change a draw. `validate-population` checks
identities, all-property coverage, original-column equality, source margins and
100 exact replays before delivery. The optional shared-fit cache and its parity
receipts are documented in the [pipeline report](docs/PIPELINE_REPORT_V4.md).

The fixed 100 showcase uses complete Codex editorial readings. For future
100,000+ runs, use the [automatic campaign runner](docs/RUNNING_ON_SLURM.md):
deterministic shards, bounded model quality/repair, durable stage checkpoints
and accepted/quarantined/pending collection require no Codex session or per-person
approval. Machine acceptance is not equivalent to the showcase audit.

For the showcase, after generation complete the per-person editorial readings and any separately
recorded Kimi correction layers before `attach-report`. The merge helper rejects
changed source profiles, duplicate ownership and incomplete reading scope;
delivery separately requires accepted revision chains and every confirmed
finding resolved. Original requests, original life-record limitations and
accepted corrections remain inspectable in the report.

After restoring the additional historical fixtures, run the complete offline
regression suite, including archived research tests. For a fresh clone, use
`scripts/check_fresh_setup.py` and the core checks in the `Fresh setup` workflow:

```sh
PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 \
  uv run --locked python -m unittest discover -s tests -v
```

The [archived experiment guide](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/experiments/archive/README.md) provides separate
test and driver commands. Historical standalone Slurm jobs must stage
`work_contracts.py` alongside `prose_generate.py`.

## Data and interpretation

Statistical records retain demographics, eligible component assignments,
source identifiers and unavailable states. Biographies retain eleven narrative
fields and two auxiliary lists. Shared storage contracts live in
[`dataset_schema.py`](src/dataset_schema.py); work-profile contracts live in
[`work_contracts.py`](src/work_contracts.py).

These are synthetic records, not recovered personal microdata. The chosen 10M
population size differs from the SCB source population count. Registered sex,
gender identity, employee-register inclusion, household membership, own children,
health observations and diagnoses have distinct meanings. Unavailable data is
not a negative observation. Name associations and transported relationships
remain labeled modeling assumptions. Fictional life details are not measured
statistical facts.

Population charts must count the complete statistical draw. The hundred
biographies illustrate people selected from that draw and do not determine its
population statistics. Current completeness and unresolved quality gates belong
in the [acceptance register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_STATUS.md).

## Released-v3 compatibility and history

The comparison baseline is `52f3388b0eeee1bb0c420664d9e55b48bec1b870`.
Historical generators/exporters retain compatible public imports; the new rich
pipeline uses shared contracts directly. Inactive alternatives are separated
in the versioned evidence archive at their original paths, with a [file migration map](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/experiments/archive/migration.json).
Historical results, including unsuccessful trials and incomplete runs, remain
available through the [evidence index](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/history/README.md).

## Licenses

Code: [MIT](LICENSE-CODE). Synthetic data: [CC BY 4.0](LICENSE-DATA), with
attribution to the project and the applicable statistical sources. Source
registries retain publisher, measurement and reference-period information.
This campaign prepares a local candidate; publication is a separate action.

The [evidence-preserving PR cleanup](docs/PR_CLEANUP.md) documents archive contents,
directory reductions and fresh-checkout verification.
