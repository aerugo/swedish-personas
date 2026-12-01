# Child self-rated health: activation evidence and semantics review

2026-11-29. Independent read-only review for the proposed adapter. No source, candidate, registry or generated-text edits. The existing six-cell candidate remains inactive.

## Evidence rechecked

The primary report confirms good/very-good health percentages for boys aged 11/13/15 of **96/92/93**, and girls **96/84/85**, observed in **2021/22**. Appendix 1 asks “Hur tycker du din hälsa är?” with four responses: *Mycket bra, Bra, Ganska dålig, Dålig*. The grouped poorer-health probabilities are rounded complements, **4/8/7** and **4/16/15** percent, not separate exact extractions. Follow the question, not the inconsistent lower-category figure captions. [FHM report, results anchor `chapter-150825_1`, questionnaire anchor `chapter-150891_1`](https://www.folkhalsomyndigheten.se/pubreader/pdfview/150807?browserprint=1).

Source question/categories and seven indexed excerpts rechecked against cached HTML SHA256 `46673068f4920a43470287f56c5fda57520a0374301242cc72a9c1e1ac93d56e`. Candidate SHA256 remains `d60e2ae77ede7a27ac11bab5fbe546860010db895ad6bd32eb40965e0714ed8f`; paths and locators are in `child_health_candidate_2026-11-29.json`. Item-valid sample sizes/intervals remain unavailable in this extraction; no invented precision.

**Crosswalk clarification:** the original questionnaire asks “Är du en flicka eller pojke?” with *Flicka/Pojke/Annat*. Table 1.3 records 107 `Annat` answers (24/39/44 across the age cohorts), among 4,567 national respondents. These are pupil-reported categories, not proven registered-sex cells. National estimates are unweighted; the expanded, weighted regional sample must not replace their denominator. [FHM national report: printed pp.24–25; Appendix 1 question 1, questionnaire p.1, PDF page index 168](https://www.folkhalsomyndigheten.se/contentassets/48b881b57779498595394ca05525d5d8/skolbarns-halsovanor-sverige-2021-2022-nationella-resultat.pdf).

The national report is now cached at `raw/fhm_hbsc_2021_22_national_results.pdf`, SHA256 `2e6b07331fdca39947eca3ffc90cf72110ae0e3e144f9bad1bc08c3652794417`, so the category/question/method evidence can be frozen alongside the rate-source HTML.

Coverage is ordinary compulsory-school pupils, not all registered children; adapted compulsory schools are outside the study. Exact persona ages 11, 13 and 15 are a bounded mapping from the survey cohorts. Keep ages 12/14, under 11 and all other ages unavailable rather than interpolate silently. The 2025/26 full database is scheduled for 2027. [FHM survey overview](https://www.folkhalsomyndigheten.se/statistik-och-data/kommenterad-statistik/skolbarns-halsovanor/).

## Recommended representation

Use a separate `child_selfrated_general_health` component and a versioned measurement contract. Two substantive states:

| State | Suggested Swedish factual label |
|---|---|
| `good_or_very_good` | bedömer sin allmänna hälsa som bra eller mycket bra |
| `fairly_poor_or_poor` | bedömer sin allmänna hälsa som ganska dålig eller dålig |

Both are affirmative descriptions of the child's assessment. Neither is an absence checkbox; neither requires literal questionnaire prose. The upper state allows ordinary positive health without certifying disease-free status. The lower state does not select a diagnosis, symptom, cause, treatment, incapacity or trauma. Neither forces happiness, hardship, a healthcare visit or any mention at all. Preserve ordinary fictional actions and relationships. Avoid narrowing either grouped state into a particular response category as though separately sampled.

Keep cell provenance empirical and rounding explicit. The implementation owner has chosen the conservative assignment label `origin=model_prior_assignment` because applying these cells requires temporal, school-population and category transport assumptions; this does not turn the underlying published rates into invented priors. Record the source wave, source group, registered-sex input, chosen mapping and unresolved population/joint assumptions separately. Recommended conservative crosswalk, agreed with root: use registered sex as an explicitly approximate survey-category mapping when self-description is absent or compatible; a known conflicting, other, uncertain or unsupported self-description is unavailable, with zero draw. Do not silently remap from identity or alter it. The 107 `Annat` responses establish a real source category; the missing health cells do not establish healthy/ill outcomes for it.

Use `reference_period='current self-report'`; preserve `source_reference_periods=['2021/22']` and, if the interface requires a numeric source year, `reference_year=2022` explicitly as wave-end year. Reuse publication source ID `fhm_health_report_2024` with a component-specific child/HBSC locator; do not inherit its adult `reference_year=2024`. Carry forward the school-population and temporal-transfer assumptions without inventing a school type for the persona.

## Concrete integration and verification points

- `rich_health_crime.py:sample` currently derives year from the first source and uses adult eligibility; a separate child adapter avoids changing archived adult semantics. Preserve existing IDs, observations and draws. Unknown eligibility/crosswalk is unavailable, not a negative draw.
- `rich_context.py:RULES['general_health']` includes adult *någorlunda* and an age-unspecific marginal. **Do not reuse it.** Give the child contract its own grouped-state rule and adjacent source-wave/crosswalk boundary. Unknown version/source/state must retain full-assignment fallback rather than receive an incorrect compressed interpretation.
- `rich_salience.py:_constraint_only_reason` already exempts the adult poorer-health complement from absence treatment. New child state names should both return no absence reason. Add reviewed rarity semantics using the selected state's own rounded probability; ordinary good health stays variably narrated, poorer health can receive the normal rarity emphasis, and neither becomes mandatory. `rich_styleguide.py` then places both in substantive `innehall`, not `endast_kontroll`.
- Focused tests should cover all six cells and both draws, complementary mass, no draw at 10/12/14/16, missing/unsupported/conflicting category, duplicate assignment, unchanged adult results, exact source wave/hash, both states' narrative eligibility and rarity, and full fallback for changed semantics. These verify representation, not whether subsequent prose is rich or medically faithful; that still needs complete-portrait reading.
