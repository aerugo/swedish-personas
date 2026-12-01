# Character writer v2: two fixed-life portraits

2026-11-29. **Decision: reject this version as the solution.** The richer input
restores substantial character detail, especially for Julia. It does not meet the
predeclared retention threshold, reproduce the Fredrik example's directness, or
preserve every corrected measurement boundary. This is useful development
evidence, not a failed claim that the people themselves are believable.

## Scope and method

Codex read all 22 text fields, both lists, both reconciled life records and their
saved selection receipts. Comparison covers the same two dev07 portraits and the
user's Fredrik passage reproduced in `writer_character_sv_v2.txt`. This is an
editorial reading by the coding agent, not an independent human panel, a blinded
comparison or another inference-based judge. No additional inference was used.

The two calls used `nvidia/google/gemma-4-31b-it`, the richer dev05 lives with
explicit logged corrections, and unchanged statistical assignments. They reused
dev07 anchor selections and projected passage selection onto the old lives. Both
the life material and writer prompt differ from dev07, so the observed gain
cannot be attributed to either intervention separately. Neither case tests a
rare criminal history or a population distribution.

| Case | ID | Dev07 words | V2 words | Fields | Supplied life details |
| --- | --- | ---: | ---: | ---: | ---: |
| Stig Nilsson | `095f7fa94d2cfc625caef9e793c87902` | 489 | 516 | 11 | 34 |
| Julia Abied | `e27c54f48a2e00c1ad7f26a76d3e7f60` | 446 | 535 | 11 | 35 |

Words use the run's whitespace-separated count across the eleven fields. Both
outputs have eleven single-paragraph fields. The recorded total is 1,051 words;
median 525.5. Completeness and length are not quality acceptance.

## Predeclared action-unit check

The prospective test in `NEXT_RETENTION_EXPERIMENT.md` requires at least five of
six action/relationship units, at least two per portrait, plus Stig's widowhood
and education. It allows semantic realization rather than literal copying. Every
unit below was available and selected in the frozen old-life projection.

| Selected input | Actual output | Editorial disposition |
| --- | --- | --- |
| Stig d04–05: photographs frost/birds, uploads pictures to his computer and emails children/grandchildren | Travel names “fotografering av frost på löv och fåglar”; skills says “hanterar datorn för att dela sina bilder med familjen”; portrait identifies children and grandchildren receiving digital pictures | **Semantic pass with compression.** Photograph → computer → family-sharing survives across fields. Email specifically is lost. This generous pass does not require the literal word *mejl*. |
| Stig d21: daughter buys theatre tickets | “återkommande besök på Dramaten i Stockholm, oftast via biljetter från hans dotter” | **Pass for relationship/action.** Daughter-provided tickets survive. Annual frequency is less precise, discussed below. |
| Stig d19: sends daughter a Valentine's card | Portrait says “små gester”; no card or Valentine's action appears in any field | **Absent.** General warmth does not express this act. |
| Julia d05–07: Buster, brushing/walks, tennis ball ends in bushes | Buster, brushing and walks appear in portrait; no ball, throwing or bushes | **Absent as the selected ball episode.** Dog-care detail survives, so this is not loss of the entire dog material. |
| Julia d16–18: makes pancake batter with mother, likes the whisking, protects favourite shirt | “Julia hjälper till att vispa smeten med elvisp och använder ett förkläde för att skydda sin favorittröja från stänk.” | **Partial.** Specific preparation and object survive; the mother and shared action are lost. The text does not identify whom Julia helps. |
| Julia d24: helps Leo with Swedish spelling when he gets stuck | Skills names Leo, “peka ut bokstäver” and “hjälpa Leo med svårstavade ord i läsboken” | **Pass.** Actual assistance survives the added competence praise. |

Result: **3/6 semantic passes, 1 partial, 2 absent**. Even the more permissive
reading that counts the pancake preparation without its mother reaches only 4/6.
Stig has two passes, Julia one plus the partial. The predeclared threshold fails
under either interpretation; there is no reason to change it after the call.

Stig's widowhood is explicit in two fields, including becoming a widower at 78.
His education is explicitly “eftergymnasial utbildning på minst tre år”. That
category survives, although the additional “akademisk bakgrund” goes beyond its
institutional specificity. Widowhood does not become compulsory grief or a
trauma plot, which is appropriate.

Julia's Saga (d04) was available but **not selected**. She nevertheless appears as
the close friend Julia sits with at lunch: a real improvement in relational
specificity. Her pointing at letters (d25) also appears voluntarily. The high-five
(d26) was available but not selected and is absent. Its omission is recorded
separately, not counted as a selected-unit failure. Selection is therefore not a
strict output filter, and its presence does not guarantee realization.

## Reading across all eleven fields

| Field | Stig | Julia |
| --- | --- | --- |
| Porträtt | Old furniture, widowhood, children and picture-sharing give substance. “lugnt och strukturerat liv”, “värdesätter sina nära relationer” and a well-functioning “balans” turn the opening into a positive appraisal again. | Named Leo and Buster and real dog care replace dev07's generic responsibility. “hjälpsam storasyster” and the final sentence about school demands, sporting tempo and a “passion” still advertise a character rather than describe one. “familjehundens Buster” is a grammar error. |
| Bakgrund och sammanhang | Education and widowhood survive. A compact origin → education → religion → marital-history inventory remains; it does not develop a relationship. | Origin → nuclear family → church → confirmation inventory. The confirmation plan is now explicitly declared fiction in the input, so retaining it is valid. No new baptism/church-attendance story is added. |
| Arbetsliv och vardag | The municipal civil-administration occupation is present in the old life ledger, not newly inferred here. Retired union membership and switching off the phone for films are useful. The film routine feels appended to this field, with “fullt fokus på berättelsen” supplying a generic benefit. | Blue mathematics notebook, computer group work, lunch with Saga and laying the table provide several concrete settings. This is substantially fuller than dev07's unspecific activities. |
| Kunskaper och färdigheter | Sandpaper, linseed oil and a bedroom worktable show actual handwork. “har ett öga för detaljer” and “behärskar ... modern digital fotografering” are ornamental evaluations, but do not erase the actions. | Flute, electric whisk and help with spelling supply actual abilities. “gott handlag”, “effektivt” and “förmågan att pedagogiskt” add unnecessary competence praise. The spelling interaction still survives. |
| Intressen | Historical biographies, political analysis, history periodicals, technical museums, British crime series and WWII documentaries replace generic cultural consumption. It is still a catalogue, but a useful one; not every field needs a scene. | Fantasy, iPad puzzles, glitter case, a jar of collected stones/shells and wildlife documentaries establish distinct pursuits. These ordinary inventions were already in the supplied life and are permitted. |
| Planer och ambitioner | Two sentences of generic preservation: no career ambitions, health and an “engagerad morfar”. The underlying wish to remain a grandfather is valid; the field mainly adds evaluation. | Veterinary ambition is specific and available in the life. Confirmation is repeated from background; “fortsätter att utveckla sina kunskaper” is a standard developmental closing. |
| Rörelse och idrott | Exact Tuesday/Thursday woodland walks remain, compatible with the reconciled input. The second sentence repeats mobility and independence. “För att hålla kroppen igång” retains the familiar purpose-first format. | Actual floorball twice weekly, parents driving, changing with the team and water after matches. The neutral water detail is inherited, not a source-derived requirement that every child behave healthily. |
| Konst och kultur | Daughter's theatre tickets and occasional watercolours survive. Annual theatre frequency becomes vague “återkommande”; this can mean annual recurrence and is not proof of a contradiction. | Margin drawings, bedroom posters and choir practice survive. “uttrycker sin kreativitet” is a generic wrapper around adequate specifics. |
| Resor och utflykter | The corrected ≥one-week holiday boundary survives exactly. Photographing frost and birds supplies a concrete local excursion. No need to turn the absence of longer travel into poverty. | Falun-area relatives and collecting stones/shells survive. Travel and interests share the collection, but supply different context; this is acceptable connection rather than wholesale repetition. |
| Mat och måltider | Sunday fika is correctly distinguished from monthly restaurant lunch. Herring and new potatoes finally provide actual food. “Alkohol intar han” is bureaucratic Swedish. | Pancakes, whisk, apron and favourite shirt replace dev07's empty family-meal paragraph. The mother's involvement and Julia's enjoyment of whisking disappear. The lunch backpack is legitimate unselected material. |
| Hälsa och omsorg | The corrected general-health boundary is weakened again and the stress measure becomes absolute absence; see exact reconciliation below. Tobacco is current non-use rather than lifetime abstinence. Audiobooks being easier on his eyes is preserved ordinary preference, not a diagnosed eye condition. | Toothbrushing and dental visits remain ordinary established routines. V2 avoids dev07's ungrounded blanket “frisk ... mår bra”. “goda rutiner” still evaluates them. No assigned child diagnosis is invented. |

## Faithfulness and reconciliation

JSON paths below are relative to each frozen case in `cases.json`, or to the
named output profile under `profiles/`.

1. **Stig general-health boundary lost again.** Reconciled
   `/life_record/details/26/text` says “inte ... bra eller mycket bra”. The
   projected `health_good_general_health` independently says the same. Output
   `/texts/healthcare_persona` says only “inte ... mycket bra”. That is a weaker
   statement, leaving *bra* possible. It is not an explicit claim of good health,
   but it fails to preserve the negative category despite the logged correction.
2. **Stig stress absence is stronger than the input.** Reconciled
   `/life_record/details/25/text` says “ingen betydande stress eller ångest för
   närvarande”; the stress projection says not quite/very stressed. Output says
   “upplever varken stress eller ångest”. The anxiety projection reports no such
   symptoms, so anxiety absence itself is not the issue; categorical no stress
   exceeds the narrower stress measure. Present tense is not a lifetime claim.
3. **Education category survives with an unsupported label.** Output background
   adds “akademisk” to ≥3-year postsecondary education. The category does not
   alone establish university rather than another postsecondary institution.
   This wording also occurred in dev07, but it is absent from this corrected
   life input: it is regenerated drift, not a fact inherited from the fixed life.
4. **Frequency omissions are not automatically contradictions.** Daughter's
   tickets remain but annual theatre attendance becomes “återkommande”. Weekly
   film versus monthly Swedish film also loses precision. Neither wording
   explicitly asserts a conflicting frequency. In contrast, restaurant monthly
   versus social weekly and the holiday-duration boundary survive clearly.
5. **Preserved fictional material is allowed.** Stig's former occupation and
   church departure, Julia's school year, Buster, Saga, flute and confirmation
   plan have supplied fictional/model-prior provenance. These should not be
   rejected merely for lacking an individual statistical source. Confirmation
   here is not deduced solely from membership. The future plan does not assign
   religion or attendance to her parents.

The output lists match visible abilities/interests, but Stig's skill item
“digitalt fotografering” has incorrect agreement; *digital fotografering* would
be grammatical. “familjehundens Buster” is another clear local language error.
Neither was in the reconciled life. These are evidence against treating schema
validity or a short forbidden-phrase scan as Swedish-language acceptance.

## Style, learning and disposition

Both introductions still open with name, age and home; both backgrounds begin
“är född och uppvuxen i Sverige” and include religion. Both ambition fields use
two sentences. These are observed similarities in **two cases**, not a corpus
prevalence claim. V2 is more specific than dev07, particularly for Julia, but the
writer retains the field-driven summary skeleton and positive evaluative voice.

Fredrik's example uses ordinary verbs to report work, relationships and practical
actions. V2 repeatedly supplies a judgment first or last: “hög grad av psykiskt
välbefinnande”, “balansen ... fungerar väl”, “hjälpsam”, “engagerad”, “gott handlag”,
“uttrycker sin kreativitet”. Some contentment and caregiving already belong to
the lives; there is no requirement to invent conflict. The defect is replacing
or padding the actual evidence of a relationship with praise, especially when
the selected card or ball episode is omitted. No crime, wealth or consultancy
facts have leaked from the Fredrik example into these two portraits.

The clearest diagnostic gain is that fuller compatible material can survive:
Saga, dishes, schoolwork, floorball, woodwork and tickets return. The clearest
remaining failure is the writing boundary: fully selected concrete material can
still be omitted or reduced to a disposition despite being present in the exact
request. Restoring a large life-detail count alone therefore cannot solve it.

Keep these fixed cases as a compact retention test, with the same acceptance
definition and no rerolling selected details to manufacture a pass. The next
design decision should address how the existing writer uses connected actions
and their participants. This result does not justify generating another full
cohort, mandatory hardship, a new small menu of narrative templates or an
additional model judge. It also does not establish that the richer life stage
has been solved: this run supplied reconciled older lives rather than generating
new ones. Root owns the next experiment decision.

## Receipts

The machine-readable companion `artifacts/rich/character_writer_v2/editorial_reading.json`
binds this reading to `profiles.jsonl`, both individual profiles, `cases.json`,
the manifest, diagnostics, prospective test specification and prompt. Exact
hashes and the action-unit dispositions are stored there. Statistical assignments
are unchanged in both outputs. Recorded inference usage is two prose responses,
29,275 input tokens and 2,225 output tokens, 31,500 total; it is not a cost quote.
