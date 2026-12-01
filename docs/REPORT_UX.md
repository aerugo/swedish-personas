# Population atlas: local report interface

The buildless report lives in `report_v4/`. It reads the persisted statistical
population through a bounded local query API; it does not download ten million
rows into the browser. The pipeline explanation works without that service.
An optional generated `report_v4/report-data.json` supplies actual saved summary
statistics and biography data when the server is absent. No demonstration counts
are silently substituted for a missing population.

Run the local store and report together from the repository root:

```sh
.venv-names/bin/python src/population_store.py \
  --data artifacts/releases/v4/population --frontend report_v4 --port 0
```

Use Python 3.11 with the dependencies in `requirements-names.txt`; the command
above uses the project's existing `.venv-names` environment.

Open the loopback URL printed by the server. Port 0 selects an available local port.
The command requires materialized Parquet shards;
the complete release also requires finished indexes/aggregates and biography
artifacts. `pipeline.html` is the illustrated reading edition of
`docs/PIPELINE_REPORT_V4.md`; keep it synchronized when finalizing methodology.
Rebuild it with the dependency-free [renderer](../scripts/render_pipeline_report.py):

```sh
python3 scripts/render_pipeline_report.py
```

The renderer resolves the repository from its own location. Invoking the script
by absolute path also works from another working directory.

The completed atlas queries the expanded population Parquet files, name/ID
index, manifests, catalogs and summaries, and reads exported biographies and
public traces. It also serves the frontend and explicitly allowed documentation
and evidence files. Original shards, frozen replay inputs, the build fit-cache
and private generation receipts are retained for reproduction and review; they
are separate from the population files queried by the report. The complete
generation workspace therefore has a larger disk footprint than the report's
runtime inputs.

## Reader workflow

1. **Overview:** actual materialized count, saved biography count, property
   coverage, reference period, connection state, and delivery status; an actual
   age-by-registered-sex population pyramid and county composition. Source
   reference totals and limits are explained separately; source/model
   comparisons belong to the population acceptance evidence.
2. **Population:** searchable property dictionary; full-draw distributions;
   optional filters; count/share modes; explicit all-record or assigned-only
   denominator; bounded value tables and CSV export with explicit truncation.
   Structured parent properties link to their children instead of exporting
   an aggregate CSV.
3. **Relationships:** choose a second property for cross-tabs. Cells expose
   counts, row shares, or full-filtered-population shares and can add filters.
4. **People:** search the complete population by name, fragment, or exact ID;
   paginate; distinguish people sharing a name; inspect the full record even
   when it has no biography.
5. **One hundred lives:** search the preselected biography sample; read eleven
   Swedish text fields and two lists; inspect the original statistical record;
   view exact saved prompts, model IDs, parameters, and responses. Derived
   editorial text shows its accepted revision provenance while original
   generation and explicit recovery histories remain inspectable.
6. **Method:** illustrated stage sequence, input/output explanation, joint-name
   uncertainty, probability/priority distinctions, and linked release evidence.

The atlas deliberately labels every person synthetic. Name lookup is a search
of fictional records, not a resident-identification service. The hero diagram
is labeled a process illustration, not a measured map or chart.

## API contract

The frontend defaults to `/api`; set `window.REPORT_API_BASE` before loading
`app.js` to use another same-origin prefix. Every endpoint returns JSON. Errors
use a non-2xx status with `{ "error": "readable message" }`. The service must
bind to loopback by default and serve the report plus permitted documentation
and evidence files. It must not expose credentials or arbitrary filesystem paths.

| GET endpoint | Query | Response |
| --- | --- | --- |
| `/api/metadata` | None | Manifest: `population_size`, `materialized_count`, `status`, `seed`, `recipe`, `name_model`, optional `reference_year`, `biography_model`, `properties`. |
| `/api/properties` | None | Array of property descriptors, or `{properties:[...]}`. |
| `/api/distribution` | `property`, JSON `filters` | `{total,assigned,missing,distinct,values:[{value,label?,count}],min?,max?,mean?,property?,unavailable,truncated,bins?}`. Exact whole-subset aggregates; bounded value tables declare truncation. Structured parents return `presentation:"structured"` and child IDs. |
| `/api/crosstab` | `x`, `y`, JSON `filters` | `{x,y,total,cells:[{x,y,count}],truncated}`; bounded responses explicitly declare omitted cells. |
| `/api/search` | `q`, JSON `filters`, `limit`, `offset` | `{results:[{index,uuid,name,age,sex,kommun,lan,has_biography?}],total,limit,offset}`. |
| `/api/person/:id` | None | `{person:{index,uuid,name,base,properties,availability,origins},biography?:{texts,...lists},trace?}`; a bare statistical person is also accepted. |
| `/api/biographies` | None | `{items:[full profiles],manifest:{model,...}}`; `{results:[{uuid,name,age,kommun,occupation,excerpt,status}],completed_count,model}` or a bare array is also accepted. |
| `/api/trace/:id` | None | `{stages:[{stage,status?,receipt:{model,request:{model,messages,temperature,max_tokens},text,...}}]}`. Preserve exact request/response content. |

Property descriptors are `{id,label,domain,type,unit?,reference_period?,
source_ids?,notes?,description?,eligibility?,value_labels?,role?}`. Types are
`categorical`, `number`, `boolean`, or `json`. `role:"identifier"` excludes a
property from distribution menus while keeping it available on a person record.
Examples include `base.age`, `base.kommun`, and `component.som_book_reading`.

Filters are an object keyed by property ID. Arrays mean OR within one property;
different properties combine with AND. `[null]` selects unassigned records.
Numeric `{min,max}` bounds are inclusive; either can be omitted. Continuous
histogram bars use `{min,max,max_exclusive:true}` except for the final bin,
so adjoining bins never overlap. Exact discrete-value bins keep both bounds
inclusive. Adding a bar
or cross-tab filter replaces that property's current condition. Adding a
categorical value through the form adds it to the property's OR selection.
Every filter remains visible and independently removable.

Unfiltered property browsing shares the overview's saved full-population summary.
All 231 current distributions come from the persisted 10M draw and switch without a new
table scan. Filtered views query the API for the selected subset. While a query
is pending, the previous statistics, chart, table and CSV action are cleared;
late responses cannot replace a newer selection. Errors leave an explicit
message instead of displaying another property's figures.

The API owns validation, parameterized queries, result limits, numeric bound
checks, Unicode/diacritic search policy, and consistent query snapshots. The
frontend never interpolates user or model text into HTML: all dynamic content
uses text nodes. A 120-second request timeout reports an explicit error; it
does not fall back to a smaller fake population.

## Denominators and chart rules

- `total` is all matching statistical records, including unassigned values.
- `assigned` is the denominator after excluding null/unassigned values.
- Unresolved strings are assigned categories, not silently merged into null.
- Original source unknown codes (`US`, `0002`, `00`), a negative employee-register
  response and unavailable assignments remain separate. The supplemental
  foundational projection exposes the selected health indicator and response;
  it does not imply a full set of observed answers for all health conditions.
- Assigned-only mode keeps the unassigned bar visible but marks its share as
  excluded from the denominator.
- Broad numerical distributions are grouped for the bar chart. Age uses
  five-year bins with a distinct `100+` category. Value tables and CSV
  retain exact drawn values within their declared response bound. Category charts show the 24 largest categories
  by default; coverage and omitted count are explicit. The client requests up to
  1,000 distinct values. If the service marks a distribution truncated, the
  table and CSV are explicitly labeled bounded too.
  Numeric histograms supplied by the service aggregate all matching records,
  even when the exact-value table is bounded. Structured parent objects link
  to their scalar child properties rather than claiming a readable distribution
  of large JSON objects.
- Cross-tabs display up to 14 row values and ten column values by frequency.
  The caption reports displayed versus returned category counts and record
  coverage. Row percentages use the complete row, including hidden columns,
  and are disabled if the service's 10,000-cell response is truncated.
- Source population counts, model expectations, actual synthetic counts,
  narrative priorities, and observed text mentions must not share an
  ambiguous rate label.

## Static data

The optional `report-data.json` has:

```json
{
  "metadata": {"population_size": 10000000, "materialized_count": 10000000,
               "status": "complete", "seed": 0},
  "properties": [],
  "summary": {"properties": {}},
  "biographies": []
}
```

This is a schema example, not measured output. The assembler must populate it
from verified artifacts. `summary.properties[id]` uses the distribution response
shape. Full biography objects can be included for offline reading. Browsers
may block `fetch()` under `file://`; use a local HTTP server or embed the same
object as `window.REPORT_DATA`. Full-population search/filter/cross-tab controls
are disabled when the live dataset service is unavailable.

## Interaction and accessibility

The interface uses semantic landmarks, visible labels, native form controls,
focus indicators, a skip link, accessible result statuses, table alternatives
to charts, and reduced-motion support. The person dialog supports Escape,
keyboard focus containment through native `<dialog>`, named tabs, and arrow/Home/
End tab navigation. Individual biography sections retain Swedish `lang` markers.
Responsive layouts stack filters, charts, cards, and the pipeline on small
screens. Desktop charts and the returned distribution remain available as
tables; no meaning depends on color alone.

All 100 accepted biographies are attached to the full 10M store with public
original-generation and correction traces. Each delivered portrait exposes
all eleven texts and both lists, while the other 9,999,900 people retain their
statistical record without an invented biography. The final delivered-source
desktop/mobile, public-content and restart evidence is tracked in the
[acceptance register](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/docs/RELEASE_V4_STATUS.md).

The original [28-check fixture](EVIDENCE.md#historical-reports "Archived original: reports/release-v4/ui-fixture/checks.json")
used 120 development records. A later 28-check 10M development run had no exported
biographies and four explicitly labelled inline rendering fixtures. Its source
binding predates the final age wording and is preserved as development evidence,
not full-cohort acceptance. Repository-only history is
`reports/release-v4/ui-population-development/binding-receipt.json` and
`reports/release-v4/ui-population-development/checks.json`.

The independent [canonical API verification](https://github.com/aerugo/swedish-personas/blob/0dfe5a2ec27a83123b47744ee816997cefa717b5/reports/release-v4/population-api-acceptance.json)
passed 146 assertions across 58 HTTP requests on the complete 10M population.
The linked receipt records measured median, p95 and maximum local HTTP latency
against the declared 10 s maximum bound.
Requests ran sequentially, including first-use queries, with independent oracle
scans between requests; this is not a concurrent-load benchmark. The final
browser run must bind the delivered frontend and all 100 exported biographies
and traces; generation or API checks alone cannot establish that result.

## Verification before acceptance

Run JavaScript syntax checking and inspect the report at desktop and mobile
widths. On the full materialized dataset, verify an unfiltered count, combined
filters, numeric bounds, null/unresolved categories, denominator switching,
distribution CSV, and a cross-tab against independent database queries. Verify
exact-ID, Unicode, duplicate-name, empty, and multi-page searches. Open a person
without text and several selected biographies; confirm eleven fields, both
lists, original record equality, exact prompt trace, keyboard behavior, and
backdrop/Escape closing. Record measured full-dataset query latency.

The frontend alone cannot establish data or prose acceptance. The 10M
population has its own acceptance receipt and the 100 biographies have complete
Codex readings; final operational/public/browser evidence and the exact
delivery manifest bind the report release. Automatic Slurm production uses
separate machine quality gates, described in [Slurm operations](RUNNING_ON_SLURM.md),
and does not require the showcase editorial workflow.

The active dictionary contains only fields with assigned values somewhere in the full draw. Conditional fields retain nulls and their source-scope explanations. Research proposals and empty aliases are absent from menus, filters, person records, CSVs and the static bundle. Original prompts remain exact historical evidence in the generation trace. See [field cleanup](FIELD_CLEANUP_V4.md).
