# Final-writing stages: a distinct mechanism to test

2026-11-29, source inspection after the completed two-order statistical audit.
No new prose inference in this inspection. The latest framing experiment had
zero clear gains; do not repeat that treatment or claim a new format is a remedy.

## Verified implementation difference

`src/prose_generate.py:288` implements the original final-writing sequence.
It writes four finished fields—background, skills, interests and ambitions—plus
the two lists. Its second call receives the same compact factual information
and the four completed texts, then writes work, sport, arts, travel, food,
health and the overall portrait. Those seven outputs must agree with the first
four and add details. No allocation/rewrite step assembles them afterward.

`src/rich_pipeline.py:1273` currently writes all eleven fields and two lists in
one final `prose` stage, after the structured life material. The preferred
`src/rich_styleguide.py` provides the Swedish guide, full role-separated inputs
and an 8192-token output allowance. The current six-response framing comparison
finishes without output truncation; lack of an output allowance is not its
observed cause of thin food passages or abstract characterisation.

The source v3 system also mandates some topics and per-field names/openings and
contains instructions to explain absence of sport. Those conflict with the
current brief and are **not** candidates for restoration. Nor does the original
small factual payload establish that the much larger current constraints can be
removed. The mechanism of interest is composing final fields in stages while
retaining the complete statistical foundation and ten aspects.

## Why this is distinct from previous comparisons

The [composition comparison](PORTRAIT_COMPOSITION_RESULTS_2026-11-29.md) moved
the overview/reuse instructions within one call; it did not feed completed first
fields into a second final-writing call. The
[prose-first assembly comparison](PROSE_ASSEMBLY_RESULTS_2026-11-29.md) wrote
unfielded paragraphs and then allocated exact spans, leaving required fields
empty. A four-plus-seven writer would directly compose each final field once.

The [latest comparison](INCLUSION_FRAMING_RESULTS_2026-11-29.md) supplies the
specific loss to test: ordinary actions remain underdeveloped, some selected
history/education disappears and the narrator substitutes calm/praise. Completed
first fields could offer the later writer concrete relationships and actions to
develop. They could equally entrench weak characterisation, propagate an error,
or increase repetition and cost. This is a hypothesis, not a result.

## Conditions before an experiment

Freeze unchanged familiar cases, life material, statistical constraints,
selection decisions, five-domain/ten-aspect values and the preferred guide's
writing principles. Change only the delivery instructions necessary for the
four-plus-seven split. Keep every field, validate the two outputs and their
merged schema, and read all eleven against the same preferred references.
No critic, routine rewrite or manually authored enrichment should be added.

Use fresh one-call controls. Declare total/per-stage output allowances and
measure total cost; the second call's repeated inputs are a real cost, not free
progress. Preflight actual second-stage context including the first response.
Never silently remove constraints or replace a failed case to fit. Freeze a
bounded run and complete-portrait advancement rule before dispatch; this note
alone is not an execution plan. A local gain in the food field cannot justify
losing education, family or individuality elsewhere.

If the staging shows no clear whole-portrait benefit, do not install a permanent
extra call. If it helps, broader testing and an honest cost decision are still
needed. Statistical linkage is unchanged throughout; this experiment cannot
validate its effects or source transport.
