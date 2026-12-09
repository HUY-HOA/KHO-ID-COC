# ID catalog schema

Generated data is versioned under `data/generated/<game-data-version>/`. The current APK file is build 19.32.4; its embedded game-data fingerprint resolves to 19.32.2. Both values are recorded so the APK build and data version are not confused.

## `tables/`

Decoded CSV tables are preserved with original headers, source types, row values, and row indexes. These are the source records for game entities such as buildings, characters, heroes, pets, skins, obstacles, scenery, and UI/game definitions.

## `all-id-records/`, `id-index/`, and `global-id-index/`

- `all-id-records/` preserves compact records grouped by original table and row.
- `id-index/` indexes identifier-like fields without conflating their meanings.
- `global-id-index/` stores deduplicated GlobalID values and links back to source table/row references.

GlobalID is a game-entity identifier. It is not an asset ShortID or an asset UUID.

## `assets-scdb/`

The decoded SQLite `meta` table contains the APK's asset registry. It includes fields such as `path`, `assetFilename`, `assetType`, `shortid`, and `uuid`.

- `tables/meta/` preserves every source metadata row.
- `shortid-index/` indexes populated ShortID values.
- `id-index/` indexes other identifier-like values.

ShortID and UUID are separate asset identifier namespaces. A missing ShortID is retained as null; it is not fabricated from GlobalID or UUID.

## `2d-assets/`

`files/` stores the raw files classified by the APK inventory as 2D/UI assets, preserving original relative paths. The manifest stores file size, extension, SHA-256, and source APK path.

This bucket contains more than raster images. PNG and SCTX files are image/texture resources; SI files are icon/vector-style sources; JSON files are UI layout/schema/timeline sources; SC files are container resources. The manifest keeps these formats separate so consumers do not mistake a UI description for a rendered picture.

## `3d-assets/`

`sc3d/` stores every raw file found under the APK's `assets/sc3d/` directory, including GLB models, SCTX textures/material resources, and PNG companions. The manifest includes original archive path, size, extension, SHA-256, and stored path.

The APK also contains asset-registry metadata for 3D resources that are not bundled as standalone files in this APK. Those records remain in `asset-map/` with availability marked accurately; they are not represented as extracted binaries.

## `apk-assets/`

This is the full APK path inventory, not just the visual files. It records the path, size, extension, CRC32, and classification of every inventoried APK asset. It is used to distinguish a file that is present in the APK from a remote/on-demand registry entry.

## `asset-map/`

This is the unified lookup layer used by applications:

- `assets/`: all asset-registry rows from `assets.scdb`, including ShortID, UUID, asset type, path, filename, source row, and actual file availability.
- `by-short-id/`, `by-uuid/`, and `by-path/`: reverse lookup indexes.
- `game-entities/`: logic-table rows with their asset references and source provenance.
- `by-global-id/`: GlobalID-to-entity/asset-reference lookup.
- `references/`: each extracted reference field, its source table/row, match method, asset keys, and matched/unresolved status.
- `mapping-rules.json`: rules and identifier namespace definitions.

Mapping precedence is exact normalized asset filename/path, exact paired container/export reference (for example an icon export name paired with its SWF container), then exact basename. No substring/fuzzy matching or guessed IDs are used. Unresolved references are retained for audit.

A matched container export is a reference to an item inside a container file; it does not mean that the export was separately stored as a standalone image.

## `scindex-catalog/` and `binary-indexes/`

SCINDEX inputs are preserved with source paths and decode outcomes. Each SCINDEX file is decoded independently so one malformed index does not block the others. The current `assetdata.scindex` source is retained but remains unresolved because its header row count and physical payload layout disagree. Coverage reports this rather than inventing rows.

## `coverage.json` and provenance

Coverage reports decoded CSV/SCINDEX tables, asset-registry rows, unique GlobalIDs, ShortIDs, embedded 2D/3D assets, and failures. `source-manifest.json` records the APK release, package build, embedded game-data version, APK SHA-256, and extraction rules.

The catalog describes the supplied APK. An asset listed in the asset registry may be delivered on demand and therefore may not have its binary embedded in the APK. Such an item is metadata-mapped but is not marked as a locally stored file.
