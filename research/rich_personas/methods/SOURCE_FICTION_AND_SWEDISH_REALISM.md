# Gemma: factual continuity without locking poor draft fiction

Design note, 2026-11-29. No new inference. The user has rejected Nemotron for
Swedish prose; the next experiment should use Gemma. Existing outputs and
reviews remain unchanged.

## What the four examples actually show

The source is Stig's `dev05_connected16` life record, reused in
`character_writer_v2` and the subsequent model comparison.

| Item | Actual origin | Consequence |
| --- | --- | --- |
| Reading the newspaper to mark the national day | Life detail `d18`; originally labelled `derived`, correctly relabelled `fictional_elaboration` in v2. The component says only celebrated the holiday in the past 12 months. | Neither this ritual nor “every year” is supplied by the survey. Preserving its action is not a factual-fidelity success. |
| Valentine's card to his daughter | `d19`, same provenance correction. The component says only celebrated Valentine's Day in the past 12 months. | A possible individual custom, not evidence of an appropriate default or a requirement to retain it. The writer may replace or omit this draft custom while respecting any selected celebration fact. Do not ban family cards universally. |
| “civilförvaltare inom kommunal sektor” | `major_attributes`, `origin=model_prior_assignment`, `component_ids=[]`; reason is merely a plausible career from age/education. Base occupation/code are null. | Placement under `major_attributes` did not validate the title. No occurrence was found in the local `data`/`src` CSV/JSON/Python search; that bounded search is not proof the word has never existed. This should not be passed as an authenticated occupational title. |
| “I hemmet behärskar han enklare träslöjd” | Woodwork is provisional `d13`; Nemotron supplies this wording. The component measures monthly craft participation, not mastery. | Preserve the participation constraint, permit natural expression and ordinary elaboration; do not turn participation into expertise. For example, “Vid arbetsbordet slipar och oljar han småsaker av trä” expresses the existing activity without an inflated competence claim. |

The v2 prompt explicitly says to keep established actions and reactions. Thus
correcting origin labels alone did not give the writer permission to improve
them. Our six-action retention subtest rewarded copying these choices. It was a
diagnostic of information loss, not an adequate measure of Swedish realism.

## One-call contract and input change

Replace the undifferentiated life-record mandate with three compact, explicit
input roles, leaving the full original evidence in the archived record:

1. **Narrative priorities:** the already sampled selected characteristics and
   useful relationship/history threads. Preserve selected unusual substantive
   traits; common characteristics may stay unmentioned. Do not reroll the
   selector or treat absence as a rare identity.
2. **Fixed continuity and factual constraints:** demographic/sample values,
   source scope and frequency, established family members/ages, significant
   events and confirmed occupational description. These constrain all fields
   even when absent from prose. Keep current versus lifetime distinctions,
   person versus household scope and unknown versus absent explicit. Remove
   source URLs, sampling mechanics and repeated methodological notes from the
   generation view only when their semantic content is preserved.
3. **Provisional ordinary material:** draft habits, objects, minor reactions,
   meals, scene mechanics and unverified occupational labels. They are options,
   not biographical commitments. The writer may retain, connect, replace or
   omit them without changing fixed relationships, resources or significant
   history. A detail's role follows provenance and meaning, not simply its
   JSON container. Unknown/ambiguous major claims remain flagged rather than
   silently becoming either verified facts or unrestricted fiction.

For this pilot, preserve the broad modeled municipal employment history but
remove the unsupported precise label from the locked set; “arbetade tidigare i
kommunen” is an adequate broad rendering. A later real specific title should
come from the existing occupation catalogue and compatible assignment process,
not from treating an awkward invented title as statistical evidence.

Do this within the existing writer call and eleven-field output. No emitted
intermediate biography, new classifier, judge or revision loop is needed. The
cheap plausibility classifier and sampled distributions remain unchanged.

### Proposed concise Swedish writer instruction

> Skriv ett fylligt personporträtt på naturlig svenska. De elva fälten är delar
> av samma porträtt, inte elva fristående presentationer. Låt läsaren lära känna
> personen genom handlingar, relationer, erfarenheter och sådant personen har
> egna åsikter om. Använd vardagliga verb och precisa substantiv; låt meningarnas
> längd följa innehållet.
>
> `prioriterat_innehåll` anger vad som ska få plats. `fasta_uppgifter` anger vad
> som måste stämma, även när det inte nämns. Bevara personkrets, tidsperiod,
> frekvens och osäkerhet. Familj, större livshändelser och statistiskt tilldelade
> egenskaper ändras inte när du skriver.
>
> `utkastmaterial` är förslag på vardagsfiktion. Använd det som fungerar och
> utveckla, ersätt eller lämna resten. En tidigare modellformulering är inte en
> källa. Du får hitta på förenliga vardagsdetaljer och små reaktioner som gör
> relationer och aktiviteter begripliga. En uppgift om att någon firat en högtid
> låser inte hur firandet gick till. Behåll gärna en ovanlig personlig vana när
> den fungerar i sammanhanget.
>
> Ge sammanhängande innehåll plats i det fält där det gör mest nytta. Andra
> fält får utveckla andra sidor av samma liv. Alla vanliga egenskaper behöver
> inte redovisas. Varken beröm, motgångar eller förklaringar behövs för att fylla
> ut texten. Återge konkreta yrken och göromål med begripliga svenska ord.
>
> Fredrik-exemplet visar saklighet och detaljnivå, inte en disposition eller
> ämneslista. Följ personens eget innehåll. Returnera endast de elva textfälten
> och de två listorna enligt schemat.

Retain the user's Fredrik example as the style example if desired. The frozen
`baseline_v1/style_targets.json` remains useful for idiom and clarity, but its
old prohibitions on all inferred motives/relationships/actions reflect the
superseded strict-facts experiment; they must not silently override today's
permission for ordinary fiction. The Nordiska reading note supports developed
activities and relationships, not a universal diary structure, mandatory
scenes or copying an actual contributor's life.

## What would make the experiment useful

Use the same two fixed people and existing selected substantive anchors for a
bounded Gemma diagnostic. Freeze the new role projection before generation.
Compare against the saved Gemma output; no model judge and no automatic retry
for style. A two-case result diagnoses a mechanism, not general reliability.

Read the complete portrait first without source machinery: does it sound like
plausible, well-written Swedish about a particular person, or like translated
survey categories joined by praise? Then inspect the evidence and record exact
passages under separate headings: language/collocation, occupational and
everyday plausibility, relationship/history development, repeated content,
fixed-fact accuracy and selected substantive omissions. Distinguish an unusual
but coherent custom from an unsupported statistical inference. Do not infer
that every Swedish family acts like the reviewer.

Success requires both useful new or developed ordinary material and correct
fixed facts across all eleven fields. Removing all risky-looking detail into
a sparse summary fails. So does preserving every draft action in awkward
prose. There is no target number of retained gestures, scenes, conflicts,
positive details or words. Evaluate the holiday examples as source-fiction
handling challenges, not as prohibited phrases or required replacements.
If promising, assess a fresh, varied cohort before claiming consistency;
report retained unusual lives and distribution changes separately from prose
quality. Human feedback and our development reading are evidence, not an
automatic native-Swedish certification or a new external approval requirement.
