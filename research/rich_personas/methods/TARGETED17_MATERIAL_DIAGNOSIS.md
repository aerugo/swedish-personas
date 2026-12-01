# Targeted 0.17: where usable portrait material is lost

2026-11-29. Read-only diagnosis, not a promoted recipe or population conclusion.
The preferred Stig/Julia and completed Anneli, Christer, Elias and Olof use the
**exact same v1 writer system SHA** `14b5407150c870be2730ecad7b686dda39e292abe7227de21263bd43d7e6e16b`.
Their complete user inputs are not identical: people, life material, statistical
projection, metadata and entrypoints differ. The preferred pair reused older
material; its manifest explicitly records three user-directed Stig corrections.
They are positive references, not untouched controls. All four current portraits
and all six material lists were read; source quotations below were checked.

## Five observations

1. **The useful unit is often a connected action, not another topic.** Stig’s
   `life_record.details[3–4]` (d04/d05) connects “frost på löv eller fåglar” to
   “skickar dem i mejl till sina vuxna barn och barnbarn”. Julia’s `[24–25]`
   connects “pekar med fingret på bokstäverna” to “Ger Leo en high-five”. The
   final portraits retain those connections. Specific camera subjects, gestures
   and family exchanges are **fictional elaboration**, not observations from
   SCB. In current Christer, d06 similarly connects Linn’s photographs to his
   painting and survives. Richness does not require conflict or an unusual event.

2. **Some current material already supplies the narrator’s flattering conclusion.**
   Anneli d20 says education has “format hennes analytiska sätt att se på politik”;
   d22 explains contentment “tack vare sitt starka sociala nätverk”. Her final
   overview expands that into “en lugn analytisk skärpa” and a balanced life.
   This is not solely a final-writer invention. Conversely, Elias d04 merely says
   he “tycker bäst om naturvetenskap”; final `skills_and_expertise` adds a special
   aptitude and chemical precision. Both upstream evaluative material and
   downstream amplification exist. Removing warmth is not the proposed remedy.

3. **The input has room for activities but often stops before the useful specifics.**
   Olof d09 offers “hjälper till med praktiska uppgifter” and d10 “engagerad i en
   intresseorganisation”. They reach the health field as equally generic help.
   His work has an actual operation: d03 says “justera ledskenorna med
   inställningsnycklar” when changing bottle size. The final work section retains
   the 500 ml to 1 litre change and tools. Its tools and workplace choices are
   established fictional work elaborations constrained by real tasks, not
   measured personal skills. The difference within one portrait is stronger
   evidence about usable specificity than comparing adult and child word counts.

4. **Selection has not physically removed most of this material.** The table is
   a receipt inventory, **not a quality score**. Both prioritized and unprioritized
   notes appear in `berattelsematerial`. Julia’s d25/d26 high-five chain,
   Christer’s d06 photos and Olof’s d03 bottle change are unprioritized but survive.
   All 15 Elias notes are visible; most of his distinctive everyday notes are
   unprioritized, yet homework, siblings, marbles and the train trip reach prose.
   Anneli’s 21 prioritized notes out of 22 leave little distinction in emphasis,
   but that observation alone does not establish an attention mechanism.

| Person | Life notes | Notes actually shown | Marked prioritized |
| --- | ---: | ---: | ---: |
| Stig | 32 | 25 | 16 |
| Julia | 35 | 35 | 24 |
| Anneli | 22 | 22 | 21 |
| Christer | 25 | 25 | 20 |
| Elias | 15 | 15 | 6 |
| Olof | 30 | 28 | 22 |

   Stig’s seven omitted notes concern absence/nonuse, including religion,
   smoking, stress, gambling, victimization, arrears and a long holiday. Olof’s
   two omitted notes are church nonmembership and no library visit. These are
   not evidence that the writer was denied the relationship/action examples.
   Do not respond by promoting every note or demanding every sampled trait.

5. **Bad material can survive faithfully, and good material does not guarantee
   good prose.** Elias’s d06 contains `fotbollsラグ`; the sports field copies it.
   Anneli’s life d16 already softens inability to afford regular paid leisure
   into avoiding expensive hobbies; the final text repeats that change of scope.
   Her source remains `ulf_paid_leisure=cannot_afford`. Christer’s general-health
   error instead appears in the writer, despite the correct constraint.
   These are separate defects from insufficient detail. The old references also
   contain decoration, praise and factual imprecision; reproducing every feature
   of them would reproduce known weaknesses.

## One bounded next experiment: controlled person-specific material enrichment

**Question:** Does supplying more usable ordinary fiction improve the complete
portrait with the current writer, before attempting to automate another method?
This is a feasibility diagnostic, not a proposed manual production workflow.

Use Anneli, Elias and Olof as explicitly reused development cases. Before any
calls, author and review a small change set **only to existing
`fictional_elaboration` note texts** that currently end at a vague activity or
explanation. Make existing activities/relationships more particular where that
serves the person. Preserve all source assignments, fixed life/household/history,
major attributes, established work, IDs, anchors, significance, priority flags,
note order and entrypoint instruction. Keep the chosen entrypoint note unchanged.
Rebuild any duplicate detail-text mirrors without rerolling priorities, so the
writer receives one consistent version. Leave already useful details intact.
No new identity, illness, crime, family event, emotional arc or source frequency;
no field coverage target, required scene, trouble, minimum detail count or
compulsory meal/friend. An unchanged note is allowed. Log the exact old/new text
and why each added detail is compatible fiction. A source conflict that cannot
be isolated from this test remains visible in both arms; do not silently repair
it while claiming an enrichment-only effect.

Generate one fresh control and one enriched-input portrait per person:
**six writer calls**, exact v1, temperature 0.7 and 8192 tokens and the existing omitted
thinking option, same request representation. No extra life or judge call and
no routine second writer in production. This changes the **person’s actual
editable material**, unlike demonstrations about other people, moving material,
reformatting statistical frames, continuous-account generation or decoding.
Do not rerun or promote those failed prior candidates.

Read all 11 fields and both lists with arm labels masked. Record whether the new
ordinary details are used as actions/relationships or merely turned into more
praise; judge the whole portrait, repetition, source fidelity, omissions and
Swedish. Require clear gains for at least two cases, including Elias, and no
material regression in the third before advancing the hypothesis. A failure
stops this mechanism. A success would establish a limited transfer capability,
**not** prove that the life generator can create such material consistently;
that would need a separate generation test. This is a proposed test, not an executed result. No code, prompt default or
generated biography was changed.

## Frozen evidence

Paths below are repository-relative. For every receipt, the writer input is
`JSON.parse(/receipt/request/messages/1/content)`; note references point into
`/berattelsematerial` by stable `id`. Life references are in the paired profile’s
`/life_record/details`; final prose is under `/texts`. SHA256 binds the exact
files used, not a newly reconstructed prompt.

- Stig profile: `artifacts/rich/gemma_styleguide_v1_8k/profiles/095f7fa94d2cfc625caef9e793c87902.json` — `cde8239d1c48adf823c312a27f93ddcada9b40f71225a4f5cfa07f3ad1fda945`
- Stig writer receipt: `artifacts/rich/gemma_styleguide_v1_8k/stages/095f7fa94d2cfc625caef9e793c87902/prose.attempt1.json` — `d1d7554c5fe28fb3d7e10627949eb022bf3b587a6b420afecaa4ae3da05bf815`
- Julia profile: `artifacts/rich/gemma_styleguide_v1_8k/profiles/e27c54f48a2e00c1ad7f26a76d3e7f60.json` — `488bf1dc6fbf86b46973bacd0e6021edd1ab05775e2f15c707f463f63b946d8f`
- Julia writer receipt: `artifacts/rich/gemma_styleguide_v1_8k/stages/e27c54f48a2e00c1ad7f26a76d3e7f60/prose.attempt1.json` — `30522c37d047717ec0e2d294a5824dca7f769e6e44ac9987d9d33e8cc249fa3a`
- Anneli profile: `artifacts/rich/gemma_v1_targeted17_check/profiles/9f0b631d7ac580aa1345b6fd0b5a0ee0.json` — `07c92844945177c3b95f59c1f846fe1577a4493902aadebc81433946c018cc2b`
- Anneli writer receipt: `artifacts/rich/gemma_v1_targeted17_check/stages/9f0b631d7ac580aa1345b6fd0b5a0ee0/prose.attempt1.json` — `8907fab45068c9ff27003aaaa390dd4d76ea792abcae717f1cffce0371f8d2ef`
- Christer profile: `artifacts/rich/gemma_v1_targeted17_check/profiles/004897374f1d38220ddd4a544481e499.json` — `a5f4f5458737311463a4229c78a5527fa68a69e5ad5ac0e1efe3d6ea383c6183`
- Christer writer receipt: `artifacts/rich/gemma_v1_targeted17_check/stages/004897374f1d38220ddd4a544481e499/prose.attempt1.json` — `52d9d4331bc7b35672d90b8c49147a9c5c500e2288b13274e4aa0c2fea3e1433`
- Elias profile: `artifacts/rich/gemma_v1_targeted17_check/profiles/6def08c10a9353711fd04ba74a761e5e.json` — `c0a0a4d6c9b58f6e723e3d7ff5a4c402930d6351e379410fd40ab29db75394bc`
- Elias writer receipt: `artifacts/rich/gemma_v1_targeted17_check/stages/6def08c10a9353711fd04ba74a761e5e/prose.attempt1.json` — `5ebf7db53ced4d2e172b69a7e94a53bdf9b5552e2073c2144883f479a9620581`
- Olof profile: `artifacts/rich/gemma_v1_targeted17_check/profiles/9155bca38a801fbe2650717a65b0be49.json` — `1524bbfd90daef0d2cb4976a80e09ea210a811bd2cd5829b3dc7b2a927cda9a4`
- Olof writer receipt: `artifacts/rich/gemma_v1_targeted17_check/stages/9155bca38a801fbe2650717a65b0be49/prose.attempt1.json` — `6fb126f8bcc0a52d24463890b5e1ce887bfe2641ffbad3fecf960350b572437c`

Preferred provenance: `artifacts/rich/gemma_styleguide_v1_8k/manifest.json` — `80b075ace6bc046fb49379b74057f980a2dda3b999e274173d55a364d56abaff`.

Prior limits checked against [continuous-life results](CONTINUOUS_LIFE_RESULTS_2026-11-29.md), [material-position results](MATERIAL_POSITION_RESULTS_2026-11-29.md), [full-demonstration results](FULL_DEMONSTRATION_RESULTS_2026-11-29.md), and [decoding results](DECODING_RESULTS_2026-11-29.md). Existing `rich_material.py` already requests connected concrete notes: another general instruction to be vivid is not the proposed intervention.
