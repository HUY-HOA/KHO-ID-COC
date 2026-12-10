# Audit coverage of every APK-derived GlobalID reference

## Purpose

The main `global-id-index/` contains 14,014 distinct values from more than one source namespace. A value appearing in that index is not automatically a game item, an artwork item, or a GlobalID that can be resolved to a visible entity.

`scripts/audit-global-id-reference-coverage.py` provides a reproducible coverage audit without merging those meanings. It reads every index chunk, validates chunk and manifest totals, counts the source namespaces, and verifies all 3,690 CSV references (both `logic/*.csv` and non-logic `csv/*.csv`) against their exact raw source rows.

## Classification

| Classification | Rule | Runtime interpretation |
|---|---|---|
| `logic_csv_entity_candidate` | At least one direct CSV reference under `logic/`, with exact GlobalID and Name verified against the raw source row | Entity candidate; still needs item/category/Base review before artwork use |
| `other_csv_identifier` | CSV reference exists, but no direct `logic/` identity was found | Keep as a source-specific identifier; do not assume it is an artwork item |
| `scindex_reference_identifier` | SCINDEX reference exists without a CSV reference | Preserve the SCINDEX namespace; do not promote it to an entity |
| `mixed_source_identifier` | Same value appears across logic/non-logic CSV and/or SCINDEX namespaces | Review every provenance before promoting or linking it |
| `other_source_identifier` | Reference source type is neither CSV nor SCINDEX | Preserve the source type for separate investigation |

The audit does not create artwork mappings, resolve unknown Base values, or perform fuzzy matching. Raw-row verification establishes the source provenance of each CSV GlobalID reference; it does not by itself establish that the referenced record is an artwork item. It does not change the underlying GlobalID index or canonical artwork registry.

## Run

From the repository root:

```bash
python3 -m py_compile scripts/audit-global-id-reference-coverage.py
python3 tests/test-audit-global-id-reference-coverage.py -v
python3 scripts/audit-global-id-reference-coverage.py --version-root data/generated/19.32.2 --summary-only
python3 scripts/audit-global-id-reference-coverage.py --version-root data/generated/19.32.2
```

The detailed report is written to:

`data/generated/19.32.2/global-id-index/reference-coverage-audit.json`

The GitHub Actions workflow runs regression tests and audits the active versioned source data. It uploads the complete report as a workflow artifact. A successful run on `main` also publishes the reproducible report beside the source index.


## Latest CI result — draft PR #1

GitHub Actions [run 48588139949](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48588139949) passed on the 19.32.2 source snapshot:
- 14,014 distinct indexed values / 17,080 source references.
- 3,690/3,690 CSV references validated against their exact raw source table, row, GlobalID, and Name (where populated).
- 1,826 direct logic CSV references and 1,864 non-logic CSV references are reported separately.
- 13,390 SCINDEX references remain identified as a separate source namespace, not promoted into artwork items.

The full report is available as the workflow artifact `apk-global-id-reference-coverage-audit`. The report artifact is attached to the draft PR workflow run; the `main` branch report is published only when the workflow runs on `main`.

## Expected baseline for APK build 19.32.4 / fingerprint 19.32.2

The current manifest declares:

- 14,014 distinct indexed values.
- 17,080 source references.
- 3,690 CSV references.
- 13,390 SCINDEX references.
- 1,826 direct `logic/` CSV references, each expected to validate against its raw table row.
- 1,864 non-`logic/` CSV references, which remain separately listed for review.

These are reference counts, not counts of missing entities or artwork. In particular, the 13,390 SCINDEX references must not be presented as 13,390 additional buildings, troops, spells, or other game items. The detailed report keeps source file, table, row, and source namespace separate so later work can establish what each identifier represents with evidence.
