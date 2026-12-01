# Identity, relationships, household and life-history evidence

Research checkpoint: 28 November 2026. `findings.json` contains **33 component families, 18 sources and two explicit dependency findings**. These are research findings; the production adapter decides what is active. Rich fiction is the objective. Important population traits need anchors, while ordinary scenes, habits and memories can be fictional elaboration.

## Strongest implementation paths

**Household:** sample the person's household type and position from SCB's 2025 joint age × registered-sex table, then sample resident child-count group from the second table conditional on age, sex and household type. The second table does not contain individual household position. That remaining conditional-independence assumption must be recorded, not disguised as a measured full joint distribution.

| Data | Public table | Cached JSON-stat2 |
|---|---|---|
| Household type × person position × age × sex | [HushallT07CKM / TAB6692](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__BE__BE0101__BE0101S/HushallT07CKM/) | `raw/scb_household_position_data.json` — 36,168 cells |
| Household type × child count × age × sex, national selection | [HushallT04konCKM / TAB6662](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__BE__BE0101__BE0101S/HushallT04konCKM/) | `raw/scb_household_children_data.json` — 26,532 cells |
| Residence ground × age × sex × time registered | [LE0105Demogr05 / TAB4014](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__LE__LE0105__LE0105C/LE0105Demogr05/) | `raw/scb_integration_data.json` — 6,930 cells |
| Adopted-child stock × age group × sex × adoption type | [LE0102T26 / TAB4505](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__LE__LE0102I/LE0102T26/) | `raw/scb_adoption_data.json` — 24 cells |

Each has matching `_metadata.json`, `_query.json` and `_receipt.json`. Receipts contain exact API URLs and SHA-256 hashes of request and response. `fetch_tables.py` verifies cached response hashes before skipping retrieval. Queries include aggregate rows: select disjoint categories and exact ages rather than summing every row.

Critical household footnotes:

- Measurement unit is **persons**, not households. The roughly 42% of households consisting of one person is not the share of people living alone.
- Household position `BBarn` includes adult children living with a parent who lack their own partner/children in that household. A child's resident-child count includes themself.
- SCB's inferred unmarried partnership rule without a common child requires opposite registered sexes, both aged at least 18, an age difference below 15, no close kinship and only one possible pair. Consequently, `other` can contain unmarried same-sex partners and large-age-gap couples as well as lodgers, siblings and friends. Never automatically translate it into a platonic roommate relationship.
- Read labels, not apparent code semantics: `ESMB25` and `SBMB25` mean children **0–24**, whereas `ESMB24` and `SBMB24` mean children **25+**.
- CKM disclosure protection means cells and totals can differ slightly. Small cells are not precision estimates.
- The tables do not identify a joint distribution with the base persona's civil status. Restricting an impossible married-partner role for a never-married person is a model constraint. A married person can live apart from their spouse.
- Three-or-more children is a group, not exactly three. Lifetime children, children living elsewhere and children in this dwelling are different quantities.

**Migration:** all foreign-born residents total 2,210,638 in this stock. Latest registered grounds include 588,032 refugee/protection and 190,935 family-to-refugee. Use the age/sex/duration conditional cells. These are the latest recorded residence-permit grounds, sometimes old; they are not a complete lifetime refugee history. Time registered is cumulative across stays, not necessarily age minus first arrival. No origin, citizenship or residence-ground variable is an ethnicity, language, religious or trauma label.

**Identity:** use the main [SRHR2024 report](https://www.folkhalsomyndigheten.se/publikationer-och-material/publikationsarkiv/s/sexuell-och-reproduktiv-halsa-och-rattigheter-srhr-i-sverige-2024/?pub=158186), published June 2026, for calibrated 16–84 estimates and confidence intervals. Its registered-sex columns condition self-described orientation and gender; the latter are separate measurements. The later hbt subgroup follow-up explicitly cautions against generalizing its descriptive subgroup figures and should not replace the main prevalence estimates. UngKAB23 provides younger relationship detail but cannot be extrapolated to all adults.

**Religion:** belief, affiliation, membership, prayer, attendance and importance are distinct. SOM2025 has belief in God 36%, at least weekly prayer 15%, at least monthly service/meeting attendance 8%, for residents aged 16+. Church of Sweden membership is a separate register measure. The three SOM marginals do not establish their intersections. An LLM can propose plausible combinations and refine routines, with resulting edits recorded and population distributions audited.

## Useful nontrivial life components

The separated-parent study supplies residence arrangements conditional on child age, plus parental agreement and satisfaction. For example, shared residence is much more common at ages 6–9 than 0–3. Most sampled mothers were satisfied with the arrangement. These findings support ordinary functioning separated families as well as tension; separation need not trigger a tragedy arc. The survey excludes a deceased, unknown or overseas second parent, and substantial mother/father response differences limit precision.

The SCB cohort report supplies older siblings at birth and parent-survival curves for four birth cohorts. These are cumulative histories, not annual hazards or modern cross-sectional rates. Maternal and paternal survival marginals do not reveal their joint distribution. Bereavement can be a past event without dictating present suffering. Adoption stock is available for children and young adults; an adoption should not automatically become an adversity component.

## Religion and drinking: measured dependence, not impossibility

Two Swedish-data sources support a dependence while preserving exceptions:

1. [GFS Swedish sample](https://www.nature.com/articles/s43856-025-01346-z), supplementary Table 54, reports alcohol in the last seven days for 24% of self-described Muslims (95% CI 18–30), 60% of Christians and 59% of respondents grouped as no religion/atheist/agnostic. Attendance conditionals are also reported. These are **not addiction rates**, not an observant-Muslim subgroup and not a religion × observance × AUD joint table. The supplement's weighted foreign-born share is only 7%, a serious coverage/measurement concern against Swedish register totals. Accordingly, this is a candidate dependency benchmark and directional evidence; its affiliation distribution is not active as a national prior.
2. [Swedish cohort/network study](https://pmc.ncbi.nlm.nih.gov/articles/PMC8031442/), Table 2, finds Muslim dyads substantially less likely to both be weekly drunk, with a nonzero estimate. This is a relative-risk ratio for friend dyads in a strategically sampled young cohort, not a population probability.

The user's illustrative 2% × 4% example is not a verified estimate. A plausibility pass may actively adjust a combination; the empirical direction, any model judgment and the resulting change should be distinguishable. A name or neighbourhood is a weak proxy compared with explicitly sampled religious practice. Keep believable exceptions, including changing practice, recovery, private inconsistency and conflict, without making all members of a group exceptions or uniformly conforming.

GFS Table 54 was rendered and visually checked (`raw/gfs_sweden_alcohol_p64.png`). The full supplement and extracted text are cached. The article was published **9 January 2026**, despite `2025` in the DOI. The Swedish demonstration dataset advertised by COS is perturbed and randomized across rows: it must not be used to estimate real joint dependencies. [COS's current data access page](https://www.cos.io/gfs-wave-data) distinguishes actual non-sensitive releases from that demonstration data and from restricted sensitive data. No restricted microdata were accessed here.

## Source discrepancies and unresolved gaps

- SRHR2024 Table 2 gives trans-experience estimates of 0.6%/0.9% in the female/male register columns; nearby prose says 0.8% in both. Table values and their CIs are retained with a warning. Gender self-description mismatch is substantially higher than self-described trans experience; do not equate them or silently relabel the table.
- The main SRHR parent-birthplace prose and table have another apparent swapped-value discrepancy. SCB is preferred for origin baselines.
- Separated-parent response rate is 32.4% in its summary and 32.3% in its method section. The latter matches 16,153 of 50,000 before any denominator adjustment; both are documented.
- MUCF's current religious-beneficiary table has a grant-rule break and an apparent displayed-total inconsistency. Beneficiaries combine members and regular participants; they do not count all believers. No national Muslim, Jewish, Buddhist or free-church identity prevalence is asserted from those grant counts.
- National ethnic self-identification prevalence was not found in the queried accessible sources. Birthplace and parental birthplace are not substitutes.
- A modern full joint distribution of identity, age, religion, migration, family formation and health is not identified by this collection. Neither is regularly observant religion × alcohol dependence. Model judgments remain legitimate but must not be marketed as verified statistics.
- Childlessness is reported at selected ages for Sweden-born adults; the source explicitly warns that foreign-born estimates are too uncertain. It does not measure voluntary childlessness, infertility or whether children live at home.

The remaining gaps should narrow claims and guide later source acquisition, not make every biography sparse. The statistical component is an anchor; a believable scene, friendship, preference, irritation, private ambition or ordinary turning point can be elaborated as fiction.
