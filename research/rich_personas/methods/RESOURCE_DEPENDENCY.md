# Resource dependence correction: experimental implementation

2026-11-28 · `rich-resources-0.1.0` · Implemented and tested; not population-certified or selected as a final production joint model.

## Problem and actual evidence inspected

The development pilot independently sampled thirteen adverse material-resource items. A person could consequently acquire one of many small constraints even when no individual item's marginal was overrepresented. The plausibility editor then twice changed subjective economic ease to difficulty, calling ease plus an affordability constraint a hard contradiction. That judgment is too strong: a manageable budget and a particular forgone purchase can coexist. Coupling the proposal and correcting that editorial judgment are separate tasks.

The [SCB economy table](https://api.scb.se/OV0104/v1/doris/sv/ssd/LE/LE0101/LE0101E/LE01012021E01) supplies the following observed associations with equivalised disposable household income. They are person-weighted estimates, not household probabilities. Income means income after tax and transfers, equivalised by household composition; it is not salary.

| 2025 measurement | Lowest income quintile | Highest income quintile |
|---|---:|---:|
| Cannot meet an unexpected SEK 14,000 expense | 50.4% | 5.1% |
| Difficult/very difficult to make ends meet | 23.6% | 2.4% |
| Easy/very easy to make ends meet | 27.2% | 68.8% |
| Cannot afford regular paid leisure | 20.3% | 2.3% |

The separate [SCB leisure table](https://api.scb.se/OV0104/v1/doris/sv/ssd/LE/LE0101/LE0101F/LE01012021F01) supplies **participation** in that same paid-leisure question: 45.2% in the lowest quintile and 81.2% in the highest. This positive answer is retrieved from the cached raw table; it is not invented as the complement of inability to afford it. The third category remains other nonparticipation/other response.

The loader reconciles all **160** extracted income/household cells, including their margins of error, directly against the cached economy-table response. It additionally reads the five 2025, all-sex paid-leisure participation cells from the cached leisure-table response. Source cache hashes must match the source catalogue. No additional inference calls or downloads are needed.

The household view is informative but not a safe additional multiplier. For example, the inability to meet an unexpected expense is 45.8% for single parents and 20.5% for partnered people with children. Those views describe the same population through another conditioning variable. Their child definition is ages 0–24 present at least half the time; that is not identical to the register-household module's adult-child definition. The implementation preserves the 80 household-view cells for inspection, but **does not multiply them into age/sex probabilities or silently map them onto register household categories**.

## Implemented model

`src/rich_resources.py` couples fifteen already-eligible measurements:

- Thirteen binary adverse items: `ulf_E212` through `ulf_E220`, `ulf_E222`, `ulf_E223`, `ulf_E224`, and `ulf_E640`.
- `ulf_economic_ease`: difficulty, ease and the residual answer category.
- `ulf_paid_leisure`: participates, cannot afford and other nonparticipation.

Other components remain byte-for-byte equivalent as Python values. In particular, this module does not add debt, diagnoses, migration, income, household members, food preferences or historical travel. It adds no adult measurements to children. Eligibility and item marginals come from the existing evidence adapter.

The method is a five-class mixture using the **shape** of the published income-quintile response profiles. Classes are computational devices, **not assigned person income quintiles**. Five equal weights are an explicit modeling choice; there is no claim that a particular age/sex stratum has a uniform empirical income distribution.

For an item with source response probability `p(q,s)` for income-profile class `q` and response `s`, form a kernel proportional to:

```text
max(profile_floor, p(q,s)) ** association_strength
```

Iterative proportional fitting then changes the item intercepts until the weighted mixture of class-conditional probabilities equals the item's existing eligible marginal `target(s)`. The normalized row distributions and weighted column target are checked to numerical tolerance. At strength 1, between-class categorical odds ratios from the source kernel are retained while the overall margin changes to the eligible age/sex target. This transports the all-sex profile shape; it does not claim an observed age × sex × income joint table.

For each person, draw one latent class, then draw every resource item independently **within** that class. This creates association between items without turning them into one all-on/all-off bundle. Mixed combinations retain positive support where the item marginals permit them. Economic ease with a particular deprivation is neither forbidden nor automatically edited. Zero/one input marginals remain zero/one under this point-estimate model; this is not a claim of physical impossibility. The small kernel floor regularizes rounded source-profile zeros and is recorded as a parameter, not as an observed rate.

### Explicit sensitivity, not an estimated correlation

| Strength | Meaning |
|---|---|
| 0 | Exact conditional independence baseline; every latent class has the same eligible item probabilities |
| 0.5 | Attenuated between-profile contrasts |
| 1 | Published between-profile contrasts, with eligible item margins fitted |
| 1.5 | Stronger contrasts as a sensitivity case |

Strength is **not** an inter-item correlation coefficient or a fitted Swedish parameter. Default 1 is an experimental pilot setting, not a demonstrated optimum. All within-class residual associations are currently zero by assumption. Survey confidence intervals are preserved in the source records but are not propagated through this sensitivity experiment.

## Integration API and receipts

```python
from rich_resources import load_resource_model, prepare_resources, sample_resources

resource_model = load_resource_model(root, association_strength=1.0)
# Run after initial eligibility/marginal sampling, before the LLM editor.
prepared = prepare_resources(components["assignments"], resource_model, context)
coupled = sample_resources(prepared, resource_rng)
components["assignments"] = coupled["assignments"]
components["assumptions"].extend(coupled["assumptions"])
components["resource_receipt"] = coupled["resource_receipt"]
```

Use a deterministic, separately seeded RNG such as `random.Random(f"resources:{seed}:{index}")`. `prepare_resources` may be reused when simulating many people with the same eligible margins. Save the entire `resource_model` in the run registry, merge its `input_hashes` and source records, and calculate the overall registry hash **after** this addition. The module never edits the existing component or pipeline files.

`sample_resources` returns copied assignments, `unavailable`, `assumptions`, and `resource_receipt`. Source IDs, measurement definitions, units, reference periods and original empirical marginals remain attached. The assignment's `distribution.target_probabilities` remains the eligible marginal; `distribution.probabilities` becomes the actual class-conditional draw distribution. A separate `resource_sampling` record retains the original draw/value, version, model hash, strength and `joint_origin=model_informed_dependency`. It must not be presented as an observed inter-item correlation. `resource_receipt.class_is_person_income` is false. Latent class indices belong in audit data, not in biographies.

Coupling rejects already edited assignments or already coupled resource assignments. It also rejects invalid probabilities, altered model hashes, missing source cells, source-extraction mismatches and bad cache hashes. The model manifest includes its code hash, source input hashes, complete profile parameters and assumptions.

## Structured diagnostic results

**160,000 draws:** 10,000 per stratum per strength, across four representative age/registered-sex strata. These strata are diagnostic choices, not a weighted national sample. Seeds are `2026112800 + stratum_index`, with strata ordered as in the table. The same seeds are reused across strengths for paired simulation. Initial eligible assignment templates use seed 47; their target probabilities, not their initial sampled answers, determine the new draws.

“Core” means the thirteen adverse binary measurements. The two categorical questions are included in a separately returned inclusive burden histogram, not double counted as multiple traits. No person is required to mention any sampled constraint in prose.

| Stratum | Strength | Any core (%) | Zero (%) | One (%) | Two (%) | Three+ (%) | Mean burden | Ease + some core (%) | Max item error (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20 / Kvinna | 0 | 63.77 | 36.23 | 40.18 | 18.27 | 5.32 | 0.935 | 26.41 | 0.69 |
| 20 / Kvinna | 0.5 | 61.26 | 38.74 | 37.30 | 17.54 | 6.42 | 0.932 | 24.16 | 0.79 |
| 20 / Kvinna | 1 | 55.65 | 44.35 | 30.52 | 15.85 | 9.28 | 0.939 | 19.54 | 0.71 |
| 20 / Kvinna | 1.5 | 49.27 | 50.73 | 24.26 | 13.09 | 11.92 | 0.931 | 14.79 | 0.59 |
| 40 / Man | 0 | 65.34 | 34.66 | 39.78 | 19.20 | 6.36 | 0.984 | 26.84 | 0.85 |
| 40 / Man | 0.5 | 62.28 | 37.72 | 36.32 | 17.89 | 8.07 | 0.983 | 24.29 | 0.76 |
| 40 / Man | 1 | 56.25 | 43.75 | 29.93 | 15.48 | 10.84 | 0.980 | 19.26 | 1.02 |
| 40 / Man | 1.5 | 50.37 | 49.63 | 24.24 | 12.59 | 13.54 | 0.985 | 14.47 | 0.50 |
| 55 / Kvinna | 0 | 63.20 | 36.80 | 38.95 | 17.89 | 6.36 | 0.951 | 29.19 | 0.59 |
| 55 / Kvinna | 0.5 | 60.50 | 39.50 | 36.17 | 16.83 | 7.50 | 0.943 | 26.86 | 0.62 |
| 55 / Kvinna | 1 | 54.88 | 45.12 | 30.28 | 14.47 | 10.13 | 0.941 | 21.96 | 0.74 |
| 55 / Kvinna | 1.5 | 48.24 | 51.76 | 23.59 | 12.26 | 12.39 | 0.932 | 16.39 | 0.83 |
| 80 / Man | 0 | 30.25 | 69.75 | 25.55 | 4.32 | 0.38 | 0.353 | 18.59 | 0.39 |
| 80 / Man | 0.5 | 29.47 | 70.53 | 24.09 | 4.82 | 0.56 | 0.355 | 17.26 | 0.66 |
| 80 / Man | 1 | 27.78 | 72.22 | 21.43 | 5.41 | 0.94 | 0.352 | 14.60 | 0.87 |
| 80 / Man | 1.5 | 25.65 | 74.35 | 18.26 | 5.77 | 1.62 | 0.349 | 11.89 | 0.70 |

The finite-sample means fluctuate. Analytically, every eligible item marginal and therefore the expected total burden are unchanged. For age 40 / male, the expected core burden is **0.993 at every strength**. The exact mixture union moves from **65.520%** at strength 0 to **56.686%** at strength 1; ease plus any core constraint remains **19.663%** at strength 1. Those percentages describe the proposed model, **not observed Swedish joint prevalence**.

For that stratum, the complete observed core-burden histograms at strengths 0 and 1 are below, indexed by burden 0 through 13:

```json
{
  "strength_0": [0.3466, 0.3978, 0.1920, 0.0536, 0.0089, 0.0010, 0.0001, 0, 0, 0, 0, 0, 0, 0],
  "strength_1": [0.4375, 0.2993, 0.1548, 0.0724, 0.0276, 0.0073, 0.0010, 0.0001, 0, 0, 0, 0, 0, 0]
}
```

Stronger dependence concentrates the same expected burden among fewer people. That is a trade-off to inspect, not an objective to maximize. Selecting the strongest setting merely because it produces fewer people with “any hardship” could create an unsupported concentration of very difficult lives. The entire burden distribution and prose mention rates must be reviewed, alongside margins, favourable/ordinary lives and editor changes.

### Reproduce the diagnostics

```python
import random
from rich_components import load_registry, sample_components
from rich_resources import load_resource_model, prepare_resources, resource_diagnostics

registry = load_registry()
strata = [(20, "Kvinna"), (40, "Man"), (55, "Kvinna"), (80, "Man")]
for index, (age, sex) in enumerate(strata):
    context = {"age": age, "registered_sex": sex, "base_background": "Sweden-born"}
    assignments = sample_components(registry, context, random.Random(47))["assignments"]
    for strength in [0, .5, 1, 1.5]:
        model = load_resource_model(association_strength=strength)
        prepared = prepare_resources(assignments, model, context)
        result = resource_diagnostics(prepared, draws=10000, seed=2026112800 + index)
        # Retain the full result in the calling experiment's artifacts.
```

`resource_diagnostics` returns observed and exact-mixture full burden distributions, inclusive distributions, item targets/observed proportions, maximum item sampling error, ease/constraint overlap, seeds, model hash and parameters. It never labels the result population-certified.

## Validation and limits

**11 focused tests pass**:

```sh
PYTHONPYCACHEPREFIX=/private/tmp/personas-pycache .venv/bin/python -m unittest discover -s tests -p test_rich_resources.py -q
```

Tests cover raw-source reconciliation, both categorical bundles, numerical preservation of every eligible margin across varied age/sex strata, exact independence at strength 0, preservation of powered between-profile odds ratios, 5,000-draw marginals and mixed lives, changed concentration with unchanged expected burden, deterministic replay, unchanged unrelated attributes, no adult-resource leakage into children, zero/one targets, rounded-zero regularization, invalid parameters, provenance and late/double application safeguards.

The dependence remains uncertain. We have not observed the full inter-item joint distribution, modeled household-specific dependence, propagated survey-design uncertainty, calibrated the edited cohort or validated narrative effects. Source uncertainty and dependence uncertainty must not be collapsed into one sensitivity parameter. The model does not justify labeling each affected person poor, distressed, unhappy or traumatized. Nor does it resolve the editor's false logical veto; that prompt/assessment correction is still necessary.

### Frozen checkpoint inputs

| Input | SHA-256 |
|---|---|
| `dependency_evidence.json` | `2e1e01a011c42369c679b400cab2f0209ff4ef95f039affe53d6d7f26398aabe` |
| `sources.json` | `b0626066f82df4f0e4e9d19281fab8da426969c001cc404d9c9114012aac8df8` |
| `raw/scb_economy_expanded.json` | `34be74a7cab7ee6fca6757af756f5bb75af10e65aed1ab05722db0a627c7a731` |
| `raw/scb_leisure_expanded.json` | `1605813c9bb24ef4607a50e6d09fe0cc9c0a7c0b7e552e76ae394b271f9d233f` |

Paths in this table are relative to `research/rich_personas/everyday/`. Module code hash at this checkpoint: `47d5e68b609a22a012ac28fe2288466cfd0d9bc747802859ccb4c9d533fe7f3e`. Strength-1 model hash: `7ae1ad91cdbe260ff51584924da7c626cd500e05dc6ff71a2d79637894df056f`. Future run receipts take precedence if code, sources or parameters change.
