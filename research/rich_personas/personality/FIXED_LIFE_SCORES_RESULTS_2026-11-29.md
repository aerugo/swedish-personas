# Fixed-life writer diagnostic: direct Big Five scores

The [predeclared diagnostic](FIXED_LIFE_SCORES_PLAN_2026-11-29.md) completed
two new Gemma Swedish-guide v1 writer calls. It used the *exact* archived 0.25
base, life, work, relationship context, narrative anchors, passage selection
and background entrypoint for [Sofia](../../../artifacts/rich/fixed_life_bigfive_scores2/013bbc7a712af8a0b98ffdea5c02aa11.json)
and [Fredrik](../../../artifacts/rich/fixed_life_bigfive_scores2/ef1fed232ad9ad508452b72d443a7220.json).
Request comparison confirms the same model, system prompt, temperature and
8,192 output limit; removing the single new `personality_big_five` item from
`statistiska_ramar.endast_kontroll` makes each user payload identical to its
archived control. Both output receipts were saved. One response per person is
stochastic evidence, not a causal estimate.

| Person | Control / scores-only-writer words | Reading |
| --- | ---: | --- |
| Sofia | 719 / 724 | The direct score constraint does not produce a convincing high-neuroticism-specific scene. It still defines her through calm handling, strength, balance and nature-as-stress-treatment. The new output has clear Swedish failures: `make` for Sofia, `Hemvid` and `hushållssyrorna`. It repeats a migration-as-personality explanation. |
| Fredrik | 716 / 703 | The high conscientiousness/lower agreeableness scores do not yield a distinct concrete reaction. The new portrait remains a generic reliable policeman/family man with mandatory dance-as-vent, and introduces `lagföring` as if it were a police skill. It keeps the work-stage title in a corrected spelling, `poliskonstapel`, but the underlying work record still says `Poliskonstable`. |

The same lexical screen gives calm/security 6→4 for Sofia and 3→4 for
Fredrik; order 2→2 and 1→1; routine/structure 1→0 and 2→2; precision stays
zero in both pairs. This neither establishes a motif reduction nor reveals
useful new conduct. In contrast, the full 0.26 recipe raised precision to seven
occurrences across the three matched people. That suggests much of the
precision increase arises upstream in newly generated life/work material, or
from interaction with it, rather than inevitably from the writer seeing scores.
It does **not** isolate the effects of the scores-only sketch, which was not in
this writer request.

Decision: do not make the direct five-score constraint a release requirement
for the writer on this evidence. Keep the numeric sampler as experimental
structured variation. Next test a life representation that offers low-stakes,
observable actions and reactions without encoding a score as anxiety,
perfectionism, hostility, therapy or a moral lesson. Retain source facts,
significant history and enough material for a rich portrait. The work-title
and Swedish-language defects need their own gates.
