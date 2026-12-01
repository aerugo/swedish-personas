# Rich personas: initial methods assessment

Status: research/design recommendation, 2026-11-28. This follows `docs/RICH_PERSONAS_PLAN.md`, including the user's authorization for substantive model plausibility edits. It does not modify production code.

## Goal and the previous failure

The deliverable is a population of rich, believable fictional people in contemporary Sweden, not a table narrated in Swedish. Statistical support constrains major characteristics and population tendencies; it need not supply each habit, domestic detail, relationship interaction, food preference, workplace episode or sentence. Richness, individual specificity and continuity are acceptance gates, not optional rewards after statistical checks pass.

Use three connected representations:

1. **Population and households:** a calibrated statistical skeleton and compatible family relationships.
2. **Biographical state and history:** evidence-based assignments, explicitly model-informed additions, and recorded plausibility edits, including time and dependencies.
3. **Fictional life and prose:** plentiful everyday detail and all eleven narrative fields, written from a shared life record rather than independently invented eleven times.

A component library should contain both ordinary and rare aspects of life. It must not become a checklist every biography must mention. Topic prevalence, a person's actual state, and whether that state appears in prose are three different variables.

## Active plausibility editing

The model may change sampled biographical components. Make this an explicit generation stage, not an invisible final rewrite. It receives the full fictional context and distinguishes:

- `incoherent`: incompatible dates, identities or states under an explicit rule;
- `very_unlikely`: a possible combination that the model thinks needs reconsideration;
- `unusual_credible`: an unusual but coherent life worth retaining;
- `ordinary`: no adjustment required.

For each proposed edit retain the original component, replacement, rationale, evidence if any, uncertainty, model/version, and the whole pre/post person. A model's confidence is not an estimated frequency. Directly relevant empirical joint evidence takes precedence over its unfamiliarity. Prefer minimal changes and include a retain-original option; some surprising people should survive.

The example involving Muslim practice and alcohol dependence motivates dependency modeling, but the supplied 2% and 4% rates are hypothetical here. Neither their product nor an assumed 'handful' identifies the true intersection. Arabic names and Rinkeby are not measurements of individual religion or drinking. A model can judge a whole synthetic life, but a deterministic religion/name/neighbourhood veto is not an empirically supported dependency.

Measure all effects before accepting the edited cohort: supported marginal drift, conditional/joint drift, deletion versus addition rates, group-specific edit rates, and the retention of a prespecified unusual-case panel. Recalibrate supported margins using candidate selection or constrained exchanges; do not repeatedly remove rare attributes and pretend the original sampling probabilities still describe the output.

## Reuse established methods

- **Statistical synthesis:** simPop combines iterative proportional fitting, simulated annealing and logistic-regression modeling/data fusion. It is a concrete reference implementation for combining calibration and conditional generation, rather than treating every component as an independent Bernoulli draw. [Templ et al., 2017](https://www.jstatsoft.org/article/view/v079i10).
- **Dependency representation:** Bayesian-network population synthesis represents joint distributions with a sparse conditional graph. Reuse the factorization idea; do not claim the graph is causal merely because it is directed. [Sun and Erath, 2015](https://doi.org/10.1016/j.trc.2015.10.010).
- **Histories:** dynamic microsimulation separates state transitions, deterministic aging and stochastic events, then aligns outcomes to external totals. This is a better template for bereavement, parenthood, migration and employment histories than accumulating independent lifetime labels. [LIAM2 user guide](https://liam2.plan.be/download/LIAM2UserGuide-0.12.0.pdf).
- **Richness:** persona-driven prompting can diversify synthetic content, but Persona Hub's web-derived persona collection is not a calibrated Swedish population. Reuse its content-generation idea and diversity checks, not its implied demographic frequencies. [Chan et al., 2024](https://arxiv.org/html/2406.20094v1).
- **Behavioral caution:** demographic conditioning alone does not establish survey validity. Testing distributional means, variance, subgroup relationships and prompt/model stability is necessary. [Bisbee et al., 2024](https://www.cambridge.org/core/journals/political-analysis/article/synthetic-replacements-for-human-survey-data-the-perils-of-large-language-models/B92267DC26195C7F36E63EA04A47D2FE).

## Immediate implementation recommendation

Build a transparent hybrid first: SCB anchors → typed component registry → sparse conditional sampler → active model plausibility editor → cohort audit/recalibration → rich life record → eleven-field Swedish writer → independent content/style review. Cache every stage so statistical or editorial changes can be compared on identical people.

Separate a representative population output from an explicitly oversampled unusual-case challenge set. Do not force every rare component into a small random showcase, or estimate population rates from a hand-selected panel.

The library needs a `source_status` and an `activation_status`. Count researched concepts, extracted numeric estimates, eligible sampling components and activated components separately. An association count without a compatible denominator is useful evidence of existence/scale, but not yet a person-level probability.

## Practical source access point

Swedish subsets of ESS, EVS and WVS can supply correlated attitudes and practices, avoiding a huge collection of isolated percentages. Their country/round/mode/weights and response categories must be preserved. WVS documentation states that downloads require registration and agreement to a non-redistribution data-use license; do not automatically vendor raw respondent data into the CC-BY repository. Check derivative parameter reuse separately. [Official WVS documentation](https://www.worldvaluessurvey.org/WVSContents.jsp?CMSID=Documentation).

## First acceptance gates

Before tuning, freeze rich v3/earlier examples and an independent richness rubric. Score concrete life detail, distinctive combinations, continuity, Swedish idiom, believable resources/time and absence of compulsory emotional arcs. Use field length only as a sparse-output alarm, not a quality target.

The first successful pilot must preserve all sampled people, produce substantive age-appropriate material in all eleven fields, distinguish sourced/heuristic/fictional origins in metadata, show actual pre/post editing statistics, and include both ordinary and unusual people. If the output is mostly empty, generic or registry-like, it fails even if every statistical test passes.
