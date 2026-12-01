# Life material, prose and substantive entrypoints

Read 2026-11-29. This is a content audit and an implementation proposal, not a
new generation experiment. The comparison is not causal: the two valued portraits
and the eight fresh people have different lives and generation histories. Their
actual material nevertheless identifies a concrete failure mechanism to test.

**Restore the operation that produced connected, particular actions. Do not
restore a quota of details or a fixed field-by-field life outline.** The old
material often lets the reader follow what someone does and what happens next.
The fresh material often arrives already summarized as a personality, a theme or
a moral interpretation. The writer then stretches that interpretation across
eleven fields.

## Evidence in the saved records

Paths below are relative to the repository root. JSON paths using `id=...` select
the corresponding object in the `details` array.

| Record and exact path | Material and finished text | What makes the difference |
| --- | --- | --- |
| `artifacts/rich/gemma_styleguide_v1_8k/profiles.jsonl`, line 1, Stig, `life_record.details[id=d04,d05]`; `texts.persona` | Material: “fotografera detaljer i naturen, som frost på löv eller fåglar” → “skickar dem i mejl till sina vuxna barn och barnbarn”. Both actions survive in the portrait. | The camera becomes part of a relationship. The specificity is in the sequence and its recipients, not the camera's brand or colour. |
| Same record, `life_record.details[id=d21]`; `texts.arts_persona` | “en pjäs på Dramaten i Stockholm som hans dotter köper biljetter till” → “tack vare biljetter från sin dotter”. | An attendance frequency acquires another person's concrete contribution. The daughter matters without a separate paragraph declaring closeness. |
| Same file, line 2, Julia Abied, `life_record.details[id=d24,d25,d26]`; `texts.cultural_background` | Help with reading → pointing at letters → “Ger Leo en high-five när han lyckas läsa en svår mening korrekt.” The final text retains the sequence. | A response completes the interaction. It is richer than “stöttande storsyster”, even though that flattering label also remains. |
| Same record, `life_record.details[id=d16,d17,d18]`; `texts.culinary_persona` | Pancakes → she likes using the electric whisk → apron protects her favourite top. | A preference affects an action. This is permitted ordinary fiction. It need not imply exceptional competence or an ideal family. |
| `artifacts/rich/gemma_styleguide_v3_fresh8/profiles.jsonl`, line 7, Erik, `life_record.details[id=d02]`; `texts.persona` | Material: Valentine's Day “ger en mjuk kontrast till hans annars rationella och tekniska vardag”. Final: “en tradition som ger en kontrast till det annars sakliga livet”. | The source passage already contains the strained personality contrast. Rewording it does not add anything Erik actually does. |
| Same fresh file, line 6, Fredrik, `life_record.details[id=d01]`; `texts.persona` | “en naturlig empati blivit en uppskattad kollega” becomes “en medfödd empati har gjort honom till en bärande kraft i arbetslaget”. | The writer intensifies an existing compliment. The problem begins before the writing guide is applied. |
| Same fresh file, line 5, Rickard, `life_record.details[id=d02]`; `texts.travel_persona` | Motor noise, foam beside the boat, a life jacket and adults tying knots survive. | Connected passages can work. This passage already supplies observation and action; short bullet records are not intrinsically better. |
| Same fresh file, line 3, Asha, `life_record.details[id=d03]`; all eleven texts | The life passage has shoes on the wrong feet and parents helping correct them. That particular interaction disappears, while generic curiosity and exploration recur. | The remaining problem is also selection: useful material can exist but lose out to characterization. More input alone does not guarantee retention. |

The old records also contain filler: object colours, absence inventories and
flattering claims. Those are not the mechanism to recover. Nor are all old
sentences exemplary Swedish. Preserve the successful actions and latitude for
warmth without treating the old material as an infallible template.

The saved old life instruction explicitly asked for “vad personen och andra
faktiskt gör, vad de använder och vad som händer sedan”, and “korta konkreta
sakuppgifter ... inte den slutliga biografin”. See
`artifacts/rich/dev05_connected16/stages/e27c54f48a2e00c1ad7f26a76d3e7f60/life.attempt1.json`,
`receipt.request.messages[0].content`.
The fresh instruction already asks for connected action and forbids narrator
grading; its six thematic passages show that stating the principle is insufficient.
See
`artifacts/rich/gemma_styleguide_v3_fresh8/stages/19a83db5769a9e637dd6ada04fcb4f97/life.attempt1.json`,
same JSON path. A compact demonstration may clarify the intended operation more
effectively than further abstract prohibitions.

## Small change to the life-writing task

Keep `details` as variable-length passages with IDs, anchors, fiction origin and
significance. No minimum passage count, one-scene-per-field rule or compulsory
relationship/conflict inventory is proposed. Existing `anchor_ids` can connect
successive passages; another graph schema is not necessary.

Suggested replacement for the opening instructions about material:

> Lämna stoff till ett personporträtt, inte en färdig tolkning av personen.
> Utveckla sådant som går att följa: vad någon gör, vem som är med, vad som händer
> sedan eller vilken liten reaktion som uppstår. Flera meningar får stanna i samma
> situation. Andra uppgifter kan sägas kort. En passage kan bära en relation, en
> erfarenhet eller en återkommande syssla; den behöver inte sammanfatta ett helt
> livsområde. Låt personliga skäl och känslor finnas utan att göra dem till bevis
> för en god egenskap. Byt inte ut handlingen mot vad den sägs ge för balans,
> utveckling eller mening. Det behövs varken en scen i varje ämne eller en
> förklaring som binder ihop hela livet. Välj några trådar att utveckla och lämna
> andra korta. Fasta fakta och betydande historia ska fortfarande bevaras.

Add one compact demonstration of the operation, not a menu of details to copy:

> Stilprov, inte nya fakta att använda: “Hon tycker om att laga mat och värdesätter
> familjen” ger lite stoff. “När hennes bror kommer på middag brukar han vilja
> salta innan han har smakat. Hon skjuter över skålen och fortsätter berätta om
> dagen” ger en handling och ett samspel. Det går också bra att skriva rakt:
> “Hon har arbetat i samma butik i nio år.” Båda uttryckssätten får finnas i samma
> liv. Låna arbetssättet, inte måltiden, släktingen eller repliken.

This demonstration deliberately has no adversity, exceptional skill or concluding
compliment. It is invented illustration, not sourced evidence about Swedish
families. A single example is still a possible copying attractor; check the new
cohort for meal/sibling imitation before adding further examples.

## Seed an actual entrypoint, not a demographic template

The pure prompt revision left all thirteen broad backgrounds birth/upbringing/
migration first. Independent calls do not know what earlier portraits did.
Use the existing narrative seed to choose from **this person's actual material**:

1. Construct candidates from eligible life passages and established timeline
   events. Keep linked action sequences together. Exclude passages already
   marked wholly constraint-only; retain mixed passages using the corrected
   salience handling. Do not score candidates by positive/negative tone, rarity,
   age, ethnicity or migration status.
2. Sample a candidate cluster with a deterministic hash of person ID, narrative
   seed and a new entrypoint-version salt. Use a separate draw from fact salience,
   so an uncommon trait can be retained without always becoming the opening.
   Equal cluster weights are a transparent initial editorial assumption, not
   population statistics. Avoid weighting by paragraph length or number of IDs:
   otherwise verbose topics dominate.
3. Pass the chosen IDs and exact existing passage as `ingangsmaterial` alongside
   the unchanged whole life. A candidate may be a plain historical fact, a
   present relationship or an action. This permits different substantive
   openings without instructing every person to begin with a dramatic scene.
4. Instruction: “Börja Bakgrund och sammanhang i det valda ingångsmaterialet.
   Återge inte bara en rubrik om ämnet: använd ett konkret förhållande ur materialet
   och låt relevant historia eller andra relationer komma därifrån. Du får ändra
   formuleringen och ordningen inom materialet. Hitta inte på en orsakskedja för
   att få allt att hänga ihop.” Keep `Porträtt` free to use a different entrypoint.
5. Archive candidate IDs and content hashes, weights, draw, selected IDs, seed,
   algorithm version and instruction hash. If no eligible material exists,
   record the fallback explicitly; do not invent a purportedly sampled scene.

This requires no extra inference call and no generated alternative biography.
It is a content-order intervention, not a prose-quality detector. Poor input
passages will still yield poor openings; improve life material first. Do not
reject a selected unusual life because the resulting scene feels unfamiliar.

## What would establish an improvement

Use the same fixed base/component inputs for a fresh life-generation comparison,
then read complete portraits. Keep Stig and Julia's valued text visible as
references rather than targets for exact copying. Check whether actions,
responses and relationships survive; whether the writer adds useful ordinary
fiction; and whether history and source meanings remain intact. Inspect all
eleven fields for repetitions and generic filler, including cases with little
statistical material. Check opening **content and development**, not just first
words. Record imitation of the example and concentration on a few topics.

Length, passage counts, fewer praise words and varied opening verbs are descriptive
checks only. Success requires a more particular, believable person with prose the
user would want to read. Underlying family/health/source-scope errors need their
separate corrections; a vivid sentence cannot validate them.
