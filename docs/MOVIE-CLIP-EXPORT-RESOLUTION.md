# Exact movie-clip export resolution

## Purpose

The asset map originally left 134 APK-derived export references unresolved because the source logic row did not provide a usable SWF container path. The archive now has a complete decoded `assetdata.scindex/movie-clip` crosswalk with 26,675 export records. This resolver uses that APK-derived evidence to connect an export name to its SWF container and stored asset record where—and only where—the exact export name is globally unique.

## Exact matching rule

The resolver `scripts/resolve-unique-movie-clip-exports.py`:
1. Reads every chunk in `assetdata-links/tables/movie-clip/` and validates its manifest row counts.
2. Reads each unresolved export reference from the canonical asset-map reference chunks.
3. Verifies the reference's exact source table, CSV file name, row index, field value, and any populated GlobalID/Name against the raw CSV row.
4. Checks inherited or direct source-row SWF/container context. If that context conflicts or is ambiguous, the reference is not resolved.
5. Requires the exact export name to identify one unique SWF path and one unique asset key across the full movie-clip index.
6. Requires the matching container binary to be stored in the catalog with a recorded SHA-256.
7. Updates the canonical reference record and the corresponding `game-entities` and `by-global-id` copies.

No basename, substring, fuzzy, or name-similarity matching is used. Duplicate export names in different SWF containers remain unresolved.

## Build result for APK 19.32.4 / fingerprint 19.32.2

GitHub Actions run [48588139894](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions/runs/48588139894) completed successfully, including the resolver regression tests, real-catalog update, and `validate-catalog.py --hash`.

| Metric | Result |
|---|---:|
| All asset references scanned | 14,170 |
| Previously matched | 14,036 |
| Newly resolved by exact movie-clip export | 131 |
| Matched after resolution | **14,167** |
| Still unresolved | **3** |
| Movie-clip records scanned | 26,675 |
| Per-row `game-entities` copies updated | 131 |
| `by-global-id` copies updated | 4 |

The 131 new links each identify one exact container, one asset key, and a stored binary. The generated reference has `relation=export_inside_asset_container`, `match_method=unique_exact_movie_clip_export_name`, the exact `container_reference`, and the original `export_name`.

## Three unresolved references retained

The three remaining references are in `logic/special_abilities`:
- Row 1964: `OverrideExportNameBase=townhall_base`
- Row 1966: `OverrideExportNameBase=townhall_lvl10_base`
- Row 1968: `OverrideExportNameBase=townhall_base`

Each name occurs in both `sc/building_bases.sc` and `sc/buildings.sc`. The source row does not establish which of the two containers applies. They remain `unresolved`; the resolver does not guess.

## Outputs and repeatability

The workflow uploads the generated asset-map snapshot as artifact `apk-asset-map-after-unique-movie-clip-resolution` (artifact ID `16426541498`). Its report is:

`data/generated/19.32.2/asset-map/movie-clip-export-resolution.json`

Run locally from the repository root:

```bash
python3 -m py_compile scripts/resolve-unique-movie-clip-exports.py
python3 tests/test-resolve-unique-movie-clip-exports.py -v
python3 scripts/resolve-unique-movie-clip-exports.py --version-root data/generated/19.32.2
python3 scripts/validate-catalog.py data/generated/19.32.2 --hash
```

The resolver is integrated into `.github/workflows/build-apk-asset-catalog.yml` immediately after the assetdata crosswalk is built and before the logic asset links. Future APK catalog builds will repeat the exact join for that versioned catalog.

**Publication note:** This result is currently a validated GitHub Actions artifact on draft PR #1, not yet merged into `main`. The existing published `main` snapshot remains at 14,036 matched / 134 unresolved until the PR is accepted and the catalog build publishes the updated asset map. No existing binary, ID, or source table was changed or deleted.
