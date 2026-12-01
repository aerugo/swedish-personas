# Other persona projects: evidence and transfers to Swedish Personas

Checked **2026-11-29** against primary papers and author repositories. This extends `PRIOR_METHODS.md`; it does not replace its classical population-synthesis references. Nemotron, *All too perfect*, SCOPE and the Barrie/Cerina belief-structure work are covered separately by the other research tasks. No inference was run and no production code was changed for this review.

**Recommendation:** retain the statistically anchored Swedish population and rich life record, then evaluate three different things separately: whether the sampled population has the intended distributions; whether the biographies preserve those people while reading like individual lives; and whether an agent using a biography predicts anything useful. The eight projects below contribute to these questions, but none validates this complete Swedish pipeline.

## Eight projects and what their evidence actually supports

### 1. PersonaHub — broad contexts for synthetic tasks

**Verified:** Chan et al. construct personas from web material and expand them through text-to-persona and persona-to-persona methods. Their strongest quantitative demonstration is task synthesis: Qwen2-7B trained on 1.07 million generated mathematics examples reaches **64.9% on MATH**. That measures the usefulness of synthetic training tasks, not realism or population representativeness of long biographies. [Paper v1, 2024, §§2 and 4.1](https://arxiv.org/html/2406.20094v1). Attribution is version-specific: this v1 lists Xin Chan first; the [current v3, May 2025](https://arxiv.org/abs/2406.20094v3), lists Tao Ge first.

The author repository distinguishes the claimed billion-persona collection from the releases: **200,000 preview personas** and, subsequently, **370 million “elite” personas**, explicitly selected for exceptional skills. It includes generation demonstrations and prompt templates. The elite subset would be an especially poor demographic prior for ordinary Swedish lives. [Official repository, release section](https://github.com/tencent-ailab/persona-hub).

**Our transfer judgment:** useful for expanding a catalogue of ordinary situations, interests and work-task contexts, followed by deduplication. Treat mined ideas as creative possibilities. Neither their online frequency nor the number of generated variants should determine Swedish prevalence. Avoid making each person exceptionally accomplished merely because an expansion prompt asks for specificity.

### 2. PersonaCraft — readable profiles from survey segments

**Verified:** Jung et al. use survey data and LLM interpretation to construct personas. The demonstrated American Trends Panel application yields four age-group personas. Evaluation includes **127 lay readers and 21 UX professionals**. Lay readers rated LLM personas higher on consistency, clarity, completeness, credibility and fluency. The UX sample showed significant improvements in clarity, completeness and fluency; **consistency and credibility differences were not statistically significant**. This is human evaluation of perceived profile quality, not validation of a synthetic population or individual behavioral predictions. [Author-hosted IJHCS 197 paper, 2025, §§4–5](https://www.bernardjjansen.com/uploads/2/4/1/8/24188166/1-s2.0-s1071581925000023-main.pdf).

**Our transfer judgment:** adopt traceability from data to readable narrative and separate reader ratings for completeness versus fluency. Do not instantiate 100,000 people by repeating segment centroids. An age-group summary can erase exactly the within-group contradictions and variation the user wants. A Swedish reviewer should evaluate concrete life content as well as attractive prose; credibility ratings alone cannot establish statistical grounding. The accessible study does not establish an all-eleven-field Swedish production cost.

### 3. Persona Generators — deliberately expand behavioral support

**Verified:** Paglieri et al. separate diversity planning from individual expansion and evolve generator programs using AlphaEvolve. Evaluation uses **40 training/validation and 10 held-out questionnaires**. A separate comparison uses **100 personas per method against 1,000 human Big Five records**: their generator reaches **62.9% coverage**, versus **51.5% for sampled Nemotron personas**, under the paper’s particular coverage metric. Three model judges rate 93.0–99.2% of 1,000 outputs realistic; this is not human validation. Optimization reportedly required **25 million Gemma 3 27B calls plus approximately 1,000 Gemini 2.5 Pro calls**, followed by cheaper use of the resulting generators. [v2, 25 May 2026, §§3.2–3.5](https://arxiv.org/html/2602.03545v2).

**Our transfer judgment:** test explicit diversity planning in a separate challenge panel and in non-demographic narrative choices. Do not optimize the main release for maximal dispersion: representing a plausible rare combination and estimating its frequency are different tasks. Do not reproduce the expensive evolutionary search before a small ablation demonstrates value. The paper’s limited human benchmark does not establish Swedish tails or population density.

### 4. Population-Aligned Persona Generation — align a candidate pool

**Verified:** Hu et al. generate narrative candidates from social media, apply importance-based selection and optimal transport against human psychometric responses, then retrieve and rewrite for subgroups. The current **v3 is dated 4 November 2026**. Their size-matched comparison uses **5,000 personas** per set. On in-domain IPIP with Qwen2.5-72B, Fréchet distance falls from **0.4630 for the raw pool to 0.2858 after resampling**; smaller improvements also appear on held-out psychological instruments. The evaluation includes response distributions and correlation matrices, not just linguistic diversity. IPIP also supplies the alignment reference, so its main table is not wholly independent validation. Internet and self-selected reference coverage limits transport to Sweden. [v3, §§3–5, Tables 1–2](https://arxiv.org/html/2509.10127v3).

**Our transfer judgment:** test population-level selection only after defining a Swedish reference and held-out endpoints. Keep pre/post selection weights and demographic drift. A persona pool selected for one simulator’s questionnaire answers may fit that simulator rather than people; require a different response model and unseen items. A long biography should not be repeatedly rewritten to improve a single psychometric score.

### 5. Interview-grounded agents — depth can improve some predictions

**Verified:** Park et al.’s current **v4, 16 November 2026**, is titled *AI Simulations Grounded in Rich Self-Reports Increase Accuracy and Reduce Distortion*. It studies **1,052 US adults** with interviews and recorded survey responses. Main Opus 5.5 GSS accuracies are **60.4% with demographics, 69.4% with interviews and 72.8% with interviews plus surveys**, against **79.5% human retest agreement**. The benefits do **not** establish improved economic-game prediction: the main-model comparison finds no significant pairwise improvement across the five information conditions. These are real self-reports, not invented lives. [v4 paper, results and SI §§9.1–9.3](https://arxiv.org/pdf/2411.10109v4).

**Our transfer judgment:** maintain a connected life record with experiences, relationships and habits; test whether its semantic compression preserves useful context. Do not describe generated Swedish biographies as “85% accurate” by borrowing the older normalized headline. A fictional account does not acquire respondent-level truth through length. For a future behavioral-use claim, obtain an appropriate Swedish human reference. The authors provide a [simulation/interview implementation](https://github.com/joonspk-research/generative_agent); do not confuse it with the earlier Smallville repository.

### 6. Sample-free population synthesis — households from aggregate tables

**Verified:** Jones, Dawson and Mills use LLM generation with marginal-distribution feedback to construct households without a microdata seed. The evaluation spans **109 countries** plus local case studies. In their batching experiment, ten households per prompt reduced reported cost by **70%** and improved mean SRMSE from **0.133 to 0.089** relative to single-household prompts. These are short household records and model/pricing-specific measurements, not costs for eleven biographies. [PLOS One, June 2026, §§5–6](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0341704).

An **August 2026 correction replaces Figure 10**: the published figure had shown a preliminary experiment rather than the intended twenty Newcastle runs. Use the corrected figure when discussing repeatability. [Correction](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0356492).

**Our transfer judgment:** useful as a candidate household-topology method where Swedish joint data are missing. Compare against the existing statistical sampler on held-out SCB household tables before adoption. Matching the supplied margins does not identify unobserved household dependencies. Retain simple numerical sampling where it already works; biography cost should be measured separately with actual payloads, retries and output lengths.

### 7. LLM-BN — feasibility and diversity have a measurable trade-off

**Verified:** Lim et al. order tabular attributes through a Bayesian network before fine-tuning a small language model. The author repository uses pooled **2010/2016/2021 Korean household travel surveys** and an identical **5% training sample** for the competing methods. [Author code and data](https://github.com/HyunsooYun/llm-pop-synth).

The accessible preprint’s Table 3 reports **95.3% feasibility and 76.0% recall** for LLM-BN, compared with **81.4% and 80.8%** for WGAN. However, marginal/bivariate SRMSE are **0.249/0.604 versus 0.032/0.094**: greater feasibility did not mean better distributional fit. “Feasibility” here is membership of a combination in the reference dataset, not an omniscient judgment of possibility. The base model is an 82-million-parameter distilled GPT-2. Its timing paragraph conflicts with Table 5, so this review does not propagate one exact runtime as settled. [Preprint, §§4.4–5.5, Tables 3–5](https://arxiv.org/pdf/2505.04196).

**Our transfer judgment:** test dependency ordering, but reject absence-from-sample as a general impossibility rule. A modern Swedish religion/addiction intersection cannot be classified using a Korean survey benchmark or an LLM’s name-based associations.

### 8. Artificial Societies Benchmark — evaluate the claim, not one score

**Verified:** this September 2026 preprint supplies **eleven tests across twenty human sources and nine models** for internal, construct and external validity. It includes Gemma 4 31B. On repeated personality items, **Gemma repeats answers approximately 99% of the time versus humans’ 73%**: maximizing consistency is not necessarily reproducing people. In SAPA, independent-marginal and rank-copula controls both fit individual response distributions, while trait-correlation errors are **0.170 and 0.040**, respectively. The study explicitly avoids a universal aggregate pass score. [Paper, §§3–5](https://arxiv.org/html/2609.30030v1).

The [author repository](https://github.com/artificial-societies/artificial-societies-benchmark) exposes tasks, prompts, configurations, results and source terms. Human-data availability varies by source.

**Our transfer judgment:** adopt its separation of evidence types and missing/underpowered estimates. Use lightweight marginal and dependence-preserving statistical baselines when evaluating simulated behavior. The benchmark does not certify Swedish narrative style or show that all eleven fields contain enough substance. Keep biography evaluation as its own track rather than treating a survey score as a substitute.

## Name collisions and exclusions

“PersonaGen” does not uniquely identify one method. [Zhang et al., 2023](https://arxiv.org/abs/2307.00390) describe a GPT-4/knowledge-graph tool that generates personas from user feedback. [Inoshita and Harada, 2025](https://arxiv.org/abs/2507.13380) use multistage persona conditioning for emotion-recognition training data. Both are relevant to staged conditioning, but neither paper’s stated task is representative national biography generation. Do not merge their evaluation claims with Paglieri’s *Persona Generators*.

The phrase “Personas at Scale” also appears in [commercial synthetic-buyer material](https://www.sociologic.ai/blog/personas-at-scale-10000-synthetic-buyers). It is not treated here as independent technical evidence. The [unofficial synthpersona implementation](https://github.com/akhatua2/synthpersona) should likewise not be identified as Paglieri et al.’s author release. Author code was verified above where accessible; a paper saying code will be released does not establish a current release.

## Proposed decisions for the Swedish pipeline

These are **our implementation judgments**, not claims that the papers have already tested our dataset.

| Decision | Adopt, test or reject | Concrete application and boundary |
|---|---|---|
| Maintain three validation tracks | Adopt | Separately report population fidelity, narrative quality and downstream behavioral usefulness. Success in one cannot compensate for failure in another. |
| Rich life record before prose | Adopt and improve | Preserve ordinary memories, relationships, work, preferences and change over time. Allow useful detail from any relevant life-record entry instead of restricting a field to a narrow tag such as holidays/religion. |
| Rare-case support panel | Test separately | Deliberately include credible unusual combinations to inspect whether the generator can handle them. Label the panel as selected; do not blend its frequencies into the random population sample. |
| Population-level behavioral alignment | Test later | Requires Swedish reference data, declared variables and weighting, held-out items, subgroup uncertainty and a different response model. Preserve original sampled traits and report every selection/edit-induced shift. |
| Dependency-aware sampling | Adopt incrementally | Prefer measured conditional relationships. Where evidence is missing, keep a declared model prior and compare sensitivity settings. Separate structural impossibility from merely unusual combinations. |
| LLM plausibility editing | Retain the user-selected score-1-only gate | One short 1–5 classifier runs before life construction; only score 1, “not believable at all,” opens the component editor. Scores 2–5 do not trigger editing; invalid output fails. Retain the original assignments, rating, bounded edits, reasons and model ID. Audit systematic identity/health/adversity changes; unfamiliarity alone should not erase an unusual life. This heuristic does not certify population fit or portrait quality. |
| Segment-centroid people | Reject as the population design | Group summaries can guide analysis but should not define everyone in a demographic cell. Within-cell variation is a release objective. |
| Maximize diversity or consistency | Reject as a sole objective | Either can produce artifacts. Report duplication, coverage, dispersion, coherence and distribution drift separately; use human references where available. |
| Global/US persona rates as Swedish probabilities | Reject | Transfer architecture and evaluation ideas. Transfer parameter values only with an explicit population argument and sensitivity analysis. |
| Repeated automated critique/rewrite | Do not add by default | It can be a cost and convergence mechanism toward one preferred persona style. First test one-pass generation on fixed inputs; preserve failures and original outputs. |

## A bounded development sequence

1. **Fix the unit of comparison.** For writing experiments, freeze the same selected components, life records, model settings and all eleven fields. A new writer should not receive credit for favorable input changes or blame for an inherited source error. Record exact prompts and receipts. The current six-person pilot is a development panel, not a prevalence estimate.
2. **Compare prose structures while preserving facts.** Use one baseline and one candidate prompt, one attempt each. Read all eleven fields side by side. Score concrete biographical content, field usefulness, recognizably Swedish language, repeated openings/transitions, and facts retained or altered. Report failures rather than silently excluding them. Keep human judgments and mechanical text diagnostics separate.
3. **Check population effects before scaling.** Reuse a larger structured draw to establish eligible denominators, known conditional cells and tail counts. After life-generation/editor changes, compare the same assigned major attributes. A smooth aggregate can hide loss of a rare subgroup or an inflated relationship between two traits. Changes caused by modeling assumptions need a separate sensitivity table.
4. **Create a small challenge panel.** Choose difficult ages, household arrangements and credible combinations that the ordinary development sample misses. Include uneventful lives as well as complex ones. The panel tests expressibility and coherence; it does not impose a hardship quota on the main release.
5. **Delay expensive optimization.** Measure actual calls, input/output size, latency and retry cost for the fixed pilot. Only test candidate-pool resampling or automated generator search after an explicit failure remains that simpler sampling and writing changes cannot resolve.
6. **Add behavioral validation only for a behavioral claim.** For example, if personas will answer Swedish survey questions or act in work-task RL environments, define that task’s human reference or task-quality endpoint. Do not infer behavioral validity from the pleasantness, richness or apparent realism of a biography.

The immediate opportunity is therefore a better life-to-prose interface and more discriminating evaluation, while keeping the Swedish evidence layer explicit. The literature supports testing those changes; it does not remove the need to read the resulting biographies or justify their population distributions.
