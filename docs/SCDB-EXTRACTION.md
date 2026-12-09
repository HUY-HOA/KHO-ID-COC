# assets.scdb data extraction

The APK-derived `assets.scdb` file is decompressed with the Supercell file decoder and inspected as a SQLite 3 database. The workflow uses Python's built-in `sqlite3`; no third-party asset-ID catalog is imported.

Every non-internal SQLite table and view is exported with its original columns and rows. Source table name, schema, row number, and source file are preserved. Identifier-like columns are separately indexed. Only a source column explicitly named `GlobalID` is merged into the version-wide `global-id-index/`; the SQLite `shortid` field is a separate asset identifier and has its own `shortid-index/`.

Explicit 3D-only columns and values pointing to `sc3d/`, `3d/`, or common 3D model file extensions are blanked in the 2D catalog while the containing row and its other identifiers remain.

Outputs:

- `data/generated/<version>/assets-scdb/manifest.json`: SQLite extraction coverage and schema summary.
- `data/generated/<version>/assets-scdb/tables/`: complete per-table row chunks.
- `data/generated/<version>/assets-scdb/id-index/`: identifier-like fields by table and row.
- `data/generated/<version>/assets-scdb/shortid-index/`: numeric asset ShortIDs joined to 2D asset path, filename, UUID, and type; 3D-only asset rows are excluded from this 2D index.
- `data/generated/<version>/global-id-index/`: deduplicated GlobalID index, cross-referenced to CSV, SCINDEX and SQLite rows.

Any table that fails to decode is recorded in the manifest; it is not silently skipped.