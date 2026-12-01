# Child health: usable Swedish evidence and remaining coverage gap

Evidence checked 2026-11-29. Research recommendation only; no registry, sampler, prompt, or generated biography changed.

## What the current library actually covers

`src/rich_health_crime.py:SPECS` starts general health, wellbeing, symptoms, depression history and disability at age 16; CAN substance/gambling measures start at 18. `src/grounded_population.py:health_band` returns `None` below 16. The inspected coverage inventory and child-leisure package contain activities for ages 12–15, not child-health observations. The health/crime evidence package includes school offending, which also supplies no health indicator. No extracted HBSC child-health cells were found in these inspected local packages.

The existing `findings.json` source `fhm_health_report_2024` describes its adult HLV use. Its linked publication **also contains a separate child-health section**, making this an underused existing source, rather than an entirely new research lead.

Concrete example: `artifacts/rich/gemma_relationship21_check/profiles/6def08c10a9353711fd04ba74a761e5e.json` has `/base/age = 11`, no selected `health_*` component, and no health observation in its base dossier. Yet `/texts/healthcare_persona` starts: “Elias är en frisk och aktiv pojke vars hälsa främst upprätthålls genom den dagliga rörelsen och idrotten.” Neither blanket health status nor that individual causal explanation follows from his sampled activities. This is a coverage/provenance gap, **not evidence that Elias should be ill**. Ordinary fictional care, play and family actions remain useful material.

## A usable first component: children's own general-health assessment

FHM's Swedish *Skolbarns hälsovanor* results provide these rounded 2021/22 percentages. The question has four categories: *mycket bra*, *bra*, *ganska dålig*, *dålig*; the publication combines them into two groups. These are Sweden-specific survey estimates, not international HBSC averages. [FHM, *Psykisk hälsa och suicid i Sverige 2024*, child self-rated-health section and Appendix 1; published 19 December 2025](https://www.folkhalsomyndigheten.se/pubreader/pdfview/150807?browserprint=1).

| Survey age | Boys: good/very good | Girls: good/very good | Complement: fairly poor/poor, boys / girls |
|---|---:|---:|---:|
| 11 | 96% | 96% | 4% / 4% |
| 13 | 92% | 84% | 8% / 16% |
| 15 | 93% | 85% | 7% / 15% |

The complementary percentages above are calculated from the published rounded values; they are not separately extracted exact cells. The figure captions inconsistently name the lower categories; use the explicit question/appendix categories. Item-valid denominators and confidence intervals were not extracted. Self-rated good health is not clinical certification, absence of disability or a diagnosis, or a compulsory cheerful personality. [Same FHM source](https://www.folkhalsomyndigheten.se/pubreader/pdfview/150807?browserprint=1).

The original national report uses 4,567 pupils in 247 schools: 1,559, 1,575 and 1,433 in the three age cohorts (table 1.2, printed p.23). Its school–pupil combined response was 44%. The expanded regional collection had 41,946 pupils; **do not attach that larger denominator to national estimates**, or treat cohort totals as item-valid sex-specific denominators. [FHM, *Skolbarns hälsovanor i Sverige 2021/22 – Nationella resultat*, pp.22–25](https://www.folkhalsomyndigheten.se/contentassets/48b881b57779498595394ca05525d5d8/skolbarns-halsovanor-sverige-2021-2022-nationella-resultat.pdf).

## Latest wave: distinguish new evidence from extractable distributions

The survey covers 11-, 13- and 15-year-olds in ordinary compulsory schools; adapted compulsory schools are not included. FHM now reports almost 45,000 respondents in 2025/26 and ten initial fact sheets, but schedules the full report and database release for 2027. This does not make the older general-health rates 2026 observations. The linked Folkhälsodata database could not be opened in this browsing session. [FHM survey overview](https://www.folkhalsomyndigheten.se/statistik-och-data/kommenterad-statistik/skolbarns-halsovanor/).

Fresh positive-wellbeing evidence is already public: 2025/26 mean life satisfaction on the 0–10 Cantril scale is 8.3/7.9 for boys/girls aged 11, 7.6/6.5 at 13 and 7.5/6.6 at 15. These are **means, not prevalence rates**; dividing 8.3 by ten would not estimate the proportion of happy children. They are a useful calibration lead, not a complete distribution to sample without added assumptions. [FHM, *Livstillfredsställelse bland skolbarn i Sverige 2002–2026*, p.1](https://www.folkhalsomyndigheten.se/contentassets/bbe6b5142c5b43adad5d6addb92eea75/livstillfredsstallelse-skolbarn-sverige-2002-2026.pdf).

FHM also publishes new recurring-symptom results, but exact age-specific cells, question period and denominators still need extraction before an adapter. Symptoms should not automatically negate good general health or become diagnoses. [FHM, *Självrapporterade hälsobesvär bland skolbarn i Sverige 1986–2026*](https://www.folkhalsomyndigheten.se/publikationer-och-material/publikationsarkiv/s/sjalvrapporterade-halsobesvar-bland-skolbarn-i-sverige-1986-2026/).

## Recommended next implementation, not activated here

Use the six historical grouped-health cells as a transparent first child component, initially only at the observed ages. Preserve question, source categories, observation period, rounding and school-population coverage. Application to today's synthetic population needs an explicit temporal-transfer assumption; mapping survey boys/girls to a register-sex field also needs an explicit boundary. Missing item counts do not make these published percentages unusable, but do prevent invented precision. Full four-category cells would be preferable when available.

Leave other ages unassigned until a separate evidence or declared interpolation decision. Do not use adult rates for younger children. Positive and negative outcomes should both be possible, without mandatory health exposition; poorer self-rating need not acquire an invented disease or trauma. Preserve unknown joints with symptoms/disability instead of independently generating contradictory clinical claims. A later adapter should test age eligibility, complementary states, source-year versus persona-time separation, and preservation of self-report semantics. Children under 11, intervening ages, and children outside the sampled school population remain explicit coverage gaps.
