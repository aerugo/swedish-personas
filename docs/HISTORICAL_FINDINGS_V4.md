# Historical findings carried into v4

All **75 findings** from the twenty-person review are preserved and mapped below. The historical review and pipeline-anatomy report contain exactly the same finding records. **None is marked fixed by this reconciliation.** A new mechanism, successful export or model change is not an accepted retest of an old content finding.

The [machine register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/historical-findings.json) contains the original interpretation, person ID, evidence paths, exact quote hashes, historical anchors, current assessment and a specific remaining acceptance question for every entry. The old portraits and receipts remain unchanged.

## What has changed, and what remains open

- The early name/family-birthplace joint is selected and has numerical/behavioral verification. This partially addresses F001, F018 and F029; experimental associations and missing broader dependencies remain explicit.
- The release retains the complete statistical draw with the component editor disabled. This protects the population record; it does not prove that a life note or final sentence preserves a measurement’s meaning.
- Work precedes life where an occupation is established, and birth-age arithmetic is checked. These mechanisms do not certify every activity status, shared-family arrangement or final-text chronology.
- The current Swedish guide and structural validators remain useful constraints. They do not establish natural language quality, varied character, source-faithful wording or observable personality effects.

At this assessment the current editorial review had read **13 of 100** biographies and was **cohort review in progress**. The [frozen review snapshot](EVIDENCE.md#historical-reports "Archived original: reports/release-v4/historical-findings-inputs/biography-review-at-assessment.json") records language, chronology, family-scope and source-meaning concerns. This is a separate new cohort, not a retest of the original twenty people. Later delivery status belongs in the [acceptance register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_STATUS.md) and current [biography review](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/biography-review.json).

## Method and evidence

Each finding links directly to the unchanged historical observation and exact text. Its current status separates implementation from evidence of outcome. Seven historical source-to-life-to-prose traces are retained; the register does not invent a first failure stage for the other findings. The acceptance questions preserve credible unusual people and compatible fiction rather than turning criticism into keyword bans or demands for modal characters.

The release configuration leaves the optional regional migration model disabled. Its existence would in any case not establish country-specific calibration. Religious attendance and its monthly threshold share a draw, but no complete affiliation/belief/prayer/attendance/membership joint is claimed.

| Current evidence | What it establishes |
| --- | --- |
| [release config](../config/release-v4.json) | Selected release settings: family-birthplaces, editor off, full writer brief, work before life, chronology; migration scenario null. |
| [identity implementation](../src/rich_identity.py) | Strict family-identity reconstruction and row/profile comparison; a structural contract, not external calibration. |
| [family verification](EVIDENCE.md#historical-reports "Archived original: reports/name-family-birthplaces-2026-12-01/verification.json") | Numerical and behavioral verification of the experimental family-birthplace mechanism. |
| [family model](EVIDENCE.md#historical-reports "Archived original: reports/name-family-birthplaces-2026-12-01/model.json") | Explicit experimental assumptions, including uncalibrated birthplace likelihoods. |
| [attendance](../src/rich_religious_practice.py) | One attendance draw and derived threshold, with empty conditioning; this is not a full religious joint. |
| [migration](../src/rich_migration_joint.py) | Optional regional association; country-specific association remains unmeasured and this release leaves the option disabled. |
| [work](../src/rich_work.py) | Catalogue-bound established work precedes life; it does not fill every unknown activity status. |
| [chronology](../src/rich_birth_chronology.py) | Birth-age arithmetic normalization; it does not validate all narrative chronology or shared family detail. |
| [reliability](../src/rich_reliability.py) | Origin and fixed-base conflict checks; not a natural-language semantic equivalence proof. |
| [style](../research/rich_personas/methods/writer_styleguide_sv_v1.txt) | Existing instructions for concrete Swedish, source scope, fictional detail and distinct fields; instructions alone are not quality evidence. |
| [current review](EVIDENCE.md#historical-reports "Archived original: reports/release-v4/historical-findings-inputs/biography-review-at-assessment.json") | Frozen copy of the current editorial review at this assessment; incomplete cohort coverage and unresolved findings remain explicit. |

## Finding register

The short descriptions below are navigation labels. The original, more nuanced interpretation remains authoritative in each linked historical finding. “Open” means the acceptance evidence has not been supplied here; it does not assert that every new biography repeats the old issue.

### C01 — Joint population relationships

| Finding and historical person | Current status | Remaining acceptance question |
| --- | --- | --- |
| [F001 · Eva Toukabri](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Name and parental origins | New mechanism; validation open | Validate name/family-country combination frequencies and retain plausible surname histories; do not rename Eva by intuition. |
| [F005 · Eva Toukabri](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Disconnected religious variables | Open religious joint | Establish a supported joint for affiliation, importance, belief, prayer, attendance and membership; review invented paradox explanations separately. |
| [F016 · Saga Källarsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Attendance without belief | Open religious joint | Evaluate religious dependency frequencies and invented social motives separately while retaining credible unusual combinations. |
| [F018 · Niklas Paulsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Name, origin and assumed migration archetype | New mechanism; validation open | Check modeled name/origin frequencies; retain unknown residence grounds and avoid inferring refugee status or religion. |
| [F029 · Björn Juncke](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Country and work migration disconnected | Partial mechanism; validation open | Validate country/region, residence grounds and work relationships; neither the name adapter nor a regional transport proves country-specific calibration. |
| [F033 · Agnes Almlöf](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Country and protection grounds | Open migration calibration | Validate conditional country/residence-ground frequencies without declaring an individual Chinese protection case impossible. |

### C02 — Reassuring and idealising interpretation

| Finding and historical person | Current status | Remaining acceptance question |
| --- | --- | --- |
| [F002 · Eva Toukabri](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Reassuring character template | Open content evaluation | Compare character, actions and concerns across the cohort; synonym changes do not demonstrate individuality. |
| [F010 · Håkan Vernström](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Calmness explains the whole person | Open content evaluation | Preserve concrete politeness without allowing it to become an interchangeable global character assessment. |
| [F021 · Niklas Paulsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Travel repeats calm-paced framing | Open content evaluation | Compare concrete travel choices and interactions across people instead of replacing calmness words. |
| [F028 · Lena Nord](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Activities always provide wellbeing | Open content evaluation | Compare concrete pleasures, irritations and social situations without requiring therapeutic framing or conflict. |
| [F038 · Erik Karlsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Occupational precision defines personality | Open content evaluation | Distinguish accurate work from a global assessment of order and reliability. |
| [F043 · Anna Zetterlind](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Generic inner-life summary | Open content evaluation | Compare particular conduct and relationships rather than reassuring precision, routines and searching labels. |
| [F054 · Anna Andersson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Family/work balance becomes praise | Open content evaluation | Preserve the blended household while reviewing interchangeable reassuring assessment across the cohort. |
| [F074 · Birgitta Risberg](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Older age receives inner-peace template | Open content evaluation | Compare particular relationships and habits instead of assuming serenity or mental sharpness. |

### C03 — Statistical meaning changes

| Finding and historical person | Current status | Remaining acceptance question |
| --- | --- | --- |
| [F007 · Eva Toukabri](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Deprivation softened to preference | Source retained; narrative open | Trace inability to replace worn clothes from assignment through life note to final text with its economic meaning intact. |
| [F008 · Ella Larsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Individual membership becomes household fact | Source retained; narrative open | Separate individual church membership from invented family practices and verify origin labels. |
| [F012 · Håkan Vernström](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Nonmembership becomes leaving | Source retained; narrative open | Keep current church membership distinct from an explicitly invented transition history. |
| [F047 · Sara Wågström](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Weekly reading becomes books completed | Source retained; narrative open | Preserve reading frequency through life material and prose; any completed-book quantity must be explicit compatible fiction. |
| [F048 · Sara Wågström](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Clothing deprivation becomes wardrobe renewal | Source retained; narrative open | Retain inability to replace worn clothing while allowing compatible secondhand practices. |
| [F051 · Håkan Torstensson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Reading quantity intensified twice | Source retained; narrative open | Audit life-note quantity and writer intensification separately; neither follows from weekly reading alone. |
| [F057 · Filip Larsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Membership implies baptism history | Source retained; narrative open | Separate current membership from the invented route by which it arose. |
| [F062 · Marie Landqvist](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Past-year non-use becomes improvement story | Source retained; narrative open | Retain the period and unknown prior use; any decision, recovery or energy benefit must be deliberate compatible fiction. |
| [F072 · Birgitta Risberg](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Reading quantity appears in work field | Source retained; narrative open | Preserve source frequency at the life stage and review field placement before accepting final wording. |
| [F073 · Birgitta Risberg](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Current nonmembership becomes departure | Source retained; narrative open | Keep membership state and transition history separate in both life material and prose. |

### C04 — Stock causes and life stories

| Finding and historical person | Current status | Remaining acceptance question |
| --- | --- | --- |
| [F006 · Eva Toukabri](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Circular museum motive | Open content evaluation | Review whether specific interests add substance without requiring a motive for every activity. |
| [F014 · Saga Källarsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Conviction becomes redemption | Open content evaluation | Review the range of present relationships to past offences; do not impose regret or reform on each person. |
| [F032 · Björn Juncke](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Civic occurrence implies deep commitment | Open content evaluation | Keep occurrence, intensity and motive separate and permit occasional practical participation. |
| [F034 · Agnes Almlöf](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Victimization causes anxiety | Open content evaluation | Trace the causal claim through life material and prose; treat it as deliberate fiction rather than measured causation. |
| [F035 · Agnes Almlöf](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Every activity becomes recovery | Open content evaluation | Review ordinary interests and genuine anxiety without requiring each activity to have therapeutic meaning. |
| [F037 · Erik Karlsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Nonbelief becomes spiritual searching | Open content evaluation | Allow nonbelief to remain a state without inventing a substitute search for meaning. |
| [F044 · Agneta Sabo](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Gender identity explains every domain | Open content evaluation | Keep identity and pronouns while checking that work and relationships have their own particular content. |
| [F045 · Agneta Sabo](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Offence implies shame and lasting traces | Open content evaluation | Treat secrecy and emotional consequences as chosen individual fiction, not a required crime arc. |
| [F052 · Håkan Torstensson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Unmarried status becomes freedom preference | Open content evaluation | Distinguish civil status from deliberate lifelong motives and evaluate variety across similar records. |
| [F053 · Håkan Torstensson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Victimization becomes phone fraud and vigilance | Open content evaluation | Keep incident subtype and emotional consequence explicitly fictional and compatible with the measured victimization definition. |
| [F060 · Marie Landqvist](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Birthplaces imply secure two-parent childhood | Open childhood inference | Keep birthplace distinct from childhood co-residence and emotional conditions; the new birthplace joint does not measure either. |
| [F061 · Marie Landqvist](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Manual work implies moral virtue | Open content evaluation | Describe concrete work and satisfaction without making occupation certify honesty or character. |
| [F064 · Emelie Abdul](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Parent education implies encouragement | Open content evaluation | Treat childhood encouragement as chosen fiction rather than an automatic consequence of parental attainment. |
| [F070 · William Pizarro](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Victimization becomes card fraud and vigilance | Open content evaluation | Trace the fictional subtype and consequence to life construction and avoid presenting them as measured facts. |

### C05 — Attention, omission and repetition

| Finding and historical person | Current status | Remaining acceptance question |
| --- | --- | --- |
| [F004 · Eva Toukabri](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Orientation presented as health | Open attention review | Preserve orientation in the record and review whether its narrative placement is personally relevant and nonmedical. |
| [F023 · Leo Andersson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Membership forces a religious passage | Open attention review | Allow a membership assignment to remain a silent constraint when it adds little personal substance. |
| [F059 · Filip Larsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — One child scene fills many fields | Open attention review | Review all eleven fields together for distinct, age-appropriate substance and unnecessary scene repetition. |
| [F063 · Marie Landqvist](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Own children disappear from account | Open attention review | Maintain a coherent account of two own children and one stepchild without requiring counts in every field. |

### C06 — Relationships and continuity

| Finding and historical person | Current status | Remaining acceptance question |
| --- | --- | --- |
| [F030 · Björn Juncke](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Nonresident child's arrangement missing | Open continuity review | Establish the daughter's location and contact arrangement without assuming she lives in Sweden. |
| [F040 · Anna Zetterlind](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Spouse and parental home unexplained | Open continuity review | Make the shared living and spouse arrangement coherent without treating the household classification as emotional evidence. |
| [F068 · William Pizarro](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — School geography and migration ambiguous | Open continuity review | Clarify where school years occurred without falsely treating nine school years and four Swedish years as a contradiction. |
| [F071 · William Pizarro](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Partner introduced through ceremony | Open continuity review | Establish the relationship with coherent shared-life detail rather than using a holiday gesture as a substitute. |

### C07 — Narrow realization of broad activities

| Finding and historical person | Current status | Remaining acceptance question |
| --- | --- | --- |
| [F013 · Saga Källarsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Crafts define an entire character | Open realization diversity | Evaluate varied craft realizations and narrative roles without changing the sampled broad activity. |
| [F017 · Saga Källarsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Reading becomes a print-book preference | Open realization diversity | Separate measured visit/reading frequency from fictional media, borrowing and genre choices. |
| [F020 · Niklas Paulsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Photography becomes an identity | Open realization diversity | Keep broad activity occurrence distinct from enthusiasm, expertise and a dominant pastime. |
| [F027 · Lena Nord](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Unnamed instrument lacks specificity | Open realization diversity | Review compatible, varied fictional instruments and practices without asserting national subtype frequencies. |
| [F031 · Björn Juncke](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Broad role-playing becomes a heavy commitment | Open realization diversity | Check chosen subtype and time burden against the rest of the life; avoid claiming measured subtype frequency. |
| [F036 · Agnes Almlöf](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Crafts repeat soothing precision | Open realization diversity | Evaluate diverse concrete practices and roles while preserving the original broad activity. |
| [F039 · Erik Karlsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Fictional repertoire repeats names | Open realization diversity | Measure supporting-character, pet and scene diversity; a single common repeated name is not an error. |

### C08 — Personality has little observable effect

| Finding and historical person | Current status | Remaining acceptance question |
| --- | --- | --- |
| [F011 · Håkan Vernström](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Personality transmission unproven | Open comparative evaluation | Use matched contrasts or other comparative evaluation of sampled aspects; do not require anger in one portrait. |

### C09 — Swedish and lexical errors

| Finding and historical person | Current status | Remaining acceptance question |
| --- | --- | --- |
| [F003 · Eva Toukabri](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Wrong spouse role word | Open editorial acceptance | Check spouse nouns and pronouns against the established relationship account in every final field. |
| [F015 · Saga Källarsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Unidiomatic friends expression | Open editorial acceptance | Verify a natural Swedish description of meeting friends against the intended action. |
| [F024 · Leo Andersson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Malformed gaming phrase | Open editorial acceptance | Check local Swedish wording while retaining the person's established gaming activity. |
| [F026 · Lena Nord](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Software word used for education | Open editorial acceptance | Use the correct Swedish educational term without changing the sampled educational assignment. |
| [F042 · Anna Zetterlind](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Malformed final word | Open editorial acceptance | Verify the corrected Swedish word in the exact final field and retain a correction receipt. |
| [F046 · Agneta Sabo](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Malformed Swedish survives writer | Open editorial acceptance | Verify idiomatic Swedish against the accepted final text, not just JSON shape or word count. |
| [F050 · Sara Wågström](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Malformed compound | Open editorial acceptance | Verify the specific Swedish compound and preserve the original response plus correction evidence. |
| [F055 · Anna Andersson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Malformed vaping expression | Open editorial acceptance | Correct idiomatic Swedish without changing the sampled tobacco or vaping fact. |
| [F056 · Filip Larsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Baptism spelling changes meaning | Open editorial acceptance | Check the intended Swedish word in context and separately review whether baptism history is established fiction. |
| [F065 · Emelie Abdul](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Malformed clothing word | Open editorial acceptance | Verify the local Swedish correction without altering economic or clothing circumstances. |
| [F066 · Emelie Abdul](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Spelling error | Open editorial acceptance | Verify the exact corrected word and preserve a reviewable correction receipt. |

### C10 — Age, health and competence overreach

| Finding and historical person | Current status | Remaining acceptance question |
| --- | --- | --- |
| [F009 · Ella Larsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Blanket child-health assurance | Open scope review | Limit health and care claims to the scope of child indicators and explicitly chosen compatible fiction. |
| [F022 · Leo Andersson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Gaming implies technical competence | Open scope review | Support specific abilities with concrete established tasks; gaming alone must not certify broad expertise. |
| [F025 · Leo Andersson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Health indicators imply balanced lifestyle | Open scope review | Verify that limited child-health indicators do not become a blanket health or lifestyle assessment. |
| [F049 · Sara Wågström](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — No tobacco implies general health | Open scope review | Ensure absence of smoking or snus does not certify overall health. |
| [F058 · Filip Larsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Toddler uses infant template | Open scope review | Review age-appropriate ordinary variation without diagnosing delay or declaring an ambiguous description impossible. |
| [F067 · Emelie Abdul](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Job membership implies broad competence | Open scope review | Check task-specific abilities against established experience rather than inferring general group-dynamics expertise. |
| [F069 · William Pizarro](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Migration and civic activity imply mentorship | Open scope review | Support particular abilities and experience without automatically converting participation into authority. |
| [F075 · Birgitta Risberg](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Ordinary reading inflated into expertise | Open scope review | Use specific knowledge or demonstrated tasks without turning basic reading into exceptional skill. |

### C11 — Work and measurement language

| Finding and historical person | Current status | Remaining acceptance question |
| --- | --- | --- |
| [F019 · Niklas Paulsson](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Volunteering replaces activity status | Open activity-status coverage | Represent employment, study, retirement or unknown activity explicitly before interpreting civic engagement as work. |
| [F041 · Anna Zetterlind](EVIDENCE.md#historical-reports "Archived original: reports/review-2026-11-30/report.html") — Screening jargon reaches portrait | Open work/language review | Retain screening-versus-diagnosis scope while expressing an appropriate account without invented symptoms. |

### C12 — Evaluation does not yet establish individuality

Cross-cutting evaluation requirement: code checks, source hashes and export integrity answer different questions from portrait quality. It adds no extra numbered finding. No new comparative literary acceptance is claimed here.

## How an entry can close

Add a specific current artifact, final-text hash and scoped assessment that answers the entry’s acceptance question. For population claims, include supported conditional evidence and distribution checks; for content claims, inspect the relevant assignment, life material and final wording. Cohort-level repetition and personality transmission need comparative evidence. Preserve the old status and observation as history, and identify whether the new evidence concerns the original person, a controlled contrast or a different release cohort.

Completing this register closes the documentation task of accounting for all 75 findings. It does not itself close the scientific or editorial findings.
