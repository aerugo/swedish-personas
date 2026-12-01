# Nemotron 3.5 Super, 32K output budget: fixed-life character reading

2026-11-29. **All six selected action units survive. This is a clear retention
improvement over Gemma v2, but the full diagnostic is not yet accepted.** The
portraits repeat substantial material, expose register terminology and weaken
some corrected source meanings. Stig's selected education duration disappears.
The model produces more useful concrete prose, with less explicit character
praise, but it has not solved the writing interface.

## Scope and controlled comparison

Codex read both complete portraits: all 22 fields, both skills/interests lists,
the frozen lives, selections and component meanings. The comparison is with the
two Gemma v2 outputs and the user's Fredrik example, not an independent human
panel or another model judge. No additional inference was used for this review.

The run is `artifacts/rich/character_writer_nemotron35_32k`, model
`nvidia/nvidia/nemotron-3.5-super-vl`, default reasoning, temperature 0.7 and
`max_tokens=32768`. The two archived requests differ from Gemma v2 only in
`model` and `max_tokens`: messages and their hashes are identical. `cases.json`
is byte-identical. Base facts, selected components, life records and narrative
selection receipts are identical in the two output pairs. Thus this is a
**model-and-output-budget comparison**, not an isolated model-effect estimate.
It uses one result per person, not repeated sampling.

| Case | ID | Gemma words | Nemotron words | Fields |
| --- | --- | ---: | ---: | ---: |
| Stig Nilsson | `095f7fa94d2cfc625caef9e793c87902` | 516 | 860 | 11 |
| Julia Abied | `e27c54f48a2e00c1ad7f26a76d3e7f60` | 535 | 792 | 11 |

Counts match `narrative_diagnostics.json`: whitespace-separated words across
eleven fields, total 1,652, median 826.0. All 22 fields are single paragraphs.
Length helps some material survive but is not itself evidence of richness.

Two successful requests used 29,674 input and 14,754 output tokens, 44,428 total.
The receipts identify 11,305 of the output tokens as reasoning tokens; these are
included in output usage, not an additional chargeable-token count. Both outputs
passed their first format validation; there were no format retries in this arm.
These totals exclude the earlier failed 7K attempts and instrumented probe. The
failed calls' complete usage is not available, so this is not total campaign
usage or a price quote.

## Same predeclared action-unit test

All six units were available and selected in the unchanged projection. A pass
means the relation and action remain intelligible, not just that a target noun
appears. The prospective threshold is at least five of six, at least two per
portrait, plus Stig's widowhood and education and a whole-portrait quality check.

| Selected material | Nemotron realization | Result |
| --- | --- | --- |
| Stig d04–05, nature photographs → computer/email → children/grandchildren | Skills links photographing frost/birds to handling the computer and sending pictures to children/grandchildren. Plans names “skicka foton och mejl till sin familj”. | Pass across fields; the communication action is explicit. |
| Stig d21, daughter buys theatre tickets | “en pjäs på Dramaten i Stockholm som hans dotter köper biljetter till”, with roughly annual attendance | Pass, including the daughter as actor and the corrected frequency. |
| Stig d19, Valentine's card to daughter | “skickar ett kort till sin dotter på alla hjärtans dag” in background, repeated in food | Pass; repetition is a separate style defect. |
| Julia d05–07, Buster and the tennis ball in the bushes | Care field says she “kastar en tennisboll till honom i trädgården, även om bollen alltid hamnar i buskarna” | Pass, with actor, dog, action and outcome. Placement in health is awkward but does not erase the episode. |
| Julia d16–18, pancake batter with mother | Food explicitly includes mother, whisking, her enjoyment, apron and favourite shirt | Pass; the relationship and reaction missing in Gemma return. |
| Julia d24, helps Leo with Swedish spelling | Introduction names helping Leo with spelling; skills gives the kitchen-table letters and successful reading | Pass, concretely developed. |

**Action-unit subtest: 6/6, three per person**, compared with Gemma's three
semantic passes, one partial and two absent. Stig's widowhood remains explicit,
including age 78. His education is now only “eftergymnasiala utbildning” and its
completion at 23. The supplied **at least three years** is absent everywhere.
Completion age does not establish course duration. The education requirement is
therefore only partially met, and the full prospective diagnostic does not pass.

Julia's high-five and pointing at letters were available but unselected; both
now appear voluntarily. Saga was available but unselected and is absent. Do not
count the high-five as successful enforcement of selection or Saga's absence as
a selected-action failure. The author can use the full compatible life material.

## Whole-portrait reading, all eleven fields

| Field | Stig | Julia |
| --- | --- | --- |
| Porträtt | Furniture, widowhood, past job, children and an adequate pension supply concrete circumstances. Much of this overview is repeated later. The language is plainer than Gemma's “balansen ... fungerar väl”. | Household names and Leo's age are right for the old fixed life. School writing, spelling help, veterinary ambition and named hobbies are specific, but the introduction previews material repeated in nearly every later field. |
| Bakgrund och sammanhang | Timeline, fatherhood, widowhood and card are retained. “två registrerade egna barn” imports a register label. Education duration is lost. Origin → timeline → religion remains the governing sequence. | “sammanboende hushåll” and “två barn i barnställning hemma” expose the source schema. The redundant no-cat/no-small-pet inventory adds little. Membership is given as a fictional personal motive for the already allowed confirmation plan; that motive is not established by the statistics, but is not a proven factual error. |
| Arbetsliv och vardag | Former occupation and union membership are legitimate supplied fiction/assignment. Weekly colleagues and monthly restaurant remain distinguished. Political discussion loses the explicit rare-frequency wording but is not explicitly called frequent. Pension age and solo household repeat earlier facts. | Group writing, mathematics notebook, packed bag, shoes and after-school dog walk are useful activities, directly supported by the chosen fictional life. |
| Kunskaper och färdigheter | Sanding/oiling and photography/computer actions give genuine substance. Public-administration knowledge is a modest compatible elaboration of the already declared former occupation. | Mother and batter, laying the table, kitchen-table reading and high-five retain connected human action. The first two school details and most food material repeat other fields. |
| Intressen | Actual book genres, films, television and nature remain. This field becomes a long list and repeats crafts/watercolours from two others. Weekly film followed by “ofta klassiska svenska filmer” loses the explicit monthly Swedish-film distinction. | Fantasy with a lamp, margin drawings, posters, the jar of stones/shells, puzzles and wildlife documentaries are specific. Fantasy/drawings/posters recur almost wholesale in culture. |
| Planer och ambitioner | Grandfatherhood and continued independence are plausible priorities. Re-listing walking, fika, films, pictures, emails and residence adds mostly repetition rather than another aspect of his plans. | Veterinary ambition and confirmation are repeated, followed by continuation of existing hobbies and the generic “framtiden ... öppen för många möjligheter”. The field is longer than Gemma's but not proportionately richer. |
| Rörelse och idrott | Tuesday/Thursday walks and correct general-health category survive. No sports-club membership and no gambling in the past year turn this into a questionnaire tail; gambling has no evident reason to sit here. | Floorball, parents' car, changing with the team and water after matches stay specific. The dog walk is repeated from workday. |
| Konst och kultur | Annual daughter-bought tickets, museum machines and history periodicals are useful. Watercolours recur. A list of absent cinema/concert/exhibition/dance visits occupies the ending. | Choir practice adds substance. Margin drawings, posters and bedtime fantasy with the lamp largely duplicate interests. |
| Resor och utflykter | The ≥one-week holiday boundary survives. Theatre with the daughter is compatible everyday elaboration, not proof that she attended in the original life. Regular reserve destinations blur the corrected low frequency. “Inga utlandsresor ... nämns” comments on the record rather than the person. | Falun relatives and collecting stones/shells survive. “ger henne chans att uppleva naturen” is a generic benefit appended to adequate content. |
| Mat och måltider | Monthly restaurant, rare wine, herring and new potatoes remain clear. Economic ease is repeated. Valentine's card is copied into the food field without a food-related development. | Pancake-making with mother and the enjoyable whisking are exactly the concrete relational material wanted. Apron, table setting and lunch bag repeat earlier fields almost unchanged. |
| Hälsa och omsorg | General health and non-significant stress are better preserved than Gemma. “enligt eget mått” is awkward provenance language. Crime and billing statements lose source boundaries and feel appended to fill coverage. | Ordinary dental routines are allowed; no unsupported global healthy-child diagnosis is introduced. The dog-ball episode is finally retained, but using the health field for dog play and a second pet inventory makes field allocation conspicuous. |

The skill/interest lists are concrete and match text content. Stig's previous
“digitalt fotografering” grammar error and Julia's “familjehundens Buster” error
are absent. The main language defect is now administrative phrasing and repeated
inventory, rather than those local grammatical mistakes.

## Exact scope checks: defects versus ambiguity

Pointers to life details below are relative to the immutable case's
`life_record`; output pointers are relative to its individual profile.

* **General health fixed.** Stig `/details/26/text` specifies not good **or** very
  good. Both `/texts/sports_persona` and `/texts/healthcare_persona` preserve this
  range. Current non-significant stress/anguish is also preserved; this avoids
  Gemma's categorical no-stress broadening. “inte fetma” does not become “inte
  överviktig”, unlike dev07.
* **Payment meaning broadens.** Corrected `/details/31/text` says no arrears
  **because of lack of money during the past year**, alongside no enforcement
  debt. `/texts/healthcare_persona` says “inga ... problem med att betala
  räkningar i tid”. The cause and time boundary are gone. Current financial ease
  is separately supported but does not establish every kind of payment-timing
  difficulty. This is an unsupported stronger formulation, not evidence that
  the fictional person actually has payment problems.
* **Victimization boundary drops.** Corrected `/details/30/text` covers reported
  victimization for **the eight types in the measure during 2025**. Output says
  “inte uppgett utsatthet för personbrott under 2025”. The year and self-report
  survive, but the finite measured scope does not. It does not claim no crime
  ever; nevertheless it can be read as all personal crime, a broader category
  than the deliberately corrected input.
* **Political frequency becomes unspecified, not proven wrong.** Corrected d09
  says one of the meetings in the last year involved political discussion.
  Output says “Vid dessa tillfällen har de diskuterat ...”, and interests says
  discussions engage him. Neither explicitly says weekly or often. Mark the
  lost precision and plural association, not a demonstrated weekly-frequency
  contradiction.
* **Film and reserve wording are ambiguous regressions.** Corrected d11 separates
  weekly films and approximately monthly Swedish classics. Output makes weekly
  films “ofta” Swedish classics. Corrected d03 moved twice-weekly walks out of a
  nature reserve into nearby woods; travel now calls woods **and reserves**
  “regelbundna mål”, then says he visited a reserve sometime during the year.
  These restore an implication of frequent activity without an exact rate.
  Neither can honestly be coded as an explicit weekly-reserve claim or a
  numerical contradiction. The exact lower frequencies were available and lost.
* **Religion plan gains a fictional causal bridge.** Julia d08 and her
  major-attribute ledger expressly allow a fictional confirmation plan
  independently of membership. `/texts/cultural_background` says “Eftersom hon
  är medlem i Svenska kyrkan planerar hon konfirmation ...”. This new personal
  motive is compatible fictional elaboration, not a proven factual error or a
  new population prevalence claim. It is not established by the statistics;
  membership must not be treated as requiring confirmation. No parents'
  religious faith or church attendance is assigned.
* **Ordinary elaboration remains allowed.** Her preference for the Falun visits,
  Stig's wish to remain independent, modest occupational know-how and attending
  theatre with his daughter do not warrant a demand for a new statistical
  source. Neither character receives the Fredrik example's crime, wealth or
  business. These two ordinary lives need not be made traumatic to improve them.

Stig's “Sedan länge tillhör han inget trossamfund” additionally extends a current
unaffiliated state into a longer history. His old Church departure alone does not
date every possible affiliation, but this can be compatible fictional history;
it is a provenance question, not a proven contradiction. The broad “konsert”
nonattendance also drops the distinction between the measured concert categories.
Neither observation warrants inventing a contrary history.

## Interpretation and next decision

Nemotron gives the same material a more literal, action-based treatment. Mother,
card, ball and successful reading genuinely survive; this is not a noun-count
illusion. It also uses fewer wrappers such as “hjälpsam storasyster” or
“uttrycker sin kreativitet”. That is closer to the useful qualities of Fredrik's
example. However, it tends to reproduce the record broadly and repeatedly,
rather than compose a portrait with forward movement.

Both introductions still start with name, age and household. Both backgrounds
start with origin and continue through family/timeline/religion. The demographic
phrases and “nämns” make the interface visible. Repetition crosses fields rather
than supplying a new dimension of an existing relationship: card twice,
pancake preparation twice, drawings/posters/fantasy twice, school-writing and
mathematics details twice. These are observed cases, not population estimates.

**Accept the action-retention improvement as development evidence; do not accept
the complete writing recipe or production release.** The full prospective
diagnostic still fails education-duration retention, source-boundary and
whole-portrait requirements. No reroll or extra model judgment is needed to reach
that conclusion. A future writing experiment should preserve this action-level
fidelity while addressing repetitive allocation and administrative-language
leakage in the existing call. It should retain the same frozen cases and avoid
turning the six diagnostic actions into mandatory production topics.

This run does not test creation of equally rich new lives, rare-trait retention,
calibrated population distributions or consistency over many samples. It changes
the model and available output budget together. Those limits should stay visible
when choosing the next production direction.

## Receipts

`artifacts/rich/character_writer_nemotron35_32k/editorial_reading.json` records
the exact profile, case, request, manifest, comparison and document hashes, action
dispositions and decision. The files were reviewed without source-code changes.

## Review adjudication, 2026-11-29

The Codex root reviewer narrowed two initial judgments to respect the user's
permission for compatible fictional elaboration. Julia's new personal motive
connecting membership and her already established confirmation plan is not a
proven fact error; it must not become a statistical rule requiring members to
seek confirmation. Stig's longer unaffiliated history is likewise a provenance
question, not a demonstrated contradiction. The initial reading and JSON are
preserved under `editorial_history/` in the run directory. This adjudication
changes neither output nor selection nor the education, style and source-scope
findings. The action-retention and overall acceptance decisions are unchanged.
