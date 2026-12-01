# Dev05: structural repetition in Bakgrund och sammanhang

Read-only diagnosis, 2026-11-29. No inference, prompt change or biography repair
was performed for this note. The finding concerns `cultural_background`, displayed
as **Bakgrund och sammanhang**, in all 15 completed profiles of
`artifacts/rich/dev05_connected16`. Inger, age 0, has no completed profile and is
excluded rather than counted as an empty background. This is a fixed development
cohort, not a prevalence sample or independent final evaluation.

I read all 15 field texts, all 61 life details tagged for this field, their
households/timelines/relevant major-attribute records, additional material used in
the examples below, the current LIFE_SYSTEM and WRITER_SYSTEM, and the frozen
style references. I also inspected an actual dev05 writer request and the frozen
0.6 source, so current prompt changes are not attributed retrospectively to dev05.
The sampled-input SHA256 is
`3852e73ce9d19790498047106b0d9f7275efb9e38784e34b8d2b2d382e53808a`.

## Finding

The field has become a religious-profile-and-celebrations summary. Avoiding the
literal opening “X växte upp i” did not diversify what the paragraph does. Names,
belief states and holidays change while the same sequence of exposition,
qualification and calendar activity remains. This is already visible in the life
records; a writer that faithfully expands those records reproduces it.

| Observable pattern | Completed backgrounds |
| --- | ---: |
| Starts with the person's first name | 15/15 |
| Discusses religion, belief, church membership or religious practice | 14/15 |
| Explicitly names Svenska kyrkan | 11/15 |
| Names at least one annual celebration: midsummer, national day, Eid, school closing, Advent or Valentine's Day | 13/15 |
| Names midsummer | 9/15 |
| Names national day | 6/15 |
| Contains both religion and a named annual celebration | 12/15 |

Liam adds a seasonal-traditions paragraph without naming a holiday, so 14/15
include either a named annual celebration or that seasonal material. Julia, 11,
has only church membership and an assumed future confirmation. These counts
describe **narrative exposure**, not how many people should possess a religion or
celebrate a holiday. Reducing the religion rate in the sampler would not address
this writing problem.

All 15 first-name openings were checked against the sampled names. The topic
counts were read manually and cross-checked against the text; they are not an
automated quality score. The backgrounds range from 36 to 87 whitespace words.
Neither this length nor lexical diversity establishes structural diversity.

## What each paragraph does

Rows retain the development indices; the gap at 5 is the failed infant case.

| Index / person | Paragraph structure and telling evidence |
| --- | --- |
| 0 Stig | Nonreligious / left church → national-day reflection → midsummer with grandchildren. “Han markerar dock nationaldagen” makes ordinary celebration a qualification of nonreligion. |
| 1 Julia Abied | Church membership → future confirmation → questions to parents. Membership is made to supply the entire background. |
| 2 Anton | Origin/arrival → no religion/belief, **but** Eid → Swedish film as language improvement. Migration becomes an explanation of cultural behaviour. |
| 3 Martin | Church membership / Christian identity, **although** no personal God → national-day lunch with Karin. |
| 4 Wilma | Good parental relationship → parents' education categories → midsummer → nonmembership/nonbelief contrasted with Buddhist “andlig vägledning”. |
| 6 Johanna | General “traditionella högtider” → midsummer cake → Valentine's presents → national-day history reading. The sole paragraph without religion is still a holiday inventory. |
| 7 Anneli | Arrival → German origin explains Bach/Beethoven → important Christianity **although** no personal God → midsummer cake → Swedish film evokes early years. |
| 8 Matilda | Origin/arrival → private belief versus churchgoing → national day/midsummer with strawberries and parks. |
| 9 Julia Forslund | Membership/attendance → nonbelief **but** prayer explained as meditation → school celebrations → unspecified demonstration. |
| 10 Marianne | Church membership as tradition/identity **despite** nonbelief → political avoidance → national-day fika → midsummer flowers/strawberries. |
| 11 Jacob | Foreign-born parents/Eid → membership/Advent as family tradition **although** personally nonreligious. |
| 12 Patrik | Membership/private faith → prayer explained as calm/structure → infrequent attendance **but** midsummer. |
| 13 Alva | Membership explained by tradition/aesthetics → national-day outing → midsummer menu. |
| 14 Liam | Foreign-born parent/language fascination → family's supposed nonmembership → mixed traditions → saffron/candles. |
| 15 Caroline | Christian self-description qualified by low importance/nonbelief → nonmembership/infrequent meetings → “dock” midsummer → educational heritage outing. |

The recurrent explanatory move matters more than any single conjunction. The
writer repeatedly reconciles independently measured religious axes into a tidy
account: cultural identity, private reflection, meditation, calm, aesthetics or
family tradition. Those are possible individual explanations, but assigning one
as a routine bridge smooths people into the same psychologically resolved shape.
It is also unnecessary: a person can describe Christianity, prayer and belief in
different terms without the narrator resolving every distinction.

## Where the structure comes from

**Directly observed in the inputs and code:**

* The English key `cultural_background` is sent as a field name without a concrete
  account of the broader Swedish display label. Both current and frozen dev05
  prompts ask for meaningful material in all eleven fields. The writer explicitly
  bans one opening phrase but does not explain this field's purpose.
* The life stage supplies 61 details tagged `cultural_background`; 53 are labelled
  `derived`. Many are individual religion/holiday answers expanded one by one.
  Stig d16–d18, Martin d12–d13/d34 and Alva d20/d24/d26 already prescribe almost the
  complete final paragraph structure. The writer is not inventing the whole
  pattern independently.
* Dev05 asks for approximately 32–45 life details, each linked to fields. It also
  required every field to have a detail tag. Current code has begun separating
  missing tags into diagnostics; that does not change the frozen dev05 inputs.
  The earlier retry audit documents real coverage-only costs, but it does **not**
  demonstrate that removing the guard alone will diversify backgrounds.
* Actual dev05 writer `style_examples` contain only `persona`,
  `professional_persona` and `culinary_persona` for each reference. They contain
  **no** `cultural_background` example. The complete frozen target file does have
  four backgrounds: three short place/upbringing-plus-family-custom summaries and
  one church/prayer/lunch account. That small set is itself insufficient evidence
  of broad structural variety. It should stay frozen rather than be edited to
  manufacture a favourable comparison.
* The code already tells both stages to select material and develop connected
  details. Repeating that general instruction more emphatically is not yet an
  evidence-backed remedy. The frequent “derived” labels suggest a practical
  misunderstanding of what constitutes development versus derivation.

**Plausible causes to test, not established causality:** the English field label
may cue a standard religion/ethnicity/traditions frame; the long ordered component
payload and field-tagged detail list may reward assembling categories; uniform
field-length guidance may encourage an extra holiday sentence when there is no
further background substance. The four-person stronger-writer ablation improved
fluency but introduced factual drift, so a model swap alone is not a demonstrated
solution. No experiment here isolates these effects.

## Keep factual defects separate from stylistic monotony

The alternative to a formula must not be more freely invented identity or history.
Some errors are already present before prose generation:

* Stig d16 turns current nonmembership into a departure “för länge sedan”. Julia
  Abied d08 turns membership into a definite confirmation plan. Neither is derived
  from membership. Such new history/plans need appropriate fictional provenance
  and compatibility; otherwise use other available material.
* Anneli d17 derives a German cause for her musical preference. The preference can
  remain ordinary fiction without that nationality-based explanation.
* Wilma d31 infers a good parental relationship and regular visits from parental
  education; Matilda d26 derives a study-valuing home from those categories.
  Preserve allowed relationship fiction while correcting its claimed basis.
* Liam's writer changes his own nonmembership into the family's nonmembership.
  This is an added scope error, not merely awkward phrasing.
* Arrival ages/durations and frequency bounds still need their existing checks.
  For example, Stig d09 supplies frequent political discussion, while his selected
  `som_political_discussion` is annual but less than quarterly. Reusing that detail
  in a more engaging background would preserve a contradiction.

The biography can omit any of these measurements. Omission is not resampling or
deletion of the underlying component. Ordinary fictional specifics remain welcome;
they should not be presented as statistical consequences.

## Efficient recipe change to test

Give this field a concise editorial purpose in **both** the life and writer
instructions, while keeping its output key for compatibility. Suggested wording:

> `cultural_background` visas som **Bakgrund och sammanhang**. Skriv om det
> sammanhang i livsunderlaget som hjälper läsaren att förstå just den här personen.
> Utveckla det som hör ihop och välj även material som har fått en annan fältetikett.
> Religion, ursprung och högtider får ta plats när de bär texten; deras förekomst
> i komponenterna gör dem inte obligatoriska att redovisa. Förklara inte varje
> kombination av tro, medlemskap och praktik med ett påhittat motiv. Låt innehållet
> avgöra öppning, ordning och längd.

For LIFE_SYSTEM, add the narrow provenance clarification:

> En vald vana eller kategori ger inte i sig personens motiv, minnen eller
> relationers kvalitet. Sådant får utvecklas som förenlig fiktion, med rätt ursprung,
> utan att varje mätvärde behöver få en förklaring eller en egen berättelsepunkt.

Do not append a menu of alternative opening scenes, rotate templates by index or
give each person a quota of childhood/work/faith material. That would substitute
another visible formula. Do not demand a national-day explanation or ban church
membership from all backgrounds. The meaningful choice is what develops this
individual's context, with different sentence functions and depth where warranted.

For a cheap first test, reuse the same complete source requests and life records
in one writer-only arm with the clarified field purpose. Let the writer use the
whole life record rather than only this field's tags. This isolates whether
selection/reorganisation helps; it cannot repair the upstream invented history
or prove the connected-life proposal. Preserve originals, record exact prompt
changes and classify inherited versus newly introduced defects. No new judge,
pairwise comparator, automatic rewrite cycle or classifier call is required.

## What using existing material differently could look like

These are short editorial demonstrations, **not** a production few-shot menu,
accepted replacement biographies or new statistical evidence. Their aim is to
show different paragraph functions using already recorded facts. They deliberately
do not all have equal lengths or include a holiday.

**Stig — material surroundings with history**, from d01/d13/d14, avoiding the
unreliable political-frequency and church-exit claims:

> Många av möblerna i Stigs trea i Botkyrka är från 1970-talet. Vid ett litet
> arbetsbord i sovrummet putsar och oljar han gamla träföremål, med fint sandpapper
> och linolja till hands.

**Julia Abied — a relationship enacted at home**, from household and d24–d26:

> Hemma på Lidingö hjälper Julia sin lillebror Leo när han fastnar i läsningen.
> De sitter bredvid varandra vid köksbordet, och hon pekar på bokstäverna i hans
> bok. När han klarar en svår mening gör de en high-five.

**Martin — continuity of a social circle**, from d18/d37, with the selected
weekly socialising and monthly-but-not-weekly restaurant/pub frequencies:

> Martin träffar fortfarande ett gäng vänner från gymnasiet. De ses varje vecka,
> ofta för att grilla. Ungefär en gång i månaden går de till en pub och äter.

**Julia Forslund — religion without a compulsory explanation**, from d03/d04 and
the selected membership, prayer, attendance and belief states:

> Julia är medlem i Svenska kyrkan och går på gudstjänst varje månad. Hemma sätter
> hon sig i tystnad och ber en stund varje vecka. Hon beskriver sig inte som
> troende på Gud.

These still need whole-portrait editing: a detail moved here should add something
to the reader's understanding rather than be copied verbatim into several fields.
None proves the full background is rich enough. In particular, a short paragraph
of concrete actions can still be thin if the rest of the life remains a list.

## Check the result across people and across fields

Read the full fixed development cohort in a field-by-person matrix. For each
background, annotate the actual opening function, subsequent moves, connective
logic and ending; do not force those annotations into an exhaustive genre menu.
Then ask whether different people are still interchangeable after names/places
are removed. Record continued religious/holiday exposure, but do not set a target
prevalence for topics mentioned in prose.

Apply the same structural reading to the other ten fields: repeated genre lists,
work-task inventories, obligatory career advancement, health-to-reassurance
endings, travel deprivation explanations and generic cooking routines may all
survive different vocabulary. Check recurrence of the *same function*, not merely
identical n-grams. Also check whether one useful relationship/process develops
across fields or is simply repeated.

Success requires a noticeable improvement in connected individual substance while
preserving all eleven final fields, richness overall, source meaning and the
existing cheap score-1-only plausibility-edit policy. A decrease in “Svenska
kyrkan”, a greater variety of first words, fewer words, or more named characters
is not by itself a pass. Treat ordinary comfort, hardship and unusual credible
lives with the same editorial standard; no conflict, mood or uniqueness quota.
