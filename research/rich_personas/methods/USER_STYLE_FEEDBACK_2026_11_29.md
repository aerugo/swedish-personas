# User style feedback and the origin of Stig's invented details

2026-11-29. The user rejects reading the newspaper as Stig's distinctive
national-day celebration, the Valentine's card to his daughter, the job title
“civilförvaltare”, and “I hemmet behärskar han enklare träslöjd”. The user also
requests returning to Gemma rather than continuing Nemotron Swedish generation.
These judgments supersede our earlier acceptance language for these examples.
No old artifact or source code was edited for this trace; no inference was run.

**Provenance is not validity.** Our previous “legitimate supplied fiction”
description established only that the writer inherited the occupation. It did
not establish that the title exists, that the detail feels Swedish or that the
sentence works. Likewise, retaining the card counted correctly as retention but
did not make it a good detail. The six-action result remains a description of
transmission, not a quality endorsement. Future tests need reviewed worthwhile
material; they must not reward faithful preservation of rejected inventions.

## Exact origin

Person: Stig Nilsson, `095f7fa94d2cfc625caef9e793c87902`.
Paths below are repository-relative. JSON indices are zero-based.

* `artifacts/rich/dev05_connected16/profiles/095f7fa94d2cfc625caef9e793c87902.json`
  has `/base/occupation`, `/base/occupation_code`, `/base/industry` and
  `/base/employment_status` all `null`. Education is ≥3-year postsecondary.
  None of these facts establishes a former municipal occupation.
* The first observed introduction of the title is
  `artifacts/rich/dev05_connected16/stages/095f7fa94d2cfc625caef9e793c87902/life.attempt1.json`:
  model `nvidia/google/gemma-4-31b-it`, started `2026-11-28T22:56:38Z`, request SHA
  `2fba7a4a33f6e83e45ab073fbf54764de00084e7d069845ef5f08d58adb9462a`.
  No request message contains “civilförvaltare”. In the JSON parsed from
  `/receipt/text`, `/major_attributes/2/value` is
  “civilförvaltare inom kommunal sektor”; `/origin` is
  `model_prior_assignment`, `/component_ids` is empty, and `/reason` is
  “rimlig bana baserat på utbildningsnivå och ålder”. These sibling pointers are
  under the same `/major_attributes/2` object.
* `/receipt/request/messages/0/content` expressly permits a plausible invented
  former career if unknown, marked `model_prior_assignment`. It supplied no
  validated occupation-title shortlist. Thus the disclosure requirement worked;
  title validation did not exist at this boundary.
* `life.attempt2.json` repeats the same title. The first attempt was retried only
  because field material for ambitions and travel was missing, as recorded in
  `life.json` `/validation_attempts/0/errors`. It was not occupational validation.
  The accepted title is at `life.json` `/result/major_attributes/2/value`, then
  the profile's `/life_record/major_attributes/2/value`.
* The dev05 prose request already contains the title, and its response writes
  it into `/texts/professional_persona`. The later frozen `character_writer_v2`
  and `character_writer_nemotron35_32k` cases inherit it; Nemotron did **not**
  invent it. The stored major attribute in each case is under
  `/0/life_record/major_attributes/2/value` in its `cases.json`.

The same first Gemma life response creates these details:

| Parsed first-response pointer | Invention | Actual statistical anchor |
| --- | --- | --- |
| `/details/17/text`, id d18 | Reading the morning paper and reflecting on Sweden as an annual national-day observance | `som_holiday_national_day=yes`; no activity, motive or annual lifetime ritual supplied |
| `/details/18/text`, id d19 | Sending a Valentine's card to his daughter | `som_holiday_valentines=yes`; no card, recipient or family gesture supplied |
| `/details/12/text`, id d13 | Woodwork at a bedroom worktable, polishing/oiling small objects | `som_crafts=monthly_less_than_weekly`; neither woodworking nor proficiency supplied |

The old life labeled all three `derived`; this was too strong. The fixed-case
reconciliation later changed them to `fictional_elaboration` without changing
their content. Relabeling fixed the disclosure, **not their narrative quality**.
In the dev05 profile the holiday assignments are `/selected_components/56`
(national day) and `/selected_components/54` (Valentine's), both with source
`som_holidays_2024` and period `past 12 months`. Crafts is index 30.

The precise bad sentence “I hemmet behärskar han enklare träslöjd” first appears
in the Nemotron output's `/texts/skills_and_expertise`. The fixed life instead
says “sysslar med enklare träslöjd”; Gemma v2 adds its own evaluations such as
“händig” and “har ett öga för detaljer”. Thus the unsupported praise problem
precedes Nemotron, but this particular awkward wording is a writer addition.
The plain action “Han slipar och oljar gamla träföremål” illustrates the language
direction; it is not an edit to the archived sample or a new factual assignment.

## Reuse real occupational vocabulary without pretending to know the past

The local `data/taxonomy/ssyk4.json` contains 400 JobTech SSYK groups, definitions,
titles and skills. `data/taxonomy/source.json` records retrieval on 2026-11-23
from `https://taxonomy.api.jobtechdev.se/v1/taxonomy/graphql`.
`src/fetch_jobtech.py` queries `ssyk-level-4` concepts and their narrower
`occupation-name` labels. “civilförvaltare” is absent from all cached labels,
definitions, titles and skills. It is also absent from the 4,348 rows of
`data/taxonomy/task_catalogue_v3.parquet`. This is a bounded catalogue finding,
not proof that the string has never appeared anywhere.

Concrete cached candidates in SSYK **2422, Planerare och utredare m.fl.** include:

* `/2422/titles`: `Kommunsekreterare`.
* `/2422/titles`: `Handläggare, offentlig förvaltning/Utredare, offentlig förvaltning`.
* `/2422/definition`: planning, investigating and handling cases; preparing
  reports and investigations in public administration, companies and organisations.

These are real retrieved vocabulary alternatives, **not inferred facts about
Stig**, and none is selected here. A group description does not establish that
every member performs every listed task. The task catalogue's 2422-01, for
example, concerns investigating societal/organisational questions and producing
a report. Its source sidecar expressly identifies the catalogue as model-written
tasks derived from JobTech, not measured worker task frequencies.

A feasible next Gemma material interface can retrieve a small set of actual
titles and definitions from the chosen SSYK group, let the existing life call
choose a coherent fictional former role, and save its SSYK code, exact title,
catalogue pointer and fictional-assignment status. Validate that a returned title
matches the retrieved vocabulary, or route an unmatched title for real-source
lookup rather than assuming it is invented or accepting it automatically.

For current workers, reuse the already sampled occupation code. For retirees
with no past occupation, choosing a previous SSYK group remains an explicit
model-informed history choice. Current employment statistics must not be
silently treated as their historical career distribution. Existing
`occupation4_by_education_age_sex_2024.csv` and the loader in `src/structure.py`
can inform compatibility, but do not identify an 84-year-old's former job.
Modern job vocabulary and tools also need era compatibility: do not transfer a
current digital-task inventory wholesale into a career ending around 2006.

The next quality check should ask whether a chosen detail is intelligible,
culturally plausible in this life and written naturally, **in addition to**
whether it is source-compatible and retained. The user's rejected examples are
specific feedback, not a ban on unusual families, personal rituals or creative
elaboration. The remedy is better judgment and real vocabulary, not replacing
rich lives with statistic-only text.
