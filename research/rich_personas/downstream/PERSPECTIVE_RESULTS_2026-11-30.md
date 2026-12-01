# R25: first same-source perspective results

Status: diagnostic completed; advance signal not met; R25 remains open.
2026-11-30. No production setting or existing biography changed.

The [complete HTML report](../../../artifacts/rich/gemma_perspective_source4_v1/report.html)
contains all twelve responses, all forty-four original biography fields, both
lists for each person, every selected component, the complete underlying records
and the exact three input conditions. It preserves the original wording.
The [plan](PERSPECTIVE_PLAN_2026-11-30.md) was frozen before inference.

## What was tested

Four familiar development people from the reviewed twenty-person delivery:
Håkan Vernström, Saga Källarsson, Sara Wågström and Birgitta Risberg. Each received
the same factual paraphrase of [Lund's official Meröppet page](https://folkbiblioteken.lund.se/mer%C3%B6ppet)
and the same hypothetical question about comparable access near their home.
This is synthetic first-person writing, not an actual interview or testimony.
Neither Lund residence nor use of the actual service is asserted.

The three conditions were demographic foundation; source-aware statistical
record; that identical record plus the eleven biography fields and both lists.
The two fuller conditions retain all ten aspects. The statistical record includes
empirical assignments and explicit model assumptions; its label does not certify
every assignment as a measured population joint. All records, scores, source
material, prompts, code and request settings were frozen before dispatch.

This directly tests one R25 requirement that previous biography-writing trials
had not tested. It is not a new prose treatment and does not itself improve the
generator. The familiar selected cases are not a representative or fresh
acceptance sample.

## Findings

The predeclared positive signal was meaningful added individual substance from
the biography in at least three of four comparisons against the statistical
condition, without a new clear source/person contradiction. **That signal is not
met.** The result is task-specific, with one draw per condition. It does not
estimate a causal effect or establish that biographies have no downstream value.

| Person | Biography compared with the statistical record |
| --- | --- |
| Håkan | Small addition: biography/history genres and home routines. The main reasoning about quick loans, access and security remains similar. |
| Saga | No clear gain. The archive interest used by the statistical response disappears; the longer input leads mainly to generic borrowing, walks and administration. |
| Sara | No clear gain. All three responses lean on the guard's working hours. The biography's more specific book quantity is repeated. |
| Birgitta | Mixed, with a useful local addition: tablet familiarity supplies a concrete personal consideration. It counters the demographic response's invented technology unfamiliarity, but is only a limited gain over the statistical condition. |

Eleven of twelve responses ask about security or safety. Similar concern is
reasonable for an unstaffed service; the common source and question also invite
the common convenience → borrowing → access/security pattern. Therefore this
count is a descriptive observation, not an automatic diversity failure score.
No clear new contradiction of the library's service rules was identified in the
reading. The source's inconsistent exact age-boundary and companion-entry
wording were excluded from precision tests before inference; all four adults
are older than eighteen.

Statistical context provides some useful differentiation. Håkan and Birgitta
read weekly but have not visited a library in the reference year. Their
statistical responses use that distinction. Mentioning past nonuse is relevant
to this question, not a breach of the biography rule against pointless negative
inventories. A person can nevertheless be interested in future access.

### Meaning, fiction and continuity

The [structured assessment](../../../artifacts/rich/gemma_perspective_source4_v1/editorial_assessment.json)
records ten findings and twenty-eight exact source/response excerpts. Every
excerpt is checked against its recorded JSON pointer. Findings distinguish:

- **Inherited precision:** Sara's `texts.hobbies_and_interests` and Birgitta's
  `texts.professional_persona` already say at least one book per week. The
  biography-conditioned answers repeat that wording. Their source component
  `selected_components[21]` measures reading frequency, not completed-book count.
  The number could be compatible fiction; it is not supported as a measurement.
  The downstream generator did not originate this particular refinement.
- **New unestablished life information:** Saga becomes a student in the
  demographic-only response. That input establishes completed postsecondary
  education and leaves current employment unknown. Student status is possible,
  but not established there. Her biography does mention studies; that separate
  input was unavailable to the demographic condition. This is not proof of a
  contradiction or a causal age stereotype.
- **Compatible ordinary elaboration:** Saga's library visits become monthly
  borrowing; Birgitta's tablet familiarity supports confidence about access
  technology. Those are plausible fictional connections, not statistical facts.
  Treating every such addition as an error would defeat the user's requirement
  for living, richly elaborated people.
- **Useful specific context:** Birgitta's biography contains tablet skill, while
  her demographic-only response invents unfamiliarity with digital systems.
  The contrast is worth retaining. One answer does not prove the cause of the
  demographic response's assumption, and tablet familiarity does not logically
  guarantee competence with every access system.

No relationship was made compulsory in the downstream answer. The loss of a
particular name or family detail is not automatically an error. The concern is
whether the remaining material supplies a distinct, coherent perspective.

## Execution and verification

Gemma `nvidia/google/gemma-4-31b-it` on the authorized NVIDIA endpoint;
temperature 0.7; thinking disabled; 1,600 completion-token limit. Stage and HTTP
attempt limits were both one, with at most two concurrent requests. Seeded order
is in the frozen manifest. All twelve calls completed; no quality retries,
revisions, replacement cases or judge calls were used.

| Verification | Result |
| --- | --- |
| Completed responses / HTTP attempts | 12 / 12 |
| Prompt / completion / total tokens | 136,435 / 2,261 / 138,696 |
| Reported reasoning tokens | 0 |
| Provider raw JSON → message → parsed stage → answer → rendered text | All 12 identical |
| Biography condition minus biography equals statistical condition | All four exact |
| Ten aspect values retained | Four complete profiles |
| Exact quoted evidence checked | 28 excerpts |
| Browser checks at widths 1,440 and 390 | 122 pass; no browser errors |
| Biography fields rendered and compared exactly | 44 |

Two focused unit tests and twelve offline StageRunner dispatch probes passed
before live inference. The report audit subsequently verifies full original
records and exact inputs in the browser, native disclosure behavior, local links
and absence of horizontal page overflow with all sections expanded. An initial
report-builder string error and mobile wrapping problem were corrected; they did
not affect inference or the preserved answers. Desktop and mobile screenshots
were visually inspected. These are integrity/rendering checks, not literary
quality scores.

The editorial reading is by Codex, non-blind, with all twelve responses and
forty-four source fields available. It is not an independent human review or an
automated assessment of believability. The four biographies retain their known
defects. There is no new release acceptance claim.

## Consequences for the plan

Keep the R25 harness available but do not optimize the population model to make
people disagree about this service. A second downstream study should use several
shared sources and less convergent questions, reuse people across contexts and
compare statistical-only with biography input. Separate meaningful personal
reasoning from word variety and distinguish task-induced similarity from
persona-induced similarity. Do not count the number of named relatives as
perspective quality or prescribe a different stance to each person.

Return the main improvement effort to W1/W4/W5: consistent shared life material,
specific fictional experiences/preferences/relationships and idiomatic Swedish
realization. The positive authored-material comparisons remain stronger evidence
for richness than another generic instruction to add detail. Do not repeat the
already failed priority-only, action-schema or general fiction-permission trials
without a discriminating new mechanism. Preserve ordinary compatible invention
while keeping its provenance distinct from measured facts.

R01–R25 and the full goal remain open where previously open. Population fit,
complete-portrait quality and downstream usefulness are separate requirements;
none substitutes for the others.
