# What persona research changes in our recipe

Research checkpoint: **2026-11-29**. This is a decision record for Swedish Personas,
not a claim that a new recipe has passed. Sources were inspected in the linked
reviews; proposed applications below are our inferences.

**Main conclusion:** reuse the separation of empirical population sampling,
individual elaboration and downstream use. Change how we construct and present
biographical material to the writer. More demographic columns, longer prompts or
higher temperature do not by themselves produce rich, varied lives.

## What we inspected

- [Nemotron review](NEMOTRON_PERSONAS_REVIEW.md): five release cards in depth,
  additional country cards, the pinned Data Designer notebook, SDG-PGMs code,
  and three fields from the first ten USA and UK records. These are convenience
  samples, not population estimates or full-profile evaluations.
- [Eight other projects](OTHER_PERSONA_PROJECTS_REVIEW.md): PersonaHub,
  PersonaCraft, Persona Generators, Population-Aligned Persona Generation,
  interview-grounded agents, sample-free household synthesis, LLM-BN and the
  Artificial Societies Benchmark. Different projects optimize training-data
  variety, UX usefulness, population fit or behavioral simulation; their success
  metrics are not interchangeable.
- [Realism and evaluation research](REALISM_EVALUATION_RESEARCH.md): positive
  narrative templates, grounding beyond demographics, and excessive correlation
  between synthetic people's attitudes.

## Practices to adopt, test or avoid

| Practice | Evidence and limit | Decision for Swedish Personas |
| --- | --- | --- |
| Explicit statistical dependencies and typed intermediate records | [Nemotron's walkthrough](https://docs.nvidia.com/nemo/datadesigner/dev-notes/designing-nemotron-personas) and [SDG-PGMs](https://github.com/NVIDIA-NeMo/SDG-PGMs) expose the architecture; the supplied US example counts are placeholders, not the released population model. | **Adopt the pattern.** Keep Swedish source tables, units, eligibility, periods and assumptions. Extend existing conditional sampling before considering a framework migration. |
| Separate population diversity from individual expansion | [Persona Generators](https://arxiv.org/html/2602.03545v2) separates those tasks; its large optimization budget and model-judged realism do not establish Swedish validity. | **Adopt the separation.** Sample the population first, then let ordinary fiction make individuals specific. Do not ask the writer to invent rare-trait prevalence. |
| Ground dispositions, practices and context beyond demographics | [SCOPE](https://arxiv.org/html/2601.07110v1) and [rich self-report agents](https://arxiv.org/pdf/2411.10109v4) find benefits from actual human information. The studies are US-based and do not show that LLM-invented interviews provide the same benefit. | **Extend evidence research.** Look for Swedish SOM/ESS/WVS measures and qualitative accounts that reveal practices and choices. Use compatible distributions where available; treat invented motives as fiction. No compulsory values section for every person. |
| Match distributions rather than maximize range | [Population-Aligned Persona Generation](https://arxiv.org/html/2509.10127v3) calibrates against human psychometrics; transfer outside calibration instruments is less certain. | **Test calibration when a Swedish reference exists.** Diverse extremes are not automatically correctly weighted. Keep challenge cases separate from a representative sample. |
| Check joint structure as well as margins | [Barrie and Cerina](https://cjbarrie.com/papers/barrie-2026-synthetic.pdf) report excessive attitude correlation; [LLM-BN](https://arxiv.org/pdf/2505.04196) illustrates that feasibility and distributional fit can move in opposite directions. | **Adopt separate checks.** Audit supported pairs, household consistency and accumulation of positive/adverse traits before and after editing. Neither rarity nor absence in a finite source sample proves impossibility. |
| Inspect narrative structure, not only repeated phrases or sentiment | [All too perfect](https://link.springer.com/article/10.1007/s10462-026-11641-3) finds recurring life-story patterns even with high-temperature generation; its prompts can themselves prime those patterns. | **Adopt structural reading.** Code opening function, topic progression, conclusions, causal explanations and concrete relationships across complete profiles. Negative words can occur inside a uniformly uplifting story. |
| Make empirical facts available without requiring all of them to dominate prose | Nemotron's [example prompts](https://github.com/NVIDIA-NeMo/DataDesigner/blob/f0ff3b522062f35f511878861c51ab77b0e4873d/docs/colab_notebooks/7-nemotron-personas.ipynb) repeatedly cue heritage, worldview and named specifics. Its first-ten USA/UK backgrounds all open with origin or upbringing in our reading. This does not prove the prompt caused every released pattern. | **Test a different interface.** Retain complete facts internally; choose salient material for a portrait. Do not turn each column into an obligatory paragraph or equate a missing prose mention with an absent trait. |
| Validate the intended use | [Artificial Societies Benchmark](https://arxiv.org/html/2609.30030v1) and the other studies expose different failure modes for behavioral agents, task data and population synthesis. | **Keep three verdicts separate:** readable individual portraits, population fidelity, and useful/faithful behavior in RL tasks. Passing one never certifies the others. |

Do **not** import generic independent Big Five draws as measured Swedish
personality, use a billion-persona headline as evidence of realism, treat synthetic
interviews as human evidence, or require disease claims, ambition narratives or
cultural explanations within the fields. Do not add a negative-trait quota to
counter positive bias.

## What our own experiments add

The original dev05 reading found all 15 main portraits household-first, 14/15
backgrounds mentioning religion, and common competence praise and health-benefit
explanations. All fifteen completed profiles were read; the original infant
failure remains in the archived run.

Two fixed-six experiments followed. The writer-only change retained the original
facts, life record and user message while changing the system prompt; it failed
to break the structure. The subsequent recipe
0.9 changed both life construction and writing while retaining identical sampled
people and components. All six completed all eleven fields, at 456–545 words
(median 500), but **all six still begin the main portrait with residence/household
and background with origin/upbringing**. Specific work and craft material often
became less concrete. Some food detail improved; factual and Swedish-language
errors remain. Neither experiment is accepted.

The second run used 16 saved model responses: six life calls and ten prose calls,
including four format/field-validation retries; 331,447 input and 28,971 output
tokens. There were no classifier or component-editor calls in this controlled
generation test. This evaluates combined life-and-writer behavior at fixed
statistical inputs and does not change the chosen
production policy. The 316 passing code tests verify mechanics, not portrait quality.

Evidence: [original structure audit](DEV05_BACKGROUND_STRUCTURE.md),
[other-field audit](DEV05_CROSS_FIELD_STRUCTURE.md),
[writer-only reading](WRITER_STRUCTURE_V1_READING.md),
[both-stage reading](STRUCTURE_DEV06_READING.md),
[comparison report](../../../artifacts/rich/structure_dev06/comparison.html),
[usage and lexical diagnostics](../../../artifacts/rich/structure_dev06/narrative_diagnostics.json).

## Next bounded experiment

**User amendment after the omission audit:** the
[narrative selection plan](NARRATIVE_SELECTION_PLAN.md) makes material selection
explicit and stochastic. Rare sampled traits should usually reach the prose;
common ones vary, while meaningful relationships, history and ordinary friction
receive weight independently of rarity. Keep all facts as consistency constraints,
select connected units, and measure faithful realization across all eleven fields.
The supplied report shows that less exhaustive prose alone is not sufficient:
selection can discard exactly the material that makes a person believable.

**Hypothesis:** the biography representation, category names, reference examples
and exhaustive component presentation are steering the writer toward an inventory
even when the prose instructions prohibit one. This is an inference to test,
not an experimentally isolated cause.

1. Preserve the same six people, statistical assignments, model and inference
   settings for development. Freeze inputs, prompts, implementation and comparison
   criteria before making calls. Keep the current failed attempts.
2. Use the existing life-building call to construct connected material without an
   eleven-field topic agenda: ordinary past, ongoing relationships, practical
   context and routines where they help describe this person. Do not impose an
   event, trauma, conflict, lesson, quirk or narrative arc on every person.
3. Present compact Swedish semantic facts with their actual scope, separately
   from the invented life. The existing context projection needs fidelity checks
   and actual token measurement before adoption. Complete provenance remains in
   stored records even when it is not repeated in every prompt.
4. Let the existing writing call select and organize that material into eleven
   Swedish fields, mapping to legacy English export keys afterward. Review style
   references for repeated openings; select references for prose qualities rather
   than copy their life content. A rename alone is not the experiment's solution.
5. Read all 66 fields and compare substance, structure, Swedish idiom, factual
   fidelity and costs. A different opening followed by the same origin → religion
   → holiday inventory fails. Longer but more generic text also fails. Preserve
   comfortable, ordinary and unusual lives without forcing equal narrative shares.
6. Only an improvement that survives complete development reading moves to the
   already planned fresh cohort. If the interface still fails, isolate model or
   reference effects in a later bounded test rather than silently escalating the
   number of review calls.

This plan keeps the **one short 1–5 classifier, score 1-only component editing**
chosen by the user. It adds no automatic pairwise judgment, alternative-biography
generation or style-revision loop. Manual experimental comparisons are development
evaluation, not per-person production stages.

## Remaining evidence gaps

None of the inspected work establishes a validated recipe for rich, contemporary
Swedish biographies covering the whole age range and the user's component breadth.
The foreign projects inform methods; their prevalence tables and cultural
associations are not Swedish data. Swedish joint life-history evidence, sampled
versus narrated trait exposure, sensitive additions made during elaboration, and
occupational-task behavior all remain separate work. The
[POR](../../../docs/RICH_PERSONAS_POR.md) retains those requirements and open gates.
