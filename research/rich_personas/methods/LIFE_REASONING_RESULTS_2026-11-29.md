# Life-stage reasoning: completed, not advanced

2026-11-29. All twelve fresh responses complete. The candidate has **zero clear
whole-portrait gains, one modest preference and two control preferences** in a
nonblind Codex reading. It does not meet the [predeclared screen](LIFE_REASONING_PLAN_2026-11-29.md).
Do not activate reasoning in the production life stage or extend this treatment
by increasing its reasoning budget.

[All six portraits](../../../artifacts/rich/gemma_life_reasoning_pair3/report.html)
and [all 160 new life notes](../../../artifacts/rich/gemma_life_reasoning_pair3/life_material.html)
are shown unchanged. The goal remains rich Swedish portraits, not additional
computation, more words or technical completeness.

## Mechanism and execution

The three familiar fixed-core cases from the earlier action-material comparison
receive byte-identical life messages in both arms. The only life request change
is `chat_template_kwargs.enable_thinking`: explicit false versus true. Both
arms use the full source context, same family/history/work, all ten aspects,
source definitions, priorities and reference catalogue. The unchanged preferred
Swedish-guide-v1 writer uses explicit false in both arms. Its input naturally
differs because each arm produces new life notes and corresponding passage and
opening selections. No former notes or biographies enter life generation.

All requests use `nvidia/google/gemma-4-31b-it`, temperature 0.7, 8192 completion
tokens, and one attempt per stage. Reasoning shares that completion allowance.
Six guarded offline dispatches verify the real validation/adapter route and
mode placement. The smallest fixture budget margin is 1058 tokens; all actual
requests pass their live budget guards without truncating input or reducing the
output allowance. All twelve responses finish with `stop`, no transport errors
and no unknown dispatches. No reference spelling changes are required.

Provider usage verifies the mechanism: the three candidate life responses use
1,249, 1,056 and 1,874 reasoning tokens. The nine other responses report zero.
No reasoning text is supplied to the final writer.

| Measure | Direct life | Thinking life |
| --- | ---: | ---: |
| Complete portraits | 3 | 3 |
| Responses, life plus writer | 6 | 6 |
| Input tokens | 139,416 | 138,663 |
| Output tokens, including reasoning | 14,154 | 17,643 |
| Total tokens | 153,570 | 156,306 |
| Reasoning tokens | 0 | 4,179 |
| Life notes | 85 | 75 |
| Words in life notes | 1,892 | 1,785 |
| Words in final portraits | 2,252 | 2,278 |
| Summed request seconds | 308.212 | 373.039 |

Combined usage is 309,876 tokens. Execution wall time is 371.626 seconds with at
most two concurrent person/condition jobs. Cost and latency are descriptive,
not a serving benchmark. The candidate consumes about 1.8% more total tokens;
the additional reasoning does not yield a consistent literary gain.

## Complete reading

All 66 fields, twelve lists and 160 life notes were read, alongside the preferred
Stig/Julia portraits and Fredrik Sunell target. Seven findings contain eighteen
verified excerpts. Initial Sofia/Emelie judgments were recorded before reading
Fredrik and remain unchanged. This is familiar-case, nonblind development work,
not independent human review or fresh population acceptance.

- **Sofia: control preferred.** Both versions replace particular life with
  appreciative explanations. Thinking intensifies a causal story about faith,
  migration, education and integration, while losing the control's Halloween
  baking with Maya. The candidate's Swedish education history begins in its
  life notes; the writer then adds language acquisition. Adult studies are
  possible, but the new significant history is not established or entered as a
  model addition. The control also invents dropping out. Neither is a factual
  gold standard.
- **Emelie: control preferred.** Thinking makes the conviction explain empathy
  for students and the separation a necessary step toward security for Leo.
  Muslim affiliation and Church of Sweden membership are both assigned; they
  need no compensating explanation. Shared documentary watching is useful
  fiction, but not enough for a better whole portrait. The control's eleven-year-
  old finishing his schooling is a clear distortion of a school-term celebration.
  Weekly reading becoming one finished book weekly is a new volume assumption;
  it can be compatible fiction, but is not the source's measured quantity.
- **Fredrik: modest candidate preference, below a clear gain.** Contact with the
  nonresident child, joint calendar planning and specific dance styles supply
  more useful material. Outdoor frequency is closer to its assigned interval,
  and the candidate avoids selecting a narrower general-health response. Yet
  the opening/background repeat the same economic tension, and most activities
  become recovery mechanisms. The child's prior move out is not established
  by a current nonresident status. Ordinary feelings about money remain allowed
  fiction, not proof of a new measured stress category or a personality effect.

The result does not justify removing all motives, warmth or unusual combinations.
It does show that extra life-stage computation did not turn the existing
instructions into sufficiently particular people. These new notes are longer
than the earlier 302–389-word examples, yet the central weakness remains.

## Corrections and integrity

The initial protocol/commentary incorrectly called the panel two women and one
man. Emelie is explicitly assigned male identity and `han`; the panel contains
one woman and two men. The frozen protocol is retained with a
[descriptive amendment](../../../artifacts/rich/gemma_life_reasoning_pair3/protocol_amendments.json).
No person, fact, request or random draw was changed to match the mistaken description.

Offline preparation also caught the archived selection 0.3/current 0.4 mismatch.
The current receipt is recomputed for both arms and must match every original
candidate, selection decision and prompt projection. Only version/policy metadata
changes in these three cases; original source profiles remain unchanged.

The research runner initially inherited two obsolete untagged-note counters
while cloning source profiles. The [metadata correction receipt](../../../artifacts/rich/gemma_life_reasoning_pair3/profile_metadata_corrections.json)
preserves both original files and verifies that only `life_field_diagnostics`
changed. No generated note, biography, list, raw response or request was edited.
The report HTML is byte-identical before/after this metadata correction.

`life_reasoning_run.py --verify` reconstructs requests, mode placement, code/source
hashes, adapters, fixed facts, all aspects, preferred writer inputs and normalized
outputs. Browser checks match all 78 portrait field/list values and 160 notes,
links, navigation, disclosures and 1440/390-pixel layout. Screenshots are visually
inspected. These are integrity/presentation checks, not literary acceptance.
Report SHA256:
`50c37426b81697a82202bdd6d8b59a5628fe5ea072cc8e02b8ce376b3498772d`.

## Next decision

Keep the current direct life mode and preferred writer. Do not repeat reasoning,
temperature, context-compression or general creative-permission sweeps. The
[source-to-life trace](LIFE_MATERIAL_TRACE_2026-11-29.md) and positive authored-note
diagnostic point to a narrower question: can the existing life call learn how
to develop a source statement into particular, compatible everyday material?

Prepare a small, varied set of **source-to-material worked examples**, drawn
from the already inspected authored edits, with empirical inputs and fictional
additions explicitly separated. This differs from complete eleven-field writer
demonstrations and from adding a permanent follow-up/enrichment call. Before any
new inference, check each example's source meaning, exclude target people,
prevent factual/personality leakage, vary the example selection and declare
copying/template checks. Include short factual notes as well as developed
interactions; do not imply that every source needs a scene, a cause, friction
or an explanation. This is a preparation task and an untested hypothesis, not
an accepted next-release recipe.

Statistical association strength is not changed to compensate for weak writing.
Joint-source gaps, linked-anchor edits, broad calibration and fresh literary
acceptance remain open independently.
