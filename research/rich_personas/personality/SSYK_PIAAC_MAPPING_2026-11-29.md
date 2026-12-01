# Verified occupation crosswalk and remaining education gap

Use SCB's actual SSYK 2012–ISCO-08 key, not a first-digit shortcut.
The [reproducible extraction](audit_occupation_crosswalk.py) records every
source row, possible ISCO code and possible coarse group in the
[audit artifact](ssyk_piaac_crosswalk_audit_2026-11-29.json). It activates no link.

The official [SCB classification page](https://www.scb.se/ssyk/) supplies the
2016-09-05 key. Its `Nyckel` sheet has 429 SSYK categories. ISCO codes map into
the four PIAAC groupings documented in
[OECD's 2024 report, note 8](https://www.oecd.org/en/publications/do-adults-have-the-skills-they-need-to-thrive-in-a-changing-world_b263dc5d-en/full-report/outcomes-of-investment-in-skills_44d6c788.html).
Several SSYK categories contain ISCO codes from more than one coarse group.

| Crosswalk result | SSYK categories | Employees in the cached SCB 2024 input |
| --- | ---: | ---: |
| All possible ISCO codes yield one coarse group | 391 | 4,461,311 |
| Possible ISCO codes span multiple coarse groups | 35 | 509,437 |
| Military categories outside the four-group mapping | 3 | 14,190 |
| Unknown occupation (`0002`), outside the key | — | 21,704 |

The employee counts summarize all rows/ages in the existing occupation extract.
They are not a new population estimate or the exact 16–65 target mixture.
No title count or number of crosswalk alternatives supplies a workforce share.
For a split category, require a supported mixture or retain an explicit no-link
fallback rather than randomly choosing ISCO codes with invented equal weights.

Even among uniquely mapped categories, ten disagree with the first-digit
shortcut. Examples include traffic instructors (`3441` → ISCO `5165`), medical
secretaries/health administrators (`4117` → `3341,3344`) and café/confectionery
assistants (`9413` → `5246`). The artifact records all ten. This matters before
calibration: an apparently harmless shortcut would attach the wrong personality
group distribution to some jobs.

## Education is not yet mapped

The persona foundation samples eight source states: two pre-upper-secondary
duration groups, two upper-secondary duration groups, postsecondary shorter
than three years, postsecondary three years or more, research education, and
unknown. PIAAC's available six-category variable instead separates ISCED97
postsecondary non-tertiary, professional tertiary, bachelor, and master/research
qualifications. Duration alone does not identify these categories.

The official OECD codebook labels and worksheet coordinates are frozen in the
[fit artifact](piaac_occupation_fit_2026-11-29.json). The current Swedish public
file has no usable `B2_Q01`, `B2_Q01_TC1`, `EDCAT7_TC1` or `EDCAT8_TC1` values;
the new audit preserves their missing-code counts. The reviewed sources do not
yet establish an executable exact education crosswalk.

Next find a Swedish joint table or defensible qualification-level crosswalk and
mixture weights. Otherwise specify a coarser identifiable common model with its
changed adjustment set and sensitivity analysis. Do not drop education from an
existing adjusted estimate, invent a qualification or call a first-digit
occupation conversion sufficient for transport. The current employee-only
restriction does match the base sampler's explicit `anställd` assignment;
non-employees and older ages still need their own declared handling.
