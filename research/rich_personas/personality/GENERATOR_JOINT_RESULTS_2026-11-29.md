# Generator-calibrated personality, recipe0.28: integration evidence

The real personas code now offers **opt-in development recipe0.28** through
`rich_generate.py --personality-joint`. It uses the previously fitted Swedish
occupation/education associations, calibrates them to the real base generator,
and then samples all ten BFAS aspects. The ordinary default remains0.24;
the0.25–0.27 sampling and writing contracts are preserved. No crime/personality
coefficient is introduced. Statistical transport and complete portrait quality
remain unaccepted.

## Calibration follows the actual generator

The [plan](GENERATOR_JOINT_PLAN_2026-11-29.md) precedes the implementation and
inference pilot. [rich_personality_target.py](../../../src/rich_personality_target.py)
computes the generator's implied distribution from 2025 population and education
counts and its transported 2024 employee and occupation counts. It follows each
county, single age and registered-sex cell, retaining the base model's existing
conditional independence and transport assumptions.

The expected eligible mass is **4,263,388.69 out of 10,605,545**, or **40.20%**.
These are model-implied counts, not a newly measured Swedish employee estimate.
Calibration weights are independent of the requested sample size, random seed
or selected development indices. The previous SCB2024-only diagnostic target
remains archived; it is not silently reused for2025 personas.

Only current employees aged16–64 with known education and an unambiguous coarse
occupation mapping receive added associations. Other adults keep the previous
personality draw. Under16s still have no adult personality scores. Fallbacks
record a precise reason; they are not redrawn until a link becomes available.

## 100,000 actual base records

The [audit](generator_joint_audit_2026-11-29.json), produced by
[audit_generator_joint.py](audit_generator_joint.py), draws 100,000 bases from
`PopulationSampler` with fixed seed2026112994. It hashes every full base before
and after personality sampling, and compares both linked and independent draws.

- **40,349** sampled people are eligible; **39,944** have at least one changed
  rounded domain score. All original base records are unchanged.
- **Zero fallback profiles change.** The 82,227 people aged16+ retain adult
  profiles; all younger people remain unscored.
- The largest eligible-cell/group count deviation is **2.90** binomial standard
  deviations; the largest fallback-count deviation is **2.62**. These are
  finite-sample checks of the generator, not empirical validation of its model.
- Across adult profiles the largest rounded domain-mean difference is **.0046
  T points**, and the largest marginal tail-frequency difference is **.042
  percentage points**, compared with the identical unlinked bases/residuals.
- The first fixed5,000 adults also pass through all ten aspects in both arms.
  The largest aspect-mean difference is **.0282 T points**, and the largest
  tail-frequency difference is **.24 percentage points**. Imported BFAS
  residuals and the instrument bridge remain explicit assumptions.

The exact calibration guarantee applies to the first two *latent* moments
under the implied target mixture. Finite samples, rounding/clipping and higher
moments require their own checks; these diagnostics do not prove that the
generator's full Swedish joint distribution is correct.

## Ledger and export

[rich_personality_integration.py](../../../src/rich_personality_integration.py)
adds the target mixture, source hashes, coefficient identity, modeled assumptions
and link/fallback receipts to the registry and component ledger. The two
personality assignments remain fixed constraints, with no mandatory prose
mention. The aspect record identifies its upstream relationship model.

The exporter reconstructs target weights from archived base inputs, reconstructs
the numeric draws and checks both original and selected personality assignments.
Changed scores or receipt values are rejected. Broad-domain export provenance
retains the relationship receipt; all ten aspect scores remain in the rich
component/profile sidecars. This does not add ten new columns to the legacy v3
schema or replace its five broad-domain columns.

Three real selected cases were reconstructed successfully from frozen input
files. Extending their source pool from21 to22 left their entire sampled rows
unchanged. Their bases and non-personality assignments match recipe0.27 exactly.
Sofia's domain changes are −1/−2/−1/0/+1 and Emelie's +1/0/+1/+1/−1 in the order
openness, conscientiousness, extraversion, agreeableness, neuroticism. Fredrik's
occupation mapping is ambiguous, so all five scores remain unchanged.

**727 rich-pipeline tests pass**, including the new arithmetic target oracle,
ledger/score tamper rejection and contract-preservation tests. Python compilation
also passes after directing the macOS bytecode cache to a writable temporary
directory. The first compile command's failure was a cache permission issue,
not a syntax failure. The test suite is mechanical evidence, not literary approval.

## Complete-portrait pilot

All three fresh Gemma portraits are complete with the unchanged guidev1,
concrete-note, work-before-life and relationship-context settings:

- [Complete HTML report and pipeline explanation](../../../artifacts/rich/gemma_joint28_matched3/report.html).
- [All eleven fields beside the archived0.27 versions](../../../artifacts/rich/gemma_joint28_matched3/comparison.html).
- [Hash-bound editorial reading](../../../artifacts/rich/gemma_joint28_matched3/editorial_reading.json).
- [Receipt and delivery verification](../../../artifacts/rich/gemma_joint28_matched3/delivery_verification.json).
- [Report verification and viewport reading](../../../artifacts/rich/gemma_joint28_matched3/visual_qa/visual_reading.json): all 33 new fields and 78 comparison values match their saved profiles; inspected desktop/narrow initial viewports are readable. Nineteen report tests pass after the report-only validation-note correction. Frozen inference code and the export bundle are unchanged.

The three portraits contain610/736/663 words (Sofia/Emelie/Fredrik). Seventeen
new calls consume288,866 prompt and20,654 completion tokens, **309,520 total**.
Sofia's life stage retries a child-age inconsistency; Fredrik's retries an
unanchored derived detail. Both original failures are preserved. All writers
finish on their first attempt. The believability stage invokes no component
editor. There is no fresh control arm, so differences cannot be attributed
causally to the small numeric shifts.

The development export preserves all33 text fields and six lists in both
Parquet schemas, all three work profiles, and the source/personality ledger;
289 delivery file hashes verify. Export status is **development_unaccepted**,
with zero dropped records. This proves integration and delivery fidelity, not
the truth of arbitrary free-text provenance explanations.

The complete reading finds useful detail but **no clear literary advance**.
Emelie's legal marriage and separate household coexist in the text, his son's
guinea pig and board-game evenings survive, and Fredrik's three children versus
two resident children become clearer. However, Sofia receives an opening full
of natural confidence, supportiveness and everyday happiness. Emelie's conviction
history becomes an explanation for moral purpose; his identity is repeated across
fields and an ordinary historical-site visit becomes a “pilgrimsfärd.” Fredrik
again opens with “mellan två världar” despite unchanged personality scores, and
several activities receive generic stress-relief explanations. The health fields
still add unwarrantedly broad assurances and negative inventories.

The specific prose benchmark remains the user-valued Gemma styleguide-v1 pilot
and the Fredrik Sunell example: direct facts interwoven with individual actions,
relationships and ordinary detail. These three portraits remain more inclined
to explain character through virtues, coping and professional identity. Positive
lives and competence are legitimate; replacing individual detail with repeated
interpretations is the problem. The new numeric associations do not solve it.

There are also remaining semantic source issues. Sofia's life log calls the
SCB-based education assignment self-reported. Finer fictional job titles receive
an empirical label through a broader occupation anchor. The country/protection-
ground joint gap remains, and Emelie's resident child is explicitly not registered
as an own child but their social relationship is not developed. These need
separate correction or explanation; mechanical lineage checks cannot settle them.

Next work should address the actual writing bottleneck, beginning with why the
concrete life notes still resemble one paraphrased component per item and why
the writer supplies stock interpretations. Check prior failed continuous-life,
first-person, composition and demonstration experiments before choosing a distinct
test. Keep the calibrated statistical module available for development, retain
all ten aspects and stochastic emphasis, and require complete-portrait reading
and a fresh broader cohort before acceptance. The full mission remains open.
