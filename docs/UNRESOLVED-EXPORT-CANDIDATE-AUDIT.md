# Unresolved exact export candidate audit

## Purpose

The active APK-derived asset map contains 134 unresolved references. Most are internal export names for SWF containers, and some source rows do not state a container path. This report checks whether those exact names occur in the decoded `assetdata.scindex` movie-clip table.

The audit is deliberately conservative:
- It validates each unresolved reference against the exact raw source CSV row, including table, source filename, row, field value, and GlobalID/Name where present.
- It matches export names exactly against `assetdata-links/tables/movie-clip/`.
- It checks whether the same source row explicitly contains a paired `*SWF` container path.
- It labels globally unique names without a source container as candidates, not as confirmed mappings.
- It never modifies the canonical asset map or changes an unresolved reference to matched.

## Candidate statuses

| Status | Meaning |
|---|---|
| `EXACT_SOURCE_PAIR_MATCH` | The raw source row supplies a container path and the exact movie-clip index contains that export in that same container. |
| `UNIQUE_EXPORT_CANDIDATE_NO_SOURCE_CONTAINER` | The export name occurs in only one container in the APK-derived movie-clip index, but the source row does not supply a container path. |
| `AMBIGUOUS_EXPORT_NAME_ACROSS_CONTAINERS` | The exact export name appears in more than one container; source context is required. |
| `SOURCE_CONTAINER_MISMATCH` | The source row has a container path, but no exact movie-clip record for that export is found in it. |
| `NO_EXACT_MOVIE_CLIP_CANDIDATE` | No exact export-name row was found. |
| `AMBIGUOUS_SOURCE_ROW_CONTAINER` | More than one distinct source-row SWF path is present, so the container context is not singular. |

A candidate is not an approved artwork mapping. A unique name without a source container remains a review item until the source relationship is accepted under the repository's mapping policy.

## Run

```bash
python3 -m py_compile scripts/audit-unresolved-export-candidates.py
python3 tests/test-audit-unresolved-export-candidates.py -v
python3 scripts/audit-unresolved-export-candidates.py --version-root data/generated/19.32.2 --summary-only
python3 scripts/audit-unresolved-export-candidates.py --version-root data/generated/19.32.2
```

Output:

`data/generated/19.32.2/asset-map/unresolved-export-candidates.json`

GitHub Actions executes the regression tests, verifies all unresolved references against the active raw CSV rows, and uploads the full report as an artifact. The generated report is additive; it does not overwrite the canonical reference chunks or alter their statuses.
