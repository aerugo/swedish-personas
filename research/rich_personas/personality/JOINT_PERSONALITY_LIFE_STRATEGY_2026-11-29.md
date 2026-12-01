# Personality and life circumstances: joint sampling strategy

Status: operational sampling sequence, fixed-history persistence and opt-in edit/reconditioning integration updated with PoR v1.77, 2026-11-29;
joint-model contract and numerical/writing checkpoints through v1.64 retained. Swedish occupation/domain fits and
opt-in occupation/history conditioning are implemented; production acceptance
and a general multi-outcome sampler remain open. This specification supersedes treating personality as an isolated
age/sex draw followed only by a prose sketch. It retains the full eleven-field,
rich Swedish portrait objective. Statistical realism and writing quality have
separate acceptance gates.

**Current user-directed delivery complete:** the [twenty fresh people and report](../methods/CURRENT30_FRESH20_RESULTS_2026-11-29.md)
close this experimental workstream. All sampled components and ten applicable
aspects are retained; two mechanical reference/chronology fixes complete export.
This supersedes pending new experiments, not the joint-model requirements below.
The small optional-fiction library stays inactive. No correlations, marginal
targets, ten-aspect bridge or writing prompt are changed for this delivery.

## Intended behaviour

Personality changes probabilities. It does not assign an occupation, a criminal
history, a hobby or a moral character. People within every supported occupation
and history group must retain broad personality variation. Uncommon combinations
emerge through sampling, without a designated exception quota.

Let X denote the established demographic/educational foundation, O occupation,
H a precisely defined history or other component, D the five domains and A the
ten BFAS aspects. The target is a joint distribution q(D, A, O, H | X). Choosing
a computational sampling order does not establish causal direction. Two orders
are equivalent only when they are conditionals of the **same fitted joint**;
separately invented forward and reverse regressions need not agree.

## Operational sequence and review checklist

The attached proposal supplies the intended mechanism; its illustrative rates
are not empirical inputs. Its description of the age/sex-only baseline has been
superseded by the opt-in occupation and history implementations recorded below.
The sequence for the next release candidate is:

1. **Freeze the population model.** Select relationship versions, eligible
   populations, calibration targets and a parameter/transport scenario. Keep
   uncertainty about coefficients at population-scenario level; do not give
   every person a different theory of the relationship.
2. **Draw the established foundation.** Retain demographic, education,
   household and occupation sampling. Mark which histories and other outcomes
   have already been assigned, with their exact definitions and time windows.
3. **Sample the linked block.** Draw five domains conditional on those fixed
   inputs using the calibrated joint model. For an unassigned linked outcome,
   draw from its conditional probability. Preserve the residual variation and
   retain precise internal scores for subsequent conditioning.
4. **Draw all ten aspects.** Use the existing hierarchical bridge and its
   explicit assumptions. Domain-level outcome evidence changes domains; it
   does not supply ten separately estimated effects. An aspect-specific link
   requires its own evidence and a revised joint model.
5. **Check consistency and apply the existing plausibility policy.** Keep
   the short-response classifier and its lowest-score-only intervention rule. If an
   edit changes a conditioning fact, the edit/recondition transaction must
   rebuild the affected block and log the consequences. The [research interface](RECONDITION_TRANSACTION_RESULTS_2026-11-29.md)
   passes 103 constructed cases. An explicit development generation/export
   option now passes 52 focused tests and two live keep-path portraits; actual
   model-triggered edit behaviour and population drift remain unvalidated.
6. **Select and write a life.** Keep stochastic inclusion: uncommon sampled
   characteristics generally appear somewhere; common details vary. Give the
   writer the person and personality context, with room for ordinary fiction.
   A probability relationship does not mandate a psychological explanation,
   a negative trait sentence, or a backstory for every unusual combination.
7. **Check the population and the portraits.** Read all eleven fields for
   richness, natural Swedish, continuity and variety. Separately compare
   sampled, edited and narrated records for lost or exaggerated associations.

The sampler's behaviour depends on what is already known:

| Situation | Required behaviour | Implementation boundary |
| --- | --- | --- |
| Occupation already assigned | Keep the job; draw a varied personality conditional on its supported coarse group and other fitted covariates | Opt-in 0.28 exists; broader acceptance remains open |
| Defined history already assigned | Keep that history; draw personality conditional on it and the established foundation | Opt-in 0.29 exists under explicit imported assumptions |
| Linked outcome not assigned | Compute its conditional probability and make a random draw; never use the largest probability as the outcome | Forward research history interface exists; automatic forward routing remains open |
| Relationship unsupported or case outside source scope | Retain the documented baseline; record absent linkage or a separately declared model-prior scenario | Missing evidence does not establish empirical independence |
| A linked fact is changed by model judgment | Retain before/after values and model-edit origin; rebuild affected conditionals and measure population drift | Explicit development generation/export option passes 52 tests and two live keep-path portraits. Actual model-triggered edit policy and population drift remain unvalidated |

Before connecting another outcome, record its parents, adjustment set and any
conditional-independence assumptions. Check whether the same information was
already used by another component. Pairwise source correlations cannot simply
be stacked: the resulting joint must be valid and preserve supported existing
relationships, subset constraints and the distribution of concurrent events.
Hard exclusions require actual logical or eligibility constraints. Unusual
eligible combinations keep nonzero probability; no fixed percentage of
exceptions, forced hardships or rejection because someone looks atypical.

At each J1–J6 review, record the following independently:

- **Evidence:** precise outcome/instrument/time scope; Swedish estimate,
  transported estimate or model assumption; effect uncertainty and adjustments.
- **Numeric fit:** marginal and supported joint targets, conditional rates,
  within-group spread, tails and induced outcome/outcome associations, compared
  with no-added-link and weaker-link scenarios. Set tolerances before running.
- **Downstream survival:** changes after editing and writing, distinguishing
  selection from realization. An omitted detail is missing narrative information,
  not evidence that the person lacks it; compare population frequencies using
  the structured records, not raw counts of mentions in biographies.
- **Portrait quality:** complete people, varied actions and relationships, and
  natural Swedish against the accepted style references. Numeric success and
  a few attractive examples do not close this requirement.

Codex owns implementation and the evidence trail; Hugi judges portrait quality.
The [fixed-history persistence delivery](JOINT_STATE_PERSISTENCE_RESULTS_2026-11-29.md)
now provides automatic opt-in recipe/export persistence, exact reconstruction
and explicit fallbacks. It passes 79 focused tests and four exact-response
generation/export replays, with all eleven fields preserved. Close outstanding
sensitivity and downstream checks before adding a second outcome. Retain
completed numeric evidence. The readable-dossier and subsequent worked-example
comparisons are complete without literary advancement. [J3's weaker-bridge
sensitivity](ASPECT_BRIDGE_SENSITIVITY_RESULTS_2026-11-29.md) now completes all
sixteen conditions on 19,345 saved people, with 1,024 exact baseline comparisons.
Individual aspect scores change materially even while margins remain similar;
no new bridge strength is selected. J5's [request audit](../methods/PREFERRED_REQUEST_AUDIT_2026-11-29.md)
finds the same preferred writer across positive and weak results. Return to a
fresh integrated development cohort. The [instrument-specific age disclosure](ASPECT_AGE_SCOPE_RESULTS_2026-11-29.md)
is now implemented and passes 47 focused tests. PIAAC covers age 17; the imported
BFAS covariance's adult scope remains a separate, explicit extrapolation
assumption. All twelve prepared people and scores are preserved. The [completed
integrated run](../methods/INTEGRATED_REFRESH_RESULTS_2026-11-29.md) yields eleven
whole portraits and one repair-budget failure; all 121 finished fields and 22
lists have been read. Its whole-cohort export rejects the missing result. The
[bounded recovery](../methods/BASE_REFERENCE_RECOVERY_RESULTS_2026-11-29.md) now
completes and exports those same twelve people with 132 fields, 24 lists and six
work profiles. Two exact reference repairs and one conditional canonical writer
input resolve the recorded capacity failures. Eleven portraits remain exact;
55 responses are replayed and one new writer response is read. All sampled facts
and aspect scores remain unchanged; the original failed runs are preserved.
This closes the particular recovery, not empirical or literary acceptance.
The [four-person trace](../methods/INTEGRATED_ERROR_TRACE_2026-11-29.md) now separates
those first-introduction stages. Seven relevant notes reach the writer intact;
faithful input alone does not preserve their interactions. The subsequent
[timeline-view comparison](../methods/TIMELINE_VIEW_RESULTS_2026-11-29.md) completes
six outputs without demonstrated benefit and stays inactive. Next examine
narrative emphasis and realization. Do not increase effects to force literary
variety. Occurrence, narrative inclusion and prominence remain separate checks.

The [selected-reference audit/comparison](../methods/PRIORITY_REFERENCE_RESULTS_2026-11-29.md)
now completes that check: twelve exact input reconstructions, five tests and six
fresh writer outputs. Appending already selected life references produces one
clear relative gain, one mixed pair and one kinship regression. The view remains
inactive. All demographic, occupation, history and ten-aspect values are exact;
the result neither validates nor invalidates their statistical associations.
Some useful unselected interactions return, underscoring that a coverage count
cannot establish faithful, rich characterization. Retain the two acceptance
gates: numerical joint realism and complete-portrait quality.

The [edit/reconditioning prototype](RECONDITION_TRANSACTION_RESULTS_2026-11-29.md)
now verifies explicit linked-history changes, reconstructs domains/aspects and
returns downstream invalidations without changing production defaults. Forty-six
no-action cases remain exact; 46 parent flips and eleven subset-only changes
also reconstruct. The deliberately extreme edit scenario changes prevalence
from 23.9% to 76.1%, so consistency must not be reported as population calibration.
Actual classifier/edit receipts, generator/export handling and policy drift
remain the next integration gate. No biography quality claim follows.

## Decision of record: statistical influence without prescribed biographies

The attached proposal is incorporated as a design input. Its example percentages
are illustrative, not source statistics. The implementation target is a sparse,
calibrated joint model with a random draw for each person. The LLM receives the
resulting person and can elaborate their life; it does not implement association
strength by interpreting instructions such as “people with this trait tend to
commit crime”. This adds numerical sampling, not another routine inference call.

The first supported route is **existing occupation → conditional five-domain
draw → ten-aspect draw**. The arrow means sampling order. It does not claim that
the job caused the personality. Retain the random residual rather than writing
the occupation's mean personality into every record. Where a history has already
been sampled, preserve it and condition the personality draw on that history
only after a compatible joint model is available. Do not sample personality from
the job, adjust it again for history, and then redraw the job to fit the result.

For future components, the runtime contract is:

1. Choose one frozen population model and uncertainty scenario, then sample the
   demographic, household and occupational foundation. Retain its evidence IDs.
2. Sample the supported joint block once, conditioning on already fixed facts.
   New outcomes use conditional probabilities; already assigned outcomes remain
   fixed. Unlinked components retain their existing documented sampling policy.
3. Sample all ten aspects beneath the domains. Use aspect-specific outcome
   coefficients only where aspect-level evidence exists. Residual aspect
   variation remains even when a domain is strongly associated with an outcome.
4. Apply the existing consistency checks and lowest-score-only plausibility
   editor. Record every changed value and its reason. Model judgment is still
   allowed; assess its aggregate effect before accepting the recipe.
5. Build the life material, select details with varied inclusion, and write all
   eleven fields. A statistical relationship need not appear as an explanation
   in the text. An uncommon combination can be stated without apology, an
   invented cause, or a claim that it is representative.

Before adding a second outcome, explicitly record which conditional independence
assumptions the model makes. Several outcomes sharing personality can become
associated with each other even if no direct link was fitted. Audit these induced
relationships and the distribution of the number of concurrent circumstances;
otherwise individually modest links could still produce implausibly uniform or
overburdened lives. Prefer a jointly measured multivariable model where available
over multiplying effects from unrelated papers.

Calibration must preserve the supported marginal totals **and existing supported
joint constraints**, with tolerances based on source uncertainty and simulation
error. Matching only overall crime prevalence or only trait means is insufficient.
Check conditional rates, covariance, quantiles, tails and within-group spread.
If the targets cannot coexist within their uncertainty, document the conflict
and revise or leave the candidate link inactive. Do not silently weaken a better
supported population target or inflate an association to make prose differences
more obvious. Rare eligible combinations emerge from the distribution; they get
neither a fixed exception quota nor automatic deletion by the editor.

### Delivery order and acceptance evidence

Codex owns these deliverables; Hugi remains the judge of portrait quality. The
order is dependency-based, with no invented calendar commitments.

| Deliverable | Dependency | Evidence required before advancing |
| --- | --- | --- |
| J1–J2: confirm the occupation/domain link's scope and usefulness | Existing PIAAC fit, mappings and actual-generator calibration | Fresh or explicitly development-only validation; no-link and weaker-link comparisons; source/target scope, uncertainty and fallback receipts. Current implementation is opt-in and shows no average predictive gain. |
| J3: retain coherent ten-aspect variation | Accepted domain model or the documented baseline | Domain moments plus aspect covariance, quantiles and tails; sensitivity to the imported instrument bridge; ordinary individual variation within each occupation. |
| J4: specify one compatible history link | Exact outcome/time definition and extracted association evidence | Numeric effect and uncertainty, or an explicit evidence gap; Swedish prevalence calibration; compatibility with existing history/subset constraints. A gap is a valid research finding, not an implemented relationship. |
| J5: test complete portraits and downstream drift | Frozen sampler and writer, paired development inputs | Check sampled record → edited record → life material → prose for both retention and interpretation. Read all eleven fields against the preferred examples; report literary quality separately from statistical fit. |
| J6: decide whether to promote the recipe | Satisfactory numeric and portrait development evidence | Predeclared fresh evaluation, population checks and logged cost; no production promotion based only on a schema pass or a few attractive examples. |

For each candidate link, the promotion record must identify the source/effect
version, applicable population, fixed and newly sampled variables, random seed,
parameter scenario, calibration targets, fallback behavior and unresolved
assumptions. Existing receipts cover parts of this for occupation; the general
multi-outcome mechanism and post-editor/prose distribution acceptance remain
work to do. This plan does not claim they have been implemented.

## Next implementation contract: one model, two sampling routes

The attached proposal's prevalence examples are explanatory only. Its statement
that the code conditions personality only on age and sex describes the earlier
baseline; opt-in recipes 0.28 and 0.29 now also condition on occupation and one
defined history. The next work extends and validates these mechanisms rather
than restarting them or treating their existence as acceptance.

**Keep the established foundation first.** Let `q0(D | X,O)` be the calibrated
five-domain model for demographics/education `X` and occupation `O`. For one
binary history `H`, define a probability `p(D,X,O)` and calibrate it so that
`E_q0[p(D,X,O)] = pi(X,O)`, the applicable target history rate. Then:

```text
q(D,H | X,O) = q0(D | X,O) × p(D,X,O)^H × (1-p(D,X,O))^(1-H)

H not yet assigned: draw D from q0; draw U uniformly on [0,1);
                    set H = 1 only when U < p(D,X,O).

H already assigned: retain H; draw D from this joint conditional on H.

Both routes: draw the ten aspects A from the documented q(A | D).
```

This is a design identity, not a new fitted Swedish coefficient. Its reverse
route is what the history prototype implements. Integrating over `H` recovers
`q0`; integrating over `D` recovers `pi`. Thus conditioning on a history does
not imply that history caused the person's temperament. Current-trait/historical-
event evidence also does not reconstruct personality at the time of an offence.
Here `q(A | D)` deliberately assumes no additional aspect/history link after
conditioning on domains. If aspect-level evidence later supports such a link,
include it in the joint model; do not silently reuse that independence assumption.

For a new profession, use the occupational conditional of the **same joint**,
restricted to genuinely eligible jobs and calibrated to the existing employment,
education and occupation targets. Draw a category from its probability vector.
Do not choose the largest probability or multiply detailed SSYK job weights by
unsupported personality factors. The present Swedish source supports coarse
groups, so finer choices retain their established conditional distribution until
finer association evidence exists. This forward job route is proposed, not
implemented or required to replace the working foundation-first route.

**Make chance substantive.** Retain the fitted residual covariance and individual
outcome draws. Use separate reproducible streams for parameters, domains,
aspects, outcomes and narrative selection. Parameter uncertainty is drawn once
per population scenario; individual randomness is drawn per person. Report
within-group distributions and overlap, not only different group means. Do not
add arbitrary noise, invent an exception percentage or force every small prose
sample to contain an unlikely case.

**Extend by compatible blocks.** Before adding a second linked outcome, specify
`q(H1,H2,... | D,X,O)` and its supported marginal/joint targets. Integrating over
personality must recover those targets, including parent/subset and eligibility
constraints. Independent outcome draws conditional on personality are an
explicit assumption: they can create outcome/outcome associations after
personality is averaged out. Sequential conditional draws are valid when they
come from this same model. Independent post-hoc adjustments are not a substitute.
If evidence cannot identify the joint, compare declared weaker/no-added-link
scenarios and retain uncertainty; do not present a model choice as measured data.

**Keep model judgment compatible with the draw.** The existing score-1-only
classifier remains. Recipes 0.29/0.30 retain their existing history locks unless
the explicit development option `--recondition-history` is enabled alongside
persisted joint state. That [tested integration](RECONDITION_INTEGRATION_RESULTS_2026-11-29.md)
retains the original state, logs a permitted change as model judgment, rebuilds
the affected joint block and prevents stale downstream reuse. Export verifies
the actual classifier/editor receipts and revised state. Fifty-two tests pass;
both live cases receive score 5 and remain unchanged, so live model-triggered
edits and their population drift remain unvalidated. Resampling dependants restores
model consistency; it does not prove that the editor's new population is correct.
An unusual but credible combination requires neither an edit nor a compensating
backstory. No additional critic or routine biography comparison call is added.

### Next work against J1–J6

Codex owns implementation and evidence collection; Hugi judges portrait quality.
Freeze each experiment's scope, tolerances and stopping rule before execution.

| Existing workstream | Next deliverable | Completion evidence / dependency |
| --- | --- | --- |
| J1–J2: occupation and relationship evidence | Reconcile source, calibration and activation status; compare no-link/weaker/reference occupation scenarios under the actual generator | Preserve supported job/education totals, latent and rounded trait distributions, uncertainty and fallback coverage. Source contrasts and held-out predictive performance remain separate findings. No effect amplification to improve prose |
| J3: ten aspects | Weaker scalar-link sensitivity and instrument-specific age disclosure complete; empirical bridge transport remains open | Sixteen conditions on 19,345 saved people preserve domains/history and all ten aspects; 1,024 exact baseline comparisons and 47 focused age-scope tests. Individual score sensitivity is visible. No strength selected; Swedish aspect norms and age transport remain unvalidated |
| J4: general conditional interface | [Two-order numerical audit](HISTORY_ROUTE_RESULTS_2026-11-29.md), [joint-state replay](JOINT_STATE_RESULTS_2026-11-29.md) and [opt-in fixed-history persistence](JOINT_STATE_PERSISTENCE_RESULTS_2026-11-29.md) pass. Forward routing and additional outcomes remain extensions | 4,096 archived comparisons, 79 focused persistence/state/export tests and four exact-response generation/export replays. Fixed-history state survives the delivered archive; code/runtime mismatches fail explicitly. Before another outcome, audit induced associations and concentration of concurrent circumstances; impossible constraints fail visibly |
| J4–J5: edits of linked anchors | Research transaction and explicit development generation/export option complete; next inspect actual policy coverage and drift without forcing model edits | Seven prototype tests, 103 constructed transactions and 52 integration/regression tests. Two complete live keep-path portraits export with original facts and all ten aspects exact; both classifiers return 5. The actual model-triggered edit path, policy prevalence/association drift and literary acceptance remain open |
| J5: survival into biographies | Priority-signal audit complete; explicit selected references tested but not advanced. Next candidate needs a new evidenced mechanism and bounded discriminating test | Compare sampled → edited → selected → life material → all eleven final fields. The six-output comparison has one clear relative gain, one mixed pair and one kinship regression. Include useful unselected interactions in the reading; neither a mention count nor absence from prose defines the person. Full richness and faithful realization remain open |
| J6: promotion | Freeze the candidate and evaluate a fresh population sample plus a separately labelled challenge panel | Numeric and complete-portrait acceptance both required. Fix any numeric tolerances from source uncertainty and simulation error in advance; rare cells may require larger simulations, not forced exceptions in biographies |

Keep the no-added-link baseline as a real candidate when an effect is too weak
or uncertain to justify deployment. Existing structured audits can supply the
baseline; they do not need to be rerun merely because this plan is revised.
New inference is justified by a specific unresolved portrait question, with
cost and failures recorded. Statistical realism need not produce a noticeable
literary difference in every individual; writing improvement is assessed on the
complete recipe, independently of the relationship's numeric validity.

### Narrative checkpoint: occurrence, inclusion and weight

Treat three decisions separately. The joint population model controls whether
a characteristic occurs. Narrative selection controls whether the writer is
asked to include it, generally favouring uncommon sampled characteristics while
varying common details. Narrative weight concerns how much of the portrait the
characteristic explains or occupies; selection does not authorize an invented
causal story. This third dimension needs complete-portrait reading, not an
arbitrary dominance quota or a stronger statistical coefficient.

The [three-pair inclusion/framing comparison](../methods/INCLUSION_FRAMING_RESULTS_2026-11-29.md)
preserves all facts, ten aspects, life-note texts and selection decisions while
removing extra editorial labels and compulsory background openings. All six
fresh responses finish, but none of the candidates clearly improves the whole
portrait. The projection remains inactive. This is negative evidence about one
writing mechanism; it neither validates nor invalidates the fitted relationships.
The subsequent [two-order audit](HISTORY_ROUTE_RESULTS_2026-11-29.md) now passes
its declared numerical screens on 19,345 eligible cases. Its forward function is
research-only. Preserve unrounded joint values or exact reconstruction before
new linked draws; substituting clipped public scores changes a probability by
up to 2.637 percentage points in the tested cohort. The implemented state
contract is described below; fixed-history persistence is now integrated with
explicit code/runtime checks, while forward routing remains separate.
Additional outcome dependencies and empirical
transport acceptance remain open, independently of the writing result.

The [two-stage final-writing comparison](../methods/STAGED_FINAL_WRITER_RESULTS_2026-11-29.md)
subsequently completes six portraits with unchanged sampled facts, selections,
life notes and ten aspects. It produces no clear whole-portrait gains across
three pairs, at 1.982 times the tokens. Keep the candidate inactive. Do not
amplify the joint model's associations to compensate for weak narrative use of
personality. The subsequent [state/reconstruction delivery](JOINT_STATE_RESULTS_2026-11-29.md)
completes J4's research contract: exact unrounded values, models, source frames,
ten aspects, fixed/new outcomes and independent RNG scopes survive serialization.
All 4,096 archived comparisons pass under the original runtime; cross-runtime
calibration drift is retained as a visible failure. [Opt-in fixed-history
persistence](JOINT_STATE_PERSISTENCE_RESULTS_2026-11-29.md) now passes the real
generation/export path; forward production routing remains open. J5's subsequent
source-meaning and writer-contract audit passes coverage, but its six-output
comparison does not improve complete portraits. Neither more words nor
numerical calibration establishes rich prose.

The later [explicit-fiction-permission comparison](../methods/FICTION_SCOPE_RESULTS_2026-11-29.md)
retains every statistical row, life note, selection and aspect score while
clarifying the writer's ability to invent ordinary detail. All six responses
finish, but no candidate clearly improves the complete portrait. This additional
instruction is not advanced. The writing result gives no reason to alter
association strengths or impose unusual combinations. The later
[readable-dossier comparison](../methods/READABLE_DOSSIER_RESULTS_2026-11-29.md)
retains all 366 source rows, 69 life notes, 64 selected priorities and ten
aspects, but yields zero clear whole-portrait gains across three fresh pairs.
Its lower token cost and greater length do not justify adoption. J5 now traces
source-to-note distortions and the difference between generic judgments and
usable relationship/action material. No stronger occupation/history effect,
exception quota or compulsory adversity follows from this negative writing
result. The [subsequent source-to-note trace](../methods/LIFE_MATERIAL_TRACE_2026-11-29.md)
locates inherited scope errors and compares ordinary authored elaboration. The
[life-stage reasoning experiment](../methods/LIFE_REASONING_RESULTS_2026-11-29.md)
then completes twelve new responses with unchanged facts/aspects, but no clear
whole-portrait gains. It remains inactive. In particular, a statistically
possible unusual combination need not acquire a fictional causal explanation
to justify its existence. Ordinary motives may still be fictional choices;
they are not newly estimated associations. The subsequent [source-to-material
example test](../methods/MATERIAL_EXAMPLES_RESULTS_2026-11-29.md) completes twelve
fresh responses, six portraits and 180 notes with all facts/aspects unchanged.
It finds no clear whole-portrait gain; the example block remains inactive.
Names and distinctive passages are not visibly transferred, but the desired
ordinary interactions also do not consistently emerge or survive. Reuse the
saved requests to diagnose that failure before another prompt experiment.
The joint-state contract remains separate completed research work; broader
statistical transport, empirical aspect-bridge validity and fresh literary acceptance
remain open.

## 1. A catalogue of relationships alongside the component catalogue

Every candidate association gets a versioned record with:

- Exact variables, component IDs, instrument/version, score scale, outcome
  definition, reference period and event/measurement timing.
- Country, sample frame, ages, year, sample size, effective sample size,
  weighting, missingness and selection limitations.
- Effect type and value: correlation, conditional mean/covariance, regression
  coefficient, odds/risk ratio or transition/hazard estimate; standard error or
  interval and joint coefficient covariance when available.
- Adjustment set and model specification, including whether other personality
  domains, education, employment or prior events were controlled. Marginal and
  adjusted associations remain distinct.
- Source/table/page, extraction and derivation, code/data hashes, and whether
  the estimate is Swedish, transported or an explicit modeling assumption.
- Target population, transport/shrinkage policy, calibration targets and
  activation status: discovered, extracted, fitted, validated, active, or gap.
- Overlap with other effects, incompatible definitions, dependencies on other
  modules, and sensitivity scenarios. A paper mentioning a relationship is
  insufficient to populate a numerical coefficient.

The graph should be sparse where evidence is sparse. No attached text, LLM
intuition or plausible direction becomes an empirical effect size. The LLM can
help identify research and develop fictional behaviour; model-prior assumptions
can also be tested explicitly when evidence is incomplete. Missing evidence is
neither proof of independence nor permission to hide an invented correlation.

## 2. First implementation: condition personality on the established occupation

Keep SCB-backed demographic and occupational assignments. Fit a survey-weighted,
regularized multivariate distribution of D conditional on available demographic,
education, activity and occupation information. Sample its full residual
variation; do not assign a group mean or rank each person into the best-fitting
occupation. Pool sparse groups toward broader groups and carry uncertainty.

The Swedish PIAAC public file already used by the project has 3,710 records and
3,338 with the current complete personality/age/sex/weight criteria. The
[reproducible availability audit](piaac_relationship_input_audit_2026-11-29.json)
finds only missing/suppression codes in `ISCO08_C`, `ISCO08_L`, `ISCO1C`,
`ISCO2C`, `ISCO1L` and `ISCO2L`. Do not promise ten major occupation groups or
428 detailed occupation/personality profiles from this file.

`ISCOSKIL4` contains four populated codes: among the 3,338 eligible records,
counts are 1,805 / 795 / 363 / 113, with 262 missing. These are unweighted
availability counts. OECD defines this variable as **current or last job**;
its routing must be reconciled with current activity before it is used as a
current occupation. The official codebook now verifies `C2_D05=1` as employed,
`D2_Q04=1` as employee and the six populated `EDCAT6_TC1` education categories.
`C2_D06` is entirely missing. The [first fitted model](OCCUPATION_FIT_RESULTS_2026-11-29.md)
restricts to current employees with complete covariates (n=2,204). Its uncertainty
uses all 80 Fay BRR replicate weights, with Sweden's .3 coefficient, rather than
ordinary independent-row standard errors. Official SSYK mappings and a coarser
shared SUN/ISCED97 education grouping are now verified; ambiguous occupation
weights and source-to-target transport remain unresolved.
[OECD analysis manual](https://www.oecd.org/content/dam/oecd/en/publications/reports/2025/03/survey-of-adult-skills-2023-data-analysis-manual_07d531f6/25a87a9d-en.pdf)

This is a practical coarse starting point. Finer Swedish occupation associations
need another usable source or access route. OECD's published three-digit
occupation comparison pools countries; it is not a Swedish coefficient table.
Its cross-sectional analyses also cannot resolve the direction of the
personality/employment relationship. [OECD analysis](https://www.oecd.org/en/publications/skills-that-matter-for-success-and-well-being-in-adulthood_6e318286-en/full-report/how-are-social-and-emotional-skills-rewarded-in-work-and-life_11809f19.html)

The first fit has small conditional group shifts relative to residual spread,
and adding occupation worsens average five-domain held-out MSE by 0.279%.
That is not proof of zero association, but it supplies no overall predictive
gain. Keep the fit outside production while assessing stability, calibration and usefulness;
do not select a more favorable split or strengthen coefficients to manufacture
visible character differences. Include no-link and stronger-shrinkage scenarios.

Calibrate the fitted conditional model against the target occupation mix and
Swedish trait moments. SCB and PIAAC frames differ; preserving job counts alone
does not preserve the trait distribution. If their targets cannot be reconciled
within uncertainty, report the discrepancy and change the model or scope.

The [common-education experiment](JOINT_SAMPLER_RESULTS_2026-11-29.md) is now
implemented separately from the first fit. It merges SCB 1–4 / 5 / 6–7 and
PIAAC 1–2 / 3–4 / 5–6 using the official keys. Its mapping-driven fit has no
average predictive benefit either; the reused partition is not fresh acceptance.
The numeric prototype centers education/occupation contrasts within an explicit
eligible-employee target mixture and subtracts their between-group covariance
from the existing trait covariance. This preserves the first two latent moments
under that mixture; incompatible residual covariance fails visibly. It preserves
the existing employee/all-adult marginal assumption rather than estimating an
employment-status contrast. Higher moments and rounded scores require separate
checks. Strength 0/.5/1 scenarios, a paired 100k numeric simulation, ten-aspect
propagation and shared parameter draws now have inspectable results. Calibration
to SCB2024 counts is not calibration to the actual 2025 generated cohort; the [generator-calibrated0.28 adapter and three-portrait reading](GENERATOR_JOINT_RESULTS_2026-11-29.md)
now exist, with no clear literary advance. Broader fresh evaluation remains open.

## 3. Extend the joint model one supported relationship at a time

For a binary component a possible model is:

`P(H=1 | X,D) = logistic(alpha(X) + beta · D)`

Fit or import `beta` with its uncertainty, then solve/calibrate the baseline so
the expected event rate over the target trait distribution matches the supported
rate in the appropriate population cell. An odds ratio is not a probability
multiplier. Multicategory choices can use calibrated multinomial probabilities.
Use supported history/transition models when the evidence actually measures
time to an event; current traits must not be presented as measured past traits.

An illustrative, **invented and non-executable** example assigns outcome rates
8%, 6%, 5%, 4%, 2% across five equally sized trait groups. The overall rate is
5%; most people in the 8% group do not have the outcome, and some in the 2%
group do. No one is assigned the most likely outcome deterministically. These
numbers are not estimates of Swedish criminal history and must not enter a
production source file.

For an already sampled history, condition personality/history assignments using
one compatible joint model. Do not repeatedly redraw a fact until it looks
typical, independently multiply published associations, or run circular
personality→job→personality adjustments. A marginally calibrated conditional
model or a probabilistic reweighting of a joint distribution are candidate
implementations. Validate implied relationships beyond the fitted pairs: sharing
personality can induce job/history associations that were never measured.

## 4. Crime is a separate measurement problem

Start by seeking one relationship matching an existing `lagföring` component,
its age window and population. Separate recorded lagföring, court conviction,
imprisonment, self-reported offending and undetected offending. Preserve the
fraud/benefit-fraud subset relation. A generic association with antisocial
behaviour cannot be attached to financial offending or used to invent offence
type, age or sentence. Sample selection among prisoners or offenders alone
cannot supply a whole-population base rate.

The [J4 evidence review](CRIME_RELATIONSHIP_RESEARCH_2026-11-29.md) now has six
verified numerical Danish HEXACO-60 source effects, with intervals, definitions,
source hashes and inspected analysis code. They come from **six separate**
background-adjusted models. Do not concatenate them into a jointly estimated
trait vector. The source's nontraffic convictions differ from Swedish cohort-age
lagföring history; HEXACO is not BFI-2-XS or BFAS. One declared transport scenario
is now available through opt-in recipe 0.29; no production crime link is active.

The Estonian lead has now been reviewed beyond its abstract: it uses ordinal
probit for judicial-history categories and NEO-FFI in schoolboys. Referenced
effect tables were absent from the accessible manuscript. Swedish psychological-
strength and prison-group studies have useful context but do not supply a direct
trait/outcome mapping. These are scoped findings, not a universal evidence gap.

Public Big Five/HEXACO meta-analysis data make an instrument-bridge experiment
concrete. Conscientiousness has paired full-BFI-2/HEXACO-60 observations, but the
audited file has no exact BFI-2-XS label. First specify the measurement and outcome
transport separately; then freeze a research-only no-link/weaker/reference
sensitivity design. Preserve Swedish targets and the existing occupation/domain
joint, rather than copying Danish prevalence or multiplying published odds
ratios. The [J4a–J4d delivery sequence](CRIME_RELATIONSHIP_RESEARCH_2026-11-29.md#revised-j4-delivery-sequence)
records the evidence needed to advance. Crime research can proceed while the
occupational and writing work continue.

## 5. Ten aspects, uncertainty and ordinary outliers

Retain all ten BFAS aspects: Enthusiasm/Assertiveness,
Compassion/Politeness, Industriousness/Orderliness, Withdrawal/Volatility,
Openness/Intellect. Where evidence measures only a broad domain, fit only that
domain's relationship. Sample aspects conditionally afterward, preserving
within-domain differences. Do not assign separate orderliness or volatility
effects from a conscientiousness or neuroticism coefficient.

The experimental 0.27 sampler transports Swiss aspect covariance under an
assumed standardized domain mapping to Swedish PIAAC. It is not a Swedish
ten-aspect measurement. Audit induced aspect means, covariance, clipping and
tails after any new domain model; importing conditional residuals does not
guarantee that the final covariance equals the original Swiss table. Include a
weaker cross-instrument-link scenario because exact domain equivalence is an
assumption. Aspect/outcome associations induced indirectly by this bridge must
be marked as such.

Individual randomness and evidence uncertainty are different. Sample a
person's residuals/outcomes within a model; vary uncertain coefficients and
transport assumptions across population simulations, saving the draw and seed.
Do not redraw a new population-level effect independently for every person.
Weak estimates should be regularized and compared with a no-added-association
baseline. Preserve positive support for unusual eligible combinations; an empty
survey cell is not proof of impossibility. Hard zeroes require actual eligibility
or logical constraints, not dislike of an unusual personality/occupation pairing.

## 6. Generation and validation

The revised sequence is:

1. Sample the Swedish demographic/household/education/activity foundation and
   occupation using their established source definitions.
2. Sample five-domain personality and supported components from a calibrated
   joint/conditional model; record source, parameter version, conditional
   probabilities or densities, uncertainty scenario and random seed.
3. Draw ten aspects conditional on domains, with bridge assumptions recorded.
4. Apply chronology/eligibility checks and the existing short plausibility
   classifier. Only its lowest score invokes the recorded editor. A surprising
   personality/outcome pairing is not itself an editing instruction; the model
   may still judge a genuinely incoherent or severely implausible whole record.
5. Build a rich life, select material variably, and write all eleven Swedish
   fields. A scores-only sketch remains an experimental option to be judged by
   whole portraits. No extra causal-explanation stage or routine rewrite loop.
6. Audit sampling, editing, life material and prose separately. The writer can
   show how an introverted salesperson acts with customers without explaining
   away the job. A conviction need not colour every relationship or interest.

The pilot must retain its independence baseline and all failures. Before fitting,
freeze training/validation splits, uncertainty treatment, acceptable deviations
and development/challenge selections. Assess:

- Population totals, eligibility and parent/subset consistency; five-domain
  marginal moments/covariance and the ten-aspect induced distribution.
- Conditional relationships, predictive calibration and uncertainty; avoid
  treating in-sample fit or successful reproduction of assumed targets as
  evidence that the assumptions are true.
- Within-group variation and probability tails; expected versus observed rare
  combinations across simulations, without demanding one in every small sample.
- Before/after editor and narrative distributions, unusual-case survival and
  whether prose exaggerates personality effects or erases consequential facts.
- Complete portraits against the preferred Gemma v1 and Fredrik references:
  idiomatic Swedish, richness, actions/relationships, variation, continuity and
  no recurring trait labels or causal morality tales.

## Execution record and next deliverables

| Step | Deliverable | Present evidence / exit condition |
| --- | --- | --- |
| J1 | Versioned relationship register and PIAAC availability/routing audit | [Register](relationship_evidence.json), codebook, [official SSYK key](SSYK_PIAAC_MAPPING_2026-11-29.md) and [three shared education groups](education_crosswalk_audit_2026-11-29.json) verified. Current-employee restriction resolved. Split occupations use baseline fallback; their mixture weights remain unknown |
| J2 | Weighted, regularized coarse occupation/domain model | Both six-category and common-education fits complete on 2,204 Swedish employees; no average predictive gain. [Numeric prototype](JOINT_SAMPLER_RESULTS_2026-11-29.md) retains spread/tails in 100k paired numeric employees and 100 parameter draws. Actual-generator calibration and opt-in 0.28 export now work; 727 tests and a 100k actual-base audit pass. Transport validity and acceptance remain open |
| J3 | Integrated ten-aspect conditional sampler | 0.27 sampler, numerical recovery tests and three complete biographies/export exist. [Writing result](RECIPE27_MATCHED_RESULTS_2026-11-29.md) fails advancement. [Fresh defined-score pairs](DEFINED_CONTEXT_RESULTS_2026-11-29.md) complete six portraits with a local semantic gain but no overall improvement. [Weaker-link sensitivity](ASPECT_BRIDGE_SENSITIVITY_RESULTS_2026-11-29.md) is complete on 19,345 saved people. Empirical instrument/age transport and prose remain open |
| J4 | One defined crime-history candidate with numeric provenance and explicit transport | [Research sampler and numerical sensitivity](HISTORY_COUPLING_RESULTS_2026-11-29.md) complete on19,310 eligible cases from50k actual bases. Fixed histories retained, calibrated probabilities and spread checked,10 aspects propagated. Imported measurement/outcome assumptions remain unvalidated; [Opt-in 0.29 integration](HISTORY_INTEGRATION_RESULTS_2026-11-29.md) completes generation, export and three portraits; no literary advancement established. No production crime/personality link active |
| J5 | Paired development portraits and stage-by-stage distribution audit | [Three fresh0.28 portraits](GENERATOR_JOINT_RESULTS_2026-11-29.md) read against archived0.27 cases; no clear literary advance. This descriptive comparison has no fresh control and cannot identify a causal style effect. Broader paired/fresh acceptance remains open |
| J6 | Frozen recipe, large structured simulations and fresh portrait sample | Predeclare tolerances from source uncertainty and simulation error; close neither population nor writing requirements with a small successful example |

Codex owns the research, implementation and evidence trail; Hugi judges the
portrait target. Review against PoR R08, R21, R23 and R24 at each deliverable.

The subsequent [direct foundation-to-portrait diagnostic](../methods/DIRECT_PORTRAIT_RESULTS_2026-11-29.md)
holds the exact same statistical draws and ten aspects in both arms. Six fresh
portraits show no clear whole-portrait gain from deleting provisional notes and
their suggested opening. This informs the writing work in J5; it neither
estimates association strength nor establishes a reason to alter any coefficient.
Keep population fit, within-group diversity and prose quality as distinct tests.
Occupation remains an opt-in development link. The [history-coupling
prototype](HISTORY_COUPLING_RESULTS_2026-11-29.md) now implements and tests one
calibrated joint under explicit transport scenarios. It preserves the fixed
history and conditions the whole five-domain draw, then retains the ten-aspect
stage. Source transport remains unvalidated. The subsequent recipe 0.29 checkpoint
below completes CLI/export integration and three full development portraits,
without establishing literary advancement. The general multi-outcome model and wider instrument-
bridge sensitivity also remain open. Rejection-induced individual changes must
be distinguished from association strength in later paired evaluations.


## Recipe 0.29 integration checkpoint (complete, acceptance open)

The [declared integration pilot](HISTORY_INTEGRATION_PLAN_2026-11-29.md) makes
J4's numeric prototype executable through generation and export. This adds no
new empirical relationship. It tests fixed histories, frozen source assumptions,
ten-aspect propagation, exact fallbacks and downstream retention. The joint
block's history anchors are immutable inside this recipe's editor; unrelated
components retain the existing model-judgment gate. A future revision mechanism
that changes an anchor must rebuild the affected block and audit joint drift.
J5 and J6 remain independent quality and promotion gates.

[Results](HISTORY_INTEGRATION_RESULTS_2026-11-29.md): 758 rich tests pass; all
three declared portraits and work profiles export with unchanged assignments
and complete receipts. Full-field reading identifies generic reassurance,
relationship loss and source-meaning drift. J4 integration is complete for this
research scenario. J5 literary acceptance and J6 fresh validation remain open.


## J5 source-meaning checkpoint: recipe 0.30

The [attendance/source-conflict pilot](../identity/RELIGIOUS_PRACTICE_RESULTS_2026-11-29.md)
adds a source-defined three-state attendance measure while retaining existing
occupation/history links and all ten aspects. It introduces no additional
personality/religion association. Two full portraits and their actual exports
pass integration, but full reading still finds meaning loss and generic prose.
Unusual belief/practice combinations remain in the structured records; later
writing can still soften them without changing a component. Check both.

The [selection0.4 recovery](../identity/IDENTITY_SELECTION04_RESULTS_2026-11-29.md)
now corrects that measured uncertain identity response's treatment as missing.
Random inclusion and historical receipts are preserved; a complete recovered
portrait exports with all ten aspects. The answer appears but receives an
unestablished psychological storyline. This distinguishes narrative realization
from faithful characterization. Next inspect how priorities, life material and
opening selection give facts disproportionate interpretive weight. Do not change
personality coefficients, assign exceptions or require identity paragraphs to
compensate. J5's whole-portrait and J6's fresh acceptance remain open.

## Workstream closure and delivery checkpoint (PoR v1.77)

The [saved decision audit](SAVED_EDIT_POLICY_RESULTS_2026-11-29.md) finds nineteen
unique classifier calls and no editor decisions; actual-policy drift remains
open. The [optional fiction comparison](../methods/EVERYDAY_REALIZATION_RESULTS_2026-11-29.md)
fails its advance condition and stays inactive. The user now requests twenty
fresh complete personas and a report using the current generator. Preserve the
full statistical/personality mechanism, classify ordinarily, retain all sampled
people and read every field. This is a descriptive development sample, not a
new causal comparison or acceptance of the Swedish joint model. Do not strengthen
associations to force character differences or add mandatory narrative topics.
