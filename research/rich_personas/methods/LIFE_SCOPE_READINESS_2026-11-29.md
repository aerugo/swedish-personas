# Life-stage scope readiness after the broader style-guide experiment

Reviewed 2026-11-29. This is a code and input-contract audit, **not proof that the
current model follows these instructions**. The broad13 experiment rewrote old
`dev05_connected16` life records; it did not regenerate them with the current
life stage. Keep inherited errors separate from new writer errors.

## What is already covered

The current recipe is `rich-swedish-development-0.10`, with
`connected-life-1.0`, `rich-generation-context-0.2` and
`rich-life-history-0.1`. In `run_person`, the life request uses
`project_components(selected, population_reference_year)`. Its shared rules are
therefore visible to life generation, not merely stored in a report. The old
dev05 life request used `compact_components` instead.

| Observed issue | Existing current protection | Remaining verification |
| --- | --- | --- |
| Below-cutoff substance screen becomes no impact on everyday life | `rich_context.RULES.screen` explicitly says a below-cutoff result does not establish absence of problems or impact; alcohol/drug rules retain the annual window and separate diagnosis. | Read any new below-cutoff case for added claims of unaffected functioning. Ordinary fictional consequences are permitted, but the screen cannot establish them. |
| Food affordability reduced to meat avoidance | `RULES.food` and the E216 statement explicitly include a vegetarian equivalent every other day. Vegetarian eating alone does not satisfy the deprivation measure. | Compare any described affordability limitation and meal pattern with the complete measure. Do not require biographies to discuss food insecurity. |
| Migration duration turned into first arrival, or latest ground into an entire migration route | `RULES.migration` retains cumulative registered time and **latest** recorded ground; unknown ground is not evidence of no refugee history. | Exact arrival ages/routes can be compatible fictional additions. Check their arithmetic, provenance and compatibility; do not label all added migration details false. |
| Own children conflated with household children | `RULES.resident_children`, `own_children` and `household` distinguish the measures, open counts and marital status. `LifeHistorySampler` does not impose a household-child floor on own parity. | Establish who the named children are when needed for a coherent story. Different counts, married/living alone, and adult children in the household are not contradictions by themselves. |
| Relative ages disagree with birth events | `LIFE_SYSTEM` already asks the model to coordinate household, timeline and details, including child ages. | `validate_life` checks event ages against the focal lifespan and member age ranges; it does **not** prove cross-record chronology. Julia, Patrik and Liam show why generation must still be read. |

No new source rules or sampling correlations were added in this audit.
`rich_context.py` and `rich_life_history.py` remain unchanged. In particular, a
failure in an old life record is not evidence that a current scope rule is absent.

## Narrow next life-stage change

For the next fresh end-to-end run, make the existing age-coordination instruction
operational: choose each relative's current age once; when describing that
relative's birth, derive the focal person's age at the event from the age
difference, allowing approximately one year for birthdays. Reuse those choices
throughout the record. This can fit in the existing life prompt without changing
the schema or adding an inference call. The fixed-life writer comparison must
not apply it retroactively to its frozen records.

Do not reject free text using a regex that guesses whose birth an event describes.
Do not equate joining a household, adoption or becoming a social parent with a
child's birth. If the event does not specify a biological birth, simple age
subtraction is not a sufficient contradiction test. Avoid forcing an exact date
into every life merely to make a check possible.

## Checks executed

`test_rich_context.py`: **17 passed**. The added regression covers all three
below-cutoff alcohol/drug use states, preserving the exact use state and annual
window, the no-impact inference warning, and non-mutation. Existing tests cover
the food equivalent, migration scope, own/resident distinction, source-window
fallback and preservation of all actual dev05 assignments.

`test_rich_life_history.py`: **13 passed**. These include source scope transport,
own-child parity without a resident-child floor, no false parental-survival
inference, preservation of unusual religious combinations, and explicitly
modeled distributions. These tests cover code and prompt inputs, not generated
prose quality or empirically validated joint distributions.

Audited file hashes:

```
9bb8acc7170681039f52c1b4f8041343d13d0a0dc0aede0fb7d18e562a7c6b43  src/rich_context.py
a762a78a32fbaf9c7cddb94ce37259828aa07584769ad8cf347c3fdf86fd7efd  src/rich_life_history.py
13bd8c0c44553b0877ab5f6c36bf6511c04f609e494cbc1d8cdf0770e984cdc9  tests/test_rich_context.py
d2954d8a46c72b57d062524cef0bcfd7a6d48df700e457ef3620a90e2c262510  tests/test_rich_life_history.py
```

For fresh generation, preserve full life/prose receipts and read every person in
the development batch. Log both violations and relevant rules that had no
applicable sampled case. Absence of an applicable case does not validate that
rule. Review comfortable and ordinary lives as well as complicated ones; do not
sample additional hardship to make this audit easier.
