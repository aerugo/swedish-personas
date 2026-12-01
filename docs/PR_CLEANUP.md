# PR cleanup and evidence preservation

This records the first cleanup at `bd9dff8`. The later
[current-only retirement](EVIDENCE.md#retired-release-implementations) removes
additional legacy release files; the counts below describe that earlier checkpoint.

The source comparison is against upstream v3 `52f3388`, using fork baseline
`0dfe5a2` before cleanup. The measured starting diff was **1,566 files**
(833,646 additions and 282 deletions), slightly newer than the earlier
1,554-file screenshot. The maintained diff is now **435 files** (205,924 additions and 282 deletions), a **72.2% reduction** in files and **75.3% fewer additions**.
No published history was rewritten. Files added by this branch and later
removed disappear from the net upstream comparison.

## What the files were, and where they went

| Directory | Before | After | Treatment |
|---|---:|---:|---|
| `research/` | 1,005 | 105 | Keep compact statistical values, catalogs, transformations and active models; archive original publications, large tables, training inputs and working experiments. |
| `reports/` | 186 | 3 | Archive generated reports and replay snapshots; keep concise current acceptance records. |
| `experiments/` | 25 | 0 | Archive superseded implementations with their dependencies and tests. |
| `tests/` | 153 | 126 | Keep maintained pipeline tests; archive research-driver/experimental tests; add archive integrity and name-parity coverage. |
| `docs/` | 25 | 19 | Archive diaries and repeated plans; keep operational documents, evidence guide and this summary. |
| `data/` | 30 | 29 | Archive generated validation output; retain extracted statistical values and source metadata. |
| `src/` | 103 | 103 | Keep maintained implementation and compatibility surfaces. |
| `scripts/` | 16 | 17 | Keep operational/extraction scripts; add verified archive retrieval. |
| `evidence/` | 0 | 10 | Compact property index, original metadata, manifests and verification receipts. |
| `report_v4/` | 4 | 4 | Keep report implementation and illustrated pipeline guide; repair archived-source links. |
| `config/`, `slurm/`, `.github/`, root | 19 | 19 | Keep setup, execution configuration, CI, packaging and repository entry points. |
| **Total** | **1,566** | **435** | **1,131 fewer files in the net PR** |

The earlier 183-file preservation selection was a starting inventory, not a
reason to discard other sources. All 1,005 tracked research files were preserved
before pruning. The final 105-file Git selection was checked against runtime
inputs, active catalogs, transformations and maintained tests. Some retained
files also have immutable historical copies in the archives.

## Preservation guarantees

[Versioned release assets](https://github.com/aerugo/swedish-personas/releases/tag/evidence-v1)
preserve **2,461 files** across statistical evidence, name-model evidence and
development history. All three archives and the 38-file runtime bundle were
published, downloaded anonymously, and verified in full **before** removing
1,146 tracked copies. The [download receipt](../evidence/archive-verification.json)
records the actual archive hashes and completion times. Every pruned file's
current bytes matched its archived member checksum before removal.

[Manifests](../evidence/archives.json) preserve original paths, individual SHA-256
hashes, sizes, modes, source URLs and available retrieval/license metadata.
Original catalogs and historical snapshots remain byte-for-byte unchanged.
Faker's MIT license and pinned revision accompany its archived lexicons and
training evidence. Unknown publisher licenses or retrieval dates remain marked
as unknown; archive creation dates do not substitute for retrieval dates.

The [property index](../evidence/README.md) covers **231 active statistical
properties plus four identifiers**. It connects extracted values and JSON
pointers, transformation code, source IDs, table/page locators, archived
originals, indirect model evidence and modelling assumptions. Sources never
captured in the completed baseline retain their recorded evidence gaps.

## Runtime compatibility and verification

Setup restores required inputs at the same paths with unchanged bytes. All
previously pinned runtime files retain their hashes; the bundle now also
supplies the original references needed by the automatic-quality path. Large
outputs, pretrained weights and training inputs stay outside ordinary Git.
Existing local population/report outputs were preserved.

The [verification receipt](../evidence/cleanup-verification.json) records:

- A clean source checkout, `uv sync --locked`, and the default anonymous asset
  downloader: **124 verified inputs, 38 installed**.
- **210 passing focused tests**, including archive safety/integrity, bootstrap,
  names, statistics, automatic generation, population access and release checks.
  The 55 affected release/public-route tests also passed after the final link
  changes; these overlap with the 210, rather than adding to the count.
- Real name/statistical sampling, a frozen four-person writer-input CLI run,
  and a queryable 32-person population with name/ID lookup.
- Exact equality of 12 complete records at seed `2026120101`, including names,
  assignments, probabilities, draws, receipts and joint state. Canonical record
  hash: `0cb2943b21a341b40ee4e67744dded12738a04c277f41a503725bce36effb383`.
- Browser checks of all 235 evidence entries, search, source/model expansion,
  desktop and 390px mobile layout, and absence of JavaScript errors.

Full historical unittest discovery still needs external historical run fixtures;
the focused result is not a claim that those absent fixtures pass. No provider
inference or Slurm deployment was needed for this packaging change. Historical
release seals remain bound to their original archived code and documents;
current release review uses the maintained evidence documents.

See [setup](SETUP.md) for reproduction and the [archive guide](EVIDENCE.md) for
verified download, separate-directory restoration and historical report paths.
