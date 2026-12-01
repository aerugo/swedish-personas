# Interaction-material development check: results

2026-11-29. Recipe 0.20. This follows the frozen [experiment](INTERACTION20_EXPERIMENT_2026-11-29.md); the plan was not rewritten after seeing the output.

**Decision: do not continue or promote this interaction-card mechanism on the present evidence.** One exposed portrait, Johanna, is modestly richer than its recipe 0.19 counterpart. The other three exposed portraits do not clearly improve as whole portraits. The supplied book/bird interaction suggestions are unused in all four. Ignoring them is allowed; it is not a compliance failure. The predeclared standard required meaningful whole-portrait benefit in more than one exposed case. It is not met. Both optional practices and interactions remain off by default.

The user's preferred [Gemma v1 sample](../../../artifacts/rich/gemma_styleguide_v1_8k/report.html) remains the prose and detail reference. Warmth, developed sentences and imaginative ordinary detail are strengths to preserve. An extra adjective, metaphor or reassuring phrase is not by itself grounds for rejection. The problem is when interpretation displaces the actions and relationships that distinguish a person.

## What was generated

The real pipeline generated all six declared people, all 66 text fields and 12 lists, with no replacement or manual text edits. The exact v1 writer was retained. The same demographic/component assignments, six classifier decisions and three work profiles were preserved through verified exact-request replay. Life material and prose were generated afresh. Only the life-stage exposure of optional, explicitly fictional interaction suggestions changed; no judging or rewriting stage was added.

| Person | Exposure | Whole-portrait reading against recipe 0.19 |
|---|---|---|
| Carina Hillgren | Book suggestion | Clearer education and health wording, but no overall gain. A selected action—sharing nature photographs with her children—becomes a general eye for photography. |
| Christer Harambasic | Bird suggestion | Painting subjects and selling paintings through a cultural association add particulars; the earlier painting sequence develops more fully. No clear overall gain. Two local language errors remain. |
| Ella Berg | Bird suggestion | Reading her brother's schoolbooks, administrative tasks and dog-walk photography are useful connections. Repeated stress explanations and losses of explicit self-description keep the result mixed. |
| Elias Karlsson | No eligible card | Family actions and a saving jar survive. The portrait is thinner than the earlier version and loses the sampled protection/refugee residence ground. A grammatical error and a categorical narrator claim about Swedish identity are separate concerns. |
| Olof Johansson | Seeded no-card result | Concrete work survives and parental education is clearer. Voluntary work and a board-game relationship disappear; other non-work interests remain general. The single/cohabitation ambiguity persists. |
| Johanna Åhlberg | Book suggestion | A modest richness gain: gifts between spouses, a board game, photographs of her children and nature that she reviews weekly, reading and political interest. Stress/recovery explanations still occupy substantial space. The specific supplied interaction is unused. |

These are qualitative Codex readings, not independent human ratings. Each reviewer read every new and baseline field/list before checking underlying material and source meanings. Exact excerpts and file hashes are preserved in the [reading files](../../../artifacts/rich/gemma_interaction20_check/editorial_reviews/). Evidence verification confirms the references and declared coverage, not the truth of editorial judgments.

## Execution, export and limits

- All 609 rich tests passed before inference. All 73 production source hashes stayed frozen during generation and export.
- Fourteen new received responses: eight life responses (including two corrections) and six writers. New usage: 270,304 prompt tokens and 34,730 completion tokens, total **305,034**.
- Nine historical replays: six classifier and three work responses. Their **139,414 historical tokens are not new inference usage**. Local diagnostics total all preserved receipts and therefore show 444,448 tokens; use the execution audit's split when discussing this run's new usage.
- No editor invocations, no extra literary judge, no post-hoc rewrites, no missing dispatch receipts or recorded transport errors. The inexpensive input classifier scores refer to pre-writing plausibility, not the quality of the finished portraits.
- Portrait lengths: 459–775 words; median 673.5. Length is descriptive, not a quality verdict.
- The actual development export contains six people and three work profiles. All 66 fields and 12 lists match the generated output exactly. All component, life, work and practice traces are preserved; 272 archived files match byte for byte. Export status remains `development_unaccepted`.

See the [complete portraits](../../../artifacts/rich/gemma_interaction20_check/report.html), [full paired comparison](../../../artifacts/rich/gemma_interaction20_check/comparison.html), [execution audit](../../../artifacts/rich/gemma_interaction20_check/execution_audit.json) and [export validation](../../../artifacts/rich/gemma_interaction20_check/export_validation.json).

This is a selected development cohort with fresh fiction and no simultaneous fresh procedure-only arm. The two no-card cases are not causal controls. Only two of eight library card types were exposed. Neither successful execution nor Johanna's local gain estimates a population effect or establishes a release recipe.

## Consequence for the plan

Do not add mandatory interactions, increase card exposure, expand this library or add another model call in response to this result. Those actions do not follow from the evidence. Retain the preferred writer and its freedom to elaborate.

The next bounded implementation question is preservation of source meaning where two assigned measures overlap: for example, self-described relationship status and registered household position. Preserve both meanings explicitly in the intermediate representation instead of letting one silently replace the other. This must not become a stereotype-based correction or an assumption that unusual family arrangements are impossible. Test that representation offline before another inference run.

Narrative selection also needs an explicit retention diagnosis: distinguish a common fact intentionally not selected, a selected defining circumstance lost during writing, and a fictional detail that was already generic upstream. Elias's migration circumstance and Carina's photo-sharing are examples of the latter two stages of loss. The existing selection ledger already allows that diagnosis; adding an all-facts checklist or forcing every biography to cover the same topics would violate the brief. Any further writing change should earn its place against complete portraits, with prose and vividness weighted alongside fidelity.

The larger evidence library, conditional distributions, source uncertainty, fresh validation and consistent literary quality remain open. No acceptance criterion closes here. The overall goal remains active.
