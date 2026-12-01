# Acceptance gaps after the meaning22 screen

Read-only acceptance review, 29 November 2026. Inspected POR v1.32, requirements
R01–R20, current production route through recipe 0.21, and the saved evidence below.
Child-health integration is concurrent work; this note evaluates its recorded
candidate, not an assumed completed implementation. No inference or production
change was made for this review. No acceptance requirement is closed.

The project has a real, inspectable pipeline and substantial Swedish evidence.
The remaining problem is demonstrating that it reliably produces **rich people
with grounded, varied lives**, across the population rather than repeatedly
improving a few known portraits. Keep the preferred v1 prose, ordinary invention
and the inexpensive score-only classifier. Another local prompt variation is not
the highest-value prerequisite for the next broad checkpoint.

## Strongest evidence actually available

- The [broad48 execution audit](../../../artifacts/rich/gemma_v1_broad48_checkpoint/execution_audit.json)
  accounts for 48 original people: 37 finished portraits, 407 fields, 74 lists,
  nine requests blocked before dispatch and two interrupted requests with unknown
  responses. All finished portraits were read. The complete-cohort exporter
  correctly refused this incomplete run.
- The [10,000-person inspection](../../../artifacts/rich/broad48_population_audit/inspection.json)
  checks recipe 0.16 sampling, source integrity and resource sensitivity. It emits
  154 distinct assignment IDs and retains all eight housing states. It explicitly
  does **not** validate empirical joints, editing, life construction or writing.
- The [retention audit](../../../artifacts/rich/gemma_v1_broad48_checkpoint/retention_review_audit.json)
  traces all 46 selected low-probability anchors in the 37 finished portraits:
  life material retains 39 and partly retains seven; final prose retains 33,
  partly retains ten and omits three. These are scoped event probabilities and
  Codex readings, not national mention-rate estimates or independent human scores.
- Later production trials demonstrate useful scoped repairs and development
  exports. But the completed profiles in targeted17, scope18, practice19,
  interaction20, relationship21 and meaning22 represent **11 distinct people,
  all from the original 48-person development pool**. Their repeated outputs are
  not independent demographic coverage. Failed people remain relevant evidence.

## Five consequential gaps

| Gap and POR requirements | What the evidence establishes | Remaining work that matters |
|---|---|---|
| **1. Rich portraits do not consistently survive automatic material creation and writing.** R01–R03, R10–R12, R20 | The user prefers the original v1 Stig/Julia prose and detail. Broad48 contains worthwhile connected work and family actions, yet its full readings find uneven individuality, stock explanations and meaning loss. Meaning22 preserved identical inputs but delivered no clear whole-portrait gain in any of three readings. | Evaluate the existing v1 route on varied people while tracing a small set of meaningful relationships/actions from material into prose. Distinguish thin upstream material from writer flattening. Preserve compatible invention and warmth; neither a longer prompt, more notes, complete fact coverage nor a mandatory scene constitutes a solution. Grounding errors and literary reservations need separate outcomes. |
| **2. The component count overstates coverage of important life situations.** R05–R07, R13, R18 | The scoped recipe-0.15 inventory records 131 families, 108 active, with 13 of those partly unresolved. This is substantial breadth. Current code has housing, own/resident children, migration, work tasks and many activities. | Refresh the executable coverage matrix after current changes. Prioritize the nonemployee complement and income/resources, family composition across ages, ordinary childhood, and language/ethnic self-identification. In the actual broad draw, 25/48 people have no established employment status; that is not a sampled student/unemployed/retired/self-employed distribution. Family schemas and arithmetic do not supply prevalence for custody, step/adoptive families or relatives' ages. Additional financial-crime subtypes and other requested examples need an explicit activation/prior/deferral disposition, not a silent zero. |
| **3. Conditional realism and the effects of model judgment remain largely unvalidated.** R04, R06, R08–R09, R12, R19 | Samplers use some Swedish conditionals and explicit modeled dependence. Resource sensitivity materially changes clustering while approximately preserving marginal means. The short classifier matched 16/16 authored routing controls, with four ambiguous cases excluded; none of broad48's 48 scores triggered editing. | Add empirical overlap controls where compatible evidence exists, and sensitivity where it does not. Highest-value candidates are family/parity/household relationships, migration context, faith/practice and substance use, and health/resource burden. Do not demand a measured joint for every fictional preference. Measure actual edits and retained unusual combinations against these controls; zero edits is not proof of correct plausibility judgments. Keep the one-score gate rather than adding a routine comparison judge. |
| **4. Fresh evaluation and population-to-prose drift are still missing for the current candidate.** R04, R11–R12, R15–R16, R20 | The original 48 were fresh at preparation and are now development material. The 10,000 structured draws are not written biographies. The 20-case challenge is classifier routing, not 20 complete portraits. Existing rarity traces cover selected anchors in successful people, not all added/removed major traits or common-detail mention patterns. | Freeze the next candidate, then draw a new random confirmation cohort without seed shopping or copied fictional cores. Keep a separately selected coverage panel for rare groups, age boundaries, unusual credible lives and hard conflicts. Trace assigned → edited → life → selected → prose, including introduced major traits, common-trait variability and narrative emphasis. Report correct eligibility denominators and uncertainty. A random 48 is useful for failure discovery and prose review, not rare-prevalence certification. |
| **5. Broad operational success and complete faithful delivery have not been demonstrated after the repairs.** R02, R07, R14–R18 | Request guards preserve evidence and prevent silent redispatch; later small cohorts complete and export. The broad run retained 16 of 23 workers among completed portraits and one reviewed catalogue computer-use mismatch. Its refusal to export was correct. | Demonstrate current operation on the whole declared cohort, retaining failures and known unknown dispatch costs. Inspect all eleven fields, both lists and every working person's role/tasks; then exercise the real complete-cohort export. Do not call file/hash validation an acceptance judgment. Resolve or explicitly carry forward original capability changes: current `sample_rich` still uses `PopulationSampler`; the separate `rich_names.py` adapter's existence is not integration, and clinical-condition/heritage/personality columns remain deliberately incomplete. |

The broad run's incomplete subset matters: 17/25 sampled people aged 30–64
finished, compared with 20/23 at other ages. This is a descriptive observation,
not proof of a population-wide failure disparity. It is sufficient reason not to
use the 37 successes alone as a representative distribution or export a reduced
sample to make the run pass.

## Child health: useful, bounded, not the next acceptance gate by itself

The [candidate](../health_crime/child_health_candidate_2026-11-29.json) contains
six school-survey cells at ages 11, 13 and 15. That can replace an unsupported
generic healthy-child assumption with a scoped self-rating for eligible people.
It does not establish absence of illness, a diagnosis, every child's health, or
the missing ages' rates. Preserve survey/population transport and sex-category
mapping explicitly; other ages remain unassigned unless separately justified.

Finish this bounded integration and test source meaning through life and prose.
Then return to the larger work. It cannot repair chronology, create varied child
relationships, calibrate childhood lives, or make a sparse portrait rich. Do not
convert a newly available health measure into a compulsory health narrative.

## Concrete next work order

1. **Finish the bounded source correction, freeze v1 and stop local style churn.**
   Keep full v1 writing, concrete material, canonical work, 8192 output allowance
   and the existing cheap classifier. Leave rejected practice/interaction/prompt
   variants off. Record the exact optional relationship policy and its unresolved
   cases rather than assuming its schema guarantees semantic coherence.
2. **Refresh coverage and choose foundational research work in parallel.**
   Produce an age/life-stage × component-family view of active, unavailable,
   empirical and model-prior coverage. Start with nonemployee status and family
   distributions; continue ordinary-childhood and language coverage. Use the
   existing 131-family inventory to choose consequential gaps rather than chase
   a larger headline count. Do not postpone every generation check until all
   possible characteristics have statistics.
3. **Run the next cheap structured audit on the frozen candidate.** Include
   current eligibility and joint/subset constraints, source uncertainty and the
   important prior sensitivities above. Mark fitted probabilities versus external
   checks. This audit can expose sampler defects without consuming writer calls.
4. **Execute a fresh broad checkpoint plus a distinct challenge panel.** The
   POR's provisional 48 random people and about 20 targeted cases are a practical
   starting point, adjustable before results are read. Reuse existing cases only
   in the development/challenge panel. Read all complete eleven-field portraits
   and lists against the preferred examples; keep every failure in the declared
   denominator. Do not wait for an unproven superior prompt before doing this.
5. **Reconcile the actual results to R01–R20 and deliver only what they support.**
   Combine whole-portrait reading, source-meaning/trait-transition checks,
   distribution evidence and work coherence; export the complete cohort with
   exact prose/list fidelity and report the remaining limits. Existing acceptance
   JSON fixtures and mechanical checks cannot supply the missing substantive
   judgment. User/native-reader feedback would strengthen literary assessment;
   this review does not invent a new approval requirement or block useful work
   on an unavailable reviewer.

## Inspection pointers and limits

Primary requirements: [POR](../../../docs/RICH_PERSONAS_POR.md),
[strategy](../../../docs/RICH_PERSONAS_PLAN.md),
[acceptance/export contract](../../../docs/RICH_EXPORT.md).
Evidence breadth: [coverage inventory](../COVERAGE_STATUS.md),
[earlier substantive coverage check](COMPONENT_COVERAGE_CHECK_2026-11-29.md),
[research adoption decisions](PERSONA_RESEARCH_DECISIONS.md).
Outcome evidence: [broad48 results](BROAD48_RESULTS_2026-11-29.md),
[meaning22 results](MEANING22_RESULTS_2026-11-29.md),
[classifier challenge summary](../../../artifacts/rich/believability_challenge_v2/summary.json),
and the sampled/manifest/profile files in the seven runs named above.

Inspected implementation: `src/rich_pipeline.py::sample_rich`,
`grounded_population.py`, `rich_components.py`, `rich_households.py`,
`rich_life_history.py`, `rich_health_crime.py`, `rich_resources.py`,
`audit_rich_population.py`, and the separate `rich_names.py`.
The saved coverage inventory describes recipe 0.15, the large sampler audit 0.16,
and current generation 0.21 at inspection; these are not interchangeable snapshots.
This is a bounded repository review, not a new external source search or a claim
that every uninspected experiment/artifact is absent.
