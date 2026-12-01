# Item-level BFAS evidence: source acquired, modeling not implemented

This is a research candidate for W4 personality transmission. The
[focused-material comparison](../methods/FOCUSED_MATERIAL_RESULTS_2026-11-30.md)
retained all ten aspects yet still produced similar motives and passive relatives.
Earlier defined-aspect context also failed to improve complete portraits
consistently. Neither result proves personality has no effect; it motivates a
different mechanism from another abstract personality sketch.

## Verified source

Haehner, Krämer, Bleidorn and Hopwood's
[Swiss BFAS validation](https://journals.sagepub.com/doi/full/10.1177/27000710251391609)
reports 4,492 adults assessed in German, French and Italian. It measures 100
items on a five-point agreement scale, with a 40-item short form. Language
invariance is incomplete. The paper links the data, code and codebook in its
[public OSF archive](https://osf.io/8sv9k/). This is an adult Swiss source,
not evidence of Swedish item distributions or child personality norms.

The acquired files and request/hash receipts are in
[item_level_sources](item_level_sources/). The archive's license endpoint states
CC BY 4.0; its metadata and exact license are frozen locally. The original source
files are unchanged. The author R script was read, not executed. No respondent
record was submitted to an inference service.

The [reproducible audit](audit_item_level_source.py), run in a separate temporary
Python environment, produces [source_audit.json](item_level_sources/source_audit.json)
and [item_dictionary.json](item_level_sources/item_dictionary.json):

| Local audit result | Value |
| --- | ---: |
| Raw longitudinal rows / columns | 12,926 / 127 |
| Completed wave-one records before quality filtering | 4,520 |
| Excluded / retained wave-one participants | 28 / 4,492 |
| German / French / Italian retained participants | 2,977 / 774 / 741 |
| Age range in retained wave one | 18–90 |
| BFAS items / items per aspect | 100 / 10 |
| Reverse-keyed items / short-form items | 46 / 40 |
| Missing BFAS cells in retained wave one | 2,611 |
| Retained participants with all 100 answers | 4,368 |

Thirteen checks pass. The codebook's item identifiers, aspect assignments,
reverse keys and short-form keys match the data and preparation code. Observed
item answers are integers 1–5. Missing values remain missing. Repeated waves
are not counted as independent people.

Two source details matter before fitting:

- The preparation script flags longest identical-response runs above 32 for
  BFAS, 4 for life satisfaction and 8 for self-esteem, excluding people with at
  least two flags. Following those exact thresholds reproduces the published
  baseline and language counts. The article's prose about 80% of items is not
  interchangeable with the BFAS threshold when there are 100 items. Record this
  distinction; do not silently substitute a threshold inferred from that prose.
- An initial exact-English dictionary join failed for four items. The separate
  item workbook uses “Seldom” where the codebook uses “Rarely”. Matching by
  aspect and within-aspect order reconciles all keys while preserving both
  wordings. The initial failed audit is retained. No response was changed.

The reader reports unsupported POSIX timestamp constructors; dates are unused
in this audit. Project dependencies were not changed. The audit pins its own
reader/library versions and all source hashes. It is not a fitted psychometric
model or a validation of importing these responses into Swedish personas.

## Proposed mechanism and decision sequence

The hypothesis is that statistically sampled, more specific tendencies could
give the life builder useful variation that numeric aspect scores alone fail to
convey. These are self-reports about dispositions. They are not observed acts,
clinical diagnoses or licenses to invent major life circumstances. The following
is a modeling plan, not a result of the Swiss paper.

1. **Audit the bridge and domain.** Retain Swedish broad-trait calibration and
   the existing ten-aspect joint model. Determine how their latent scores relate
   to BFAS response scales. Search Swedish item-level evidence before importing
   an association. Label every Swiss transport and translation assumption; do
   not extrapolate the adult model to children.
2. **Fit a small offline candidate before inference.** Compare an ordinal
   conditional model with an independence baseline using participant-disjoint
   validation. Condition on the ten aspects while representing residual
   within- and cross-aspect association. Do not convert a point score into one
   inevitable response. Distinguish item response error, response style and
   stable individual variation; the current audit does not identify them.
3. **Avoid circular validation.** A reported aspect mean contains the item it
   is used to predict. Use a latent measurement formulation, held-out item blocks
   or appropriate leave-item-out scoring when assessing predictive value.
   A high apparent correlation caused by that arithmetic is not new behavioral
   evidence. Predeclare missingness handling, language sensitivity and the
   split; evaluate tails and joint response patterns, not only mean scores.
4. **Keep the sampled persona authoritative.** New tendency draws must not
   silently alter the existing ten aspects, demographics or life outcomes. Any
   relationship with profession, health, crime or belief still needs its own
   evidence. Store model/version, uncertainty, draw and provenance. Do not copy
   a whole respondent's record as a synthetic life.
5. **Vary narrative attention separately.** Select a variable subset of usable
   tendencies, with context and noise, rather than reciting 100 items or ten
   aspects. Allow the same tendency to appear in different compatible actions,
   and allow it to remain implicit. A low score must not become a mandatory
   flaw; a high score must not become a compliment. Established rare life facts
   still receive their existing attention policy.
6. **Test actual character and prose.** Freeze a bounded comparison with the
   current input and the candidate; preserve all responses, all eleven fields
   and the user-valued reference portraits. Read full lives for continuity,
   particular conduct, active relationships and repeated motives. Subsequently
   use several common source/question tasks. A sampler passing numerical tests
   cannot establish that the portraits are richer or the perspectives distinct.

Do not begin another production generation batch merely because the data are
available. First decide whether the offline model has useful residual variation
and defensible scope. Keep the four simultaneous mission conditions and the
user's requirement—consistent, unique storytelling without repeated tropes—as
the acceptance standard. No production setting changes at this checkpoint.
