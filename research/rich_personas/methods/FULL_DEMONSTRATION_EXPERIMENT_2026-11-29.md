# Complete-portrait demonstrations: paired writer experiment

Predeclared before inference, 2026-11-29. This is an isolated development test, not a production change or a claim that complete examples will solve the writing problem.

## Design and serving constraint

Use all eight people, in their existing order, from `artifacts/rich/gemma_notes_work_v1_replay8`. Copy each exact **full writer payload** from its recorded request. Preserve all source constraints, life material, relatives/history, work commitments, priorities and chosen background entrypoint. No corrected person-specific input, silent compaction, resampling, new life generation, plausibility edit or judge call.

Generate a fresh paired control and demonstration response for each person: sixteen new writer responses in total. Both arms use the same Gemma 4 31B endpoint, temperature 0.7, **4096 maximum output tokens**, and format-validation policy. The control uses the exact preferred v1 system text, SHA256 `14b5407150c870be2730ecad7b686dda39e292abe7227de21263bd43d7e6e16b`. The treatment adds two complete authored demonstrations, adult and child, covering all eleven fields and both lists, with explicit fictional provenance. Preserve the exact v1 text within that prompt and archive the complete combined prompt/hash.

The original intention was to retain 8192 output tokens. Actual baseline receipts show a longest prompt of 23,569 tokens. Against the observed endpoint limit of 32,768 total tokens, that leaves only 1007 tokens for additional prompt material when reserving 8192 for output. Two complete demonstrations will not fit. A 4096 budget therefore applies to **both new arms**, while the production default remains 8192. Baseline completions were roughly 900–1600 tokens, but that is no guarantee against truncation: record finish reasons and preserve any truncated or failed response. Do not quietly shorten examples, lower only one arm's budget, or compare a fresh treatment exclusively with the old 8192-budget outputs.

The old baseline and original preferred Stig/Julia remain qualitative references. The primary comparison is the new same-budget pair. A single stochastic response in each condition cannot estimate a general causal effect size. Account for all people, raw attempts, request/response hashes, timing and new usage separately; report any retries and missing fields. Do not select the best of several unreported outputs.

## What earlier experiments establish

The [v2 reading](GEMMA_STYLE_GUIDE_V2_INDEPENDENT_READING.md) found useful actions alongside malformed Swedish, positive appraisal and source drift. It changed examples, input compression, draft selection and order together. Saga and the developed high-five scene were removed before writing. Thus it neither proves demonstrations ineffective nor supports repeating selected-only input reduction. The new test keeps all baseline material.

The [v3 design](STYLEGUIDE_V3_EXPERIMENT.md) varied two general instructions. The archived `gemma_styleguide_v3_broad13/editorial_reading.json` found no consistent improvement: upbringing-first openings, abstract praise and language errors remained. More general admonitions did not reliably deliver the intended prose.

In the preferred `gemma_styleguide_v1_8k` portraits, Julia points out letters to Leo and gives him a high-five when a sentence works; she lunches with Saga and searches the bushes for Buster's ball. Stig photographs something, transfers the pictures and emails relatives; his daughter provides theatre tickets. These are relationships and actions with continuity. Their warmth is allowed. The same texts also contain inflated competence, reassurance and errors such as “höstlov” for a leaf. Use their substantive strengths as the target, not every sentence as an exemplar to imitate.

## Predeclared reading and acceptance

Read **all eleven fields and both lists for all eight people in both new arms**. Read the complete portrait before recording targeted faults. Compare source fidelity and literary quality separately, then judge the result jointly. Exact quotes and JSON paths must bind to the final profile/request hashes. Report gains and losses even where they oppose the overall result.

Assess:

- Whether the reader meets a particular person: recognizable relationships, history, everyday choices, reactions and useful action sequences. Specific nouns alone, extra possessions, longer fields or more adjectives are not richness.
- Whether fields develop different aspects of one life, without repeating the same small set of facts or ending each activity in a positive character assessment. A scene is optional; a direct factual sentence can be excellent.
- Whether meaningful history and selected rare characteristics survive. Distinguish useful variation in omitted common facts from losing the relationship or event that gives a portrait its substance. Check that what is said agrees with nonresident children, work and other established continuity.
- Whether Swedish reads naturally, with precise verbs, idiomatic combinations and coherent rhythm. Distinguish definite language errors from taste judgments; one metaphor or warm sentence is not failure.
- Whether comfortable lives remain comfortable and unusual combinations remain possible. No quotas for trouble, trauma, quirks, scenes, emotional valence or named relationships are introduced.
- Whether meals, work, care, interests and plans carry actual information where elaboration is useful. “Vardagsmat som passar en tonårsfamilj” is still generic; a distinctive interaction or actual meal need not appear in every bio.

Format completeness, passing tests, fewer flagged words and lower token cost are necessary operational observations, not literary acceptance. A clear source-fidelity regression or loss of defining character must not be concealed by smoother style. If the result is mixed, report it as mixed and retain both arms. Do not promote the recipe on the strength of a few attractive excerpts.

## Source-fidelity targets, kept outside the generation prompt

These are review checks against baseline records, not person-specific corrections supplied to the model. Paths are relative to `gemma_notes_work_v1_replay8/profiles/<ID>.json`; full IDs and decoded writer-source pointers are in [the canonical-brief predeclaration](CANONICAL_BRIEF_EXPERIMENT_2026-11-29.md).

| Target | Baseline paths and boundary |
|---|---|
| Martin: education duration | `/life_record/details/26/text`, `/texts/cultural_background`: after ninth grade versus highest completed education shorter than nine years. Attending a grade without completing it can be compatible; do not equate duration with exit age or automatically reject ninth-grade attendance. |
| Christoffer: diagnosis period | `/life_record/details/27/text`, `/texts/healthcare_persona`: “never” or no current clinical diagnosis does not follow from no reported doctor diagnosis during the last twelve months. |
| Yvonne: current/lifetime tobacco | `/life_record/details/27/text`, `/texts/healthcare_persona`: current non-use does not establish never smoking/snusing. |
| Activity frequencies | Yvonne `/life_record/details/8/text`: weekly TV versus monthly-but-less-than-weekly; distinguish film from TV series. Erik `/life_record/details/19/text` and `/texts/travel_persona`: quarterly reserve visits versus less than quarterly. Fredrik `/life_record/details/20/text`: weekly film does not imply frequent documentaries. |
| Fredrik: food and health | `/life_record/details/7/text`, `/texts/culinary_persona`: E216 includes a vegetarian equivalent, not merely fresh fish/meat. `/texts/healthcare_persona`: overweight is unassigned; the canonical trial's stronger “obesitas” is a regression to watch, not a target fact. |
| Unmeasured consequences | Erik `/life_record/details/26/text`, `/texts/healthcare_persona`: mild symptoms/no reported disability do not establish zero work impact. Martin's gambling screen does not establish harmless financial consequences. Do not infer severe consequences either. |
| Child health | Asha, Rickard and Liam `/texts/healthcare_persona`: generic healthy/adequately cared-for assertions are not supplied by child-health sampling. Everyday care actions can be fictional without manufacturing a general health assessment. |
| Debt/history and relatives | Fredrik `/life_record/details/24/text`: current no enforcement debt is not lifetime absence of all debts. Erik d12/d13: Sami, phone contact and occasional shared board games must be considered when assessing relational loss, not counted as mandatory names or phrases. |

These are not exhaustive. Record new errors, omissions and scope changes anywhere. The baseline family checks establish explicit count/arithmetic consistency; they do not certify every event's semantic label or new prose claim.

## Contamination checks

Before inference, freeze an inventory of example-specific names, places, ages, jobs, named objects, unusual food details, family arrangements, health/crime/religion traits, characteristic phrases and recognizable action/plot sequences. Preserve the examples and their authored provenance; they are not sampled evidence or distribution targets.

After generation, compare possible matches against each person's **baseline payload first**. A dog, child, football or a familiar Swedish name already present in the input is not evidence of copying. Flag unsupported transfer of an example's distinctive name/trait, an unusual sequence, or a cluster of details. Check semantic imitation as well as exact strings; repeated paragraph structure or the same resolution across people can contaminate the collection without copying words. Conversely, shared ordinary phrasing alone is not sufficient proof.

Look especially for the adult demonstration exporting its relationship pattern, employment history or self-rated health to other adults, and the child demonstration exporting a sibling/hobby/school performance to children without those circumstances. Neither authored example supplies crime, debt or illness history; their absence must not become an invented assertion that other people lack these experiences. Repeated little mishaps or neatly repaired conflicts would also become a formula. Treat candidate string matches as prompts for reading, not automatic failures or a lexical ban.

### Frozen example inventory and independent reading

The complete authored prompt independently read before inference is [writer_styleguide_full_examples_v1.txt](writer_styleguide_full_examples_v1.txt), SHA256 `a95fabe00177caf7f135ec2f6b0851255a9e9ce80d12deb78bf3e8a2bc9ad25e`. Its [provenance](writer_styleguide_full_examples_v1.provenance.json) records every example circumstance as fictional. The final reading includes the revised adult arts sentence and the clarified instruction to write the person in the actual input.

| Example | Candidate identity/trait transfers | Characteristic sequences to inspect in context |
|---|---|---|
| Nora Sandell, 46 | Alingsås; library studies in Borås; librarian; husband Oskar; Märta, 16; Hjalmar, 12; neighbour Leena; friend Cecilia; row house and garden; good self-rated health | Friday dinner continues after children leave and Märta returns; visitor remembers a cover and Nora searches with a colleague; pencil-marked book-club passages; hemming trousers while Märta stands at a mirror; tomatoes, beans and dahlias with seed notes and exchanged plants; plant-swap table; spouses swim in separate lanes and meet at the exit; family debates coast versus city; fish, boiled potatoes, lemon-and-dill sauce tasted by both spouses; son cooks the whole pancake batch; parents divide dental accompaniment according to working days. |
| Otto Hedman, 10 | Sundsvall; grade four; friend Nila; parents Annika and Jens; brother Isak, 15; grandfather in Härnösand; own small room beside the kitchen; weekly gymnastics | Sit at front of bus and guess stops; invented bus route, island and last departure waiting for everyone; block-built stops, paper labels and recorded announcements on an old phone; planned trip to the terminus; tell Nila a story before writing it; watch an older brother play with friends; borrow the brother's old comics; grandfather points out his old workplace and Otto asks about the desk; oven pancake with lingonberry jam, measuring flour and preferring the edge; one more bedtime story to tell; ask before the dental chair tilts while father sits beside him. |

The independently read examples are suitable to test. Nora's visitor-search sequence shows competence through work; Märta and Leena take different roles across fields instead of simply recurring as names. Otto's game develops through collaboration, drawings and a plan; his care passage describes an interaction without an invented general health assessment. Natural warmth is a strength here and need not be removed.

Watch three specific limits without turning them into automatic rejection rules. Otto's bus/map theme occupies several fields and could induce portraits built around one overextended hobby. Both examples contain dental accompaniment, which could become a stock replacement for the earlier repeated health-centre material. Nora's fictional good-health self-rating could be imported where the person's source record supplies none. Also inspect whether the two comfortable, two-parent households encourage unsupported family harmony or household changes. Common meals, books, buses, bedtime and dental visits are not themselves contamination; an unsupported distinctive combination, transferred circumstance or collection-wide repeated plot is stronger evidence. These observations do not require adding adversity, a flaw, a scene quota or new prompt prohibitions.

## Why complete examples may still fail

Completeness can demonstrate cross-field continuity and how to distribute substantial material; it cannot establish that the prose is good. Two biographies can model eleven tiny topic summaries, a repeated moral conclusion, or a compulsory scene in every field. A schoolchild/adult pair also does not cover infants, old age, unusual households or varied health circumstances. The model may copy surface objects or plots while retaining generic appraisal underneath.

The baseline inputs contain conflicting fictional paraphrases beside correct source statements. Stylistic demonstrations do not reconcile those automatically, and a vivid example can encourage more confident invention. Longer prompts also increase serving pressure. Inspect the authored texts independently before use, preserve the paired failures afterward, and judge whether the final people become more believable and particular without losing source meaning.
