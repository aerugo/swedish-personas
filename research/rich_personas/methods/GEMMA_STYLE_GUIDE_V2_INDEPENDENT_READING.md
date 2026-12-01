# Gemma style guide v2: independent subagent reading

2026-11-29. **Rejected as the writing solution.** The shorter input, examples
and shuffled draft order have not produced natural, consistently good Swedish.
Concrete activities remain, but much of the added prose is abstract appraisal.
This is a separate Codex subagent reading of all 22 fields and both persons'
skill/interest lists against the actual v2 payloads, not a human panel or an
automated production grader. No inference or source/profile changes were made.

Run: `artifacts/rich/gemma_styleguide_v2`. Stig has 713 words and Julia 566
(whitespace-separated words across eleven fields), compared with 683/602 in
v1. Length alone does not explain the quality. These are repeatedly inspected
development cases; several inputs change together, so there is no isolated
causal finding about examples, compression or shuffling.

## Language and characterization

The output contains unmistakable surface problems: **“tidentidsandan”**,
**“glitter skal”**, **“släktningar”** and **“en storstötta”**. The last should
express that Julia is a support to Leo, without this malformed construction.
**“änklingstillståndet”** is grammatically interpretable but bureaucratic and
unnatural here. Stig's opening follows it with the claim that life's events
“har landat i en trygg pensionärstillvaro”. This is the unwanted smoothing of
a life into an approved emotional conclusion.

Other examples are “små, medvetna glädjeämnen”, “en stillsam tillfredsställelse”,
“en analytisk förmåga”, “viktig kulturell höjdpunkt i hans årscykel” and Julia's
“Denna ambition driver hennes nyfikenhet på djurens välmående och hälsa”. They
use space to explain a favourable personality instead of developing a specific
relationship or action. The model is not obliged to replace contentment with
sadness. It can simply describe a satisfying ordinary life without repeatedly
certifying its balance, meaning and stability.

There are useful concrete details: the camera and emails, colleagues' fika,
daughter's theatre tickets, Buster's ball, the blue notebook, pancake batter and
apron. No novel everyday scene is rejected merely for being invented. Nor is
Julia's already established fictional confirmation plan a statistical error:
membership does not require confirmation, but this particular fictional girl
can plan it.

## All eleven fields

| Field | Stig | Julia |
| --- | --- | --- |
| Porträtt | Mostly appraisal of order, continuity and emotional settlement; the duplicated word and “änklingstillståndet” interrupt it. | Specific books, posters, drawings and Leo, but it previews several later fields and contains “storstötta”. |
| Bakgrund och sammanhang | Education category, children and widowhood survive. “akademisk bakgrund” adds specificity; “funnit en balans” supplies another soothing conclusion. | Family and confirmation are coherent. “rutiner och gemenskap” is generic; laying the table is concrete. |
| Arbetsliv och vardag | Broad municipal administration is the declared fictional career. Sunday fika and monthly lunch survive; “fördjupar de samtalen” is embellished but compatible fiction. | Dog walk and blue notebook are concrete; “glitter skal” is a clear spelling problem. |
| Kunskaper och färdigheter | Camera/email mechanics are useful, but “god förmåga”, “behärskar” and “analytisk förmåga” inflate them. | Detail concentration and collaboration are inferred virtues. Choir practice is more useful than the surrounding appraisal. |
| Intressen | Camera, watercolours and historical periodicals remain; “främsta inspirationskälla” and “djupt intresse” are broad judgements. | Fantasy, animals and collecting repeat the introduction; the ball landing in bushes supplies an actual event. |
| Planer och ambitioner | Active grandfather is a coherent aim. Opening with no career goals is a stock life-stage formulation. | Veterinary ambition is clear; its final explanatory sentence adds little. |
| Rörelse och idrott | Daily walking is newly elaborated within the source's at-least-weekly category. This is not a frequency contradiction. | Floorball and parental lift are concrete; the post-match glass of water is inherited draft material, not a new writer invention. Its dramatic emphasis remains unhelpful. |
| Konst och kultur | Daughter's tickets survive. The “årscykel” conclusion is inflated; documentary frequency remains in its monthly-but-not-weekly source category. | Choir, flute, drawings and posters repeat other fields; the flute adds a distinct activity from the supplied timeline. |
| Resor och utflykter | “De stora semesterresorna har ersatts” adds an unestablished past and a familiar ageing narrative. Local outings are compatible ordinary fiction. | Falun relatives and collecting survive, with the spelling error “släktningar”. |
| Mat och måltider | Monthly lunch repeats workday; the wine “markerar tillfällets speciella karaktär” is unnecessary explanation. | Batter, apron and shirt survive. Mother was in the selected draft but disappears from this otherwise concrete action. |
| Hälsa och omsorg | Again loses part of the exact self-rated health category; financial security and contentment wrap the field in reassurance. | Dental habit survives; “Hon är frisk” newly supplies a blanket health state absent from the input. |

## Selection loss is not writer omission

The actual writer receives `payload.berattelsematerial`, not every detail in
the archived `life_record`. The audit records 16 selected Stig drafts and 24
Julia drafts. All statistical components remain in the compact constraints,
but that does not preserve all the useful fictional relationships and actions.

| Material absent from v2 output | Actual input status | Attribution |
| --- | --- | --- |
| Stig's wooden objects, bedroom worktable, sanding and oil | `life_record.details` d13/d14 are absent from `payload.berattelsematerial`. The broader monthly craft component remains. | Input selection removed these particular actions; do not call this writer loss. |
| Julia's friend Saga | d04 is absent from the writer material. | Input selection loss. |
| Julia and Leo at the kitchen table, followed by a high-five | d25/d26 are absent; d24's spelling help remains. | Input selection removed the developed scene. The writer preserves the surviving general help. |
| Stig's weekly films and monthly Swedish-film routine | d11/d12 are absent; the statistical film rows remain but are not priority IDs. | Not a failure to reproduce a selected episode, and not evidence of a conflicting film frequency. |
| Mother helping with pancake batter | d17 explicitly says “Hjälper mamma att vispa smeten”. | Writer compression loses a participant that was actually supplied. |
| Photos emailed to adult children and grandchildren | d05 explicitly supplies recipients; the skill field only says he emails pictures. Family contact with digital images appears separately in plans. | Partial flattening/dispersal, not total loss of the family link. |

This does not imply making every old detail mandatory. It means future quality
comparisons must inspect what survived selection before scoring the writer.
The omitted friend and connected sibling scene carry different value from an
isolated object or routine. Removing them can make the available portrait less
relational even when every statistical row is retained.

## Source boundaries versus permitted fiction

* **Stig's health loses its category again.**
  `health_good_general_health=does_not_meet_measure` explicitly says neither
  *bra* nor *mycket bra*. `/texts/healthcare_persona` says only not *mycket bra*;
  the introduction's “inte ... helt bra” is also not an exact rendering. This
  is a semantic weakening, not an explicit diagnosis or a direct assertion of
  good health. The selected draft d27 already had the full correct wording.
* **Julia's new “frisk” is unsupported health completion.** Her input has
  `givna_forhallanden.base.health_observations=[]`, and no selected component
  establishes general health. Activity and toothbrushing are compatible
  fiction; they do not establish being healthy overall. This is not proof
  that she is ill, but a boundary the writer has crossed without a declared
  health assignment.
* **Education retains the three-or-more-year category.** “Akademisk” still
  adds an institution/type interpretation not supplied by that category.
  Ordinary educational memories may be fictional; the supplied category
  should not quietly be presented as proof of an academic degree.
* **Politics loses specificity, without a proved contradiction.** The
  priority concerns discussion at least once but less than quarterly in the
  past year. A general ability to contribute “i politiska diskussioner” does
  not explicitly assert frequent discussion. It also fails to carry the rare
  event from selected d09. Do not score it as a numerical conflict.
* **Travel acquires a fictional before/after.** The silent control says no
  holiday of at least one week in the past twelve months. It does not establish
  previous large holidays, their permanent replacement, or a preference for
  local travel. The writer's version can be compatible invented history, but
  is not a conclusion from this statistic and reproduces an ageing trope.
* **Documentaries and walks are compatible elaboration.** Two documentaries
  a month remains within monthly-but-less-than-weekly; daily walks remain
  within at-least-weekly exercise/outdoors. Exact old draft frequencies were
  editable, unlike the statistical category. No invented contradiction here.

Routine negative inventories are still largely absent. “Stig drivs inte längre
av yrkesmässiga mål” is unnecessary stock framing, not an inventory of criminal,
religious or substance-use absences. Legitimate negation and meaningful adverse
conditions must continue to be distinguished from those inventories.

## Decision and receipts

The new examples and ordering do not solve the language problem in these two
cases. Richness has also weakened in ways attributable to both selected input
and the writer's abstract restatement. Preserve the permission for ordinary
fiction and the suppression of absence inventories; do not certify this as a
successful recipe or repair its biographies silently for presentation.

SHA-256, raw file bytes:

* `profiles.jsonl`: `ebecd47c0f2657ee9a8aa7337a13584f2647209500c6fbcc78dd28a37ae24c06`
* `cases.json`: `08747638efb2384b37a057e0bff8efdc4c6ec73a6ed58a2d032ed17422200f2a`
* `prompts.json`: `121645d86be46fa1aee15b21ca4b40b95aaa38049c2fe0746f91f49ce9ec1f5e`
* `input_audit.json`: `e4696a1b6bf1590c3f7527dbc91635af72d1610cc371c2dd24dc9057b6658cdc`
