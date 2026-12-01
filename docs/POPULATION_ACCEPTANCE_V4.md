# Population storage, coverage and acceptance

The current assigned-field projection has 235 catalog entries and 231 statistical properties. It removes 60 globally empty entries and preserves all retained values. Dated counts and receipts below describe the original frozen population and earlier tests. See [current cleanup verification](FIELD_CLEANUP_V4.md).


The release target is ten million actual, deterministic statistical draws.
Full-population acceptance is pending while the canonical build runs; the
[execution register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_STATUS.md) distinguishes completed checks.
Only the fixed uniform sample of one hundred receives model-written text.
Every biography keeps its original global index and UUID; population charts
count the stored statistical rows, including people without biographies.

## What is stored

The original rich projection preserves all base values and every final component
value. Structured objects and lists retain both their complete value and
individually queryable child fields. Component availability reasons and origins
are separate columns. Shared source evidence, model definitions and code are
frozen once in `population/replay`, with hashes in the population manifest.

An audit found that five foundational outcomes had remained only in the
`grounded_dossier` receipt. The supplemental projection exposes them without
changing any original draw:

| Outcome | Property | Meaning of an absent value |
| --- | --- | --- |
| Education source category, including `US` | `component.grounded_education_code` | No available education source cell |
| Employee-register membership, including `false` | `component.grounded_employee_register_member` | No compatible register/population denominator cell |
| Occupation register code, including `0002` | `component.grounded_occupation_register_code` | Not assigned register membership, or membership unavailable |
| Industry register code, including `00` | `component.grounded_industry_register_code` | No applicable industry source cell |
| Selected FHM health indicator and response | `component.grounded_health_self_report` and its `indicator`, `outcome`, `source_id` children | No available source indicator in that age/sex cell |

These are eight property descriptors. Source unknown codes are assigned
categories. A negative register response does not establish unemployment,
retirement or study. A negative health response concerns only the selected
indicator; it does not establish absence of other conditions.

The supplement replays the original independent education, employee,
occupation, industry, health-indicator and health-outcome streams using the
frozen base sampler and the stored demographic context. It does not rerun name
or rich sampling. Expanded Parquet shards sit under `population/supplement`;
the original shards and their receipts remain unchanged. Every expanded file
is read back and all original Arrow columns are compared exactly before commit.
Matching ranges, source hashes and implementation hashes make resume explicit.

The complete source-branch and receipt audit is recorded in
[population-property-coverage.json](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/population-property-coverage.json).
It checked all ten foundational assignment branches and 10,093 final component
assignments in the canonical hundred rows. Their union has 295 property
descriptors; the final population catalog is determined from all shards, rather
than assuming the sample contains every possible structured child.

Omitted receipt fields are documented individually in that audit. They include
source coordinates, probabilities and random uniforms; discarded earlier
assignments; internal resource-mixture classes; unrounded personality latents;
and household age/size proxies used for source eligibility. They remain
replayable provenance. They are not additional final person measurements.
For example, the resource class explicitly does not denote personal income,
and a child-plus-thirty adult-age proxy does not establish a parent's age.

Source category equivalences are preserved: the `100+1` age cell becomes
`age=100` with `age_is_lower_bound=true`; marital codes map one-to-one to legal
status labels; person birthplace status follows its stored country code, with
`ÖOF` denoting source unknown. Parental unresolved statuses are explicit fields.

## Acceptance gates

`population_validate.py` produces five separately timed gates. Completion
requires every gate to pass; a small fixture passing is development evidence,
not acceptance of the full release.

1. **Integrity:** original shard hashes, contiguous index ranges, ten million
   unique indices and UUIDs, frozen source/code hashes, and complete SQLite
   identity-index coverage.
2. **Supplement linkage:** matching original and expanded shard ranges and
   hashes, identical frozen-input declarations, one supplement implementation,
   and recorded exact readback of every original column.
3. **Properties and denominators:** every catalog property has an aggregate;
   assigned plus missing equals the entire population; availability agrees
   with nullness; assigned component values have origins; complete value tables
   and numeric histograms conserve assigned counts. Domain totals count
   person-property assignments, not unique people across overlapping properties.
4. **Declared margins:** actual counts are compared with the executable source
   or model mixture. Controls include the base demographic joint and margins,
   county-conditional municipality, education, employee membership, occupation,
   industry, selected health indicator/outcome, historical name margins and
   family birthplace states. Each comparison states whether it is source-based
   or a transported/model expectation. Simultaneous two-sided Bernstein bounds
   retain rare cells and apply a union bound; they do not assume independence
   between controls or certify unmeasured associations.
5. **Full replay:** the canonical hundred indices are reconstructed from the
   frozen full-receipt sampler. Every projected base value, component value,
   supplement outcome, availability reason and origin must match the stored
   person exactly. The report attachment separately requires the same hundred
   biography IDs, fixed values, model, complete text fields and editorial review.

The family model's one positive-population/zero-background source context,
Gotland registered males aged 100+, uses the declared national same-age/sex
prior. This is a bounded model transport, retained in receipts and expectations,
not a measured local country distribution.

The final canonical acceptance receipt is
`artifacts/releases/v4/population-acceptance.json`; an identical copy belongs in
`reports/release-v4/population-acceptance.json` for report links. The report
assembler rejects incomplete foundational projection, mismatched contract or
population size, failed gates, and a replay sample different from the canonical
hundred.

## Operation and resource bounds

After the original builder has finished both indexing and aggregation, run:

```sh
.venv-names/bin/python src/release_campaign.py supplement
.venv-names/bin/python src/release_campaign.py validate-population
```

The lower-level supplement CLI accepts `--data` and `--workers`; its default is
six workers. It freezes its own implementation before execution and resumes
only matching committed shards. Do not edit frozen implementations. The
original generator and supplemental projection must not write summaries
concurrently: the supplement explicitly requires the builder's complete status.

A ten-thousand-person shard benchmark took 1.219 seconds for supplemental
projection, write and exact readback, with a 622 MB peak process RSS under the
concurrent rich build. Its compressed size grew from 1,883,325 to 1,922,742
bytes. These are local benchmark observations, not a completion-time guarantee.
Six workers use bounded ten-thousand-row batches. Aggregate computation follows
worker completion, uses two DuckDB threads and a 4 GB query-memory limit, and
does not rebuild the unchanged identity index. Expect an additional expanded
copy of roughly the original population-shard size, plus its receipts.

The family-fit acceleration is operational only: all 4,242 exact context fits
were compared before use, and the canonical hundred full/compact records passed
parity. The cache is immutable, read-only and model/source-bound. Its launch
receipt records the adapter and cache hashes. The generator's headline
`completed_rows / elapsed_seconds` after resume includes previously committed
rows; use differences between recent progress records for current throughput.

## Exploration and delivery

SQLite indexes identities and preserves Unicode names. Default name search
matches normalized token fragments; indexed prefix search is available as an
explicit mode. UUID and global index lookup distinguish duplicate names.
Result pages contain at most one hundred records, but offsets can reach the
entire declared population. Deep offsets and fragment searches can scan more
rows; the service reports query errors rather than substituting a small sample.

DuckDB reads only the needed Parquet columns for filtering and cross-tabs.
Single-person lookup resolves the index and reads its one shard. Numeric
properties include counts, minimum, maximum, mean and conserving histograms;
discrete personality scores retain their rounded/clipped T-score scale.
Unresolved categories remain visible. Missing children of a structured value
are described separately from an entirely unavailable assignment.

The server binds to loopback by default. Its public evidence resolver allows
named documentation/source links, historical report snapshots, release evidence
and exact cited historical delivery files. It rejects traversal and symlinks.
Historical transport envelopes expose only public requests and final answers.
Live HTTP checks are recorded in
[population-http-links.json](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/population-http-links.json).

## Independent HTTP acceptance

After the original build and supplemental projection have completed, run:

```sh
.venv-names/bin/python scripts/check_population_api.py \
  --data artifacts/releases/v4/population --serve \
  --output reports/release-v4/population-api-acceptance.json
```

The runner starts and stops its own temporary loopback server. An existing
server can be supplied with `--url http://127.0.0.1:8765` instead of `--serve`.
It imports no population-store query helpers: a separate read-only DuckDB
connection computes expected results from the complete expanded Parquet data.
It checks unique identities and index coverage; every catalog property's
assigned/missing counts; the four identifier fields separately from aggregate
properties; numeric intervals; null, false and source-unknown categories;
filtered and truncated cross-tabs; and full single-person property values.
Search checks include Unicode folding, fragments within names, duplicate names,
UUIDs, global indices, the final record and final page. The canonical run also
checks a page beyond the former 100,000-offset limit.

Defaults cap the run at 100 HTTP requests, a 1,200-second query-phase budget
and a 120-second timeout per request or oracle query. Temporary server startup
has a separate 60-second allowance and shutdown a ten-second allowance before
forced termination. The oracle uses two threads, at most 2 GB query memory and
8 GB temporary spill space, which is deleted at exit. Any response over ten
seconds fails the latency gate; the receipt also records every response time,
median, p95 and maximum. These sequential measurements include first-use
requests and intervening oracle scans. They are not a concurrent-load benchmark
or a claim that ten-second interactions are desirable.

The [evidence schema](../config/population-api-evidence.schema.json) separates
fixture success from canonical acceptance. The completed 2,000-person fixture
passed 143 assertions across 57 HTTP requests, covering 295 catalog entries
and 291 aggregate properties, in 3.42 seconds. Its
[receipt](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/population-api-fixture-acceptance.json) explicitly
leaves the canonical 10M run pending; fixture timing does not establish 10M
query latency. An external server's data contract is verified, but local source
hashes are not presented as attestation of an external server's running code.

CSV is generated in the browser, not by an API endpoint. This runner verifies
the typed values, exact counts, denominators, nulls and truncation metadata
consumed by that exporter. The separate browser acceptance checks actual UTF-8
downloads, quoting, filters and missing/false values. CSV contains the displayed
bounded value table plus its missing row; histogram totals can still cover all
matching records. Structured parent objects link to their children and do not
offer an aggregate CSV export.

## Unattended completion

`scripts/supervise_population_acceptance.py` waits for the canonical builder
without controlling or restarting it. It binds the builder PID to its original
start time and command, checks the exact population contract every sixty
seconds, and stops on a failed/unknown state, a dead or reused PID, changed
operational source files, or a six-hour deadline. It waits through indexing and
aggregation even when all ten million rows have already been written.

Before starting the supplement, it requires complete progress, ten million
actual Parquet rows with contiguous shard receipts, a final identity-index
digest and index coverage, complete base-summary denominators, and the final
hundred linked sample identities. It runs the six-worker supplement and all
five population acceptance gates in sequence, requires exactly the canonical
hundred full-replay indices, copies the acceptance receipt byte for byte to the
public reports directory, and then runs the independent canonical HTTP checks.
That last check uses a temporary ephemeral localhost port; browser acceptance
and final report delivery remain separate steps.

The run directory preserves a read-only implementation snapshot, launch
contract and source hashes, current status, event log and separate stage logs.
Frozen statistical inputs are hashed at launch and before each stage, not on
every minute poll. The launched supervisor uses `caffeinate -i` only for its
own lifetime and changes no global power setting. Its
[guard evidence](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/population-supervisor-guards.json) records
seven passing tests and the read-only 2,000-record readiness fixture; it does
not claim the still-pending canonical stages have passed.
