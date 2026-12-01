# Portrait composition: observed losses and bounded hypotheses

Read-only diagnosis, 2026-11-29. No new inference, prompt edits or biography repairs. The objective is a recognizable person conveyed through rich, natural Swedish, including comfortable lives and compatible creative elaboration. More detail rows or fewer positive words are not quality measures.

## What the requests actually contain

Martin's reading with Leo was **supplied and selected**, not removed by the selector. Decode `/receipt/request/messages/1/content` in his full-baseline and adjacent writer receipts below. In both, `/berattelsematerial/3` is the same `d04`:

> Martin läser högt för Leo nästan varje kväll, ofta äventyrsberättelser som de följer tillsammans.

It has `origin: fictional_elaboration`, `significance: central`, `prioriterad: true`, `entrypoint_candidate: true` and anchors `som_reading_to_child`, `r2`. The full baseline retains the relationship in `Konst och kultur`; the adjacent output omits it across all eleven fields and both lists. The selected background entrypoint is instead `d01`, a care-work action. That instruction applies to `Bakgrund och sammanhang`; it does not exclude reading elsewhere.

The reading anchor is absent from `prioriterade_uppgifter`, but that array contains **anchor** priorities; the separate selected draft is still present early. Current [rich_styleguide.py](../../../src/rich_styleguide.py) sorts drafts by priority and ID, and calls `prompt_selection(anchors)`. [rich_salience.py](../../../src/rich_salience.py) records passage selection separately. This is a writer-selection loss, not evidence that d04 was filtered out.

| Request | Eligible drafts | Prioritized drafts | Anchor priority rows | Drafts with historical `fields` tags |
|---|---:|---:|---:|---:|
| Preferred Stig | 25 | 16 | 18 | 25 |
| Preferred Julia | 35 | 24 | 4 | 35 |
| Martin, full and adjacent | 30 | 25 | 29 | 0 |

Martin's heavily populated priority signals may be weak at distinguishing what deserves space. These counts do **not** demonstrate attention failure or prescribe a smaller quota.

## What made the preferred material useful

The original requests already offer connected actions. Stig's `d04` photographs frost and birds; `d05` then sends the pictures to children and grandchildren. `d13` places his woodwork at a small bedroom table; `d14` adds sandpaper and linseed oil. Julia's `d24` helps Leo spell, `d25` points at letters beside him, and `d26` gives him a high-five. Saga, Julia's canteen friend (`d04`), and the high-five survive despite being unprioritized. These are relationships and actions with continuity, not merely an inventory of possessions.

Historical `fields` tags sometimes explicitly route these actions to `persona`: Stig's photo-sharing and Julia's help with Leo. Current notes lack those tags. This is a plausible composition aid, **not** a reason to restore compulsory topic/field quotas. The original diagnostic also changed projection and corrected rejected inventions, so it is not an isolated routing experiment.

Martin's source material also contains abstract seeds: `d08` calls volunteering part of his `samhällsansvar`, `d22` records stable finances, `d24` satisfaction with life, and `d29` a `tryggt hem`. His overview expands these into a generalized reassuring character description. Positive circumstances are legitimate; the loss is that concrete relationships can disappear while general appraisal occupies the space. Some inflation goes further: the adjacent skills field calls him an `expert` and says he can `laga det mesta i huset`.

## Composition hypothesis, with counterevidence

Both preferred requests and both Martin requests use exactly the same v1 system SHA256:

`14b5407150c870be2730ecad7b686dda39e292abe7227de21263bd43d7e6e16b`

All four use temperature 0.7 and an 8192-token allowance. The shared instruction says:

> Porträtt ska inte referera de tio andra fälten. Fylligheten ska komma från nytt innehåll, inte upprepning.

One hypothesis is that the writer reserves concrete subject matter for specialized fields and treats the first overview as a residual character summary. Permission to develop shared material could remove that pressure. The preferred examples succeeded with the same wording, so it cannot be a sufficient explanation; connected source material, routing, representation and sampling remain confounded.

I independently counted accepted `stages/*/prose.json` field orders and checked them against the accepted receipts' final JSON text: all **44** start with `Porträtt`, followed by the same ten-field order. Runs: `gemma_styleguide_v1_8k` (2), `gemma_styleguide_v2` (2), `gemma_notes_work_v1_replay8` (8), `gemma_canonical_brief_v1_same8` (8), `gemma_full_examples_v1_same8/arms/control` (8), its `demonstration` arm (8), and `gemma_adjacent_statistics_v1_same8` (8). This establishes no causal ordering effect, especially because the preferred two also start with the overview.

## Independent review of the proposed test

The [predeclared 2×2 plan](PORTRAIT_COMPOSITION_EXPERIMENT_2026-11-29.md) isolates reuse permission and overview-last execution with fresh controls for Martin, Rickard and Fredrik. The replacement text matches v1 exactly. Its complete fixed user payloads, unchanged 8192 allowance, twelve-response ceiling, no quality retries, raw-order observation and retained failures make it a useful bounded diagnostic. The order factor properly includes both template movement and an execution instruction; it is not presented as JSON order alone. No blocking design issue found.

Read the complete portraits rather than choosing the best opening. Common details may vary; the test must not turn d04 or any other example into a universal retention checklist. Distinguish invented consequential motives/redemption that change the person from ordinary compatible motivations or warm interpretation. The small, deliberately selected cohort supports an extension decision, not a general quality claim or population conclusion. Default production behavior should remain unchanged until broader evidence supports a change.

## Exact evidence locations

All paths below are relative to the repository. Request payload pointers above refer to the decoded user-message JSON; final text is `/result/texter/<field>` in the sibling `prose.json`.

- Preferred Stig: `artifacts/rich/gemma_styleguide_v1_8k/stages/095f7fa94d2cfc625caef9e793c87902/prose.attempt1.json`; SHA256 `d1d7554c5fe28fb3d7e10627949eb022bf3b587a6b420afecaa4ae3da05bf815`.
- Preferred Julia: `artifacts/rich/gemma_styleguide_v1_8k/stages/e27c54f48a2e00c1ad7f26a76d3e7f60/prose.attempt1.json`; SHA256 `30522c37d047717ec0e2d294a5824dca7f769e6e44ac9987d9d33e8cc249fa3a`.
- Full Martin: `artifacts/rich/gemma_notes_work_v1_replay8/stages/6ae817a8c3c32d8710723db306e19254/prose.attempt1.json`; SHA256 `2ad7a1dface6d6709b309cdb601fa573c5f80c64a6cc8144311c19fc320babb4`.
- Adjacent Martin: `artifacts/rich/gemma_adjacent_statistics_v1_same8/stages/6ae817a8c3c32d8710723db306e19254/prose.attempt1.json`; SHA256 `dc3ce74bde52c369f462c8e2a8e289c76d9db5a1338b3ae4d1252ae33da27ce9`.
- Original projection and coupled corrections: `artifacts/rich/gemma_styleguide_v1_8k/code_snapshot/research/rich_personas/methods/gemma_styleguide_diagnostic.py`, `payload_for` and `prepare`.
