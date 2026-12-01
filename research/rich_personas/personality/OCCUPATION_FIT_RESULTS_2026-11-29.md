# First Swedish occupation/personality fit

The coarse source model finds modest conditional differences and considerable
within-group variation. It does **not** improve average held-out prediction
error. Keep it as fitted research evidence while resolving mapping, calibration,
stability and model usefulness; it is not active in persona sampling.

The [predeclared analysis](OCCUPATION_FIT_PLAN_2026-11-29.md) and
[reproducible estimator](fit_occupation_personality.py) produce the
[complete numeric artifact](piaac_occupation_fit_2026-11-29.json). Its codebook
section contains exact worksheet rows, variable definitions, source URL and
SHA-256. The [relationship register](relationship_evidence.json) records this
fit separately from the still-unextracted crime-history lead.

## Scope and method

The verified source coding allows current employees to be isolated:
`C2_D05=1` (employed), `D2_Q04=1` (employee). This avoids mixing former
occupations and self-employment with the current employee target. Source
education has six `EDCAT6_TC1` categories; no SSYK/SUN crosswalk is yet applied.

Of 3,710 source rows, 2,204 remain. Sequential exclusions are 776 not known
currently employed, 298 not known current employees, 69 missing occupation,
277 missing education and 86 missing personality/demographic/weight information.
These labels include unknown states, not only definite negative states.
Complete-case selection may alter representativeness despite using the survey
weights.

Five outcomes share age-by-reported-sex cell and education indicators plus
occupation contrasts. Five-fold training selection chooses occupation-only
ridge penalty .01. The fixed split contains 1,778 training and 426 test rows.
After the held-out comparison, the descriptive model is refitted on all 2,204
rows; all 80 replicate-weight fits supply a full coefficient covariance matrix.
Sweden's Fay BRR factor and .3 coefficient are verified against the raw metadata
and [OECD manual, Table 5.1](https://www.oecd.org/content/dam/oecd/en/publications/reports/2025/03/survey-of-adult-skills-2023-data-analysis-manual_07d531f6/25a87a9d-en.pdf).

## What the fitted groups show

The following values are conditional contrasts in the source's standardized
extraversion score relative to group 1, adjusted for the included age/sex and
education variables. They are descriptive penalized estimates, not causal
effects or ten-aspect coefficients. Occupation classification describes jobs,
not the intelligence or worth of their holders.

| Source occupation group | n | Kish effective n | Extraversion contrast | Replicate SE |
| --- | ---: | ---: | ---: | ---: |
| Skilled occupations, reference | 1,399 | 1,184.3 | 0 | — |
| Semi-skilled white-collar | 518 | 435.3 | −0.258 | 0.064 |
| Semi-skilled blue-collar | 228 | 185.1 | −0.334 | 0.074 |
| Elementary | 59 | 49.7 | −0.268 | 0.128 |

The pooled residual extraversion standard deviation is 0.961. Thus a group mean
shift would be small relative to individual variation. It would not make all
people in a group alike. Other trait estimates and their joint uncertainty are
in the numeric artifact. The smallest group has too little support for fine
age/sex/education interactions. Replicate SEs condition on the fixed penalty and
do not resolve model-selection, missingness or transport uncertainty.

## Held-out comparison and decision

| Outcome | Age/sex/education baseline MSE | With occupation MSE |
| --- | ---: | ---: |
| Openness | 1.05071 | 1.05264 |
| Conscientiousness | 0.91879 | 0.93417 |
| Extraversion | 0.92003 | 0.91844 |
| Agreeableness | 0.97705 | 0.98027 |
| Emotional stability | 0.79431 | 0.78838 |

Average error increases by 0.279%. This one split provides no evidence of an
overall predictive improvement and does not establish that the population
associations are zero. The source contrasts and held-out errors answer different
questions; neither alone validates a synthetic joint distribution.

Do not compensate by increasing effect strength or choosing a favorable split.
Next inspect stability, source-to-target mapping and the distribution produced
under the actual SCB occupation mix, with no-link and stronger-shrinkage
comparisons. Keep the employee-only scope and broad domain/aspect distinction.
Any later activation needs a calibrated joint and complete-portrait evaluation.

## Verification

A known multivariate synthetic regression with unequal weights is recovered to
nine decimal places; removing occupation leaves its known signal unexplained,
and regularization reduces the occupation coefficients. Every fitted replicate
passes the weighted normal-equation residual check. Source/exclusion accounting,
matrix dimensions and finite covariance values are checked. These verify the
estimator mechanics, not causal validity, Gaussian assumptions or Swedish prose.
