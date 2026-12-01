# W2 dependency priorities after the twenty-person review

Status: optional regional adapter numerically checked and integrated through
real preparation/registry/export; no production default activated. See
[model results](MIGRATION_REGIONAL_JOINT_RESULTS_2026-11-30.md) and
[integration evidence](MIGRATION_GENERATOR_INTEGRATION_2026-11-30.md).
Preserve
existing partial joints and all unusual reviewed people. Importance, evidence
availability and downstream consequences determine this order, not how odd an
individual biography feels.

| Priority / relationship | Current implementation and gap | Evidence / next implementation | Acceptance evidence |
| --- | --- | --- | --- |
| P1 Birth region × latest residence ground × time in Sweden, conditional on age/registered sex | Default remains the independent country/history join. Optional `migration_scenario` uses calibrated regional dependence with unchanged country and history marginals; full preparation/registry/export integration now tested | [Two-iteration results](MIGRATION_REGIONAL_JOINT_RESULTS_2026-11-30.md): common-category crosswalk, 210 fits and 20,000 draws; support-based shrinkage and an unknown-birthplace fallback. [Integration](MIGRATION_GENERATOR_INTEGRATION_2026-11-30.md) adds an actual 32-person CLI audit and frozen reconstruction. Next review sparse/temporal assumptions and detailed country differences; explicit migration reconditioning remains unimplemented | Numerical margins, positive baseline support and integration pass; this does not validate unknown 2025 cells, detailed country effects, period transport or the full population model |
| P1 Current activity × education × occupation coverage | Existing independent employment allocation overstates some youth work probabilities. A 2024 seven-state joint-fit prototype exists and is inactive | Reuse [BAS/YREG fit](../activity_status/BAS_YREG_JOINT_FIT_SPEC_2026-11-29.md); implement versioned foundation adapter and explicit 2024→2025 transport, rather than leaving employment unknown and filling a work paragraph with volunteering | Whole eligible population calibration, age-specific employment/education margins, unknown occupations and non-covered work retained; explicitly scope under16/65+ gaps |
| P1 Family graph × civil status × household position × own/resident children | Counts and compatibility checks exist, but explanation and nonresident partners/children can remain underspecified | Audit existing family/relationship modules; build shared relational facts before narrative details. Distinguish registered status from present romantic relationship and demographic parenthood from step/social parenthood | Reconcile counts, ages, co-residence and contact/location when used; keep unusual valid arrangements. Do not require every relative to appear in every field |
| P2 Names × family naming history × origin/migration/cohort/place | `src/rich_names.py` explicitly uses independent first/surname pools and no origin/heritage conditioning. Local newborn fashions are transported to older residents | Use the new [Swedish naming-mechanism evidence](NAME_DEPENDENCY_EVIDENCE_2026-11-30.md), including Isof/SCB marriage-name cohorts; research remaining origin and mixed-family dependencies; separate available marginal data from modeled associations. Build conditional stochastic naming, not an ethnicity lookup | Name diversity and supported marginal/conditional frequencies; mixed/uncommon names remain; do not infer religion, orientation or identity from the chosen name |
| P2 Affiliation × importance × belief × prayer × practice × membership | `src/rich_life_history.py` already rakes affiliation/importance. The other axes are separate and not a measured full joint. Attendance has its own Swedish 2025 partition | Identify harmonizable Swedish respondent-level evidence or published cross-tabs. Declare incompatible survey/age/language scopes and partial-joint assumptions. Keep narrative mention selection separate | Marginals and available overlaps, minority/small-cell uncertainty, uncommon combinations and editing drift; no assumption that every Syrian-born person is Muslim or every nonbeliever avoids services |
| P2 Activity occurrence × intensity × subtype/context | Broad cultural/leisure activities have age-conditioned annual occurrence and nationally transported participant frequency mix; fiction repeatedly narrows them | Check available age-frequency tables and activity overlaps. Separately evaluate stochastic fictional realization and narrative attention. Do not pretend every chosen subtype has a measured prevalence | Source frequencies remain meaningful; common activity can be silent; subtype/genre/skill/motive variation improves without forcing novel or eccentric hobbies |
| P2 Personality × life outcomes and narrative behavior | Ten aspects and existing occupation/history associations are present, with imported bridge assumptions. Behavioral transmission is unaccepted | Retain the joint-state/evidence strategy, sensitivity analysis and versioned effects. Test sampled aspects through concrete conduct/perspective before strengthening coefficients | Calibrated population plus within-group variance/tails; distinguish score calibration from detectable individual portraits; avoid deterministic trait-to-job/crime mappings |
| Continuing catalogue breadth | Existing coverage is broad but uneven: fine family ties, ordinary childhood, language/social register, resources and less culturally prestigious ordinary activities still need attention | Extend the component and association repositories using Swedish research, official tables and well-described association/survey evidence. Label LLM/model priors and transport assumptions | Count supported usable families separately from raw rows; audit joint burden and representation after writing. More components alone cannot close richness |

## New regional source: usable evidence, incompatible bins

The retrieved [SCB table](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__LE__LE0105__LE0105X/LE0105Demogr01N/)
describes the 2024 population stock by broad birth region, latest recorded
residence ground, cumulative registered time, age and sex. It is not a survey of
initial migration motives. Its combined work/study and refugee/protection/family
categories are broader than the current component states; time bands are 0–3,
4–9 and 10+ rather than the current 0–4, 5–9, 10–14 and 15+.

Missing/suppressed counts remain unknown, bounded 0–5 under the published rule.
The [audit](migration_joint_2026-11-30/audit.json) does not impute them or treat
them as impossible events. Broad-region ground proportions differ materially,
establishing useful dependency evidence; they do not determine a particular
country's probabilities. All raw metadata, query, response and hashes are saved.

The coarse joint, country crosswalk and temporal calibration now have explicit
implementations and sensitivity results linked above. Finer grounds and duration
splits preserve the existing national mixture; country-specific dependence
remains unknown. Suppression and transport assumptions still require review.
The alternative housing
table was rediscovered under the API branch LE0105X after the stale LE0105B
route returned HTTP400. Its frozen metadata also ends in 2024 and uses the same
coarse bins; it does not supply a 2025 or finer-category replacement.
