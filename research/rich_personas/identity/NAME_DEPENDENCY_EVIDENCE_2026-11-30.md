# Name/background dependency: evidence and a modeling boundary

Research update for W2; no naming rates activated. The current independent
first/surname adapter remains unchanged during the frozen writing comparison.

An origin-aware name generator should model family naming histories. It should
not reject an unfamiliar first/surname pairing merely because it differs from
the most common pattern for a birth country.

## Swedish evidence located

**Marriage and surname transmission.** Isof commissioned SCB register statistics
for different-sex marriages in five-year snapshots, 1985–2020. Leibring reports
that about 44% of 2020 newlyweds kept their respective surnames, compared with
about 10% in 1985; adoption and double-name choices also vary over time. This is
a usable historical-cohort anchor for a naming mechanism, not an origin-specific
joint distribution or a probability for all currently married people. The author
explicitly identifies age, remarriage, region and birth-origin breakdowns as
missing. Keep reported rounded categories intact rather than forcing them into
an exhaustive normalized vector. [Isof primary publication](https://sprakochfolkminnen.diva-portal.org/smash/get/diva2:1808939/FULLTEXT01.pdf).

**Joint first/surname statistics.** SCB's FAQ states that it does not publish
first names and surnames together for confidentiality reasons. This limits that
specific public source; it does not prove that no suitable aggregate research
exists. Its undated headline name counts are not treated here as current 2025
calibration. [SCB FAQ](https://www.scb.se/hitta-statistik/statistik-efter-amne/befolkning-och-levnadsforhallanden/ovrigt/namnstatistik/produktrelaterat/Fordjupad-information/fragor-och-svar-om-namnstatistiken/).

**Name changes after migration.** Arai and Skogman Thoursie's Swedish study
compares immigrants who changed to Swedish-sounding/neutral surnames with
non-changers from the same birth regions. It establishes a relevant mechanism
and research lead, not a contemporary national probability of such a change.
No coefficient from its earnings analysis is imported into this sampler.
[Stockholm University working paper record](https://swopec.hhs.se/sulcis/abs/sulcis2007_001.htm).

**Current surname mechanisms.** Skatteverket documents retaining one's name,
adopting a spouse's name, forming a double surname and retaining a surname after
divorce unless a change is requested. These are available pathways, not observed
frequencies. [Skatteverket](https://www.skatteverket.se/privat/folkbokforing/namn/bytefternamn.4.76a43be412206334b89800020669.html).

## Consequence for the generator

Separate a birth-name model from later surname transmission. Draw family/origin,
birth cohort and naming history jointly enough that the final name fits a
possible life. Preserve statistical evidence for name marginals, and declare
unknown conditional weights as model assumptions. Marriage, mixed families,
adoption and voluntary name change are possible mechanisms; do not attach one
as a compulsory explanation to every uncommon name.

For Eva, Sweden-born parents do not establish the origin of her current married
surname. The record lacks the naming history, so a specific explanation remains
unestablished. This supports improving the generative mechanism, not inventing
an ethnicity for Eva or rewriting her family to match a name stereotype.

Next deliverable: a source/assumption register for conditional naming, with
historical marriage-name choices separated from birth-country/cohort name
pools and intergenerational transmission. Assess both marginal name frequencies
and conditional diversity. A new naming model must allow shared and unshared
surnames within families and leave gender identity, faith and orientation to
their own components. The sources above do not yet provide a complete model.
