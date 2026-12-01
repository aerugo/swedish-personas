# Personality and criminal-history relationships: evidence and next experiment

Reviewed 2026-11-29. **Research progress, no production coefficient activated.**
This advances J4 of the [joint strategy](JOINT_PERSONALITY_LIFE_STRATEGY_2026-11-29.md).
It does not resolve portrait quality, the ten-aspect instrument bridge, or fresh
population acceptance. The study search is scoped to the sources below, not a
claim that other suitable Swedish evidence does not exist.

## What the source check establishes

The Danish study by Bader et al. (2025) links HEXACO-60 responses to registered
convictions. It is a useful numerical candidate for a transported relationship.
The source's main measure excludes traffic-law offenses and covers 1980–2021;
personality was measured in 2021–2022. These are current-trait associations with
past history. Of 12,496 retained respondents, 12,409 enter the background-adjusted
models. A random invitation followed by voluntary response does not establish
representativeness of respondents. [Institutional record](https://researchprofiles.ku.dk/da/publications/basic-personality-and-actual-criminal-convictions/),
[author manuscript, methods](https://www.researchgate.net/profile/Martina-Bader/publication/384861125_Basic_personality_and_actual_criminal_convictions/links/670a31e0a121520191682d46/Basic-Personality-and-Actual-Criminal-Convictions.pdf).

Six **separate** one-domain logistic models in the public supplement give:

| HEXACO domain | Log-odds coefficient | Printed SE | Odds ratio | 95% OR interval |
| --- | ---: | ---: | ---: | --- |
| Honesty–Humility | −0.18 | 0.03 | 0.84 | 0.78–0.88 |
| Emotionality | −0.19 | 0.03 | 0.83 | 0.78–0.89 |
| Extraversion | 0.09 | 0.03 | 1.09 | 1.03–1.16 |
| Agreeableness | −0.08 | 0.03 | 0.92 | 0.87–0.97 |
| Conscientiousness | −0.15 | 0.03 | 0.86 | 0.81–0.91 |
| Openness | 0.07 | 0.03 | 1.07 | 1.01–1.13 |

Each domain is standardized. Each model adjusts for age, sex, immigration
status, region, urban residence, education, employment, long-term unemployment
and income. These are not six mutually adjusted coefficients to concatenate.
Printed SEs do not provide joint coefficient covariance. Statistical significance
alone does not establish a useful or transportable effect.
[Additional Materials 4](https://osf.io/download/pc679/),
[author analysis script](https://osf.io/download/8jzs9/).

The [structured extraction](crime_relationship_extraction_2026-11-29.json)
preserves coefficients, intervals, scale, adjustment set, page locations, hashes
and access limitations. All four rendered supplement pages were inspected and
the script confirms six separate models, standardization and the nontraffic
outcome. The private Danish data were not obtained or reanalysed. The locally
verified extraction does not yet cover the manuscript's all-domain model.

## Alternatives screened

| Source | What was inspected | Consequence for this pipeline |
| --- | --- | --- |
| [Mõttus et al., 2012](https://www.pure.ed.ac.uk/ws/files/15004863/Longitudinal_associations_of_cognitive_ability_personality_traits_and_school_grades_with_antisocial_behaviour.pdf) | Accessible 21-page manuscript: 1,919 Estonian schoolboys; NEO-FFI, grades and cognitive measures; ordinal probit for no judicial record / misdemeanour / criminal offense. Referenced results tables absent from that accessible copy. | More than an abstract lead, but no executable numeric coefficient extracted. Do not convert a reported significant path into a Swedish binary-logistic effect. |
| [Kendler et al., Swedish cohort](https://doi.org/10.1017/S0033291715001403) | Primary abstract: 1,653,721 men assessed at 18–20 with a nine-point interview measure of psychological strength. | Strongly relevant Swedish history research; the source measure is not a Big Five domain or BFAS aspect. No numerical trait crosswalk established. |
| [Eriksson, 2010 thesis](https://www.diva-portal.org/smash/get/diva2:354369/FULLTEXT01.pdf) | Swedish prison, student and guard groups using IPIP domains. | Selected group comparisons cannot directly supply population conviction probabilities or a Swedish adult trait effect. |
| [Eriksson, 2012 thesis](https://hkr.diva-portal.org/smash/get/diva2:609311/FULLTEXT01.pdf) | Swedish prison/control comparison, conscientiousness facets and psychopathy. Cover year is 2012; archived filename retains the initial 2013 retrieval label. | Institutional and control selection differ from the intended population. Six conscientiousness facets are not the requested ten BFAS aspects. |

These sources are neither pooled nor treated as interchangeable replications.
Their population, instrument and outcome differences are recorded in the
[relationship register](relationship_evidence.json).

## A measurable route between instruments

Thielmann et al.'s meta-analysis supplies public, study-level correlation data
and instrument codes. Its 6,828 effect rows are **not 6,828 people**. Our
[availability audit](instrument_bridge_availability_2026-11-29.json) finds 130
self-report cross-instrument rows pairing BFI-2 with HEXACO-60, including four
conscientiousness correlations. Those four observations span the US, Canada
and Germany; they are candidates, not Swedish norms. The two Swedish source
groups only cover Honesty–Humility cross-instrument correlations. No inventory
is explicitly labelled BFI-2-XS in this file. [Primary paper](https://journals.sagepub.com/doi/10.1177/08902070211026793),
[public data](https://osf.io/download/zv7mb/), [coding guide](https://osf.io/download/re9h8/).

This changes the next task from an unspecified literature search to checking a
particular instrument connection. Before fitting, verify original study frames,
short-form measurement and same-sample covariance coverage. Keep observed-score
correlations distinct from reliability-corrected latent estimates. Do not multiply
a Danish log-odds coefficient by a correlation and call the result a fitted
Swedish coefficient. A latent-score mapping, residual variation and its
transport assumptions need an explicit model and sensitivity check.

## Revised J4 delivery sequence

1. **J4a — extraction, completed for the bounded source above.** Six Danish
   separate-model effects and source code are now archived and checked. Other
   candidates have explicit scope/extraction statuses.
2. **J4b — measurement and outcome proposal, next.** Test conscientiousness as
   the first limited candidate, since paired instrument observations exist.
   Inspect the BFI-2/HEXACO-60 connection and the remaining XS gap. Separately
   decide whether a Swedish nontraffic measure can be sourced or whether an
   effect on broader `lagföring` must be a declared transport assumption.
   Current work establishes neither equivalence. Seek a comparable Big Five
   history study as an alternative; importing HEXACO is not compulsory.
3. **J4c — predeclared, research-only numerical sensitivity.** Freeze the
   candidate, model and target cells before generating results. Include no
   added link, a weakened link and a source-scale reference; specify why each
   strength is informative. Carry statistical uncertainty separately from
   uncertainty about transport. Calibrate to Swedish source-defined rates and
   preserve the existing occupation/domain distribution and fraud subset.
   These scenarios test consequences of assumptions; they do not validate the
   assumptions merely by reproducing their own inputs.
4. **J4d — full portrait and editor check.** Only after the numerical model is
   usable, compare complete matched portraits with the existing Gemma writer.
   Keep all ten aspects and substantial within-group spread. A crime history
   must not automatically become a temperament, an explanation of the whole
   life, or a compulsory topic in every field. Check whether the classifier,
   life builder and writer erase unusual combinations or exaggerate the link.

For an already sampled history, a coherent implementation can define
`q(D,H | X,O) = q0(D | X,O) p(H | D,X,O)`, calibrate `p` to the history target,
then draw `D | H,X,O` by Bayes' rule while retaining the fixed history. For a
new outcome, draw D and then H from that same joint. This is a candidate
computational factorization, not a causal claim. Conditioning on a fixed history
will change that person's trait distribution; mixing over histories must recover
the intended domain distribution. Do not apply successive independent score
nudges for job and crime. The fraud subset may inherit an indirect association
through the parent history; retain and label the existing conditional-independence
assumption until subtype-specific evidence is available.

## Reproduction and limits

Run `extract_crime_relationship_evidence.py` with Python and `pypdf`. It checks
frozen source hashes, page-specific numerical rows, rounding-compatible arithmetic,
source-script semantics, raw effect counts and correlation bounds. See the
[verification receipt](crime_relationship_verification_2026-11-29.json).
Visual inspection is recorded source review, not an automated judgment of validity.

Public OSF materials and Swedish thesis PDFs downloaded successfully. Direct
downloads of the main Danish and Estonian manuscripts returned HTTP 403; their
accessible web text was used for scope, with the limitation retained in retrieval
receipts. No protected access was bypassed. No source R code was executed.
The bridge-data audit uses the documented CSV encoding and preserves source
rows; it does not pool their effects. No production sampler, default, biography
or statistical acceptance status changes in this checkpoint.
