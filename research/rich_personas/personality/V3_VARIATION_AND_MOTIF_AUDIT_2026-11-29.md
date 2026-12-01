# V3 variability and repeated-motif audit

This checks the user's observation against the 37 completed portraits in
`artifacts/rich/gemma_v1_broad48_checkpoint/profiles.jsonl`. The cohort is a
development sample, not a Swedish prevalence estimate. Matching uses word-start
patterns in all eleven finished text values and the life record's detail text;
it does not count field names or component metadata.

| Motif (word-start forms) | Life details / 37 | Finished / 37 | Introduced in finished text where absent from details |
| --- | ---: | ---: | ---: |
| precision / precise / careful (`precision`, `precis`, `noggrann`) | 5 | 13 | 11 |
| order / organised / sorted (`ordning`, `ordentlig`, `organis`, `sorter`) | 17 | 21 | 9 |
| structure / routine (`struktur`, `rutin`) | 10 | 28 | 18 |
| calm / secure / stable / harmony (`lugn`, `trygg`, `stabil`, `harmoni`) | 28 | 37 | 9 |
| woodworking (`träslöjd`, `träarbete`, `snick`, `tälj`, `trämodell`, `trähantverk`) | 7 | 7 | 0 |

The third column counts people in whom the writer introduced the motif, not
the difference between the first two columns; a motif can also disappear.
Word matching is only a screening measure: `trygg` can refer to housing or
safety rather than personality, and `precis` can mean timing rather than skill.
The whole-portrait reading nonetheless confirms a recurrent calm/ordered
interpretive voice. In the separate fresh 0.25 cohort, calm/security occurs
in all three finished portraits and structure/routine in two.

The 2025 SOM component `som_crafts` measures *handarbete/hantverk* during the
past year, **not a woodworking subtype**. It was positive in 19/37 broad-cohort
people. Seven finished portraits mention woodworking; all seven are among the
positive craft records, but all seven are men. In that cohort 10/15 adult men
and 9/17 adult women had positive craft assignments; woodworking appeared in
7/15 adult men's finished texts and 0/17 adult women's. That is a conspicuous
generation pattern in a small sample, not an empirically supported craft-by-sex
distribution. The life builder introduced all seven woodworking specifics.
The source itself supplies a broad craft occurrence, leaving medium and the
reason for doing it to fictional elaboration.

Legacy v3 varied more than demographics. `src/generate.py` drew five independent
normal Big Five T-scores, two `QUIRKS`, leisure/sport/art/travel choices, meal
and cultural-value phrases. Its later `src/prose_seeds.py` passed five bucketed
trait descriptions, a random per-field opening instruction, up to twelve
leisure ideas and a randomly selected health-contact pattern to the prose model.
These controls were **synthetic writing variation**, not all Swedish statistics.
The old `QUIRKS` list itself includes planning/ordning, calm/listening,
routines, and checking details twice; importing it verbatim would reinforce
the present complaint. Health-contact lottery and universal culinary/cultural
values also risk turning arbitrary suggestions into unsupported facts.

Current rich recipes already replace much of that surface variation with
statistically sourced SOM leisure frequencies, household/family assets,
pre-life work tasks, seeded narrative emphasis, concrete life material,
practice prompts and variable entrypoints. Those mechanisms have not delivered
adequate distribution of *interpretive voice*: the final writer still converts
different activities and jobs into calm, order and precision. Recipe 0.26
therefore restores latent Big Five variation from **Swedish PIAAC** age/sex cell
moments, plus a scores-only model sketch before life construction. It keeps
the five numbers out of the narrative-priority list, and exports adult scores
with model provenance. Its prose effect requires fresh reading.

Next controlled change if 0.26 does not solve the craft motif: give the life
builder a small, varied *fictional* craft-medium suggestion only when the
sampled broad craft assignment is positive and editorially selected. Do not
turn each suggestion into a required line or claim that the subtypes have
measured Swedish proportions. Check gender balance and the number of people
with no craft mention. Random field openings may be tested separately, but
forcing an opening type for every field previously produced formulaic work;
the existing entrypoint choice should first be measured for diversity.
