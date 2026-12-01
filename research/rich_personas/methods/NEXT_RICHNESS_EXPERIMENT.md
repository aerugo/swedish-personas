# Proposed next experiment: concise facts and a connected life account

Status: reviewable design only. No inference or production change. This follows
`DEV05_READING_A.md`: seven complete portraits still read mostly as inventories;
a stronger writer added fluency and length but retained or introduced factual
drift. The classifier, its five levels and score-1-only editor routing are untouched.

## Question and fixed inputs

Can a shorter, semantically complete factual context and a connected life account
produce richer eleven-field portraits at lower cost, without changing sampled facts?
Do not use longer prose, more named people, conflict or unusual traits as proxies
for success.

Use these six existing development rows from `dev05_connected16/sampled.json`:

| Index | Person / ID | Useful coverage |
| --- | --- | --- |
| 0 | Stig / `095f7fa94d2cfc625caef9e793c87902` | Contented older person; current versus lifetime history; nested activity frequencies |
| 1 | Julia / `e27c54f48a2e00c1ad7f26a76d3e7f60` | Child; family relationships; membership must not become parents' religion |
| 2 | Anton / `0a3d014767d88a6343e621adbad7091f` | Migration intervals; absent occupation; partner without cohabitation |
| 3 | Martin / `a0f956766f923afa05115fc92444cd19` | Known occupation; child chronology; alcohol nonuse; financial constraints |
| 5 | Inger / `4e13fb67035abc0d855723163671886f` | Age0 boundary; prior life generation failed, so no baseline prose exists |
| 7 | Anneli / `5e5ef974cca103bfd55ede18bf5a0b4d` | Living alone while married; unusual religious combination; resources and health |

Freeze selected components, base records, registry, sources, reference examples and
all prompts before requests. Reuse their existing pre-life classifier/editor
outcomes; this is a generation experiment, not a new opportunity to edit traits.
Keep Gemma4 31B as both life and prose model and retain the same generation settings
in both arms. No model swap, ranking model or automated review/rewrite loop.

## Deterministic context projection

Build one versioned adapter that renders **every active selected component** into a
short Swedish factual statement. Do not select only appealing or narratively useful
traits. The prose may leave any of these facts unmentioned. Keep IDs so the life
ledger and audit can still point to the original assignments.

Example generation rows:

```json
{
  "id": "smoking_current",
  "sv": "Röker inte nu. Tidigare bruk är inte fastställt.",
  "origin": "empirical_assignment"
}
```

```json
{
  "id": "som_nature_reserve",
  "sv": "Besökte naturreservat minst en gång men mer sällan än varje kvartal under de senaste tolv månaderna.",
  "origin": "empirical_assignment"
}
```

Each row's text must carry its unit, exact value/range and time window when these
matter. A small shared rules block can state repeated semantic limits once, with
explicit row references. Preserve `empirical_assignment`, `derived`,
`model_prior_assignment` and prior `model_plausibility_edit` distinctions. These are
fictional assignments, not observations of a real individual.

Keep the following meanings from actual inputs; neither a short label nor `yes/no`
alone is enough:

| Component family | Meaning that must survive in generation context |
| --- | --- |
| Basics / missing data | Exact age including0, reference year, place, registered sex distinct from identity, legal status, education and known occupation. Unknown employment is not unemployment/retirement. No birth country or ethnicity inferred from a name. |
| Household / children | Person's position versus household type/count; registered own children versus resident children, stepchildren and wider family. Open `four_or_more` stays open. Adult children can count in the register household definition. Marriage need not mean co-residence. |
| Identity / religion | Orientation, partner's gender, identity and registered sex remain separate; affiliation, membership, belief, importance, prayer and attendance remain separate. A focal person's membership says nothing about parents' religion. A `no` at a weekly threshold is not never. |
| Activities | Preserve both bounds of the exclusive frequency bin and past-year window. Broader outdoors/exercise must not override narrower reserve frequency. Participation is not ownership, expertise or an enduring passion. |
| Tobacco / alcohol / drugs / gambling | Current nonuse is not never use; past-year nonuse is not lifetime abstinence. Screening criteria are not a diagnosis or proof of no impairment. Drug composite excludes prescribed-as-directed medicine; substance/frequency remain unknown unless assigned. No conversion to criminal identity. |
| Health / disability | Symptom severity, self-rated wellbeing, self-reported diagnosis and disability are different measures. General-health complement includes fair health; no cause follows. Not classified as reduced work capacity is not proof of no limitation. |
| Resources | Subjective ease can coexist with a particular constraint. Food measure includes a vegetarian equivalent; holiday affordability includes staying with friends/relatives. Actual holiday measure requires at least a week. No-week-long-holiday is not no trip. Affordability and realised behaviour are distinct. |
| Migration / history | Cumulative residence duration and latest residence ground are not first arrival or complete migration history. Early parental-loss state concerns only the stated childhood interval; none does not mean both parents alive now. Modelled child ages and exact event dates need their own provenance. |
| Assets / access | Household ownership differs from personal ownership/use; participation can involve rental/friends. Preserve uncertainty in broad boat categories. No recent use is not proof of no access. |
| Crime modules | Retain reference interval, event versus unique-person unit, victimisation versus offending, and self-report versus conviction. Missing or negative narrow measurement is not a clean lifetime record. |

Source observation year and synthetic reference year are different. Keep both in
the audit; render historical/extrapolated source use as a short scope flag where
needed, never as an invented dated life event. Preserve unknown/not-applicable
states, lower bounds and explicitly unsupported conditional scope. Do not send
disabled research entries as sampled facts.

The following can stay **only in the immutable sidecar**, because they explain how
the sample was constructed rather than what happened in the fictional life:
URLs, publisher/table/page IDs, hashes, raw source cells, sample sizes, response
rates, confidence intervals, detailed representativeness caveats, distribution
weights, random draws, rounding calculations, alternative conditioning tables,
copula/resource latent parameters and source retrieval notes. Retain source IDs in
the sidecar mapping keyed by component ID. Their absence from the prompt must not
mean deletion from evidence or a claim of empirical certainty. A latent resource
class is never inserted as the person's income.

Do not simply truncate `notes`: some contain the only definition, such as friends
included in holiday affordability. Make projection rules explicit by component
family and preserve an unfamiliar component's original semantic notes until its
adapter is reviewed. No LLM summarisation call is needed. Offline validation must
show every selected ID/value is accounted for and every semantic limit above has
a rendered location. Context reduction may fail its cost target rather than lose
a meaning.

## Two bounded arms

**A — concise context, existing life representation.** Use the projected facts
with the existing life schema and detail-planning instructions; use the same concise
facts for prose. This gives a baseline for the representation comparison.

**B — same context, connected account.** Keep household, timeline, major-attribute
ledger and detail IDs, but replace the32–45-detail instruction with a continuous
`life_account_sv` inside the **same life call**. It describes how this person's
ordinary life works, allowing history, relationships, practical processes and
preferences to develop where useful. Keep a flexible supporting detail list and
field links for traceability; it records the account's particulars rather than
requiring a separate fact for each questionnaire item. Do not duplicate every
sentence in the ledger. Give this account to the writer alongside the stable facts.

Suggested short B instruction:

> Skriv först ett sammanhängande livsunderlag om hur personens vardag faktiskt
> fungerar. Utveckla sådant som hör ihop; komponenterna är förutsättningar, inte
> en innehållsförteckning. Vanliga relationer, sysslor och personliga preferenser
> får ta plats utan att något särskilt behöver hända. Låt stödlistan fånga de
> konkreta uppgifter du använder, med ursprung och fältkopplingar. Alla elva fält
> ska kunna få åldersanpassat innehåll, men inget bestämt antal scener, problem,
> intressen eller relationer krävs.

Do not change sampled values in either life/writer stage. New permissible major
life facts belong explicitly in the life ledger as model priors; logging does not
make them empirically measured. The writer can develop small ordinary details but
cannot invent new major family/religious/medical histories. The infant's material
concerns care, surroundings and emerging behaviour, not an adult education/work
timeline. Shared infant guidance and hard validations must be identical in A/B.

Maximum24 generation requests: six people × two arms × life/prose. Use one attempt
per stage for this experiment; record schema/semantic failure and skip that person's
writer when life fails. No hidden rescue or replacement people. Existing dev05 is
an observational development reference, not a perfectly matched control for every
prompt change. A versus B isolates the representation change more closely; one
stochastic output per cell cannot establish a general causal effect.

## Recorded outcomes and decision

- **Meaning before inference:** every component survives the projection with unit,
  scope and origin intact. Unsupported/missing states stay unknown. This is a hard
  gate; smaller prompts cannot compensate for lost definitions.
- **Cost:** report actual prompt/completion tokens, request count, latency and
  failures by stage and arm. Aim for at least 40% fewer component-context tokens
  than the frozen original, without treating that engineering target as permission
  to drop semantics. Include the new account's output cost and total per completed
  portrait, not just prompt savings.
- **Completeness/coherence:** six retained IDs per arm; each successful portrait has
  all eleven meaningful fields and both lists. Record every failed person. No
  unresolved age/household arithmetic contradiction, measured-frequency change,
  screening-to-diagnosis conversion or unlogged new major attribute can be accepted.
- **Richness and Swedish:** read every complete portrait and life record. For each,
  identify what a reader learns about how this particular life works beyond an
  activity inventory; give actual passages as evidence. Mark repeated information,
  ornamental objects, generic praise, obligatory gloom and malformed Swedish.
  More words or more scene links cannot supply a pass. Comfortable and unusual
  combinations must remain possible; no misery/cheerfulness quota applies.
- **Adoption:** prefer neither arm by default. If B adds narrative substance while
  meeting factual/completeness gates and the cost is justified, take the candidate
  recipe to fresh evaluation. If only a few profiles improve, report the split and
  retain the unresolved failure modes. Do not certify a Swedish population from
  these six development cases or introduce another automatic rewrite gate.

## Narrow prerequisite: remove the life-tag coverage rejection

Offline inspection of all 16 dev05 first life receipts used the run's frozen 0.6
`validate_life`, not a newly relaxed validator. Its errors matched every saved
successful stage's validation history; the infant's failed attempts were also
parsed and checked. No inference was run for this analysis.

| First-attempt outcome | People | Subsequent life requests | Subsequent prompt / completion tokens |
| --- | ---: | ---: | ---: |
| Only missing coverage across the eleven detail-field tags | 11 | 11 | 256,799 / 45,263 |
| Missing coverage plus another validation error | 3 | 4 | 46,419 / 16,103 |
| Passed immediately | 2 | 0 | 0 / 0 |

Thirteen first lives lacked `career_goals_and_ambitions` tags; the infant instead
lacked healthcare tags and also had impossible ages. Stig additionally lacked
travel tags; Matilda lacked skills tags. Jacob and Liam had substantive provenance
errors as well as missing career tags. Removing only this guard would therefore
leave those three mixed-error cases rejected under the same frozen checks.

The eleven coverage-only retries consumed 302,062 tokens, or 43.73% of 690,804 total
life-stage tokens across 31 requests. All eleven first lives already had 32–36
details. Every original detail text survived in its retried life; the eleven full
retransmissions added just 16 distinct detail texts between them. For example,
Alva gained an ambition to become a manager/buyer, Caroline a mentoring ambition,
and Stig a generic “närvarande morfar” goal plus a travel statement. Liam gained
door-handle and “dino-expert” goals, but his retry was also needed for provenance;
its cost is **not** counted as solely caused by coverage. These are observed
validation/retry effects, not proof that the guard caused the overall prose style.

**Recommendation:** remove only rejection when the union of life-detail field tags
does not cover all eleven fields. Retain valid nonempty tags on each detail, the
18-detail minimum, ID/anchor/origin checks, household and timeline checks, and the
final prose requirement for exactly eleven populated fields plus both lists.
Retain missing-tag coverage as a diagnostic; do not automatically add tags or
invent an ambition to make the diagnostic green. The writer already receives
base facts, selected components, household, timeline and the complete life record,
so a missing tag does not prove a lack of usable material.

This admits eleven saved first lives under the existing formal validator and
eliminates their observed coverage-only retries in an offline counterfactual. It
does not establish savings for the whole pipeline: different first lives may
change writer output, failures and cost. A real risk is a thinner final field or
writer-invented filler. The 18-detail minimum and final eight-word-per-field schema
are not adequate evidence of richness; retain full-portrait reading and factual
checks. The change removes a weak proxy, not the substantive richness requirement.
Apply it identically to both proposed arms and record it separately from effects
attributed to context compression or the connected-account representation.

Implementation checkpoint: recipe 0.8 removes this coverage rejection and saves
`life_field_diagnostics` on new profiles. The final-field validator is unchanged.
This is a tested code change; no new inference validates its output quality yet.

The independent offline revalidation is saved in
[`life_tag_guard_audit_v1.json`](../../../artifacts/rich/dev05_connected16/life_tag_guard_audit_v1.json).
It hashes the frozen and current validators and each first receipt, confirms all
eleven coverage-only failures now pass, and preserves the mixed-error rejections.

The unintegrated context prototype is now version 0.2. Independent review found
and corrected missing state/unit/period guards and a household membership scope
error. Sixteen focused tests include 390 mutations across 130 observed component
IDs. The [fixed-input measurement](../../../artifacts/rich/dev05_connected16/component_context_projection_v02_measurement.json)
records 700,103 to 591,718 characters (15.48% reduction), and 42,846 to 36,653
whitespace words (14.45%). All 1,566 current assignments retain explicit rules;
unreviewed variants retain the full assignment. These are serialization counts,
not tokenizer counts, inference cost or evidence that generated text improves.
