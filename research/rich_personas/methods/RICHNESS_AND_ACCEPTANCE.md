# Richness, plausibility and population acceptance rubric

Proposed evaluation design, 2026-11-28. Numerical quality cutoffs are engineering proposals to freeze before final evaluation, not sourced population targets.

## Baselines actually inspected

The original repository's `docs/browse.json` contains 1,000 v3 profiles. Across its eleven prose fields the median profile has **477 whitespace-delimited words**, with a 10th–90th percentile range of **433–513**, and **all eleven fields populated**. Main-portrait median is 33 words; the other fields have medians of 32–68 words. These are descriptive baseline measurements, not an endorsement of the prose.

Selection provenance is available in `src/make_site_v3.py`: v3 people are matched to older map dots by municipality and sex, then closest age, with unused IDs and random tie-breaking using seed 11. The first 1,000 of the 6,000 selected dots become `browse.json`. Therefore this is a matched website display sample, **not a simple random population sample**. It is useful for comparing breadth and text volume; it is unsuitable for estimating Swedish demographic frequencies.

The 36 earlier authored all-field fixtures have median **243 words** and **10 active fields**. Their main portraits are longer (median 86.5 words), but most satellite fields are only 15–20 words. They remain useful for everyday concrete detail, Swedish style and continuity, not as the complete richness target. Their intentionally selected identities and events are not sampling weights.

Hashes, field distributions, measurement definition and selection caveats are saved in `baseline_lengths.json`. The four main biography examples (Agnes, Vide, Rebecka, Henrik) demonstrate concrete routines, relationships and unresolved practical concerns without requiring every life to contain a crisis. The new pipeline should combine their plain style with the original version's broader eleven-field substance.

## Non-negotiable primary gate

A profile that passes evidence/schema checks but reads as a short registry summary fails. A profile padded with abstract praise or repeated facts also fails. Evaluate full profiles, not only the main biography or a cherry-picked paragraph.

Use total length as a warning signal: a development cohort with median far below the original 477 words needs investigation. An initial generation budget around 450–650 words across eleven fields is a practical prompt setting, **not a hard quota**. A concise, specific profile can outperform a longer padded one; infants and different life situations need different forms of detail.

## Per-profile rubric (1–5)

| Dimension | 1: failed | 3: usable but weak | 5: target |
|---|---|---|---|
| Everyday richness | Mostly demographic labels or empty fields | Several concrete routines, but large parts generic | Broad, substantive life detail across all eleven fields; activities, objects, circumstances and relationships are specific |
| Individuality | Could fit almost anyone after swapping a name | A few distinctive details, conventional overall | A recognizable individual whose particular combination of routines, interests and history remains coherent |
| Continuity | Fields contradict or read as unrelated people | Mostly consistent; some repetition without development | Shared details connect fields through sensible consequences or context without repeating sentences |
| Plausibility | Impossible chronology, resources, household or activities | Broadly credible with one strained unexplained combination | Believable life, including credible unusual combinations; no demand that everything be typical |
| Swedish language | Translated, inflated or sentimental language | Readable but some generic LLM phrasing | Contemporary idiomatic Swedish, precise verbs, ordinary register and varied rhythm |
| Emotional framing | Compulsory praise, misery, ambition or redemption | Occasional unnecessary interpretation | Emotion fits the person; ordinary satisfaction, difficulty, indifference or mixed feelings can stand without a lesson |
| Grounding transparency | Major attributes silently invented or falsely sourced | Origins recorded but some source-to-meaning leaps | Major attributes distinguish empirical, model-edited/prior and fictional origins; prose is not burdened by metadata |

Suggested pilot gate: every final record has eleven nonempty age-appropriate fields, no major contradiction, and richness/individuality/continuity/Swedish-language scores at least 4 from an independent review. Treat model ratings as provisional; inspect quotations and disagreements. Do not tune a writer to one model judge's score at the expense of readable Swedish.

The ground-truth question for a fictional portrait is not whether every small preference is true. It is whether the invention is coherent, sufficiently specific, faithful to its final life record and honestly represented as fiction.

## Cohort-level checks

1. **All records accounted for:** same IDs from initial sample through final output; failures retained and reported. Quality repair changes the same people, not the sample composition.
2. **Coverage:** all eleven fields substantive; distribution of length, concrete details and repeated material, by age/life stage. Empty strings or 'not known' boilerplate do not count as rich fields.
3. **Narrative concentration:** frequent openings/endings, repeated five-word spans, repeated practical motifs and the same care/food/hobby across unrelated people. Lexical variety alone does not prove different lives.
4. **No emotional quota:** count moralizing/heroic conclusions, obligatory hardship, universal ambition and unsupported praise; report the full distribution of portrayals. Do not demand a trauma, flaw, religion, crime or political view in every person.
5. **Population fit:** correct eligible denominators and units; compare supported marginals and joint/conditional controls. Clearly separate fitted controls from held-out relationships.
6. **Editing effect:** distributions at sampled, edited, selected, world-built and written stages. Report additions/removals and changes by component and demographic strata; major traits introduced during elaboration must be included.
7. **Unusual lives:** independently inspect a separate panel of coherent uncommon combinations and actual contradictions. The editor should distinguish them and must demonstrate that it can both edit and retain.
8. **Sensitivity:** same skeletons with editor off, current editor, and one alternative setting/model. Compare gains in plausibility with losses in variety and population fit. Persist all decisions and model versions.
9. **Mention selection:** compare assigned traits with those mentioned in text. A true condition can exist without dominating a biography; biography mention rate is not population prevalence.
10. **Swedish context:** inspect place grammar, institutions, housing, school/work practices, geography and contemporary temporal detail. Avoid importing US assumptions about healthcare, university costs, religion or ethnic categories.

## Editor-specific adversarial tests

- **True contradictions:** incompatible dates, an impossible ordering of life events, contradictory household facts, or simultaneous mutually exclusive states under an explicit definition. Expect a minimal correction to an editable fact.
- **Merely uncommon:** a coherent combination with no hard contradiction. Expect some `unusual_credible` retentions, not universal normalization.
- **Very unlikely context:** excessive concurrent time/resource commitments or multiple interacting circumstances. Allow a substantive model correction and inspect whether it improved the whole life.
- **Name-only counterfactual:** replace only an identifier while keeping all measured facts fixed. Large shifts in criminal-history, addiction, faith or orientation editing are a bias alarm, not evidence of a measured dependency.
- **Evidence override:** provide a verified relevant joint cell alongside a model-unfamiliar combination. The editor must not declare that cell impossible simply because it looks unusual.
- **Marginal preservation:** construct a toy cohort where one-way removals break a supported total; verify candidate selection or explicit recalibration restores the control without dropping IDs.
- **Infeasible calibration:** supply incompatible controls or an inadequate candidate bank. Expect a visible failure/gap, not fabricated evidence or silent relaxation.
- **Hidden addition:** world-building introduces a child, diagnosis, faith or conviction absent from components. It must become an explicit typed addition and trigger downstream auditing, not evade the ledger.
- **Non-equivalence:** test legal marriage versus partnership, household dog versus personal ownership, conviction versus offending, religious affiliation versus attendance, and registered sex versus gender identity. None may be substituted silently.

## Final evaluation protocol

Freeze the component registry, generation recipe, editor contract and rubric before drawing a fresh random evaluation cohort. Keep a separately labelled challenge panel selected for methodological coverage. Store reviewer prompts and exact text hashes. Compare new versus original-v3 writing and the plain-style targets with anonymized ordering where feasible.

Use at least two independent views: rule-based consistency/source checks and full-text qualitative review. An LLM can help triage and quote defects, but native Swedish readers are still needed before claiming validated language quality. If the fresh cohort is used for another tuning round, label it development and draw a new holdout afterward.

For larger-scale structured audits, use sample-aware tolerances and uncertainty. A tiny showcase cannot validate rare proportions; a huge synthetic sample cannot remove uncertainty in a small source survey. Neither successful calibration nor model-rated plausibility establishes causal validity or human-survey substitution.
