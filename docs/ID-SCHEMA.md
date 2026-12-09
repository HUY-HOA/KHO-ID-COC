# ID catalog schema

Generated data is versioned under `data/generated/<game-version>/`.

## tables/

Each decoded CSV becomes a JSON file preserving its source table, original headers, type row, and retained source rows. In mixed tables, explicit 3D-only fields, 3D asset paths and model payloads are blanked while non-3D IDs, TIDs, metadata, and 2D icon/art references remain.

## all-id-records/

`manifest.json` lists chunks grouped by source table. Each record preserves its source row, exact GlobalID field when present, internal-name candidate, text-ID candidate, identifier-like fields, and provenance. Complete source rows remain in `tables/`.

## id-index/

`manifest.json` lists compact index chunks grouped by source table. Each entry is `[value, field, row_index, internal_name, text_id]`. The original field name is retained, so a GlobalID, TID, file reference, internal name, and asset ShortID are not conflated.

## scindex-catalog/

Contains parsed row data, metadata, and exact GlobalID references from the 17 source SCINDEX files. The source file name and row index are retained. Parser metadata/raw row data remain available where the upstream format does not expose all fields as ordinary text.

## assets-scdb/

The decoded SQLite database is exported by table. It contains 6,515 rows in the `meta` table for this source version. All source columns and values are preserved with row provenance, except explicit 3D-only paths/fields/payloads blanked for the 2D catalog.

- `id-index/`: all identifier-like fields by table/row.
- `shortid-index/`: 2D asset ShortIDs with path, asset filename, UUID and asset type. ShortID is not a GlobalID.

## global-id-index/

Deduplicated exact GlobalID values. Each record links back to its CSV and SCINDEX source table/row. Asset ShortIDs, UUIDs, TIDs and internal names are kept in their own indexes.

## binary-indexes/

Decompressed SCINDEX/SCDB inputs are preserved with status and provenance. Their interpreted outputs are in `scindex-catalog/` and `assets-scdb/`. A decoded file is not automatically proof that every opaque subfield in every payload has been semantically classified.

## coverage.json

Reports CSV table count, row counts, 3D filters, SCINDEX decode coverage, SQLite table coverage, GlobalID counts, asset ShortID counts, and errors/unparsed sources.

## Provenance and limits

Every generated record originates in the APK-derived package identified by `source-manifest.json`. The current catalog covers the structured tables/indexes in the supplied 19.32.2 package. It does not assert coverage of dynamic/server-generated IDs, every previous game version, or every still-opaque binary payload.

## 2D-only policy

Dedicated 3D tables/files are excluded. For mixed tables, only explicit 3D-only fields and 3D asset paths/payloads are blanked. The containing record and its non-3D identifiers remain. In `assets.scdb`, 3D-only asset rows are excluded from the 2D ShortID index while source rows remain traceable.
