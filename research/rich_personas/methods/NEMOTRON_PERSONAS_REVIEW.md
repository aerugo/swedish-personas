# Nemotron Personas: what to reuse, and what it does not solve

Research checkpoint: **2026-11-29**. Public-source inspection only; no inference, installation, or production changes. Findings distinguish released data, executable example code, authors’ descriptions, and our proposed changes. Cached inputs and SHA-256 receipts are in `nemotron_sources/retrieval_manifest.json`.

**Recommendation:** reuse the separation between statistical sampling and imaginative elaboration, explicit dependency graphs, typed intermediate records, and reusable person seeds. Do not adopt Nemotron’s prose prompts or biographies as the style target. The available examples reproduce the background formula we are trying to remove. A different writer interface is a justified experiment; another longer instruction against formulaic writing is not evidence of a solution.

## 1. Current releases and counting units

The current NVIDIA catalogue contains 13 repositories: USA, Japan, India, Singapore, Brazil, France, Korea, El Salvador, Vietnam, Belgium, Germany, UK, and Finance-Japan. The last is a domain extension. This inventory was checked against the public API and cached; the developer note’s seven-country headline is older than this inventory. [Current collection](https://huggingface.co/collections/nvidia/nemotron-personas).

The headline number often counts **descriptions**, not distinct people. USA’s six million personas are one million records with six principal persona-description fields. Counts should therefore never be compared directly with Swedish Personas’ person count.

| Release inspected | Card version/date | Records and language | Reported generator | Important boundary |
|---|---|---|---|---|
| [USA](https://huggingface.co/datasets/nvidia/Nemotron-Personas-USA/blob/5b4cd35ab46490c1da1bd2b5a2324d6f871be180/README.md) | 1.1, 2025-10-28 | 1M, English | GPT-OSS-120B | Adult-only; replaces the original 100k-record Mixtral release |
| [Japan](https://huggingface.co/datasets/nvidia/Nemotron-Personas-Japan/blob/f1f37019d8497143c507b3deb547e65646de2ab7/README.md) | 1.0, 2025-09-23 | 1M, Japanese | GPT-OSS-120B | Adult-only; six principal descriptions per record |
| [India](https://huggingface.co/datasets/nvidia/Nemotron-Personas-India/blob/adefeefcc0fc3f85726d20bed0e4ed8d66372a54/README.md) | 1.0, 2025-10-13 | 3M rows across English, Devanagari Hindi, Latin-script Hindi | GPT-OSS-120B | Seven principal descriptions; cross-language identity equivalence was not audited here |
| [UK](https://huggingface.co/datasets/nvidia/Nemotron-Personas-UK/blob/0bb75b1469b90795eb56fa8a64927dac77dd0a11/README.md) | 1.0, 2026-10-20 | 1M, English | Gemma 4 31B | Same writer family as our pilot; three national census PGMs |
| [Finance-Japan](https://huggingface.co/datasets/nvidia/Nemotron-Personas-Finance-Japan/blob/c73cc865652320aa2a4ee1c48fcd8ccc8a3d6b94/README.md) | 1.0, card date 2026-11-10 | 1M, Japanese | Gemma 4 31B | 50 columns including UUID; nine principal descriptions |

These are card release dates, not repository creation or last-modification dates. All five releases declare CC BY 4.0. The cache also includes the other eight country cards, but they are not needed to decide our immediate prose experiment.

## 2. What is actually published about generation

The author walkthrough describes a four-stage Data Designer DAG: personality sampling; demographic PGM sampling; one structured LLM call for cultural background, skills, goals, hobbies and list forms; then another structured LLM call synthesizing domain descriptions. It also describes adding domain columns. Its illustrated final schema includes finance and healthcare, whereas general public releases omit those columns. It is a reusable example, not a version-exact manifest for every country release. [Author walkthrough](https://docs.nvidia.com/nemo/datadesigner/dev-notes/designing-nemotron-personas).

The actual public USA schema contains ten narrative fields and two list fields. Our eleventh narrative field, healthcare, therefore cannot inherit statistical grounding from that public text schema. Output compatibility does not require using identical English category names inside the writing prompt.

**Exact inspectable recipe:** the [pinned companion notebook](https://github.com/NVIDIA-NeMo/DataDesigner/blob/f0ff3b522062f35f511878861c51ab77b0e4873d/docs/colab_notebooks/7-nemotron-personas.ipynb), cells 28–29 and 35–36, publishes the actual example prompts and Pydantic fields. Its example model is GPT-OSS-20B, not the releases’ universal generator. Its default path consumes an existing NGC person seed. The new-PGM branch raises `NotImplementedError` until a custom generator is supplied.

Prompt instructions require cultural explanation of worldview, the name in every description, implicit heritage through traditions/values, named dishes/artists/destinations, and specific health conditions. Final descriptions are mostly one sentence. The helper samples five independent traits using `Normal(50,10) + Normal(0,2)`, clipping to 20–80 and rounding, then maps them to prose labels. Its default path instead reads existing traits. These are inspectable implementation choices, not demonstrated Swedish distributions. The notebook supplies no automatic source-research agent, biographical event-history engine, or population-certified writer.

The [SDG-PGMs framework](https://github.com/NVIDIA-NeMo/SDG-PGMs/tree/c34fd1a317d8aedddae7de646a7942cf6a1e1e16) provides cascaded Bayesian networks, conditional sampling, constraints through rejection sampling, and post-processing. The [US worked example](https://github.com/NVIDIA-NeMo/SDG-PGMs/blob/c34fd1a317d8aedddae7de646a7942cf6a1e1e16/examples/us_person/README.md) has executable Python and table schemas, **but its supplied counts and category examples are intentionally synthetic placeholders**. It is not the released US empirical population model. Country adaptation means supplying count tables, graph edges, conditional distributions, and local post-processing. Its documented `seed` does not seed every auxiliary Python-random field.

Both code repositories declare Apache 2.0. Reusing code is practical; reproducing published country datasets exactly is not established by these assets. The inspected USA/Japan/India dataset trees contain data, cards, and graphics, not their complete production prompts and empirical PGM packages. The later open example does not make those earlier release manifests complete.

## 3. Statistical dependence is explicit, but incomplete

| Evidence | What is grounded or assumed | Consequence for Sweden |
|---|---|---|
| USA card | ACS aggregate statistics plus name-distribution research. Occupation assumed independent of ZIP conditional on education, age, and sex. | Copy the practice of declaring the graph, not this geography assumption. |
| Japan card | Japanese population statistics and a local name provider. Occupation assumed independent of education conditional on prefecture and sex. | This assumption would undermine our explicit education–occupation improvement. |
| India card | Census 2011 and electoral-roll names. Occupation assumed independent of education conditional on district, age, sex. LLM-assisted expansion from 26 broad categories to roughly 3,000 detailed occupations. | Catalogue detail is not equivalent to measured detailed occupation rates. Old evidence must remain dated. |
| UK card | Census 2021/2022, harmonization and IPF; religion, origin, disability can condition prose while withheld from public columns. Local-area personality means use a cited study; Northern Ireland receives an imputed average. | A prose attribute absent from the public schema is not automatically invented. Preserve our auditable internal provenance. |
| Finance-Japan card | Census, name provider and J-FLEC sources; household assets reference the household head’s age/sex distribution, distinct from the focal person’s income. | Reuse the unit distinction. A young adult’s household wealth must not become that adult’s personal wealth. |

Sources are the pinned cards in the release table. These are descriptions of the authors’ methods, not independent reconstructions of all fitted probabilities. None establishes that a population’s full joint life-history distribution is recovered.

The UK card acknowledges a football-support/community association used without a supporting club-by-religion distribution. Its disclosure is useful; it is not evidence to import that association. Our registry should similarly distinguish measured conditionals, declared model heuristics, and fictional detail.

## 4. What the biographies actually look like

**Fixed convenience sample:** first ten USA rows and first ten UK rows from the public preview, checked 2026-11-29. Directly read `cultural_background`, `persona`, and `career_goals_and_ambitions`; this is not a full-profile audit. No returned cells were truncated. The first rows are not a random population sample, and these counts are not population estimates. Raw previews and row UUIDs are saved; `nemotron_sources/first10_style_coding.json` records the coding definitions.

| Observed textual feature | USA first ten | UK first ten |
|---|---:|---:|
| Background opens with ancestry, origin, or upbringing | 10/10 | 10/10 |
| Background explicitly mentions religion or church, including upbringing | 5/10 | 8/10 |
| Overall persona uses the literal word `balances` | 3/10 | 8/10 |

[USA preview](https://huggingface.co/datasets/nvidia/Nemotron-Personas-USA/viewer/default/train), [UK preview](https://huggingface.co/datasets/nvidia/Nemotron-Personas-UK/viewer/default/train).

The UK openings are particularly uniform: the first six begin with birth/raising, the next four with raising. Overall portraits repeatedly combine profession, admirable values, and one harmless quirk. The US backgrounds repeatedly turn ancestry/locality into work ethic, community commitment, or personality. For example, row 4 links Rochester upbringing to scientific/artistic interests; row 8 links Missouri ancestry and upbringing to reliability and organization. These are observed rhetorical patterns, not verified social causal relationships.

There is variation: UK rows 4 and 9 prefer stability or reduced stress over advancement, while row 8 is openly competitive and financially ambitious. Thus “everyone is relentlessly aspirational” would overstate the evidence. The problem is repeated explanatory structure, even where sentiment differs.

Additional inspection was limited to three preview rows each from Japan, India-English, and Finance-Japan. Japan’s overall descriptions frequently read as abstract combinations of personality, work, and community qualities. India’s three backgrounds organize the individual around community, heritage, and festivals. Finance-Japan’s three backgrounds offer more economic-era or parental context. These small observations do not establish language quality or a country-level ranking. [Japan preview](https://huggingface.co/datasets/nvidia/Nemotron-Personas-Japan/viewer), [India preview](https://huggingface.co/datasets/nvidia/Nemotron-Personas-India/viewer/default/en_IN), [Finance-Japan preview](https://huggingface.co/datasets/nvidia/Nemotron-Personas-Finance-Japan/viewer).

**Our inference:** the field ontology and dependency direction are plausible contributors to formulaic backgrounds. The observations are consistent with that mechanism; they do not isolate it experimentally from model, training data, or country-specific prompts. We should test the interface, not declare causality proven.

## 5. Validation evidence and its limits

USA publishes demographic breakdowns and professional-persona embedding visualizations. Those establish visible coverage patterns, not factual consistency of every biography or absence of structural repetition. Japan and India likewise provide descriptive distributions. UK reports manual and automatic review followed by prose regeneration; it does not publish a complete correction ledger or reviewer error rates in the inspected card. Finance-Japan shows age, income and household-asset distributions. The release cards’ broad bias-reduction/model-collapse claims are not controlled prose-quality or population-fidelity ablations.

The [Nemotron 3 Super technical report](https://research.nvidia.com/labs/nemotron/files/NVIDIA-Nemotron-3-Super-Technical-Report.pdf) documents persona use in long-context construction and user-LLM seeding for tool-use rollouts. This supports practical downstream reuse. It does not isolate the effect of statistically grounded persona quality from all other training changes, nor validate simulated people as survey respondents.

In the inspected assets, I did not find a released benchmark quantifying background-structure diversity, preservation of measured frequencies after prose generation, rare-intersection retention, or unjustified sensitive-attribute additions. This is a scoped search result, not a claim that NVIDIA performed no additional evaluation.

## 6. Concrete implications for our next experiment

These are **our proposals**, not claims that Nemotron has validated them.

1. **Keep the statistical record separate from the writer’s document shape.** Preserve eleven export fields for compatibility. Internally, try a Swedish background/history slot without the English cultural-identity cue; map it to `cultural_background` only at serialization. Renaming alone is a hypothesis, not a fix. The test must also give that slot person-specific history and relationships rather than a preselected religion/holiday bundle.

2. **Replace a coverage checklist with a connected life representation.** Use the existing life-building call to develop an ordinary past and ongoing relationships, with factual anchors retained. Do not add another automatic critic or require a traumatic event, mentor, conflict, or quirk. An uneventful comfortable life remains a valid outcome. The final writer should have usable material beyond sampled activity frequencies without having to narrate every measurement.

3. **Decouple fact presence from prose salience.** Religion, orientation, health and hobbies can remain in the structured record without every biography foregrounding them. This does not remove grounded facts. Measure both omission where prose needs a fact and overexposure of attributes simply because a column exists.

4. **Do not import universal OCEAN profiles as a statistical correction.** Personality may eventually be a useful fictional control, but independent generic normal draws are not established Swedish prevalence or a solution to life-history dependence. Avoid replacing the Pollyanna stereotype with a compulsory negative trait.

5. **Reuse the PGM engineering pattern selectively.** Our source registry already contains Swedish evidence and exclusions. A future adapter can convert compatible count tables into conditional factors, with original units, years, eligibility and assumptions retained. Use existing tests and compare sampled marginals/joints before contemplating a framework migration. The dummy US package is useful as code, never as seed data.

6. **Keep our user-selected cheap believability route.** Nothing here justifies a new multi-call judging loop. The five-level classifier and score-1 revision policy can remain unchanged while we test a different writer input. Statistical/schema checks and direct reading stay distinct from this heuristic.

### Bounded test that would answer the immediate question

Use the same fixed people and selected components already used in the failed structure experiment, same model and inference settings. Freeze an alternative life/writer interface before generating. Change the representation/content selection, not the number of warnings. Preserve all eleven output fields and ordinary-fiction latitude.

Compare complete portraits, with a per-field table of opening function and progression: is background about prior life, relationships, current context, origin, or a mixture? Do not prescribe those categories as generation templates or impose equal shares. Check whether multiple subjects genuinely follow different organizing ideas, whether relationships persist across fields, and whether concrete daily material replaces general virtue statements. Read every field for factual drift and repetition. A changed first sentence followed by the same origin→religion→holiday progression fails; richer wording around the same activity inventory also fails.

Report prompt/output tokens, retries, retained detail, factual errors and observed structure together. Any improvement must survive a later fresh cohort before production adoption. A six-case development comparison cannot certify the Swedish population or solve style distribution generally.

## Reproducibility notes

- Data Designer source commit: `f0ff3b522062f35f511878861c51ab77b0e4873d`.
- SDG-PGMs source commit: `c34fd1a317d8aedddae7de646a7942cf6a1e1e16`.
- Dataset-card snapshots are pinned above; corresponding API catalogue metadata is cached.
- Preview API responses are saved with hashes and retrieval times. The preview URLs are current endpoints, not immutable revision endpoints; matching main-revision metadata was inspected contemporaneously, not proven by a revision-bound row response.
- The style audit read three fields per USA/UK row, not all ten narrative fields. Additional country reading was smaller and qualitative.
- No downloaded dataset was executed. No inference key, inference request, production source edit, or publication was involved.
