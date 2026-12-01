# Compact material sets: not advanced

Status: experiment concluded; no production adoption or full-writer follow-up.
The [HTML report](../../../artifacts/rich/gemma_compact_material4_v1/report.html)
contains every received passage, the code selections, unselected alternatives,
complete source records and the reading. The [execution plan](COMPACT_MATERIAL_PLAN_2026-11-30.md)
and [research candidate](COMPACT_MATERIAL_SAMPLING_CANDIDATE_2026-11-30.md) retain
their pre-inference wording and are frozen with the code. Their planned status
is superseded by this result, rather than edited after the experiment.

## Mechanism and outcome

Four familiar adult development people receive one direct passage, three plain
alternatives, and three alternatives with relative model weights. A saved code
draw selects the plain/weighted material. Every condition has identical source
assignments, ten aspects, fixed family/timeline/current activity and work.
The old detail notes, eleven-field prose and isolated personality sketch are
withheld. No authored example, chosen topic, mandatory scene, hardship quota or
tail-only probability request enters the prompt.

**The weighted condition does not meet the predeclared three-of-four material
gain criterion.** Its four pairs are complete. The plain condition has only
three completed pairs because Saga's call timed out; no clear qualifying gain
appears in those received pairs. Neither method advances. This is evidence about
this particular input/prompt/model configuration, not a general disproof of
Verbalized Sampling or of alternative generation.

| Person | Plain set versus direct | Weighted set versus direct |
| --- | --- | --- |
| Håkan | Modest specific addition: light over the archipelago; the rationale still centers on calm and benefit. | No clear gain: routine, reading, social stimulation, balance and tradition. |
| Saga | Missing after timeout; not scored as a literary failure. | No clear gain: archaeology/nature replace some topics but preserve relief, stability and coping. |
| Sara | No clear gain: nature and exercise restore balance; little particular conduct. | Modest local addition: Leo and collecting cones; the passage still follows occupational recovery. |
| Birgitta | No clear gain: digital games maintain mental sharpness and balance. | No clear gain: nearly the same tablet story, with Lennart present but little developed interaction. |

The code-selected passages were read before the remaining alternatives. All
**25 received passages** were then read, including the fourteen not selected.
The [editorial assessment](../../../artifacts/rich/gemma_compact_material4_v1/editorial_assessment.json)
records nine findings and a qualitative interpretation trace with one exact
example from each passage. The trace is not a classifier or a requirement that
all feelings or motives disappear. Such interpretations can suit an individual;
their concentration across people and alternatives is the problem.

Two separately generated, selected Birgitta passages start with exactly the same
sentence about unexpected delight in the tablet. Most alternatives change an
activity while retaining a familiar benefit: calm, mental sharpness, recovery,
security, belonging or balance. The unselected possibilities do not reveal a
rich collection of distinctive stories hidden by an unlucky draw. There are
useful small details, but no basis for selecting favorites after reading and
presenting them as a successful sampling recipe.

## Source meaning and first failure stage

One unselected weighted Sara passage explicitly says that her clothing choices
are not due to lack of money and turns them into a sustainability project.
Her exact input `ulf_E218` says she cannot afford to replace worn clothes with
new ones. General household economic ease does not negate that specific
constraint. This is a clear source-meaning conflict, already present in fresh
life material before any eleven-field writer is called. It is not a permitted
score-1 plausibility edit, and no such edit is recorded.

Other problems are weaker and are classified accordingly. Håkan's direct reading
frequency becomes a book count; that could be compatible fiction but is not the
measured quantity. Saga's present nonbelief becomes a change from earlier belief;
the history is not established by the current-state observation. Sara's plain
political alternative says she reads documentaries and labels her views balanced
without showing her reasoning. Birgitta's supposed contrast between academic
study and digital strategy games is an editorial oddity, not an impossible
combination. No unusual credible person is removed or normalized.

Because old detail notes and final prose were absent, copying those phrases in
the final writer cannot be the sole explanation for this experiment's problems.
The experiment does **not** isolate whether the remaining whole-person context,
fixed core framing, model, short-material task or prompt causes the pattern.
The material prompt is not the complete preferred final-writing guide; this is
not a controlled comparison of final Swedish prose styles.

## Execution and integrity

Gemma `nvidia/google/gemma-4-31b-it`, temperature 0.7, thinking false, at most two
concurrent calls. Direct limit 600 completion tokens; set limits 1,400. Each
call has one stage attempt and one HTTP attempt. Selection seed 2026113006;
request-order seed 2026113007. The same person-specific uniform draw maps into
plain or normalized model weights. All candidates and selection receipts are
preserved; weights are uncalibrated fictional model priors, not Swedish rates.

| Condition | Dispatched | Responses received | Input tokens | Output tokens | Known total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct | 4 | 4 | 66,277 | 715 | 66,992 |
| Plain set | 4 | 3 | 48,665 | 1,462 | 50,127 |
| Weighted set | 4 | 4 | 66,337 | 2,108 | 68,445 |

Known received-response usage is **181,279 input + 4,285 output = 185,564 tokens**.
The timed-out request's server outcome and usage are unknown. It has a durable
`dispatch_exception` record with `dispatched=true`, `received_response=false`,
`usage_unknown=true` and a one-attempt transport configuration. The client
process terminated normally after preserving that failure. No request was
redispatched. The incomplete cell must not be reported as zero cost or a valid
empty candidate set. All eleven received completions ended with `stop` and
reported zero reasoning tokens.

Two meaningful sampler tests and twelve offline actual StageRunner exercises
passed before live calls. The audit reconstructs frozen sources/code, exact
requests, provider raw response → parsed result → selected text, and every draw.
The report verifies **44 exact excerpts**, including statistical source meanings
and the 25-passage interpretation trace. Chrome checks all 25 passages, eleven
selections, full records, common input, links and disclosures at widths 1,440 and
390: **82 checks pass**, with no browser errors or horizontal document overflow.
The desktop overview and narrow Håkan viewport were visually inspected.

The review is non-blind Codex judgment, not an independent human panel or an
automatic quality score. No population acceptance follows from four selected
development adults. The production generator and original twenty biographies
are unchanged.

## Next mechanism to investigate

The [context/transport audit](../../../artifacts/rich/gemma_compact_material4_v1/context_and_transport_audit.json)
shows that each short-material request includes 49,549–56,646 compact-JSON
characters of statistical context. These are character counts, not token counts
or attention measures. Much of it is substantive source meaning; the largest
individual fallback rows do not account for the entire size. This does not
justify blindly deleting provenance or imply that a shorter input will write
better. Prior readable-dossier and writer-only rearrangement trials already
failed to establish a remedy.

The next distinct question is whether material generation should begin from a
specific, already established part of a life rather than a whole-person summary
request. Before more inference, define the relevant facts and silent constraints
for a bounded material request, show exactly which facts are included/omitted,
and test continuity across the resulting pieces. Keep all ten aspects and the
family/work facts needed for compatibility. Topic selection must remain varied
and must not create mandatory crime, religion, hardship or family sections.
Retain the complete population record for later realization and verification.

This remains a hypothesis, not a production fix. Do not repair this failed trial
with a new seed, favorite candidate, routine critic or full-biography rewrite.
The positive authored-material intervention and the user-valued Gemma portraits
remain references for the actual target: specific relationships, conduct and
history in rich, coherent, idiomatic prose. W1/W4/W5, population acceptance and
multi-context R25 validation remain open.
