# R25: first same-source perspective diagnostic

Declared before inference, 2026-11-30. The previous turn completed optional
migration integration. This turn first compared the preferred Gemma material,
the positive authored-material intervention and the already unsuccessful writing
trials. Those do not justify another general instruction to add detail. This
diagnostic tests a different unverified requirement: whether the present complete
biographies add individual, consistent perspectives when used downstream.

## Frozen comparison

Use four already reviewed development people from
`gemma_current30_fresh20_verified`: Håkan Vernström, Saga Källarsson,
Sara Wågström and Birgitta Risberg (indices2,3,12,19). Two older people allow
comparison beyond an age stereotype; the younger adults supply different
household/work circumstances. Selection is diagnostic, not representative.
No person, score, component, life note or biography is regenerated or corrected.
Known defects in the biographies remain part of what is being tested.

Each person receives the same factual source and interview question under three
conditions: demographic foundation; full source-aware statistical record;
that identical full record plus all eleven finished biography fields and both
lists. The statistical arms include all ten aspects with the existing source
semantics; no new personality sketch is generated. Biographies are additional
fictional context and cannot override measured circumstances or source facts.

The common source is the official Lund public-library page about Meröppet,
[read and frozen locally](https://folkbiblioteken.lund.se/mer%C3%B6ppet).
A short Swedish paraphrase describes self-service access, enrollment, access
credentials, practical services, staffed help and variable opening hours. It
does not claim a new political decision or a staffing reduction. The source's
slightly inconsistent wording of the age boundary (18/over18) and companion-entry
rule are not used as precision tests; all four focal people are older than18.
The question is hypothetical about comparable access near the persona, not a
claim that they live in Lund, have visited these libraries, or have actually
been interviewed. Persona ages remain their frozen reference values.

## Execution

Gemma4 31B on the authorized NVIDIA endpoint; temperature0.7, thinking false,
1,600 maximum completion tokens, one stage attempt and one HTTP attempt.
At most two concurrent calls. Twelve responses maximum. No quality retries,
judge, biography revision, alternative selection or replacement case. Request
order is seeded and saved. Source page/receipt, paraphrase, exact input cases,
prompts, code and request budgets are frozen before dispatch. A real StageRunner
offline probe checks isolation and response binding before live calls.

The answer is one Swedish first-person response of roughly80–160 words. It may
express indifference or uncertainty; it need not mention every source or persona
fact. Only JSON/text shape and a generous40–250-word boundary are automated.
These boundaries are operational checks, not quality scores.

## Reading and decision

Read every answer with its exact available persona inputs and source, comparing
the two fuller conditions within each person and comparing people within each
condition. Record:

- Source facts retained, contradicted or expanded into invented service rules.
- Persona statements supported by statistical assignments, inherited biography
  fiction, new compatible fiction, or contradictory/unsupported major claims.
- Specific lived concerns, relationships, preferences and reasoning; distinguish
  useful content from merely naming an occupation or an activity.
- Whether each answer could be transferred almost unchanged to another person;
  distinguish common legitimate concerns from repeated stock rationales.
- Any inherited biography defect amplified in the downstream answer.

Exact phrase overlap is descriptive only. Different wording is not proof of a
different perspective, and identical stances need not be a failure. No political
stance, attitude to technology, conflict or negative reaction is prescribed.
No fake blind-review claim: Codex knows the method and source people.

A positive pilot signal would be meaningful added individual substance from
biographies in at least three of four comparisons against the statistical record,
without a new clear source/person contradiction. Mixed results remain mixed;
do not assemble per-person winning conditions into a successful cohort. This is
a feasibility screen, not a causal effect estimate or R25 acceptance. One task,
four familiar adults and one draw per cell cannot establish consistency.

Return the complete responses and evidence in a local HTML report. Use the result
to prioritize the next life-construction/writing intervention. Keep the full
mission active: this evaluates existing portraits and does not itself improve
their prose, validate the population model or certify a release.
