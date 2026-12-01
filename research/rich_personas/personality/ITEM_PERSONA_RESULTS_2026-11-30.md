# Conditional personality tendencies: adapter works; writing screen does not pass

Status: research-only, no production activation. The numerical item model is
retained, but appending its sampled tendencies to the final writer does not meet
the declared literary criterion. All eight responses are preserved. The mission
remains active and unachieved.

The [full paired report](../../../artifacts/rich/gemma_item_tendencies4_v1/report.html)
contains every biography field, both lists, the complete original records, all
twenty sampled responses per person, exact writer inputs and editorial evidence.
The [pre-run plan](ITEM_PERSONA_PLAN_2026-11-30.md) remains frozen.

## Adapter and numerical checks

The real source module [rich_personality_items.py](../../../src/rich_personality_items.py)
adds a reversible research adapter. Existing ten-aspect scores, demographics,
components, life records and narrative selection are unchanged. The adapter
returns a separate receipt rather than modifying the original profile. It uses
the [frozen Swiss conditional model](ITEM_TENDENCY_RESULTS_2026-11-30.md), with
hash-verified parameters and item wording. No raw research respondent is sent
to the inference provider.

One of five alternative twenty-item blocks is sampled, with the declared
50%-shrunk residual correlation. Raw agreement and reverse-keyed responses stay
distinct. Three to six items are uniformly selected for the writer, including
neutral answers when drawn. This attention distribution is a design choice,
not an estimated Swedish prevalence. Nothing forces all aspects to appear or
assigns an event, flaw, occupation, crime or scene from a response.

The full-score to eight-item-predictor conversion remains an explicit
unvalidated assumption. The research writing uses the predeclared identity
bridge. Two weaker scenarios are numerical sensitivity checks, not alternatives
chosen after seeing the writing. Adult scope is 18–90; three of the original
twenty records are outside it and receive ineligible receipts.

The [adapter audit](../../../artifacts/rich/bfas_item_adapter_v1/audit.json)
contains 10,200 draws: seventeen eligible people, 200 seeds and three bridge
scenarios. Original hashes are unchanged; probabilities are finite and sum to
one; attention counts include 3, 4, 5 and 6. Every one of the 200 draws per person
in the identity scenario has a distinct block/response pattern. This says
nothing about whether the resulting lives are distinct.

Three hundred probabilities match the SciPy implementation to a maximum absolute
difference of 2.22e-16. Mean absolute response changes versus the identity bridge
are 0.2505 for strength 0.8 and 0.5581 for strength zero. These quantities measure
sensitivity, not measurement error or Swedish calibration. Four implementation
tests cover replay, immutability, RNG separation, reverse keys, payload isolation,
age/score scope and parameter-tamper rejection.

## Actual writing comparison

Four fixed, familiar adults receive a fresh control and a fresh candidate. Both
use the original Gemma Swedish guide, statistical constraints, life material,
priorities and work records. The only input difference is the additional tendency
field. Neither receives the previous finished biography. Existing provisional
material may constrain the effect; this comparison does not test tendency-led
construction of new life material.

All eight requests complete through the actual client and StageRunner:
`nvidia/google/gemma-4-31b-it`, temperature 0.7, thinking off, maximum 8,192 output
tokens, one HTTP attempt and one stage attempt per request. There are no failed
or unknown provider outcomes, replacements, quality retries, sketch calls or
critic calls. Provider usage is **182,065 tokens**: 170,689 input and 11,376 output.
No input truncation or output-budget reduction occurred.

All **88 text fields and sixteen lists** were read against the complete four
life records, their 95 detail notes and sampled tendencies. This was a non-blind
Codex reading with one draw per cell. It is not a panel result or an estimate
of average model behavior.

| Person | Whole-portrait judgment | Main evidence |
| --- | --- | --- |
| Håkan | Control slightly stronger; no clear gain | The control retains ordinary irritation. The candidate substitutes general distance and history-related praise, adds a book quantity and a broad negative inventory. |
| Saga | Mixed, with new meaning drift; no clear gain | Friends and games return to running prose, but recovery and roots dominate. The 14,000-kronor cash-margin threshold becomes an unspecified few thousand. |
| Sara | Control slightly stronger; no clear gain | Concrete work and dancing with Leo survive in both. The candidate gives less explicit information about Maja's residence, softens the clothing constraint and retains awkward inherited phrasing. |
| Birgitta | No clear gain; new chronology discrepancy | The colleague friendship receives more space, but inner peace remains the organizing interpretation. Moving in with Lennart becomes ten years ago despite age 80 and the given household event at 75. |

**Zero of four pairs shows a clear whole-portrait improvement; at least three
were required.** More words do not alter this judgment: two candidates are
longer and two shorter. No claim is made that every selected tendency must be
explicitly visible. The failure is the absence of a convincing overall gain,
not incomplete checklist coverage.

The comparison preserves distinctions between error types. Saga's lower cash
threshold is an unsupported refinement, not a logical impossibility. Håkan's
advent church visit is inherited; church attendance need not mean attending a
service, so its relationship to the no-service measure is unresolved, not a
proven new contradiction. Sara's low stress measure and mood variation can
coexist. Neither low orderliness nor a particular compassion score prohibits
skill, kindness or an unusual combination.

The user-preferred Stig/Julia portraits and the earlier
[authored-material comparison](../methods/MATERIAL_ENRICHMENT_RESULTS_2026-11-29.md)
remain useful positive references: relationships carry particular actions and
small reactions. They are not flawless gold standards, nor templates to copy
into every person. The current item addition does not reliably recover that
kind of specificity.

## Integrity and report verification

The saved verifier checks frozen code, model, input and source hashes; exact
provider request and response reconstruction; one-attempt bounds; all eleven
fields; and preservation of underlying facts and life records. The separate
editorial file records **seventeen findings**, with **34 exact output excerpts
and twenty exact source values** checked by the report builder.

Desktop and mobile browser checks verify 104 rendered text/list values per
viewport, all four full source records, all four tendency receipts, all eight
exact inputs, links and expanded layout. **242 checks pass**, with no browser
errors; desktop overview and mobile portrait screenshots were inspected. These
are artifact checks, not automated literary ratings.

The report SHA-256 is
`ebc7586b394ceabd332737772ab4e1bbcfd276aac2b0dc3b3f760a85b7ec57c7`.
The source twenty-person delivery remains unchanged and is still development
material, not a fresh evaluation cohort.

## Decision and next work

Keep the adapter inactive in the production generator. Do not select different
items, turn up correlations, increase output tokens or add a routine rewrite
loop to make the experiment look successful. This result narrows the claim:
an empirically fitted response model does not itself solve narrative realization,
and the tested late addition did not overcome the old material's framing.

Before another inference batch, specify the first stage being changed and why
its mechanism differs from the already failed personality sketches, focused
material, action schemas and final-writer additions. Distinguish two still open
questions: how new life material can embody varied sampled tendencies, and how
the writer can preserve and develop good material already present. Do not assume
moving the same instructions earlier will work. Use the actual positive authored
examples to define substantive evidence, without turning their form into a
mandatory scene or relationship checklist.

W1 must also retain exact household chronology and measurement meanings across
fields. A future narrow source-contract repair needs its own declared test; it
cannot claim richness merely by preventing errors. R01–R25, all ten aspects,
varied narrative attention, population realism, rich consistent unique prose
and downstream perspective individuality remain requirements. This checkpoint
updates evidence and priorities, not the mission's acceptance standard.
