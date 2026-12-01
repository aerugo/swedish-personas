# Three losses after the .20 writer: request-level diagnosis

2026-11-29. Read-only Codex diagnosis, not a new experiment or a cohort-quality score. All eleven finished fields and both lists were read for Carina, Elias and Olof before tracing the accepted writer requests. The preferred v1 Stig and Julia remain references for rich, warm prose, not factually perfect templates. No inference, production changes or edited biographies are part of this note.

**Finding:** all three missing elements reached the writer. The problem is selective realization, not a missing-input defect. A priority flag currently expresses emphasis; it does not guarantee the action, participants or full distinguishing circumstance survive.

## Actual exposure and final realization

| Case | Selection and actual writer input | What the final portrait does | Attribution |
|---|---|---|---|
| Carina: photographs shared with children | d29 is a whole-passage selection, supplied with `prioriterad:true`. Its statistical photography anchor was **not** selected. | Keeps “ett öga för naturfotografi” and the skill-list item “Naturfotografi”; loses taking and sharing pictures with the children. | Supplied, passage-prioritized relational action flattened into ability. This is not a rare-trait omission or intentional removal of the draft. |
| Elias: refugee/protection residence ground | Selected migration anchor; explicit ground in the priority, statistical frame, fixed timeline and major-attribute ledger. | Keeps arrival at four and Bengali at home; never states the protection ground. | Supplied and anchor-prioritized distinguishing circumstance omitted. Saved prevalence is unknown; selection uses family/life-context salience, not a measured rare-person threshold. |
| Olof: volunteering and board games | d13 volunteering and d08 board games are supplied, prioritized `protected_anchor_bridge` passages. Two volunteering subtypes and board games are selected statistical anchors. | Volunteering disappears. “brädspel” survives only in the hobby list; monthly play with Saga/friends disappears. | Total omission of selected volunteering; partial, list-only realization of board games. A positive subtype remained selected despite the umbrella volunteering anchor being unselected. |

All accepted attempts are attempt 1, temperature 0.7, output allowance 8192, exact v1 guide, and provider `finish_reason: stop`. Carina/Elias/Olof used 1519/967/1297 output tokens. These are not clipped endings. Carina has 25 prioritized drafts out of 32 and 23 anchor priorities; Elias 6/15 and 2; Olof 22/30 and 33. Those counts describe competing input, not proof of causal overload. Elias's low count particularly rules out a sufficient explanation based only on a long priority list.

### Exact trace locations

For each receipt, decode the JSON string at `/receipt/request/messages/1/content`; pointers prefixed **payload** below address that decoded object. Profile pointers address the profile file listed in the bindings.

- **Carina:** payload `/berattelsematerial/21/text`: “Hon fotograferar ofta naturen under sina promenader och delar bilderna med sina barn.” Its `/prioriterad` is true. Profile `/narrative_selection/passages/candidates/31` records `whole_passage_draw`, probability 0.62 and selected true; `/narrative_selection/anchors/candidates/80` records photography selected false. Payload `/statistiska_ramar/innehall/18` retains the weekly photography category. Final `/texts/skills_and_expertise` has “ett öga för naturfotografi”; `/skills_and_expertise_list/5` is “Naturfotografi”. Children and walks appear elsewhere, but there is no sharing action across all eleven fields/lists.
- **Elias:** payload `/prioriterade_uppgifter/1/content` and `/statistiska_ramar/innehall/4/sv` both explicitly include “flykting/skyddsbehövande”. Payload `/givna_forhallanden/liv/timeline/1/event` is “Flyttar till Sverige med familjen som skyddsbehövande.” `/givna_forhallanden/liv/major_attributes/1/value` is “flykting/skyddsbehövande”. However `/berattelsematerial/0/text` and `/redaktionell_ingang/stoff` say only “Elias kom till Sverige när han var fyra år gammal och minns knappt tiden i Bangladesh.” Final `/texts/cultural_background` closely follows that narrower opening. This supports a *possible* draft/opening dominance mechanism; one response cannot establish it. No trauma, cause of flight or exact legal history should be invented to restore the grounded distinction.
- **Olof:** payload `/berattelsematerial/6/text`: “Olof och Saga brukar spela brädspel ungefär en gång i månaden, ofta tillsammans med ett par vänner.” `/berattelsematerial/10/text`: “Han har tidigare varit involverad i ideellt arbete inom en social organisation och en intresseförening.” Both `/prioriterad` flags are true. Selected priorities are `/prioriterade_uppgifter/13` (games), `/31` (interest/union volunteering), `/32` (social volunteering). `/statistiska_ramar/innehall/45` and `/46` retain **past-twelve-month** positive volunteering. The draft's “tidigare” already weakens that period, so copying it is not a source-fidelity fix. Final `/hobbies_and_interests_list/5` is “brädspel”; no volunteering occurs anywhere. Politics with Saga/friends survives in `/texts/hobbies_and_interests`, making competition between overlapping social activities plausible, not proven. The broad volunteering note itself contains no practical task or particular person to preserve.

## Why this is not a new discovery that priorities or material are missing

`src/rich_styleguide.py::build_payload` already supplies every non-excluded detail, sorts selected details first, gives selected anchors their own priority list, and retains all non-detail life fields under fixed life. The guide explicitly permits replacing and omitting editable actions: “Ett prioriterat ämne kräver inte just det gamla utkastets handling.” This permission protects creative prose but also leaves the topic-versus-relationship distinction weak. `rich_salience.py::passage_selection` protects an input bridge; it does not validate a final semantic realization. `rich_writer_interface.py::normalize_prose` changes keys only, so export normalization did not remove these clauses.

Prior work constrains the next step:

- [v2 independent reading](GEMMA_STYLE_GUIDE_V2_INDEPENDENT_READING.md): selected-only inputs removed Saga and the developed high-five scene before writing. Other supplied participants were still compressed away. Do not repeat the selection loss or attribute every omission to the writer.
- [Connected selection](CONNECTED_SELECTION_EXPERIMENT.md): anchor priorities and connected life material already improved some factual survival without reliably producing rich prose. The selection ledger is not an accepted writing solution.
- [Canonical brief](CANONICAL_BRIEF_EXPERIMENT_2026-11-29.md): preserved all 180 drafts and 143 priorities, removed redundant metadata, and still lost relationships (including Erik's son/calls/games). A smaller reference-based list is not new evidence of better retention.
- [Material position](MATERIAL_POSITION_RESULTS_2026-11-29.md), [composition](PORTRAIT_COMPOSITION_RESULTS_2026-11-29.md) and [complete demonstrations](FULL_DEMONSTRATION_RESULTS_2026-11-29.md): moving material, changing overview order/reuse permission, and giving complete examples did not earn promotion. None establishes that another rearrangement will solve these losses.

The preferred v1 supports the editorial objective: Stig's photographs become emails to children/grandchildren, and Julia's reading help includes Leo's difficult sentence and the high-five. Warm interpretation coexists with these actions; removing every reassuring phrase would target the wrong distinction.

## One bounded, low-token hypothesis

If a retention-specific trial is later warranted, change **the meaning of using a selected detail**, rather than adding more priority flags or another model call: when an already selected detail contributes to a field, retain its substantive actor–action–recipient link or the event's distinguishing circumstance while permitting new wording and compatible development. A hobby label alone should not count as carrying a supplied relational action. This can be one short replacement instruction in the writer contract; all existing stochastic choices, full optional material and source constraints remain unchanged. No per-person hand-authored core, obligatory topic order, mandatory scene count, post-writing repair or all-traits checklist is needed.

This is an untested semantic-preservation policy, not a proven improvement and **not activated here**. It plausibly addresses photography→ability, games→list and migration→generic arrival. It cannot by itself ensure a wholly omitted activity such as volunteering is used, and it must not freeze incorrect draft time windows or ambiguous relationships. The pending structured relationship-context work should resolve overlap in authoritative facts first; this note is not a request to change the v1 prose guide during that work.

## File bindings

SHA256 binds the exact accepted artifacts and inspected implementation/experiment notes. These bindings do not certify editorial judgments.

- `artifacts/rich/gemma_interaction20_check/profiles/22ea8e6c0d8d26da463890d9e0ec4744.json`: `37fd1c422eea001377a4db0d2b3aee202e3753b0ee4fb2cc8c7861a14ba4dcb7`
- `artifacts/rich/gemma_interaction20_check/stages/22ea8e6c0d8d26da463890d9e0ec4744/prose.attempt1.json`: `b8109d071f96c7110e75941bc070bc6ba0d94d048b014f56dbc6c190088d58d1`
- `artifacts/rich/gemma_interaction20_check/profiles/6def08c10a9353711fd04ba74a761e5e.json`: `6de5f5244420bfc8d0b878783452aeb4c7ead4708749ad1fa230eb359a3a1b79`
- `artifacts/rich/gemma_interaction20_check/stages/6def08c10a9353711fd04ba74a761e5e/prose.attempt1.json`: `0c3e9cbc7ca59ccc4a8efa6df69250727dd9304e018e4bcf032d02ebb315f692`
- `artifacts/rich/gemma_interaction20_check/profiles/9155bca38a801fbe2650717a65b0be49.json`: `d058a71d37a0d8245cd4444ceade2982b8078af388ece786ecc1f3e28f5ec528`
- `artifacts/rich/gemma_interaction20_check/stages/9155bca38a801fbe2650717a65b0be49/prose.attempt1.json`: `529812b39744b22175aa7df81f0c4925bd3ba1a63265802690d8968430c506fc`
- `artifacts/rich/gemma_interaction20_check/code_snapshot/src/rich_styleguide.py`: `0fdff45ca1ca2d340cc1f0b0b352f920f86b3e842b40ba9b2cc4a1ddff3bd8c1`
- `artifacts/rich/gemma_interaction20_check/code_snapshot/src/rich_salience.py`: `2d40be1ec1136c26b7e0131d59d0f2d8a13e9b9a20d5c97e99576684ea55f6f6`
- `artifacts/rich/gemma_interaction20_check/code_snapshot/src/rich_writer_brief.py`: `bf3da0a81c370ef37a9582cadd85713bc4d0e4a31edb528273a564ce367359b3`
- `artifacts/rich/gemma_interaction20_check/code_snapshot/src/rich_writer_interface.py`: `ef40d41dbb1dc69c0aefd90d9bf7f78340bb4656408dd4c226339d44594294eb`
- `research/rich_personas/methods/GEMMA_STYLE_GUIDE_V2_INDEPENDENT_READING.md`: `60f26716c6824deb5630cc12f6e0385e6be7c3902251e2286ba4cadad43bc5a7`
- `research/rich_personas/methods/CONNECTED_SELECTION_EXPERIMENT.md`: `bb6997c3bf313950bd99740dae994a97e31261f211f595c95f799f084fd010f1`
- `research/rich_personas/methods/CANONICAL_BRIEF_EXPERIMENT_2026-11-29.md`: `69894ff9647942bfa2361d796d2952b7eca8c4b2413ae211432a6d3281563eb0`
- `research/rich_personas/methods/MATERIAL_POSITION_RESULTS_2026-11-29.md`: `e7c20164b766494b65469bee23c828a1dfebbf01e97ee80a7c20e2341bf7a7d0`
- `research/rich_personas/methods/PORTRAIT_COMPOSITION_RESULTS_2026-11-29.md`: `54c7bf5d16172252f4243d38c8d3600f7e7a125e3b3860e79bbee7590514f4d3`
- `research/rich_personas/methods/FULL_DEMONSTRATION_RESULTS_2026-11-29.md`: `6cb75813460f5e19d6038e36ea2bbe82101db984d412f5d02f90df3f2dd3702f`
- `artifacts/rich/gemma_styleguide_v1_8k/profiles/095f7fa94d2cfc625caef9e793c87902.json`: `cde8239d1c48adf823c312a27f93ddcada9b40f71225a4f5cfa07f3ad1fda945`
- `artifacts/rich/gemma_styleguide_v1_8k/profiles/e27c54f48a2e00c1ad7f26a76d3e7f60.json`: `488bf1dc6fbf86b46973bacd0e6021edd1ab05775e2f15c707f463f63b946d8f`
