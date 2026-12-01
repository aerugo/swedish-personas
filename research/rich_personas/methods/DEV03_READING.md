# Independent reading of dev03_smoke

Status: dev03 run complete; one complete profile, two life-schema failures and one final-review validation failure. Martin's profile and Anton's staged prose have been read across all eleven fields. This is a direct reading by the coding agent, not an additional inference evaluation, a human panel, or population validation. No generated artifacts were edited. Findings below distinguish preliminary life records from accepted repairs, staged prose and accepted final reviews.

## Comparison scope

Four base IDs are held fixed between dev02 and dev03: Stig (84), Julia (11), Anton (26), and Martin (51). Dev02 produced three complete profiles; Anton failed before final prose. Dev03 changes component sampling through resource coupling, health and household assets, as well as prompts and assessment. Changes in a person's economy or assets therefore cannot be attributed solely to writing quality. This is a diagnostic development comparison, not a controlled style ablation or representative population sample.

Compared with the frozen style targets, useful richness means connected relationships, routines, concrete work or school activities and meaningful material across all eleven fields. It does not require an unusual hobby, hardship, a positive lesson, or every sampled component to appear in the prose.

## Preliminary life records

### Stig — 095f7fa94d2cfc625caef9e793c87902

Source: `artifacts/rich/dev03_smoke/stages/095f7fa94d2cfc625caef9e793c87902/life.attempt3.json`.

There is more usable material than in dev02: a plausible previous archivist career, a named former colleague, wood carving, a concrete preferred meal and a camera routine. Choosing a previous career despite a null current occupation is permitted fictional elaboration. A tablet, step counter, specific meal and camera do not require separate prevalence evidence.

Material source/ledger problems remain in this preliminary record:

- Daily nature-reserve walks conflict with reserve visits less often than quarterly; ordinary outdoor walks could retain the daily routine without changing the reserve frequency.
- Political discussion at monthly lunches conflicts with the less-than-quarterly political-discussion measure when presented as the current routine.
- `Har inga skulder` exceeds absence of an enforcement-debt record. The latter does not exclude a mortgage or ordinary credit.
- Current non-smoking/non-snus/non-vaping is expanded to a longer history; no past-year gambling is expanded to `aldrig`. The explicit measurement windows should survive.
- A daughter, grandchildren and an owned summer cottage enter details outside the major-attribute ledger. These are permissible modeled additions, but the claimed provenance should say so.
- A newspaper and streaming subscription are home expenditures, not an explanation of the sampled paid leisure **outside the home**. Components need not all be verbalized, but these expenditures cannot be treated as a derivation of that measure.
- Subjective ease making ends meet is described as `Goda marginaler`, while the editor additionally calls him `välbärgad`. These are stronger economic interpretations than the measure itself.

This person has not yet reached semantic audit or final prose. The recorded failure is a schema failure: newly added details refer to earlier existing detail IDs, which the current validator rejects. Those references are not a content contradiction. The first attempt also omitted material for two fields; subsequent attempts supplied it.

### Julia — e27c54f48a2e00c1ad7f26a76d3e7f60

Source: `artifacts/rich/dev03_smoke/stages/e27c54f48a2e00c1ad7f26a76d3e7f60/life.attempt3.json`.

The preliminary life is noticeably richer and more age-appropriate than dev02: school group work with Maja, English vocabulary difficulties, drawings in a maths notebook, dog walks, saving for riding clothes, Minecraft with friends and everyday interaction with Leo. The dog is now a sampled household asset; breed and name are ordinary elaboration. These details create material for eleven fields without requiring adversity.

Some choices remain conventional (fantasy, riding, pink belongings), but conventional preferences are not themselves defects, and an unusual detail should not be forced in to make her acceptable. The stronger improvement is that professional_persona can concern a school day rather than selling drawings to parents. A villa, regular riding and extra school travel are fictional socioeconomic additions, not direct consequences of living on Lidingö. Orthodontic treatment is a new modeled health detail that should be visible in the major-attribute ledger if retained.

The run has recorded a schema-induced failure on four legitimate references from details to other existing details. There is no final prose or semantic review for this person yet; no style success is claimed from the life record alone.

### Anton — 0a3d014767d88a6343e621adbad7091f

Sources: `artifacts/rich/dev03_smoke/stages/0a3d014767d88a6343e621adbad7091f/life.json` and `life_audit.json`.

The life supplies a relationship, craft workspace, science-fiction reading, cooking, friends and a cultural celebration without treating nonbelief and Ramadan celebration as incompatible. This is useful ordinary fictional substance. His migration ground is the latest registered ground, so arrival as a refugee is an assumption rather than an exact historical derivation.

The initial semantic audit correctly catches:

- A political discussion attached to the no-discussion-in-reference-year state.
- `Aldrig rökt eller snusat` from current non-use.
- Podcasts incorrectly anchored to the audiobook measure.
- Swedish TV series incorrectly anchored to the Swedish-film measure.

Remaining issues it does not surface:

- Photographs `några gånger i månaden` exceed the sampled quarterly-but-not-monthly frequency.
- Job-seeking is introduced from unknown current occupation/employment. It is allowed modeled world-building, but should be recorded as an important modeled status rather than becoming an established base fact without a ledger entry.

The gym routine merits clarification, not automatic rejection: paid leisure is not sampled, but the text does not establish that the gym costs money. A free arrangement could be coherent. The audit appropriately accepts ordinary meals, relatives, a boat trip and a budget app as fiction rather than rejecting them for lacking separate statistics.

### Martin — a0f956766f923afa05115fc92444cd19

Sources: `artifacts/rich/dev03_smoke/stages/a0f956766f923afa05115fc92444cd19/life.json` and `life_audit.json`.

The life has useful work-specific and ordinary detail: an early shift, home strength training, food-industry knowledge, Karin, reading to visiting children, volunteer roles and a boat borrowed from a friend. Home exercise and borrowing a boat now avoid implying an expensive gym or owned boat. The alcohol and gambling statements preserve their one-year scope. Stress coexists with good self-rated general health; this is not automatically contradictory.

The initial audit usefully notices grandchildren without a corresponding major-family ledger entry. Grandchildren imply children but are not biologically implausible for this age. The solution can be to disclose and develop that modeled family history, without replacing it with nephews merely to minimize fiction.

The audit calls amateur theatre `för några år sedan` a **major direct contradiction** of theatre participation in the reference year. This is overstated: past and recent participation can coexist. The concrete defect is anchoring the older event to a one-year observation. The old event can remain as fiction with that anchor removed, or the recent participation can be added separately. The component does not force the old event's date to be rewritten.

## Repaired life records

### Anton

The repair changes the four flagged passages: it includes both Swedish films and series, replaces podcasts with an audiobook, changes lifetime tobacco negatives to current non-use, and replaces a political discussion with reading the news. All four adjudications choose `fix`. The ordinary podcast detail could also have been kept as fiction by removing its erroneous audiobook anchor; repair instead makes the content conform to the component.

The after-repair audit introduces a consequential false positive. It calls the **unchanged** Ramadan celebration a major contradiction with nonbelief, although the initial audit explicitly accepted that combination. The detail already describes a `viktig social punkt`, not religious belief or observance. The supplied sources independently assign nonbelief and celebration, and the fictional social explanation is coherent. The auditor invents religious motivation in its interpretation of an accurately quoted sentence.

The same audit calls reading several books monthly contradictory to reading at least weekly. The two are compatible: reading rate and books completed are different quantities, and completion rate is ordinary fictional elaboration, not an empirical estimate. It also objects to helping at a relative's school celebration rather than celebrating: that is at most an ambiguity about participation, not a logical contradiction. These objections should not force the portrait back into verbatim survey categories.

The observation about `aldrig kyrkor` is sound as a warning against deriving lifelong attendance history from nonmembership and nonbelief. The computer-purchase objection has a valid provenance point but the detail is already labeled fictional elaboration: an anchor can be an enabling condition, not necessarily a claim that every word was measured. The system needs to distinguish these relationships explicitly rather than treating all supporting anchors as exact derivations.

### Martin

The repair follows both suggestions: grandchildren become nephews/nieces, and the earlier theatre event moves to spring of the reference year. Both are marked `fix`. The result can be coherent, but this is evidence that an overstated review can erase a valid modeled family history and rewrite chronology instead of repairing source attribution. The allowed `retain` adjudication is unused in these two repairs. No claim about the overall frequency of that behavior is possible from two cases.

## Final prose across all eleven fields

### Anton: prose available, final independent review rejected

All eleven prose fields have now been read from `stages/0a3d014767d88a6343e621adbad7091f/prose.json`. There is no completed dev02 prose for this ID to compare.

The prose contains 471 words across eleven fields and is coherent and substantially more than a sparse statistics-only sketch. It preserves a partner, friends, craft space, reading, a boat outing and practical employment goals. It does not impose a trauma narrative because he has refugee status. Nonbelief and Ramadan celebration are naturally combined as a social occasion; the after-repair audit's religious contradiction is absent from the actual text. The writer also avoids the inflated lifetime smoking claim and drops the problematic numerical photography frequency.

However, richness is still mostly a breadth of activities. Several passages remain generic: `traditionella rätter från Kosovo`, `praktiska förmåga`, `stabilt liv`, `känner sig trygg i sin vardag`. The partner is unnamed, no actual craft project is developed, and professional_persona and career_goals largely repeat the same job-seeking goal. Skills and arts repeat documenting crafts. Compared with the frozen targets' concrete shared routines and objects, the portrait needs more connected detail rather than more sampled traits or an unusual event. The school-relative and mother relationships in the life record are omitted; this is allowed, but their relational material could have replaced repetitions.

The Swedish is generally plain and understandable. `Underhålla sitt svenska språk` is less natural than a concrete description of language practice, and `traditionella rätter`/`finare middag` remain placeholders. There is no florid praise resembling the original Pollyanna example, although generic statements of stability and practical ability persist.

The job-seeking status remains disclosed in the life details but absent from its major-attribute ledger. The final text follows that life detail; it is not a new unsupported final-stage attribute. That distinction matters when assessing reviewer flags.

The final independent review failed its evidence-location validation on all three attempts. The same two life-detail paths are off by one (d32 points to array index 32 rather than 31, and d25 to 25 rather than 24); another quotation changes `Han upplever` to `Anton upplever`. Those are real citation errors and should remain visible as rejected assessment receipts. Schema retry feedback repeats the generic instruction rather than supplying the actual text at the mistaken path, and the model repeats its output instead of repairing it.

The rejected review's broad criticism of an activity checklist, repetition between career and professional fields, and thin personal context is fair. Its stated temporal gap between finishing school and age 26 is an opportunity for useful life material, not proof that every intervening year needs explanation. Several purported defects are false positives:

- It says present-tense `Anton röker och snusar inte` implies never-use. The sentence states current non-use and matches the component; it does not assert a lifetime history.
- It rejects partner support and saving money/health as motives because causes are not statistically measured, despite those motives being present as ordinary fictional elaboration in the life record. The correct check is plausibility and truthful labeling, not a demand for a measured individual causal explanation.
- It asks whether Ramadan celebration is social or familial while quoting the sentence that already calls it a `viktig social punkt` with family and friends.
- It rejects helping at a relative's school celebration because that active role was not directly measured. That is a permitted fictional role within the sampled event, subject to ordinary plausibility.

These rejected scores cannot be treated as an accepted assessment or pass/fail outcome. They are useful evidence about reviewer calibration.

### Martin: prose and final independent review available

All eleven prose fields have been read from `stages/a0f956766f923afa05115fc92444cd19/prose.json`. Length increases from 434 words in dev02 to 540 in dev03. The improvement is not only length: a 05:30 shift, home strength training, meat drying, borrowing a boat, visiting children and the interaction of stress, sleep and alcohol abstention give more usable substance. The divorce/cohabitation combination is now accepted without requiring an explanation of every base fact. The stress is varied with competence, relationships and interests; the portrait is neither uniformly miserable nor uniformly cheerful.

It remains less individually developed than the strongest target examples. `Besitter en hög yrkeskunskap`, `praktiskt handlag` and `utforskat sin kreativa sida` are abstract endorsements; actual work practices or a particular theatre experience could replace them. Meat drying is repeated in skills and food, while neither passage develops a shared meal or concrete preference. The food field mainly repeats the restaurant-frequency observation and other facts already elsewhere. Many activities still feel listed rather than connected through one particular relationship or episode.

There is a sentence-level error in hobbies: `Under sina promenader fotograferar han gärna naturen med mobilen och ser Eurovisionfinalen varje år tillsammans med Karin.` The initial temporal phrase grammatically attaches both activities to walks. Separate the Eurovision sentence. This is a prose defect, not a demographic issue.

A real source-scope inflation remains in cultural_background: `aldrig ber` is stronger than the sampled below-weekly-prayer threshold. A below-threshold response cannot establish a lifetime negative. `Saknar kontantmarginal` in the main portrait is also survey language rather than a natural description of having difficulty meeting an unexpected expense.

The final independent model review scores richness 4, individuality 3, continuity 4, plausibility 4, Swedish 4 and emotional framing 3. Its assessment of generic career/history detail and lack of specific work scenes is substantially fair. It also correctly flags `utforskat sin kreativa sida`, although labeling that language problem a contradiction is inaccurate.

Two other review claims are demonstrably false:

- It says abstaining from alcohol to improve sleep has no support in the life record. Repaired life detail d29 explicitly states `Har inte druckit alkohol under det senaste året för att förbättra sin sömn`, with origin `fictional_elaboration`. The writer is following its permitted fictional life material, not inventing an unsupported cause at the prose stage.
- It calls the main portrait repeating internal life detail d38 an economic repetition. The internal life record and final prose are not two sections of the reader-facing biography. Agreement between them is expected; this is not evidence of duplicate prose.

The review misses the excessive `aldrig ber` interpretation and the Eurovision/walks sentence. Its final claim of no hard contradictions should not be read as a comprehensive source-scope pass. The diagnostic result supports improvements to both writing and evaluator reliability; it does not justify accepting all review suggestions literally.

### Stig and Julia

No final prose in dev03 because of the documented validator failures. Their dev02 lengths are 411 and 395 words respectively. A complete four-person before/after style comparison cannot be claimed for this run.

## Reviewer calibration observations

The new audit is a substantial improvement over dev02 in recognizing allowed fiction and checking real source scopes. Located quotations make its claims inspectable, but do not guarantee correct interpretations. In particular:

- A past event outside an annual frame may coexist with recent events. Wrong source anchoring is distinct from a logical contradiction.
- A statement not appearing in one part of the life record may be present elsewhere. A missing major-attribute ledger entry should be repaired as provenance, not treated as evidence that the relationship cannot exist.
- Ordinary purchases, genres, devices, relatives and plausible concrete routines do not each need their own prevalence number.
- No-current-use and no-event-in-the-last-year must not silently become lifetime negatives.
- Missing direct evidence should remain distinct from a false statement. A costly activity cannot be assumed from a location or activity name alone.

## Implications for the next iteration

1. Preserve the distinction between sampled values, explicit plausible additions and inaccurate derivations. An anchor can mean that a fictional detail is compatible with a condition; if it is intended to mean exact derivation, that relationship needs its own label. Incorrect anchors should not force deletion of ordinary life material.
2. Keep source windows and negative-response thresholds explicit, particularly non-use, prayer, attendance, debt and annual activity. This is where real semantic errors recur.
3. Ask the reviewer to compare final prose with the life record for consistency, but count repetitions only within the eleven reader-facing fields. Explicitly present fictional causal motivations as allowed material to assess for plausibility rather than pretending they are statistical findings.
4. Quote validation should identify the actual string at a rejected path and, where unambiguous, offer the matching detail ID/path. It should not silently repair the original audit receipt or accept a paraphrase as evidence.
5. Enrich through a few connected routines, relationships and work/school episodes. Merely increasing the number of sampled components or the word count does not resolve generic phrasing and duplicate fields. Martin gains useful substance, but neither available portrait yet matches the strongest targets consistently.

The run does not establish a consistently successful recipe: three of four profiles fail completion, one reaches an accepted review with mixed quality scores, and independently observed source and reviewer errors remain. Its concrete progress is better life material, more scoped components, preservation of failed receipts and testable failure mechanisms. No population or distribution claim follows from these four selected records.
