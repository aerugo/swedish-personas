# Realism evaluation: evidence relevant to the current writing failure

Read 2026-11-29. These are research findings, not Swedish population estimates or
validation of our Gemma recipe. The applications below are our proposed adaptations.

## Narrative sanitization and structure

[Corrêa et al., *All too perfect*, Artificial Intelligence Review, 15 July 2026](https://link.springer.com/article/10.1007/s10462-026-11641-3)
study 40,000 personas from Llama 3.3 70B and Qwen 2.5 72B in English, Portuguese,
Spanish and German. Their minimally conditioned prompts and high-temperature
sampling still produce strong positive framing and repetitive origin/growth
narratives. The authors acknowledge that their backstory instruction itself
encourages some shared structure. Sentiment labels also misread some
adversity-to-redemption stories. Data and scripts are released in the
[authors' dataset repository](https://huggingface.co/datasets/Polygl0t/multilingual-personas).

This is an observational study, not proof that alignment alone caused the pattern
or that a particular mitigation works. There is no matched base-model comparison.
Swedish and our model were not tested. Its narrative-role categories are analytic
devices, not target population proportions.

**Application:** inspect topic sequence, the role of opening/closing sentences,
compulsory explanations and emotional resolutions. Do not optimize a negative
sentiment quota or copy literary archetypes into the sampler. Keep comfortable
and uneventful lives. Temperature is a test variable, not the primary remedy.

## Rich information versus rich-sounding prose

[Venkit et al., SCOPE, arXiv2601.07110v1, 12 January 2026](https://arxiv.org/html/2601.07110v1)
compare persona constructions using a 141-item protocol from 124 US participants,
seven models and an external SimBench evaluation. Human-grounded values, identity
narratives and behavioral facets improve some alignment measures over demographic
conditioning. Longer model-written summaries do not replace that grounding.
In the reported GPT-4o SimBench comparison, Nemotron text-only accuracy is 49.6%
and SCOPE-augmented Nemotron 53.3%; these are task-specific results, not biography
quality scores or all-model population accuracy. The paper acknowledges cultural,
instrument and calibration limits; it describes code release as forthcoming.

**Application:** grow Swedish evidence for values and ordinary practices, and
retain the difference between observed distributions and invented life detail.
Do not infer all values from education, religion or origin. Longer text alone
cannot close our realism gate. Assess writing quality and any later agent behavior
separately. SCOPE's facets are a research coverage guide, not compulsory sections
to fill for every person. This study does not validate ungrounded LLM completion
as a substitute for Swedish evidence.

## Excessive consistency can be another distortion

[Barrie and Cerina, author manuscript, 26 February 2026](https://cjbarrie.com/papers/barrie-2026-synthetic.pdf)
compare 28 LLMs with the 2024 US General Social Survey across 52 attitude items.
Their analysis examines correlations, dominant dimensions and demographic
mediation, finding more tightly constrained belief patterns in the generated
responses. Matching individual item frequencies can therefore coexist with
distorted relationships between answers. This is evidence about synthetic survey
responses, not a direct experiment on our biography editor or Swedish culture.

**Application:** keep the user's lowest-rating-only editor gate, but evaluate its
effects on joint structure. Include believable cross-cutting lives in tests and
record how often they trigger editing. Where Swedish joint data exist, compare
associations before and after life generation and writing. Where they do not,
report model assumptions and sensitivity; do not call a tidy story empirical
validation. The goal is to remove actual implausibility without turning all
traits into one mutually explaining lifestyle.

## Concrete additions to the evaluation plan

1. Audit all eleven fields by topic sequence and rhetorical function, with named
   cases and denominators. Similar embeddings and repeated n-grams are useful
   screens; editorial reading establishes what the repetition means.
2. Track both assigned prevalence and prose mention rates. A rare identity may
   dominate every paragraph even when its assigned population count is correct.
3. Compare richness through sustained relationships, remembered experiences,
   decisions and practical competence—not object colors, adjective counts or
   word counts alone. Ordinary fictional detail remains permitted.
4. Keep source definitions and final biography claims linked. A readable life
   may still change annual to lifetime scope, a household count to own children,
   or a frequency interval to an incompatible routine.
5. Run separate representative and challenge samples. Challenge-set breadth must
   not become the population's frequency distribution.
6. Before RL use, evaluate goals, task constraints and interaction behavior with
   held-out tasks. A good portrait is useful input but does not establish that its
   agent behaves like the Swedish subgroup it represents.
