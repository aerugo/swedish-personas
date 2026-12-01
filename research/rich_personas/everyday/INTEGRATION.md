> Historical research note. Its proposal counts and extraction commands predate the assigned-field cleanup. Current inputs are the versioned JSON definitions, checked by `validate_catalogue.py` or `validate_findings.py`; obsolete extraction builders are preserved only in the cleanup evidence archive.

# Everyday components: evidence handoff

This catalogue supplies statistical anchors for rich fictional lives. It does not require mentioning every sampled attribute, and it does not prescribe an emotional quota per person. The model can elaborate routines, interests, relationships, objects and incidents around these anchors. Such detail is fictional elaboration, not an additional measured Swedish prevalence. A museum visit need not become a lifelong passion; volunteering need not become a moral character assessment; a debt must not become a criminal past.

The checkpoint contains **121 research entries from 16 source records**, with **344 joint age/sex cells** and **234 separate conditional cells**. Entries are measurements or declared priors, not 121 independent traits: some share a family, question or threshold. Seven entries describe households, one boat objects and one organisation membership counts. Most reference 2024 or 2025; the child measurements reference 2023, and the holiday-travel measure remains 2022. The scouting youth prior has publication year 2024 and unknown observation year. The 2026 pet press release is recorded but held because its method paragraph leaves the national denominator unclear.

Files:

- `components.json`: numeric anchors, units, eligibility, periods, source locators, dependencies and activation limits.
- `sources.json`: source URLs, sampling frames, survey sizes, response/coverage limitations and cache hashes.
- `dependency_evidence.json`: 160 SCB income-quintile/household-type conditional estimates. These are alternative views of the same respondents, not a full joint distribution.
- `gaps.json`: explicit exclusions and next research targets.
- `raw/`: publisher PDFs, extracted text, HTML receipts, SCB metadata, requests and responses.
- `build_catalogue.py` and `supplement_catalogue.py`: reproducible extraction/build.
- `validate_catalogue.py` and `validation.json`: integrity checks, including source hashes and direct SCB cell reconciliation.

## Useful backbone for biographies

The strongest everyday source is the [SOM culture report for 2025](https://www.gu.se/sites/default/files/2026-06/Kulturvanor%20i%20Sverige%201987-2025.pdf). Its 38 activities include reading, music, crafts, games, cinema, sport, friends and outdoor activity. Each has nested weekly/monthly/quarterly/annual frequencies. This creates far more plausible texture than binary enthusiast labels. The source provides age and sex estimates for annual participation in 32 activities, but not the full age-by-sex-by-frequency table. Preserve that distinction when calibrating.

SOM also supplies current organisation membership, political interest, demonstration participation and nine holidays/customs. The [2024 volunteering study](https://mchs.diva-portal.org/smash/get/diva2%3A1941543/FULLTEXT03.pdf) adds a parent volunteering rate, age conditionals, frequencies among volunteers and overlapping organisation subtypes. Its long prompt includes one-off contributions, so a positive outcome need not produce a weekly volunteer role. Subtypes imply parent participation. They cannot be sampled as unrelated events alongside a second independent volunteering decision.

The [SCB child release](https://www.scb.se/pressmeddelande/ny-statistik-flickor-mar-samre-och-kanner-sig-inte-lika-trygga/) bridges ages 12–15 with 21 measurements of cultural visits, reading, exercise, friends and screen use. It does not cover younger children. Use the actual thresholds and periods: half-year cinema participation is different from weekly reading or a three-hour weekend screen threshold. Sex-specific cells use the adapter's `registered_sex` field; the release itself labels groups girls/boys and does not separately establish gender identity.

## Dependencies that matter immediately

Two SCB pairs are answers to the same question and should be sampled categorically:

| Question | First category | Second category | Remaining category |
| --- | --- | --- | --- |
| Household finances, 2025 | Difficult/very difficult: 9.7% | Easy/very easy: 46.5% | Fairly difficult/fairly easy: 43.8% |
| Regular paid leisure outside home, 2025 | Participates: 62.6% | Does not because of cost: 9.2% | Does not for other reasons: 28.2% |

Their joint age/sex cells support the same categorical construction. `mutually_exclusive_with` and `exclusive_question_family` mark these relations. Material-deprivation indicators overlap. Independently attaching each to a persona would make an artificial catalogue of hardship. Income and household type provide observed conditioning information, but the current evidence does not identify the full correlation structure between all hardship items.

For example, the [SCB economy table](https://api.scb.se/OV0104/v1/doris/sv/ssd/LE/LE0101/LE0101E/LE01012021E01) reports inability to meet an unexpected SEK 14,000 expense at 50.4% in the lowest income quintile and 5.1% in the highest. The relevant income is equivalised disposable household income after tax and transfers, not monthly salary. Single-parent and partnered-with-children rates are 45.8% and 20.5%. These are person-weighted experiences of household circumstances. They are not probabilities per household. The full cells and margins are in `dependency_evidence.json`; do not multiply these probabilities by age/sex estimates.

The [ULF definitions](https://www.scb.se/contentassets/0cd017fd7d7e458189d0027c8da56bd6/ulf-indikatorer-och-redovisningsgrupper-i-statistikdatabasen.pdf) specify registered legal sex and age at the end of the year before the survey. Some household questions distinguish affordability from preference. Lacking internet, shoes, a car or paid leisure for other reasons is not counted as inability to afford it.

## Keep denominator boundaries visible

Pet ownership, dwelling form and boat ownership need household integration. Do not draw independently for members of the same household. Cat and dog ownership overlap; their union is not obtained by addition. The 2024 pet source also gives pet-count distributions conditional on owning that species. Household pet rates can ground an ordinary home scene without forcing the animal into all eleven fields.

Boating participation is a person rate for ages 20–74. Boat ownership is a household rate for households containing someone in that age range. Boat-type percentages refer to objects, so they cannot establish a national sailboat-owner probability. The national scouting count remains inactive as a person probability. A separate `scouts_membership_youth_prior` is now active for ages 8–25 only: nominal 0.025, `model_prior_assignment`, from Scouterna's approximate national reach statement. Publication year 2024 is distinct from its unknown observation year; the rate is not claimed as an observed current-year rate. Membership/affiliation does not establish attendance. No conditional correlations are added, and outside-age membership remains unknown. [Evidence and limits](SCOUTING_EVIDENCE_2026-11-29.md). Party membership is available in aggregate; individual party membership rates are not established here.

Kronofogden provides resident debtor counts by age and sex. The published total includes children even though a headline rate describes an adult denominator. The catalogue instead derives conditional rates using matching SCB population cells and labels the resulting denominator approximate because those cells have disclosure control. Enforcement debt does not mean a criminal record, mortgage debt or lifetime exposure.

## Production use and audit

An entry marked `numeric_anchor` still needs its eligibility and dependency rules; it is not automatic approval for independent sampling. For the initial rich pipeline, prefer graded activities, eligible civic participation, direct child cells and categorical economic questions. Integrate household facts at household level. Hold count-only/object measures and uncertain survey frames until their adapters are explicit. The current travel rate is historical, not a 2025 estimate.

The writer can turn a small number of coherent anchors into a detailed life. It may also leave many sampled facts unmentioned. The active plausibility editor should retain merely unusual combinations and label its judgment as heuristic. Audit changes against the intended distributions before and after editing, including whether economically comfortable or ordinary lives have gained invented hardship and whether minority identities have been systematically removed from counter-stereotypical combinations.

Run from the repository root:

```sh
python3 research/rich_personas/everyday/build_catalogue.py
python3 research/rich_personas/everyday/validate_catalogue.py
```

The checks establish extraction and shape consistency. They do not establish that independently sampled entries reproduce Sweden's joint population distribution, nor that the generated prose has passed human review.
