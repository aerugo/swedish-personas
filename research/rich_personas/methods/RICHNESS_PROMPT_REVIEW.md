# Connected portraits: dev04 prompt review

Read-only review, 2026-11-28. All four completed dev04 profiles, their life records,
the four frozen style references, three v3 reference portraits and the current
recipe 0.5 LIFE/WRITER prompts were inspected. No source or test code changed.
This is an editorial development assessment, not a population or human-validation
claim. The chosen one-call believability classifier and score-1-only editing policy
are unchanged; the proposal below concerns initial life/prose generation only.

## What the actual examples show

| Portrait / exact location | Observed strength or weakness | Useful development already available |
| --- | --- | --- |
| Stig, 486 words, persona and hobbies | The introduction lists finances, politics, friends, subscriptions and pets. Hobbies run from carving through audiobooks, film, library visits and photography. Bengt is named but the reader learns only that they discuss society. | Life d04 identifies a former colleague; d10 says carving was learned later in life; d39 describes wanting to carve more complex figures. Develop an ordinary encounter or practical carving process from these anchors instead of adding another pastime. |
| Julia, 377 words, persona | “Hon hjälper Leo med hans läxor i svenska ibland” and asking Leo to remove spiders make the siblings act differently within the same relationship. The named dog, objects and recurring home setting help. Other fields remain extremely brief: sports is one sentence about swimming. | Life d07/d18/d29/d30 connect play, spiders, snails and homework with the same brother. d09/d10/d26 connect riding, an aspiration and saving pocket money; they can support a fuller account of one activity without another sport. |
| Anton, 512 words, professional and ambitions | Both fields repeat finding stable work in production/logistics. His girlfriend and mother appear as “a stable/good relationship”; no ordinary shared interaction develops beyond the holiday dinner. Hobbies are another activity list. | Life d01/d02/d21 connect a workshop corner, furniture repair and photographing projects. d08/d09/d22 connect his partner, cooking and dancing at home. These offer specificity without inventing a crisis or changing his sampled circumstances. |
| Martin, 509 words, persona and sports | Match-day volunteering is repeated rather than developed. His activities, organisations and interests accumulate. “besitter en hög teknisk skicklighet” reads as a competence claim rather than an observed practice. | Life d09 can develop what he actually does on match day; d18 identifies reading to a nephew/niece; d12/d24 provide outings and meals with Karin. Existing work skills can be shown through a particular action rather than praise. |

The problem is not primarily short total length. Stig, Anton and Martin are already
near or above the 477-word v3 browsing-sample median. Their 35–39 life details
mostly give one independent fact or activity each. Numerical richness and narrative
richness differ. Julia has fewer words but a more legible sibling relationship.
This does not make her short one-sentence fields complete enough.

The reference examples suggest useful distinctions:

- Frozen Agnes develops a contented shared home through breakfast, flexible errands
  and the balcony arranged for evening coffee. There is no mandatory adversity.
- Frozen Vide relates objects and skills to people and use: the low shelf holds his
  builds, he helps his grandfather set the table, and he prefers a particular glass.
  His empty fields are not a template for our eleven-field requirement.
- v3 Josef develops aquarium care through plants and water conditions. Its upbeat
  generalisations and automatic origin-to-personality stories are not style targets.
- v3 Madeleine links the nature of work to practical future preferences. That
  connection is useful; her pain, self-sacrifice and moral praise must not become
  required ingredients for everyone.

## Small prompt change to try

Current LIFE already asks for connected details, but also asks for approximately
32–45 short facts mapped to eleven fields. Current WRITER similarly asks for
connection and then specifies field lengths. Repeating “rich and connected” adds
little. Make selection and development explicit inside the existing calls/schema.

Replace LIFE's first detail-planning paragraph with this short block, retaining
the existing all-field, chronology and provenance instructions:

> Bygg ett fylligt livsunderlag med ungefär 32–45 konkreta detaljer. Det är utrymme
> för fördjupning, inte lika många nya ämnen. Välj några relationer eller
> återkommande sysslor som får ta mer plats. Skriv flera detaljer i följd om hur
> samma situation brukar gå till: vad personen och andra faktiskt gör, vad de
> använder och vad som händer sedan. Låt det finnas historia och personliga skäl
> där det passar. Övriga komponenter kan ligga kvar som förutsättningar utan att
> bli egna berättelsepunkter. Alla elva fält behöver användbart material, men varje
> detalj behöver inte motsvara ett nytt intresse eller ett enkätsvar.

Add to WRITER's existing first paragraph, replacing redundant connection/length
admonitions if needed rather than continually expanding the prompt:

> Välj bland livsunderlagets detaljer. Du behöver inte nämna alla egenskaper eller
> aktiviteter. Ge en vald relation eller syssla utrymme att bli begriplig i flera
> sammanhängande meningar innan du byter ämne. När något återkommer i ett annat fält
> ska läsaren få veta mer om det, inte få samma uppgift igen. Behåll alla elva fält
> och deras bredd, men låt flera av dem visa olika sidor av samma vardag.

These are initial-generation instructions, not another check, classifier, repair
loop or request for an extra planning response. Existing detail IDs, fields and
anchor links suffice. Do not include the named sample people or their specific
activities in the production prompt: they are analysis examples, not templates.

## Pitfalls and next reading

Do not turn this into a quota for relationships, scenes, conflict, named friends,
unusual habits or emotional arcs. People may live quietly or mostly alone. A
practical process can have depth without another person, and a relationship can
be comfortable without friction.

Omission from prose must not become deletion from the sampled record or a change
in meaning. In particular, occasional annual participation must not become a
weekly routine just to sustain a narrative. Separate a trait's prevalence from
its narrative mention rate. A few chosen threads should not explain every aspect
of a life or repeat across all eleven fields.

Existing facts remain authoritative. Stig's life d20 mentions grandchildren while
the final dev04 cultural text addresses a daughter instead. That is a preserved
example of a repair changing family detail, not a richness improvement to imitate.
Ordinary fictional development is allowed; changing major family facts during
writing is not the proposed method.

Read dev05 on the same criteria before further prompt changes: can a reader
describe how a relationship or recurring activity works, rather than merely list
it; do returning topics add substance; do all fields have useful material; and
does the prose remain natural Swedish? Record where it still fails. Retain the
same development IDs and compare full portraits, including an uneventful life.
Word counts and model scores remain diagnostics, not substitutes for that reading.
No automatic rewrite follows this review.

## Frozen material inspected

- dev04 complete profiles: SHA-256
  `28f335b2b921fcbcf0877b1583de5b1754fd853ff72b27ca4a3a1d3505eb0336`.
- Frozen style targets: SHA-256
  `582672cee39c29c97f7ce6dabd8ecfa31b18737056a3b564b9ed5e7b58ceda17`.
- Frozen v3 reference subset: SHA-256
  `0c1781aa150917412bdc57d253856a0ceaa9e5680802139f7357f03c27bdaeac`.
- Current rich_pipeline.py at review: SHA-256
  `6e69d730ddf6d3dd20e87a6ba00216659f550d48375d637eeeb485e97d4be498`.

The v3 browsing sample is a writing baseline, not a simple random population
sample. The authored style references are fictional editorial examples, not
demographic targets. Neither establishes that this proposed prompt change works.
