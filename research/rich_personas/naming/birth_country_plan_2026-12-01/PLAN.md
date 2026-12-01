# Name-conditioned birth countries: proposed mechanism

Research and plan, 1 December 2026. **No generator implementation or activation.**

The recommended mechanism combines overlapping name clusters with a statistical model of family birth countries. It samples the person's country of birth and both parents' countries **jointly**, conditional on the name and demographic context. It preserves population totals while allowing mixed families, names shared across countries, and Swedish-born descendants. A cluster is evidence about naming patterns, not a country or an ethnicity.

The target is fictional people representing Sweden's registered population on **31 December 2025**, matching the existing generator. Age refers to that date. The result is a synthetic assignment, not a way to establish a real person's background.

**What the statistics establish**

The national SCB background table gives these 2025 counts. Percentages below are calculated from its published total of 10,605,529 people.

| Person and parents | People | Share |
|---|---:|---:|
| Person born outside Sweden | 2,210,638 | 20.8% |
| Person born in Sweden; both parents born outside Sweden | 726,205 | 6.8% |
| Person born in Sweden; one parent born outside Sweden | 845,089 | 8.0% |
| Person and both parents born in Sweden | 6,823,598 | 64.3% |

Age changes the prior substantially: foreign-born people are 9.8% of ten-year-olds and 34.9% of forty-year-olds; Swedish-born people with two foreign-born parents are 17.4% and 3.7%, respectively. An age-independent name-to-birthplace rule would miss this. These are population proportions, not probabilities for a particular name. [SCB background table, TAB6648](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__BE__BE0101__BE0101Q/UtlSvBakgFinCKM/).

SCB's country-origin table distinguishes six categories: foreign-born; Swedish-born with two foreign-born parents from the same country; two different foreign countries, reported separately through father and mother; Swedish-born mother/foreign-born father; foreign-born mother/Swedish-born father. Its country variable has 206 entries, including unknown. It has sex and year but **no age dimension**.

| Country link | Person born there | Swedish-born with at least one parent born there | Swedish-born share of these two groups |
|---|---:|---:|---:|
| Finland | 122,462 | 256,071 | 67.6% |
| Syria | 194,606 | 73,568 | 27.4% |
| Vietnam | 21,998 | 13,397 | 37.8% |

These calculated shares concern birthplace links, not name bearers or ethnic populations. A person with parents from different countries appears in both countries' linked populations. The mother and father columns for different-country parents describe the same population; do not add them to count people. Country sums suggest approximately **74.4% same-country / 25.6% different-country parents** among Swedish-born people with two foreign-born parents, across all ages. [SCB country-origin table, TAB6772](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__BE__BE0101__BE0101Q/FolkmForUrspCKMv2/).

Published 2025 cells include controlled random perturbation (CKM), so totals need not add exactly. For example, the four national background cells sum to one more than the published population total. Fitting must reconcile published constraints transparently rather than claim to reconstruct exact confidential counts. [SCB table notes](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__BE__BE0101__BE0101Q/FolkmForUrspCKMv2/).

SCB also uses an imputation convention when parental birthplace is missing: for the background classification, a missing parent is treated as Swedish-born if the person was born in Sweden, and foreign-born otherwise. This does **not** supply an exact parental country. [SCB definitions](https://www.scb.se/hitta-statistik/temaomraden/integration/regeringsuppdraget-registerdata-for-integration/sa-har-ar-statistiken-om-integration-uppbyggd/om-statistiken---integration-och-demografi/).

Birth cohorts need different country mixtures. SCB's study of the 1975, 1985, 1995 and 2005 birth cohorts documents the shift from predominantly Nordic parental origins toward more Asian origins. It concerns historical birth cohorts, not the complete 2025 resident population, so it supplies cohort checks and possible soft priors, not directly interchangeable population counts. [SCB, *Fyra generationer*, pp. 28–30](https://www.scb.se/contentassets/1fddfb9a88f34226ae5bfa34278013d7/be0701_2025a01_br_be51br2505.pdf).

Naming evidence also argues for overlap. Frändén's study of Sweden-Finnish families describes international names, spelling adaptations and choices made in relation to surnames. It supports mechanisms, not national probabilities. Swedish minority naming traditions also include long-established domestic traditions. Both parents being born in Sweden must therefore remain compatible with names of varied linguistic origins. [Frändén, 2015](https://www.diva-portal.org/smash/get/diva2:1385986/FULLTEXT01.pdf), [Isof](https://www.isof.se/namn/personnamn/lar-dig-mer-om-personnamn-i-sverige/minoriteters-personnamn).

**Proposed processing order**

```mermaid
flowchart TD
  A[Fixed name, age, registered sex, county and reference year] --> B[Separate given-name and surname features]
  B --> C[Overlapping clusters plus source evidence and uncertainty]
  D[SCB background, birthplace and parental-origin counts] --> E[Joint family birthplace prior]
  C --> F[Name compatibility with family configurations]
  E --> F
  F --> G[Fit population constraints while preserving name frequencies]
  G --> H[Draw person and both parents' birth countries jointly]
  H --> I[Return countries, alternatives, evidence and reproducible draw]
```

Steps 3–5 below primarily build a reusable model offline. Runtime processing extracts the name evidence, looks up the fitted conditional distribution and makes one reproducible joint draw.

1. **Fix the context and preserve the name.** Keep original Unicode, compound names, order and component roles. Use a separate normalized lookup key and documented variant links. Input context is reference year, age/birth cohort, registered sex where supported by the source, and county of residence. Do not infer this context from the name. Missing context is marginalized over the target population, with that loss of precision recorded.

2. **Represent overlapping naming patterns.** Reuse the current byte embeddings as candidate features, retaining several cluster memberships for each component. Compare the existing 24- and 96-cluster resolutions; select using held-out target evidence. Add evidence for exact names, documented variants and compound components. Maintain an unresolved component. A name can belong to several naming traditions, and each tradition can occur in several countries. Cluster distance strengths must not be presented as country probabilities.

3. **Construct a family-country prior.** Represent a state as `(person_birth_country, mother_birth_country, father_birth_country)`, using the source's parental-role definitions. Internally retain explicit unknown values and field-level evidence status. Verify biological/adoptive-parent precedence in the chosen source before mapping it into the schema; these columns do not describe the current household or caregivers.

   For Swedish-born people, use five mutually exclusive structures: both parents Swedish-born; only mother foreign-born; only father foreign-born; both foreign-born in the same country; both foreign-born in different countries. For foreign-born people, sample the person's country from the age/sex country table, with county constraints where available; their parents require an additional conditional distribution.

   Fit national parental-country constraints together with the existing county/age/sex background constraints and own-birth-country constraints. They are overlapping margins of one model, not independent draws. Use a documented nonnegative reconciliation of CKM discrepancies, prioritizing published totals, retaining raw values and reporting every adjustment.

4. **Model parental dependence explicitly.** For the same-country structure, draw one parental country and use it for both parents. For one-foreign-parent structures, use the appropriate mother/father country column. For two different foreign countries, fit a country-pair matrix to the separate published maternal and paternal margins, with a zero diagonal for known countries because this particular category explicitly requires different countries. Unknown codes need separate missingness handling, not the same diagonal rule.

   The initial off-diagonal matrix can be the maximum-entropy distribution matching those margins. This is a declared missing-association assumption, **not an observed pairing pattern**. Test alternative association matrices and replace the assumption when joint evidence is obtained. Do not infer a mother's birthplace from the first name or a father's birthplace from the surname. Do not treat surname inheritance as universally paternal.

5. **Connect names to family states, then fit the constraints.** Learn compatibility between the joint given-name/surname features and family-country states. Allow latent naming traditions to persist through Swedish-born generations and allow current surnames to differ from inherited birth names. Marginalize over these possibilities; a country assignment must not invent a marriage, adoption or name-change story.

   Prefer Swedish-resident aggregate evidence linking name features to birth countries and parental structures. Country-level name-frequency sources can supply weaker auxiliary evidence, with their cohort and population definitions retained. A name list from a country's residents is not a sample of people born in that country who now live in Sweden. Faker locale membership and dictionary examples are unsuitable as calibrated birthplace labels.

   Use a positive compatibility kernel with shrinkage toward the demographic prior. Keep first/surname dependence rather than multiplying two supposedly independent country classifiers. Choose influence strengths from calibration data; test a zero-influence baseline. Shared or unsupported components contribute little or no evidence. When both components are unresolved, return the demographic prior exactly.

6. **Sample all three countries together.** Select a full family state from the fitted conditional distribution. Retain the selected probability and alternative states. Derive the background category consistently from the selected state, subject to the source's documented missing-data convention. Where the data cannot support a parental country, return an explicit unresolved field; model uncertainty is distinct from SCB's recorded unknown-country category. Existing explicit birth-country facts, if supplied, are conditioning constraints, not values to overwrite.

7. **Produce an inspection receipt.** Include original and normalized names, variant links, cluster memberships, evidence levels, demographic context, source years and hashes, prior distribution, name scores, fitted distribution, constraint adjustments, selected state, random seed/draw, and assumption identifiers. Large distributions may be stored in a linked artifact with a checksum. The user must be able to compare the same name at different ages and see why its distribution changes.

**How to preserve both names and population statistics**

Let `n` be a joint name-feature cell, `h` a family-country state and `x` demographic context. Let `p(n|x)` be the fixed name distribution, `q(h|x)` the reconciled family prior and `K(n,h,x)` the positive compatibility score.

Fit a joint distribution `J(n,h|x)` close to `p(n|x) q(h|x) K(n,h,x)` using relative-entropy minimization, with the name margins and reconciled demographic margins constrained. Then draw from `J(n,h|x) / p(n|x)`. Use hierarchical/factorized state tables rather than a dense 206-by-206-by-206 cube per name.

Unresolved-name rows must be explicitly fixed to `p(n|x) q(h|x)`; merely setting their kernel to one would allow ordinary matrix scaling to change their conditional distribution. Preserve every eligible name's probability, and retain positive support for plausible family states. Structural restrictions arise from the sampled category or supplied facts, not a nationality blacklist.

These guarantees apply to names drawn from the model's target distribution. An arbitrary user-selected batch of names need not have Swedish national birthplace proportions. Report that distinction instead of silently forcing targeted name queries into national quotas. Also inspect whether fitting requires large score corrections: matching totals alone does not demonstrate realistic conditional assignments.

**The assumptions and remaining data gaps**

| Issue | Proposed treatment | Evidence status |
|---|---|---|
| Different-country parental pairings | Maximum-entropy off-diagonal seed; compare alternatives with the same margins | Margins measured; associations unmeasured |
| Parental country by child's age/cohort | Fit broad cohort evidence where population-compatible; otherwise label all-age-to-cohort transport explicitly | Full country-by-cohort joint not found in queried public sources |
| Geography of parental countries | Preserve measured county background totals; shrink unsupported finer country differences to national patterns | Country-specific county dependence remains partly modeled |
| Parents of foreign-born people | Seek own/mother/father-country joint aggregates; allow both same, mixed, Swedish-born and third-country parents | The retrieved origin table supplies no parental breakdown for this group |
| Name-to-country likelihoods | Calibrate on target-population evidence; auxiliary naming sources remain weak evidence | Current name-cluster experiment is not calibrated for this task |
| Shared names, name changes, domestic minorities, later generations | Overlapping evidence and positive support for Swedish-born parent configurations | Mechanisms documented; full transition rates missing |
| Missing parental data | Keep missingness and SCB classification conventions explicit | Do not convert an imputed category into a measured exact country |
| Historical country codes | Preserve original SCB codes and labels; version any crosswalk | No automatic reassignment of former states to successor countries |

For parental countries of foreign-born people, copying the person's country to both parents would be a strong unsupported assumption. The recommended public-data prototype leaves unsupported parental fields unresolved. An optional completion experiment could draw them from an explicitly labeled family-template prior, varying same-country, Swedish-parent and third-country weights. It must remain a sensitivity experiment until those weights are supported. Numerical weights are deliberately not invented in this plan.

Likewise, all-age parental-country totals cannot by themselves determine the correct distribution for every birth cohort. Historical birth data need adjustment for survival and migration before being treated as current resident-stock constraints. If only a broad regional cohort estimate is supported, keep country detail within that region marked as modeled.

Eurostat's `lfsa_pgaccpm` was also queried for Sweden in 2025. It supplies broad parental-country groups and overlapping age bands, not separate exact mother/father countries. It is a possible auxiliary source for cohort patterns after checking its combined-parent coding, survey uncertainty and private-household coverage. Do not equate its `NAT` parental group with two Swedish-born parents: the retrieved table also uses it for native-born people with one foreign-born parent. Its figures are not activated as priors here. [Eurostat table](https://ec.europa.eu/eurostat/databrowser/view/lfsa_pgaccpm/default/table?lang=en), [survey scope](https://ec.europa.eu/eurostat/statistics-explained/SEPDF/cache/140889.pdf).

The most useful additional source would be disclosure-controlled SCB aggregates of **own country × parental-country pair × age band**, including foreign-born people and explicit missingness. A second request would ask whether coarse given-name/surname cluster features can be tabulated against those family structures in an approved setting. Start nationally with broad groups and separate marginal tables where full crossings are too sparse. Feasibility and release conditions are unconfirmed; no request has been sent. RTB documents own and parental birth countries, but the existence of register variables does not imply public access to every crossing. [SCB RTB](https://www.scb.se/vara-tjanster/bestall-data-och-statistik/register/registret-over-totalbefolkningen-rtb).

SCB's public name FAQ explicitly excludes full first-name/surname combination statistics. This is a limitation of that source, not proof that all useful aggregate name-background evidence is unavailable. [SCB name FAQ](https://www.scb.se/hitta-statistik/statistik-efter-amne/befolkning-och-levnadsforhallanden/ovrigt/namnstatistik/produktrelaterat/Fordjupad-information/fragor-och-svar-om-namnstatistiken/).

**Fit with the current project**

The current pipeline draws background in `grounded_population.py`, foreign birthplace in `rich_households.py`, and later applies the dependent name sampler. That sampler contains an explicit 80% country-family target assumption. The separate clustering experiment already draws names without that country tilt, but remains experimental.

For the proposed name-first mode, put a single name/family-country assignment at the early demographic boundary. Use the existing name-pair distribution without the old country tilt, then jointly assign the three birth countries and background before country-dependent consumers run. Remove the duplicate background/birthplace draws for this mode. Do not first bias names from a country and then treat those names as fresh evidence to rediscover the same country. Preserve the existing mode for comparison. This describes a future integration point; production code has not been changed.

**Implementation sequence and acceptance criteria**

| Phase | Deliverable | Required evidence before proceeding |
|---|---|---|
| 1. Data contract | Frozen source tables, codebooks, reconciliation report and gap register | Correct populations, parent definitions, unknown handling and no duplicate counting |
| 2. Family prior | Standalone joint distribution without name influence | Reconciled population constraints reproduced; cohort and pair assumptions visible |
| 3. Name-conditioned prototype | Name → distribution over all three countries, plus inspectable receipts | No circular country prior; name probabilities preserved; unresolved input uses exact prior |
| 4. Validation | Population audit, independent conditional evaluation and sensitivity report | Numerical and empirical checks below pass for the claimed scope |
| 5. Integration proposal | Narrow early-pipeline change with a reviewed before/after trace | Acceptance evidence supports activation; unresolved coverage is stated |

Numerical checks should include maximum probability-margin error below `1e-8` against **reconciled** targets, exact reproducibility, full eligible-name support and coherent country/category combinations. Verify distributions analytically, then run a standalone 100,000-person simulation to check sampling behavior and report Monte Carlo uncertainty. No text-generation calls are needed.

Empirical validation needs evidence withheld from fitting: compare prior-only, existing heuristic and proposed models using log loss, Brier scores and calibration, stratified by cohort, family structure and evidence coverage. Split spelling variants and related name families together; keep a fresh final test set untouched. If only aggregate data are available, report aggregate validation and do not claim individual probability calibration. A naming-specialist review can assess plausibility and exceptions but cannot substitute for measured frequencies. The earlier 18-name pairing panel is unsuitable as a birthplace test.

Include challenge cases such as Muhammed Hassan, Muhammed Nguyen, Minh Nguyen, Anna Nguyen, Mikko Korhonen, Kim and unseen Unicode names. Expectations concern behavior: overlapping country support, Swedish-born possibilities, no automatic parent assignment from name role, and increased uncertainty when evidence conflicts. Do not declare one exact country triple to be the correct answer for any such name without independent data. In particular, differing naming traditions must not automatically generate a mixed-parent explanation.

Repeat evaluation with name influence removed or weakened, alternative different-country pair seeds, and alternative cohort transports. Report how much country distributions and unresolved coverage change. Population-total checks alone are insufficient for activation. A complete, empirically calibrated three-country generator remains contingent on filling the parental and name-link evidence gaps above.

**Research artifacts**

The adjacent `parent_origin_*` files retain the 2024/2025 query, metadata, raw response and retrieval receipt. `background_*` retains the 2025 national/age query and response. `eurostat_parent_background_*` retains the auxiliary-source response and receipt. `statistical_summary.json` records the calculations used here and their denominator definitions. These are research inputs and a plan; no new sampler has been implemented.
