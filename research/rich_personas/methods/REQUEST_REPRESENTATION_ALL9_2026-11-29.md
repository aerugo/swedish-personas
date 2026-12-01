# Offline representation check and proposed development cohort

All nine context-blocked broad48 requests fit the pinned offline estimator after applying the production `json-whitespace-only-0.1` representation. The full 8,192-token output allowance and 64-token reserve remain unchanged. No requests were sent and no archived files were changed.

[The structured probe](request_representation_all9_2026_11_29.json) records full before/after budgets, exact request hashes, original validation errors, source hashes and preservation checks. [The reproducible script](probe_request_representation_all9.py) uses the actual production helpers. Decoded JSON types, key order and values match; original JSON string lexemes, fences, system text, validation feedback and settings are preserved. Ali's duplicate-key assistant response cannot be strictly decoded, so it remains byte-for-byte unchanged; compacting its initial payload still supplies enough room.

Indices below are zero-based in the original 48-person sample. Headroom is the remainder after reserving the full output allowance, before subtracting the 64-token safety reserve.

| Index / person | Stage | Original input estimate | Represented input estimate | Resulting headroom |
|---|---|---:|---:|---:|
|8 Fredrik Holstensson|Life retry|24,515|21,075|3,501|
|9 Anneli Wennerdahl|Life retry|25,490|21,710|2,866|
|15 Magnus Ahmadi|Life retry|25,449|21,985|2,591|
|21 Frida Välimäki|Life retry|25,271|21,755|2,821|
|25 Ali Berg|Life retry|25,463|23,132|1,444|
|29 Olof Johansson|Initial writer|25,559|22,562|2,014|
|33 Johan Andersson|Life retry|25,385|21,775|2,801|
|39 Sebastian Thomsen|Life retry|25,289|21,605|2,971|
|42 Joakim Yaqobi|Life retry|26,327|22,549|2,027|

This establishes offline feasibility, not schema recovery or identical model behaviour. The estimator is calibrated, not provider-exact. Original family, reference and duplicate-key errors remain. The two interrupted dispatches without receipts are excluded and must not be silently resubmitted.

## Recommended eight-person development check

Use indices **9,11,17,25,29,32,41,42** from the complete original pool with seed 2026112931 and narrative seed 0. [The cohort specification](request_representation_family_development_cohort_2026_11_29.json) includes every original row ID, full-row/base/component digest, exact historical errors and source bindings. Generate the same 48-row pool before selecting; do not sample an eight-row replacement pool.

| Index / person | Purpose |
|---|---|
|9 Anneli Wennerdahl|Blocked child-age arithmetic and missing provenance anchor.|
|11 Christer Harambasic|Previously accepted birth object under `event`; nine-year age conflict missed because zero linked events were checked.|
|17 Elias Karlsson|Completed child comparator with siblings and migration history; originally needed one birth-age schema retry.|
|25 Ali Berg|Duplicate `event` key; preserve ambiguity until a valid model response exists.|
|29 Olof Johansson|Accepted life followed by a blocked initial writer request.|
|32 Camilla Larsson|Previously accepted misplaced birth objects with two ten-year age conflicts.|
|41 Johanna Åhlberg|Rich completed portrait with correct birth arithmetic but misplaced objects; correct handling should preserve the coherent family.|
|42 Joakim Yaqobi|Largest blocked retry and empty provenance IDs for a health fact already in the dossier.|

These are four blocked cases, two missed family errors and two completed comparators. Johanna is not schema-clean, and Elias is not a first-attempt control. Five have existing work profiles. This selection better tests the newly discovered family-shape gap than a cohort containing only rejected responses.

Use a new development directory. Keep source rows exact, retain all outcomes and inspect all eleven fields, both lists and applicable work tasks. Separate operational completion, source/family correctness and whole-portrait quality. Do not add a judge/editor call or demand uniformly plain prose. Fredrik's household-position mismatch and Magnus's unsupported death/reference case remain outside this small live cohort, though their representation budgets were checked offline. Eight targeted development people cannot establish release readiness or population realism.
