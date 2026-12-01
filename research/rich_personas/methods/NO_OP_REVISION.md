# Making preservation an executable revision outcome

Research/design checkpoint, 2026-11-28. No new inference was run for this note.
The proposed choice gate is experimental, not a demonstrated cure for action bias.

**Decision status: not adopted.** The user rejected the token cost of blind
original/revision comparisons and directed work toward a short five-level
believability classifier. Only the lowest level, “not believable at all”, should
trigger revision. The evidence and earlier design below are retained as research
history; they are not instructions to implement or continue the comparison gate.
Root stopped the related pilot and retained its partial results. No export
adjudication implementation was made in response to this note.

The user's illustrative lowest-level anchor combines strongly observant Muslim
practice with active alcohol dependence. Muslim identity alone is not that anchor;
an explained exception may change the classification. This remains a model
judgment about the full fictional context, not a measured zero probability or a
new source statistic. The classifier's false changes, missed contradictions,
stability and effects on uncommon lives still need evaluation. Five verbal levels
must not be presented as calibrated probabilities.

The disagreement-adjudication section remains a possible later offline acceptance
improvement. It is deferred, not an authorized current implementation task.

## Evidence that changes the design

| Primary source | Verified finding and boundary | Consequence for this pipeline |
| --- | --- | --- |
| [Are LLMs reliable code reviewers?](https://link.springer.com/article/10.1007/s10515-026-00638-5), Automated Software Engineering, 2026 | Across paired correct/buggy code tasks and five models, explanation/fix prompts often traded fewer false acceptances for more false rejections. Some verdicts contradicted their rationales. Its execution-based filter is specific to code; biographies lack an equivalent complete test oracle. | Do not assume adding more instructions to “fix only if necessary” solves overcorrection. Measure both error directions and check verdict/evidence consistency. |
| [Judging the Judges: A Systematic Study of Position Bias](https://aclanthology.org/2025.ijcnlp-long.18/), IJCNLP-AACL 2025 | The study evaluated 15 judges across more than 150,000 comparison instances; position bias varied by judge, task and candidate quality gap. | A single random candidate order spreads a bias but does not detect it for an individual decision. Compare both orders and save disagreement. |
| [Large Language Models are not Fair Evaluators](https://aclanthology.org/2024.acl-long.511/), ACL 2024 | Reordering candidate responses changed judgments; the authors tested calibration against manually annotated win/tie/lose comparisons. | Treat pairwise selection as another measured subsystem, not an unbiased replacement for the reviewer. |
| [When Can LLMs Actually Correct Their Own Mistakes?](https://aclanthology.org/2024.tacl-1.78/), TACL 2024 | The survey separates feedback sources and finds stronger evidence where feedback is reliable or models are trained for correction; it warns about evaluation designs that overstate prompted self-correction. | Separate generation from acceptance and distinguish externally checkable constraints from subjective prose judgment. Its conclusions concern the surveyed literature, not every later model. |
| [Large Language Models Can Self-Correct with Key Condition Verification](https://aclanthology.org/2024.emnlp-main.714/), EMNLP 2024 | PROCO reports improvements on reasoning tasks by testing a reconstructed key condition before correction, instead of only asking for criticism. | Positive results exist for specific verification designs. Reuse the principle of a separately checkable condition, not its arithmetic/question-answering performance numbers as biography evidence. |

These papers motivate an experiment. They do not establish an error rate for Gemma,
Sonnet, Swedish prose, or this component editor. “Action bias” here means an
observed tendency to make or recommend unwarranted changes, not a proven account
of model training or intent.

## Bounded design to test

1. **Always retain an immutable original.** Store the proposed revision separately.
   If it is identical, code chooses the original with no judge call. A changed
   output is a proposal, not an automatic improvement.
2. **Check actual invariants first.** Validate eleven fields/lists, stable person
   IDs and the relevant stage's immutable facts. Component editing has different
   authority from final prose refinement. A forbidden new child or deleted family
   history cannot be redeemed by a higher style score. A model's semantic concern
   remains a fallible judgment unless supported by a deterministic rule or exact
   record/text evidence.
3. **Separate proposal creation from comparison.** The comparator sees the shared
   facts, requested task/rubric and the two complete candidates, but not which is
   original, which was repaired, the producer's model, repair explanations, earlier
   numerical scores, or an instruction that one must be improved. Use fresh calls.
   The prior critique can motivate a proposal; it should not predetermine its win.
4. **Use both label orders.** Seed the initial random mapping for reproducibility,
   then reverse it. Map both verdicts back to content hashes. Permit substantive
   equality and uncertainty, as well as preference. Do not describe labels as
   “before/after”, “corrected”, or “accepted”.
5. **Code makes the conservative choice.** A proposed policy is to replace only
   when both orders identify the same content as a material improvement, with
   evidence and no unresolved hard regression. Equality, disagreement, insufficient
   evidence, invalid output or model-call failure retains the original. Record the
   reason. A retained original may still be defective; retention is not acceptance.
6. **Do not iterate toward comparator satisfaction.** Run the bounded comparison
   once for a particular pair. A further candidate belongs to a new declared
   experiment. Save both texts, full verdicts, label mapping, hashes and decisions.

The two orderings are correlated judgments from a model, not two independent
experts or a calibrated confidence interval. Unanimity can still preserve shared
biases, prefer length, miss factual errors or reject an unusual life. If either
ordering demands universal adversity, activity, ambition, or conflict, that is a
reviewer defect; it is not a new requirement on the biography.

Do not apply a hard “no regression on any subjective score” rule mechanically:
the same quality can receive different scores in repeated calls, and a valid
revision can trade redundant detail for better continuity. Use precise facts for
hard controls and a declared, testable comparison rule for subjective tradeoffs.

## Regression panel and measurements

Freeze examples and expected dispositions before measuring the gate. Include:

- Identical originals/revisions: deterministic preservation; no inference required.
- Competent portraits with harmless paraphrases: no presumed improvement from
  changing wording, length or order alone.
- Valid unusual lives and authorized ordinary fiction, including cycling, a quiet
  uneventful routine and a religious holiday without inferred belief.
- False reviewer accusations with exact counterevidence: a family/history detail
  already present in the life record, or a literal “no new error” claim accidentally
  placed in `new_major_attributes`.
- Planted real contradictions, added major traits, removed important relationships,
  generic praise and missing fields, paired with a repair that actually resolves
  them. Hard-defect and style-defect labels must be reported separately.
- Tradeoffs: a fluent revision that deletes relational substance; a longer activity
  inventory versus a shorter but connected account; a factual repair that also
  introduces an unrelated error. Include both candidate orders.

Report counts and denominators for unwarranted changes, missed beneficial repairs,
new regressions, ties, uncertain decisions, order disagreement and call failures.
Also report unconditional keep-original, unconditional take-revision and the prior
review/repair procedure on the **same** pairs. A retain-all gate can minimize false
changes while missing every useful repair; it must not pass on preservation alone.
Keep challenge cases separate from a representative fresh sample. Small challenge
results validate mechanisms and reveal failures, not Swedish population rates.

Do not train the gate on this panel and then label the same results fresh
evaluation. Model/rubric changes require new held-out checks. Objective planted
defects can support automated regression labels. Subjective quality labels remain
documented judgments; record disagreements instead of inventing a human consensus.

## Adjudication without erasing the raw review

Current production export requires the model review itself to pass. That is too
strong if a demonstrated false accusation is preserved in the raw verdict. A
future path should accept a hash-bound disposition record that names the exact
review target, original verdict, quoted prose, linked life-detail IDs and the
specific decision rule/evidence. Allowed outcomes are supported, refuted or
unresolved. Persist the model verdict; do not rewrite its score into a pass.

A refuted accusation is not the same as a globally accepted portrait. Acceptance
must still resolve genuine defects and pass the independently defined richness,
distribution and schema requirements. An unresolved semantic dispute cannot be
hidden by an unsupported adjudicator assertion. This is an evidence workflow, not
a new mandatory human-approval checkpoint.

## Connection to cohort selection and richer writing

`rich_selection.py` separates statistical feasibility from its declared engineering
utility. Its default positive utility for an editor proposal is **not** an
independent proof that editing was useful. Test a comparison-derived preference
later; do not claim the present cohort selector resolves action bias. Any such
extension must retain both candidates and keep model preference distinct from
source probabilities.

For the next writing experiment, first choose a few connected relationships or
recurring activities from a shared life, then develop their circumstances, history
and practical consequences. Keep all eleven fields, but let many sampled
measurements remain unmentioned. Measuring annual participation does not require
inventing a weekly routine or a new interest. Narrative focus is separate from
trait sampling and must not alter the underlying sampled facts.

Compare this with the current questionnaire-to-detail approach on the same people.
Inspect whether relationships gain depth and whether distinct fields add new
substance without repeating sentences. Do not require a fixed thread count,
conflict, trauma, friction, eccentricity, or personality arc. An uneventful but
specific and connected life is a successful possible outcome.
