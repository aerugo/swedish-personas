# Demonstration scope: one frozen Broad48 conflict

Research only; no changes to sampled records, code, requests or biographies. The companion JSON binds the exact files and the offline cohort scan.

**Finding.** Oscar Kalkan (`558f8d3f3c747768ec65a7cb2ed378bf`, sample index22) has `som_holiday_may_day=yes` and `som_demonstration=no`. Different source years do not resolve the conflict in the *current generation contract*. Both actual writer rows mean the same past-twelve-month window. This is an input consistency gap, not evidence that the writer should restore May Day participation or that an unusual political life is implausible.

## Source observations versus target meaning

- `selected_components/51`: demonstration=no; source `som_trends_2025`, year2025, national marginal7%. The primary report’s PDF page38 says participation during the past12months.
- `selected_components/59`: May Day demonstration=yes; source `som_holidays_2024`, year2024, national marginal5%, sampled age30–49 marginal7% (n483). PDF page13 (printed11), Table9; question wording on PDF page5 is also past12months.
- These are different surveys, not conflicting observations of one real person. Their measurement windows need not coincide. Their years cannot establish which year this fictional person demonstrated.
- The saved `prose.attempt1.json`, decoded `receipt.request.messages[1].content`, projects the positive at `/statistiska_ramar/innehall/26`: “Deltagit i första maj-demonstration: ja (under de senaste tolv månaderna).” The negative is `/statistiska_ramar/endast_kontroll/27`: “Deltagit i demonstration: nej (under de senaste tolv månaderna).” `persona_reference_year` is2025.
- The same request’s global rule explicitly says `reference_year` denotes the **source year**, and must not become an invented event year. There is no separate dated target-window identifier. Treating these rows as individual2024 versus2025 events would violate this contract rather than explain it.

Thus there is a concrete same-window subset conflict in the generation input, although exact calendar endpoints remain undocumented. A future policy retaining genuinely distinct historical windows could permit the combination, but would be a changed longitudinal model, not a repair justified by these marginal tables alone.

## What currently catches dependencies

`rich_components._everyday` configures volunteer subtypes under any volunteering and Swedish-film frequency under all-film frequency. `sample_components` couples their draws and saves `distribution.parent_conditioning`; it does neither for May Day. `rich_pipeline.component_constraints` checks declared parent links, household/assets/life-history and recorded-crime constraints. It currently returns `[]` on Oscar’s complete assignments. `rich_selection.build_candidate_bank` delegates to that same function; it is not an additional dependency detector. The pre-life classifier scored Oscar4 and did not invoke editing; that fallible plausibility score is not a semantic consistency certificate.

Offline scan of the unchanged48 sampled rows:42 have both components and **one**, Oscar, has MayDay=yes/demo=no. This is a saved-cohort diagnostic, not an estimated Swedish rate. Life d15 describes occasional May Day demonstrations; the independent full-portrait review finds no meaningful reference in any final field/list. The omission does not reveal why the writer omitted it.

## Smallest bounded future correction

First explicitly declare the common target window for transported current-year activity assignments while retaining each source year. Add a same-window binary subset contract `MayDay -> demonstration` and a deterministic check that rejects the incompatible pair before life generation. Do not infer a year from source metadata, silently flip either assignment, reject all political combinations or require the detail in prose. Distinct/unknown target windows must not be treated as a proven overlap.

For generating valid new samples rather than merely detecting errors, the existing conditional-draw pattern can support a reviewed binary subset coupling: with compatible target marginals `q <= p`, use `P(MayDay=yes | demonstration=yes)=q/p` and zero when the parent is no. Preserve both targets and record that the dependence is modeled; report infeasible `q>p` rather than clamp. Do **not** attach the volunteer-specific implementation unchanged: its commentary and transport assumptions are specific to volunteering.

Oscar illustrates an important limitation before activating such coupling: his child target7% equals the all-age parent target7%, which would make every modeled demonstrator in this age band a May Day participant. That follows from combining mismatched marginals, not from measured Swedish joint evidence. Prefer extracting a compatible same-year age-conditioned parent/subtype pair; otherwise declare and evaluate this strong approximation before activation. The immediate justified fix is an explicit scope-aware conflict diagnostic; the numerical coupling needs that review.

Regression checks should cover same-window yes/no rejection; yes/yes and no/no allowance; distinct or unresolved windows without false rejection; compatible marginals preserved across an offline draw audit; `q>p` visible as unavailable/infeasible; and unchanged archived contracts. No new model calls are required for these checks. The frozen Broad48 sample remains unchanged and its failure/omission stays visible.
