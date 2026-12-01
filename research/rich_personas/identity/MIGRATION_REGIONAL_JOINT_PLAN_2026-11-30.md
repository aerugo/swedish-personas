# Regional migration dependence: development implementation contract

Status: declared before fitting or sampling the new model. Not a production recipe.

The existing country draw and residence-history draw are independent conditional
on five-year age band and registered sex. Introduce the additional regional
dependence supported by SCB's frozen 2024 joint, while retaining the generator's
2025 country probabilities and full duration/ground joint marginal. Country,
ethnicity, citizenship, religion and first-arrival motive remain different concepts.

## Compatible partitions

Do not interpolate across the 0–3/4–9 and 0–4/5–9 boundary. Collapse both sources
to **less than ten / at least ten cumulative registered years**. The 2024 10+
category corresponds to the union of 2025 10–14 and 15+.

Use four common latest-ground groups: work/study; family of non-refugees;
protection/refugee/family; and other/missing/not applicable. In particular, do not
equate 2024 other/not-applicable with 2025 other, or 2024 missing with the combined
2025 missing/not-applicable category. Combining those two groups avoids an
unsupported split. The finer 2025 distinctions are restored conditionally within
each common group, with that within-group independence assumption recorded.

Map current country codes with a frozen UN M49 classification and explicit SCB
exceptions. The actual SCB table places Turkey and Cyprus in Europe from 2004;
an older LISA EU15 grouping would classify them differently and must not be used.
Historical Soviet Union remains in SCB's rest-of-world group; former Yugoslavia,
Serbia/Montenegro and Czechoslovakia map to Europe. Kosovo maps to Europe, Taiwan
to Asia, and unknown birthplace remains unknown. These last crosswalk decisions
are explicit categorical mappings, not inferred ethnicity or migration behavior.

## Fitting and assumptions

For each age/sex stratum, fit a region × common-history probability matrix by
iterative proportional fitting. Row targets are the unchanged 2025 country
mixture aggregated to regions. Column targets are the unchanged 2025 fine-history
distribution aggregated to the common partition. The seed is the 2024 published
joint collapsed to those groups. This transports regional association into new
margins; it does not claim an observed 2025 country-level joint.

Suppressed source cells are **unknown counts in [0,5]**, not zeros or structural
impossibilities. Evaluate seed scenarios 0.5, 2.5 and 5 per suppressed source cell,
plus a weaker-association scenario (square root of seed weights) and independence.
These are sensitivity scenarios, not reconstructed confidential counts, credible
intervals, or a claim to satisfy every 2024 published subtotal simultaneously.
Each fitted scenario must satisfy its 2025 probability margins. A future
constraint-aware uncertainty model can improve these seeds. No default scenario
is accepted for release by this protocol.

Within each region/common-history cell, preserve the existing 2025 mix of finer
grounds and durations. Countries within a region share the added association;
the source does not identify their separate histories. Do not claim that a
US-born person's rate has been measured by a rest-of-world regional rate.
All positive existing fine-history probabilities stay possible in every supported
region. Known age-duration structural constraints must be checked. Zero baseline
cells retain the existing CKM limitations; a new regional zero must not silently
erase a rare combination.

## Development gates

- Exact country mapping coverage; ambiguous/unmapped input fails visibly.
- Every age/sex fit converges with maximum marginal absolute error ≤1e-10.
- Recover each unchanged country probability and each fine-history marginal
  analytically, not only from Monte Carlo.
- Independence recovers the existing history distribution within 1e-10 in every
  supported country. No positive baseline combination becomes impossible.
- Source hashes, suppression counts, kernel scenario, fit residuals, probabilities
  and sampling uniforms are retained; no synthetic weight is called a headcount.
- Check sampling frequency with a fixed seeded simulation and inspect conditional
  shifts, uncertainty sensitivity and sparse strata. Numerical passing is not
  source transport validation or better biography prose.
- Opt in through the real household sampler without changing unrelated household,
  child-count or country draws. Default behavior and all archived samples remain.

No inference calls are needed for these gates. Production recipe/export activation
and complete-person tests follow only after this evidence is reviewed. Shared
family continuity, more detailed country associations and remaining population
dependencies stay open.
