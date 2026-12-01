# Household pets and boats: bounded implementation

Implemented 28 November 2026 in `src/rich_household_assets.py`. This adapter uses the existing everyday evidence and adds no inference calls. It does not alter `rich_households.py`, `rich_components.py` or the pipeline. Integration is a separate root-agent action.

The adapter makes pets, ordinary small boats and sailing boats available without treating household prevalence as measured person prevalence. A pet or boat is shared at household level. Personal boating use remains a separate observation.

## API and returned receipts

```python
from rich_household_assets import (
    HouseholdAssetsSampler,
    validate_asset_constraints,
)

assets = HouseholdAssetsSampler(root=repository_root)
extra = assets.sample(
    base,
    rng,
    assignments=existing_assignments,
    household_context=None,
)
errors = validate_asset_constraints(existing_assignments + extra["assignments"])
```

`sample` returns `assignments`, `unavailable`, `assumptions`, `household_context`, `person_weight`, `person_age`, `audit_observations` and `preserved_assignment_ids`. It never mutates the input. Merge `assets.sources` and `assets.input_hashes` into the registry receipts. Remove superseded disabled catalogue entries from displayed unavailability when the adapter actually supplies those assignments.

Use a separately seeded RNG per persona. The normal `base.uuid` becomes the stable default focal-household ID, so generating a larger sample does not change earlier personas. Supply an explicit `household_context.id` if several records really share a household. Independent calls to `sample` do not share a cache; use the batch method for shared households.

```python
results = assets.sample_population(rows, rng)
report = assets.audit(results)
```

Batch rows accept `base`, `assignments` or `components.assignments`, and optional `household_context`:

| Context field | Meaning |
|---|---|
| `id` | Shared household identifier. Without one, a unique focal-household ID is constructed from the row ID or index. |
| `member_ages` | Complete household age list, including the focal person; determines size unless supplied separately. |
| `size` | Positive integer household size when complete ages are unavailable. |
| `person_weight` | Person expansion weight, default 1. |
| `household_weight` | Optional explicit household expansion weight. It is applied once to a shared household, not once per member. |

When size is unavailable, the adapter estimates it from SCB household type and resident-child count. A focal child is already included in that child count. The 3+ group is provisionally three; adults in “other household” are modeled. For a child with unobserved co-resident ages, an adult age `child age + 30` is used **only to determine survey-frame eligibility**. This assumption is logged and is not emitted as a parent-age fact. Explicit member ages override it. Older people living alone are not brought inside a survey frame through an invented younger co-resident.

The default ownership association with household size is neutral: `boat_multi_person_odds_ratio=1.0`. A nonneutral value is a sensitivity assumption. In batch mode a fitted logit intercept preserves the household-weighted 19% target. The report gives a qualitative direction—larger households are more likely to own boats—but no numerical ratio used here. Single-record mode always uses the unadjusted source household rate.

## Sources and units

| Measure | Evidence | Unit and limit |
|---|---|---|
| Any pet 34%; dog 14%; cat 20%; smaller pet 5% | Agria/SKK/Novus 2024 | Household rates; 9,854 panel respondents aged 18–89. No published cross-species joint. |
| Dog count: one 77%, two 18%, three or more 5% | Same survey | Conditional on a dog-owning household. |
| Cat count: one 56%, two 32%, three or more 12% | Same survey | Conditional on a cat-owning household. |
| Own/part-own/pool a leisure boat: 19% | Transportstyrelsen 2025, figure 2.1.1, p.11 | Households with at least one member aged 20–74. Includes small craft and boards. |
| One boat 53%, two 24%, three 12%, four or more 11% | Figure 2.1.2, p.12 | Boat-owning households. |
| Seaworthy 86%, needs repair 13%, scrap 1% | Figure 2.1.3, p.13 | Boats, not households. |
| Detailed boat-type shares | Table 2.2.1, p.18 | Seaworthy boats. Twelve detailed categories sum to 100%. |
| Recent boating participation 36% | Figure 3.1.1, p.23 | People aged 20–74 who used or spent time in a leisure boat in Sweden during the previous 12 months. |
| Somebody in household belongs to a boat club: 11% | Figure 3.8.1, p.40 | Boat-owning households. Does not identify which person belongs. |

The primary sources were checked directly: [Agria's 2024 release](https://news.cision.com/se/agria-djurforsakring/r/fler-husdjur-i-svenska-hushall,c4050158) and [Båtlivsundersökningen 2025](https://www.transportstyrelsen.se/globalassets/global/publikationer-och-rapporter/rapporter/sjofart/batlivsundersokningen-2025.pdf). Existing source IDs remain `agria_pets_2024` and `boating_2025`. The 2026 pet release is not used: its public description leaves the national-prevalence denominator unclear. The 2024 rate remains explicitly historical.

Boat source files and the everyday registry files are hashed by the adapter. The cached boating PDF hash is checked against the source register. Extra numeric extractions are recorded in `assets.sources["boating_2025"]["adapter_extractions"]` with page and table/figure locators. No new household sailboat rate is attributed to the source.

## What is modeled

Pet sampling fits the maximum-entropy joint over the seven nonempty dog/cat/small-pet combinations, plus no pets. It matches all four published household marginals. This is a joint-distribution assumption, not evidence that dog and cat ownership are independent. The three surveyed categories are treated as covering survey pets; horses or unmeasured animal categories do not receive invented prevalence. Small-pet species and breeds may be ordinary fictional elaboration. Dog/cat counts keep three or more as an open group.

Boat inventories are modeled in stages: household ownership, source count group, object condition and object type. The four-or-more group is represented by four illustrative objects. Type and condition are provisionally independent within and between households; the measured seaworthy type mix is explicitly transported to repair/scrap objects. These choices make a usable first model but do not reproduce every source's estimated fleet total, wealth association or geography.

The detailed source shares distinguish sailing boats without overnight accommodation (1.8%), sailing boats with only temporary overnight accommodation (0.4%) and cabin sailing boats or motorsailers (3.6%). Together they are 5.8% **of seaworthy objects**. The resulting chance that a modeled household has at least one sailing boat depends on the number of boats and the assumed within-household allocation. It is not a measured 5.8% household ownership rate. The module records its resulting household prevalence with no source target rather than silently comparing unlike units.

Existing `boating_participation` is preserved. If absent, it can be sampled at 36% for ages 20–74, with the unmeasured ownership/use relationship declared independent. Owning a boat does not force recent use; recent use does not force ownership. The derived relationship permits a nonowner to have been on a friend's, hired or other boat, while the specific explanation remains fiction. Lack of recent use does not mean lack of access.

## Editing and invariant checks

`validate_asset_constraints(assignments) -> list[str]` accepts the complete assignment list and changes nothing. It checks:

- Pet-any against species presence, including valid conditional count groups.
- Boat ownership against inventory, boat-count group and conditional club membership.
- Inventory length and object categories against the count group.
- The derived sailboat flag against the actual modeled boat types.
- The derived ownership/use relationship against its parents when both are supplied.

`household_boat_inventory`, `household_sailboat` and `boat_ownership_use_relationship` have `editable=False`. The inventory and relationship have a single allowed current state. The editor must honor this flag. If a structural parent changes, regenerate its dependent inventory/relationship; do not keep stale derived statements. Other coordinated changes must pass the helper before prose generation. `audit` reads current assignments and rejects incoherent edits instead of trusting stale cached outcomes.

## Source-weighted validation

For a uniform person sample, a focal household's contribution to household estimates is `person weight / household size`. Shared household IDs sum the contributions of their sampled members; explicit household weights override that projection. This corrects the measurement unit under the size assumptions. It is not a guarantee that guessed sizes or an unrepresentative sample are accurate.

The audit compares pet and boat ownership at household weight, animal counts within the appropriate owner households, boating participation at person weight, and seaworthy boat type at object weight. Each boat inherits its household expansion weight. It reports modeled household sailboat ownership separately with no measured target.

Fourteen focused tests passed with:

```text
python3 -B -m unittest discover -s tests -p 'test_rich_household_assets.py' -v
```

A seeded validation fixture contained 6,000 synthetic age-40 focal records with household sizes 1–4; it is a sampler test, not a representative Swedish sample. Seed 55177, neutral size association:

| Quantity | Weighted result | Source target |
|---|---:|---:|
| Any pet, households | 33.73% | 34% |
| Dog, households | 13.95% | 14% |
| Cat, households | 19.57% | 20% |
| Smaller pet, households | 4.98% | 5% |
| Boat ownership, households | 19.04% | 19% |
| Recent boating, people | 35.17% | 36% |
| Sailing boats, seaworthy objects | 5.66% | 5.8% |
| Any modeled sailing boat, households | 1.81% | No measured target |

Tests also verify the exact weighted expectation under a nonneutral sensitivity ratio, shared-household consistency, age-frame boundaries, preservation of existing personal use, no double-counting the focal child, stable IDs, source hash receipts and rejection of incoherent edits. No inference or biography generation was performed for this package.

Remaining gaps are the pet species joint, numerical ownership associations with household size/income/location, the four-plus boat-count tail, co-ownership links between different households, and boat type clustering within households. These are declared assumptions or open scope—not reasons to suppress pets and boats from the fictional population.
