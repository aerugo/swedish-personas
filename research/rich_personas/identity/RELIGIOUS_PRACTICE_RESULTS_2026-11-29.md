# Recipe 0.30: clearer attendance statistics, integration passes, prose unaccepted

The [declared checkpoint](RELIGIOUS_PRACTICE_PLAN_2026-11-29.md) is complete.
The real generator and exporter support an opt-in three-state attendance measure.
Two complete portraits preserve useful work and family details, but still lose
source precision, ordinary interactions and natural Swedish. This is not a
literary improvement or a production default change.

## Source and implementation

The old monthly threshold could not distinguish occasional from no visits.
The inspected [SOM chapter by Magnus Hagevi](https://www.gu.se/sites/default/files/2026-05/355-372%20Magnus%20Hagevi.pdf),
figure 1, printed page 357, gives a complete 2025 partition: 9% at least monthly,
30% some visits below monthly and 61% no visits in the preceding twelve months.
These are rounded survey estimates for valid respondents. The exact 2025 sample
size was not established; the figure reports a range across years. The earlier
trend report gives 8% monthly. That discrepancy remains unexplained. Recipe 0.30
explicitly uses the complete new partition and retains the old assignment/source
receipt. It does not average the estimates or claim that the older one was wrong.

The [evidence file](religious_attendance_2025.json) retains the PDF hash, scope,
denominator, period and limitations. One categorical draw supplies both frequency
and the derived monthly threshold. A permitted recorded frequency edit updates
the threshold; direct threshold edits are rejected. Under-16s receive no adult
score. A separate deterministic stream leaves other draws unchanged, except for
the recorded attendance context of related components.

No new personality, ethnicity or denomination association is introduced. None in
a year does not imply atheism or lifelong nonattendance. Occasional visits do
not determine affiliation, venue or motive. Positive frequency and its threshold
are one narrative topic; absence receives no emphasis. Compatible circumstances
can still be fictional elaboration.

The [conflict inventory](../../../artifacts/rich/religious_practice30_checks/source_conflict_inventory.json)
qualifies the earlier writing review. Johan's marriage-date change is a new
writer error. Emma's child counts leave a relationship unresolved, not impossible.
Martin's rare gaming category and “ibland” do not alone prove a frequency
contradiction. Habitual framing merits review, not automatic deletion. Old outputs
remain untouched.

## Executed checks

- Four focused tests and the full rich suite pass: **767 tests**. They cover
  deterministic frequencies, age scope, source/seed reconstruction, dependent
  edits, tampering and unchanged other assignments. An initial shell timeout was
  rerun to completion; its separate log remains.
- Thirty thousand random draws give 9.14%, 30.06% and 60.80%. A deterministic
  10,000-point quantile test gives exactly 900/3,000/6,100. These are sampler checks
  against the specified model, not empirical population validation.
- Fixed pool: 64 people, seed `2026112999`. No eligible person aged 18–65 has the
  monthly state. Indices 0 and 3 are the first cases in the other two states.
  No reroll. The selection file's “three-state panel” describes the intended
  design; `states_complete: false` and its two rows describe the actual coverage.
- Real generation: **two portraits, 22 fields, four lists and two work profiles**;
  no failed/dropped people. The cheap classifier scores both 4, so no editing is
  invoked. All ten BFAS aspects and occupation/history receipts remain.
- Ten first-attempt Gemma requests: **167,384 input + 10,571 output = 177,955
  reported tokens**. Writer allowance 8,192. Complete messages and allowances
  retained; minimum estimated context headroom 790. No critic or literary rewrite.
- Actual development export reconstructs frozen inputs. Readback matches every
  text field, four decoded legacy list strings and both complete rich profiles.
- The [HTML report](../../../artifacts/rich/religious_practice30_pilot/report.html)
  matches all 22 fields/list items. Search and 1440/390 layouts pass without
  browser errors or horizontal overflow. Desktop overview and mobile reading
  screenshots were visually inspected; this is not whole-page visual review.

Receipts: [mechanical](../../../artifacts/rich/religious_practice30_pilot/mechanical_verification.json),
[export](../../../artifacts/rich/religious_practice30_pilot/export_verification.json),
[browser](../../../artifacts/rich/religious_practice30_pilot/visual_qa/browser_verification.json),
[selection/numerical](../../../artifacts/rich/religious_practice30_checks/selection_and_distribution.json).

## Complete-portrait reading

Codex read every field/list against the records and preferred Stig/Julia and
Fredrik references. This is model-based editorial reading, not independent human
assessment. The [reading attachment](../../../artifacts/rich/religious_practice30_pilot/editorial_reading.json)
contains 17 mechanically verified quotations and the full findings.

**Claes, 63, 729 words.** Concrete care work, wife Karin, adult children,
grandchild reading and a shared dinner survive. Monthly board games with Karin
disappear while resilience, stability, balance and social relief expand.
Occasional attendance survives, but its time window does not. Unaffiliated
self-description coexists with belief and church membership without forced
editing; omitting some identity facts is not itself contradiction. “Upplever inte
av” is a clear language error; “tungstämplad erfarenhet” is awkward.

**Jonas, 55, 600 words.** His own daughter and his partner's two children remain
distinct, and renovation work is concrete. This particular stepfamily is fiction
compatible with the counts, not a statistically established joint household.
Important faith coexists with no visits in the year. But already in the life
stage, that period-bound zero becomes “sällan”; the writer repeats it. This loses
precision rather than proving a contradiction about all earlier years. No
absence sentence was necessary. Food and ambition remain generic. Tobacco/alcohol
absence becomes global health praise. Carpentry is his sampled occupation, so it
should not be counted as an invented woodworking hobby.

The portraits fall short of the preferred examples' connected gestures and
unforced concrete detail. There is no concurrent control here, so this pilot
cannot identify a causal prose effect of the new source. No generated biography
was improved after the fact for the report. Integration passes; writing and
population acceptance remain open.

## Specific next correction

Claes's sampled orientation is `uncertain`. Selection assigns it zero emphasis
with `missing_state_is_constraint_only`. The inspected [FHM SRHR report](https://www.folkhalsomyndigheten.se/publikationer-och-material/publikationsarkiv/s/sexuell-och-reproduktiv-halsa-och-rattigheter-srhr-i-sverige-2024/?pub=158186),
table 3, treats uncertainty as an answer: 1.8% of men, CI 1.4–2.3. Table 2 also
separates uncertain gender identity and declining a category. Such responses are
not unrecorded answers. These are not age-specific estimates; uncertainty does
not establish another orientation, partner gender, distress or a life story.

Next inspect these states' source wording, then version their narrative policy.
Distinguish valid self-description from actual missingness and apply stochastic
inclusion without compulsory identity passages. Preserve old receipts and
unrelated random priorities; replay saved cases before new inference. Then check
whether the meaning survives life building and writing. This fixes a concrete
implementation defect rather than repeating an undirected prompt sweep.

Attendance-window fidelity, family relationships and true chronology errors are
separate outstanding work. None calls for stronger personality coefficients,
outlier quotas or an explanation of every unusual combination. J5/J6 and the
overall goal remain open.

## Reproduction

```sh
.venv/bin/python src/rich_generate.py --output artifacts/rich/religious_practice30_pilot --size 64 --seed 2026112999 --development-indices 0,3 --religious-practice --writer-style swedish-guide-v1 --life-material concrete-notes --work-before-life --workers 2 --key-file /Users/hugi/Desktop/inference-key.txt
.venv/bin/python research/rich_personas/identity/religious_practice_audit.py --run artifacts/rich/religious_practice30_pilot
.venv/bin/python src/rich_export.py export --run artifacts/rich/religious_practice30_pilot --out artifacts/rich/religious_practice30_pilot_export --allow-development
.venv/bin/python research/rich_personas/identity/religious_practice_reading.py
.venv/bin/python src/rich_report.py --run artifacts/rich/religious_practice30_pilot --output artifacts/rich/religious_practice30_pilot/report.html
```

Historical replay uses frozen code/inputs. Do not overwrite the pilot with changed
code or call new stochastic text generation a deterministic replay.
